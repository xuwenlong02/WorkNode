"""Cold debug apps are initialized only after a verified HDC sandbox rejection."""
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from core.devices import DeviceRef, DeviceService
from core.devices.hdc_errors import SandboxUnavailableError, check_hdc_rejection
from core.devices.sandbox_files import SandboxFileService
from core.devices.sandbox_lifecycle import ensure_debug_sandbox, launch_target, _main_ability


BUNDLE = 'com.hxa.flutter.flutter_live_motion'
REJECTED = '[Fail][E003001] Invalid bundle name: ' + BUNDLE


def metadata(debug=True, name=BUNDLE, **changes):
    value = dict(name=name, entryModuleName='entry', applicationInfo=dict(debug=debug, enabled=True),
                 hapModuleInfos=[dict(name='entry', moduleName='entry', moduleType=1, mainAbility='EntryAbility')])
    value.update(changes)
    return name + ':\n' + json.dumps(value)


class SandboxLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.device = DeviceRef('harmony', 'fixture-device')

    def test_real_service_classifies_protocol_rejection_before_missing_shell_marker(self):
        paths = Mock()
        paths.resolve.return_value = 'hdc'
        runner = Mock(return_value=subprocess.CompletedProcess([], 0, REJECTED.encode(), b''))
        service = DeviceService(paths, runner=runner)
        with self.assertRaises(SandboxUnavailableError) as caught:
            service.shell(self.device, ['pwd'], bundle=BUNDLE)
        self.assertEqual(caught.exception.bundle, BUNDLE)
        self.assertNotIn('没有返回完整退出状态', str(caught.exception))
        self.assertIn(REJECTED, str(caught.exception))
        for text in (REJECTED, '[Fail][E003001] The specified bundle name "' + BUNDLE
                     + '" is not a debug application or the debug application path does not exist'):
            with self.subTest(text=text), self.assertRaises(SandboxUnavailableError):
                check_hdc_rejection(text, BUNDLE)
        with self.assertRaises(RuntimeError) as mismatch:
            check_hdc_rejection(REJECTED, 'com.other.app')
        self.assertNotIsInstance(mismatch.exception, SandboxUnavailableError)

    def test_cold_app_full_shell_pipeline_launches_selected_main_once_then_retries_original(self):
        paths = Mock()
        paths.resolve.return_value = 'hdc'
        mounted = False
        calls = []
        def run(argv, **_):
            nonlocal mounted
            calls.append(argv)
            script = argv[-1]
            marker = re.search(r'__WORKNODE_EXIT_[0-9a-f]+__', script)[0]
            if '-b' in argv and not mounted:
                body = REJECTED
            else:
                if script.startswith('bm dump -n '):
                    value = metadata()
                elif script.startswith('aa start '):
                    mounted = True
                    value = 'start ability successfully.'
                else:
                    value = 'sandbox command complete'
                body = value + '\n' + marker + '0\n'
            return subprocess.CompletedProcess(argv, 0, body.encode(), b'')
        service = DeviceService(paths, runner=run)
        sandbox = SandboxFileService(service, BUNDLE)
        result = sandbox.shell(self.device, ['ls', '/data/storage/el2/base'])
        self.assertEqual(result, 'sandbox command complete')
        launches = [argv[-1] for argv in calls if argv[-1].startswith('aa start ')]
        self.assertEqual(len(launches), 1)
        self.assertTrue(launches[0].startswith('aa start -a EntryAbility -b ' + BUNDLE + ' -m entry;'))
        self.assertEqual(calls[0][:-1], calls[-1][:-1])
        self.assertEqual(calls[0][-1].split('; _worknode_status')[0], calls[-1][-1].split('; _worknode_status')[0])
        self.assertNotIn('kill', '\n'.join(' '.join(args) for args in calls))

    def test_ready_app_is_not_relaunched_when_another_worker_already_recovered_it(self):
        service = Mock()
        service.shell.return_value = 'sandbox'
        ensure_debug_sandbox(service, self.device, BUNDLE)
        service.shell.assert_called_once_with(self.device, ['pwd'], timeout=3, bundle=BUNDLE)

    def test_non_debug_missing_or_disabled_app_does_not_get_started(self):
        for output in (metadata(debug=False), metadata(name='com.other.app'), 'not installed',
                       metadata(applicationInfo=dict(debug=True, enabled=False))):
            service = Mock()
            service.shell.side_effect = [SandboxUnavailableError(BUNDLE, REJECTED), output]
            with self.subTest(output=output), self.assertRaises(ValueError):
                ensure_debug_sandbox(service, self.device, BUNDLE)
            self.assertEqual(service.shell.call_count, 2)

    def test_entry_module_and_component_names_are_validated_before_launch(self):
        for changes in (dict(hapModuleInfos=[]), dict(hapModuleInfos=[dict(moduleType=1, mainAbility='EntryAbility; command')]),
                        dict(entryModuleName='', hapModuleInfos=[dict(moduleType=1), dict(moduleType=1)])):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                _main_ability(metadata(**changes), BUNDLE)

    def test_provision_type_debug_app_without_boolean_passes_debug_gate(self):
        """rea 逆向（DevEco SandboxUtil）：云签 debug-profile 应用可能只报 appProvisionType=debug、无布尔 debug。"""
        texts = (metadata(applicationInfo=dict(appProvisionType='debug', enabled=True)),
                 metadata(applicationInfo=dict(debug=False, appProvisionType='debug', enabled=True)),
                 metadata(applicationInfo=dict(debug='true', enabled=True)))
        for text in texts:
            with self.subTest(text=text):
                self.assertEqual(_main_ability(text, BUNDLE), ('EntryAbility', 'entry'))
        service = Mock()
        service.shell.side_effect = [SandboxUnavailableError(BUNDLE, REJECTED),
                                     metadata(applicationInfo=dict(appProvisionType='debug', enabled=True)),
                                     'start ability successfully.', 'sandbox']
        ensure_debug_sandbox(service, self.device, BUNDLE)
        self.assertEqual(service.shell.call_count, 4)

    def test_non_debug_rejection_names_the_failing_criterion(self):
        with self.assertRaisesRegex(ValueError, 'appProvisionType'):
            _main_ability(metadata(applicationInfo=dict(appProvisionType='release', enabled=True)), BUNDLE)
        with self.assertRaisesRegex(ValueError, '未安装'):
            _main_ability('not installed', BUNDLE)

    def test_launch_target_resolves_entry_without_debug_gate(self):
        """Profiler 启动对齐 DevEco Insight：release 应用也能启动采集，仅校验归属与入口。"""
        for text in (metadata(debug=False), metadata(applicationInfo=dict(appProvisionType='release', enabled=True)),
                     metadata(applicationInfo=dict(appProvisionType='debug', enabled=True))):
            with self.subTest(text=text):
                self.assertEqual(launch_target(text, BUNDLE), ('EntryAbility', 'entry'))
        with self.assertRaisesRegex(ValueError, '其他应用'):
            launch_target(metadata(name='com.other.app'), BUNDLE)
        with self.assertRaisesRegex(ValueError, '未安装'):
            launch_target('not installed', BUNDLE)

    def test_mount_delay_is_bounded_and_unknown_failures_do_not_get_retried(self):
        error = SandboxUnavailableError(BUNDLE, REJECTED)
        service = Mock()
        service.shell.side_effect = [error, metadata(), 'start ability successfully.'] + [error] * 7
        with patch('core.devices.sandbox_lifecycle.time.sleep') as sleep, self.assertRaisesRegex(RuntimeError, '仍不可用'):
            ensure_debug_sandbox(service, self.device, BUNDLE)
        self.assertEqual(sleep.call_count, 6)
        for text in ('设备操作已取消', 'timed out', '设备端命令失败（1）：Permission denied',
                     '设备端命令失败（1）：' + REJECTED):
            service = Mock()
            service.shell.side_effect = RuntimeError(text)
            sandbox = SandboxFileService(service, BUNDLE)
            with self.subTest(text=text), patch('core.devices.sandbox_files.ensure_debug_sandbox') as recover:
                with self.assertRaisesRegex(RuntimeError, re.escape(text)):
                    sandbox.shell(self.device, ['rm', '/data/storage/el2/base/owned-test-file'])
                recover.assert_not_called()
                self.assertEqual(service.shell.call_count, 1)

    def test_send_and_receive_recover_only_pre_transfer_bundle_rejection(self):
        for method in ('push', 'pull'):
            service = Mock()
            operation = getattr(service, method)
            operation.side_effect = [SandboxUnavailableError(BUNDLE, REJECTED), 'complete']
            sandbox = SandboxFileService(service, BUNDLE)
            args = ('host-file', '/data/storage/el2/base/file') if method == 'push' else ('/data/storage/el2/base/file', 'host-file')
            with self.subTest(method=method), patch('core.devices.sandbox_files.ensure_debug_sandbox') as recover:
                self.assertEqual(getattr(sandbox, method)(self.device, *args), 'complete')
                recover.assert_called_once_with(service, self.device, BUNDLE)
                self.assertEqual(operation.call_args_list[0], operation.call_args_list[1])
            operation.reset_mock()
            operation.side_effect = [SandboxUnavailableError(BUNDLE, REJECTED)] * 2
            with patch('core.devices.sandbox_files.ensure_debug_sandbox') as recover, self.assertRaises(SandboxUnavailableError):
                getattr(sandbox, method)(self.device, *args)
            self.assertEqual(operation.call_count, 2)

    def test_file_transfer_service_retains_typed_bundle_rejection_for_recovery(self):
        paths = Mock()
        paths.resolve.return_value = 'hdc'
        runner = Mock(return_value=subprocess.CompletedProcess([], 0, REJECTED.encode(), b''))
        service = DeviceService(paths, runner=runner)
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / 'fixture.txt'
            source.write_bytes(b'fixture')
            for operation in (lambda: service.push(self.device, source, './data/file', bundle=BUNDLE),
                              lambda: service.pull(self.device, './data/file', source, bundle=BUNDLE)):
                with self.assertRaises(SandboxUnavailableError):
                    operation()


if __name__ == '__main__':
    unittest.main()
