"""hypium 设备租约的 run 生命周期 + 投屏入口门禁（Fake 服务/驱动，零 hypium/hdc）。

覆盖（对应 driver_manager「租约按 run 让出」设计，勿回退成 connect 后持有到退出）：
- end_run 最后一个令牌归还时让出租约、驱动保活；多 run 并存时租约保持。
- 让出后 ensure_lease / connect 复用路径自动重取；设备被占时报可读错误。
- ClaudeAIClient._on_run_finished 归还全部令牌；基类钩子为 no-op。
- close 真正让出设备：关驱动之外，结束它在设备上留下的 uitest 守护进程（带扩展名的不碰）。
- release：run 活跃时拒绝；空闲时断开并结束守护进程。
- run 开始时核对保活的驱动：守护进程已被别处结束 / 换了，就丢弃驱动（不去动设备上的进程）。
- 投屏门禁：没连接放行 / run 活跃拦截 / 空闲连接直接让出（不再询问）。
"""
import sys
import time
import unittest
from types import SimpleNamespace
from unittest import mock

from core.devices.models import DeviceBusyError
from core.ai_module.mcp.hypium_tool import driver_manager as dm
from core.ai_module.mcp.hypium_tool.driver_manager import DriverManager


class FakeDeviceService:
    """记录 acquire/release 的设备服务桩；``busy`` 置 True 后 acquire 拒绝。"""

    def __init__(self):
        self.busy = False
        self.acquired = []
        self.released = []

    def acquire(self, device, owner, purpose):
        if self.busy:
            raise DeviceBusyError('设备正由 投屏 使用（设备投屏，本机进程 1），请先停止该会话')
        lease = SimpleNamespace(id=f'lease{len(self.acquired)}', device=device,
                                owner=owner, purpose=purpose)
        self.acquired.append(lease)
        return lease

    def release(self, lease):
        self.released.append(lease)


PS_HEADER = 'UID PID PPID C STIME TTY TIME CMD\nroot 1 0 0 00:00 ? 0:00 /init\n'


class Phone(FakeDeviceService):
    """带设备命令的桩：``ps -ef`` 列出 ``daemons``（PID → 命令行），``kill`` 之后它们消失。"""

    def __init__(self, **daemons):
        super().__init__()
        self.daemons = daemons
        self.calls = []
        self.offline = False
        self.kill_fails = False

    def shell(self, device, args, timeout=20):
        self.calls.append((tuple(args), timeout))
        if self.offline:
            raise RuntimeError('设备命令失败（-9）：[Fail]Connect server failed')
        if args[0] == 'ps':
            lines = [f'shell {pid} 1 0 19:24:31 ? 00:00:03 {command}'
                     for pid, command in self.daemons.items()]
            return PS_HEADER + '\n'.join(lines)
        if args[0] == 'kill':
            if self.kill_fails:
                raise RuntimeError('设备端命令失败（1）：Operation not permitted')
            for pid in args[2:]:
                self.daemons.pop(pid, None)
            return ''
        raise AssertionError('unexpected device command: %r' % (args,))

    @property
    def kills(self):
        return [args for args, _ in self.calls if args[0] == 'kill']


SHARED = 'uitest start-daemon singleness'
EXTENSION = SHARED + ' --extension-name libworknode_cast_00112233445566aa.z.so'


def connected_manager(service, *, daemon='30'):
    """构造「已连接 + 已持租约」的 manager（不触真 hypium / 真设备服务）。"""
    manager = DriverManager()
    manager._driver = SimpleNamespace(device_sn='SN-1', restore_sleep_time=lambda: None,
                                      close=lambda: None)
    manager._device_sn = 'SN-1'
    manager._device_service = service
    manager._daemon_pid = daemon
    manager._device_lease = service.acquire(
        SimpleNamespace(platform='harmony', serial='SN-1'), 'Hypium', 'hypium')
    return manager


def closed(manager):
    return manager._driver is None and not manager.lease_held and manager._daemon_pid is None


class RunScopeLeaseTests(unittest.TestCase):
    def test_last_run_end_releases_lease_and_keeps_driver(self):
        service = FakeDeviceService()
        manager = connected_manager(service)
        original_lease = manager._device_lease
        token = manager.begin_run()
        self.assertTrue(manager.run_active)
        manager.end_run(token)
        self.assertFalse(manager.run_active)
        self.assertFalse(manager.lease_held)
        self.assertIs(service.released[0], original_lease)
        self.assertIsNotNone(manager._driver, '驱动应保活（跨 run 复用连接）')
        self.assertTrue(manager.connected)

    def test_lease_held_while_any_run_active(self):
        service = FakeDeviceService()
        manager = connected_manager(service)
        t1, t2 = manager.begin_run(), manager.begin_run()
        manager.end_run(t1)
        self.assertTrue(manager.lease_held, '还有活跃 run，租约保持独占')
        manager.end_run(t2)
        self.assertFalse(manager.lease_held)

    def test_end_run_unknown_token_keeps_active_lease(self):
        service = FakeDeviceService()
        manager = connected_manager(service)
        token = manager.begin_run()
        manager.end_run('no-such-token')  # 无效令牌不得动在飞 run 的租约
        self.assertTrue(manager.lease_held)
        manager.end_run(token)
        manager.end_run(token)  # 重复归还幂等
        self.assertFalse(manager.lease_held)

    def test_ensure_lease_reacquires_after_idle_release(self):
        service = FakeDeviceService()
        manager = connected_manager(service)
        manager.end_run(manager.begin_run())
        self.assertEqual(len(service.acquired), 1)
        manager.ensure_lease()
        self.assertTrue(manager.lease_held)
        self.assertEqual(len(service.acquired), 2, '让出后下一个操作自动重取')
        self.assertEqual(service.acquired[1].device.serial, 'SN-1')

    def test_ensure_lease_busy_gives_readable_error(self):
        service = FakeDeviceService()
        manager = connected_manager(service)
        manager.end_run(manager.begin_run())
        service.busy = True  # 让出后设备被投屏占走
        with self.assertRaises(RuntimeError) as ctx:
            manager.ensure_lease()
        self.assertIn('设备当前被其他会话占用', str(ctx.exception))
        self.assertIn('驱动保持连接', str(ctx.exception))

    def test_connect_reuse_path_ensures_lease(self):
        service = FakeDeviceService()
        manager = connected_manager(service)
        driver = manager._driver
        manager.end_run(manager.begin_run())
        with mock.patch.object(dm, 'UiDriver', object(), create=True):
            got = manager.connect(device_sn='SN-1')
        self.assertIs(got, driver)
        self.assertTrue(manager.lease_held, 'connect 幂等复用也要重取让出的租约')
        self.assertEqual(len(service.acquired), 2)

    def test_release_failure_does_not_raise(self):
        class Boom(FakeDeviceService):
            def release(self, lease):
                raise OSError('locked')
        service = Boom()
        manager = connected_manager(service)
        manager.end_run(manager.begin_run())  # 不抛
        self.assertFalse(manager.lease_held)


class DeviceReleaseTests(unittest.TestCase):
    """close / release 真正让出设备（勿回退成只断本机连接）。"""

    def test_close_stops_the_shared_daemon_it_leaves_on_the_device(self):
        phone = Phone(**{'30': SHARED, '31': EXTENSION})
        manager = connected_manager(phone)
        manager.close()
        self.assertTrue(closed(manager))
        self.assertEqual(phone.kills, [('kill', '-9', '30')])
        self.assertEqual(phone.daemons, {'31': EXTENSION}, '带扩展名的是别的投屏会话的进程，不碰')

    def test_close_after_idle_release_still_finds_the_device_service(self):
        phone = Phone(**{'30': SHARED})
        manager = connected_manager(phone)
        manager.end_run(manager.begin_run())  # run 结束：租约已让出、驱动保活
        manager.close()
        self.assertTrue(closed(manager))
        self.assertEqual(phone.daemons, {})

    def test_close_without_a_device_service_runs_no_device_command(self):
        manager = connected_manager(FakeDeviceService())
        manager.close()
        self.assertTrue(closed(manager))

    def test_close_keeps_going_when_the_device_is_offline(self):
        phone = Phone(**{'30': SHARED})
        phone.offline = True
        manager = connected_manager(phone)
        manager.close()  # 设备不在线：只记日志
        self.assertTrue(closed(manager))
        self.assertEqual(phone.kills, [])

    def test_close_is_idempotent(self):
        phone = Phone(**{'30': SHARED})
        manager = connected_manager(phone)
        manager.close()
        manager.close()
        self.assertEqual(phone.kills, [('kill', '-9', '30')])

    def test_release_refuses_while_a_run_is_active(self):
        phone = Phone(**{'30': SHARED})
        manager = connected_manager(phone)
        manager.begin_run()
        self.assertFalse(manager.release())
        self.assertTrue(manager.connected)
        self.assertEqual(phone.kills, [])

    def test_release_frees_an_idle_connection(self):
        phone = Phone(**{'30': SHARED})
        manager = connected_manager(phone)
        self.assertTrue(manager.release())
        self.assertTrue(closed(manager))
        self.assertEqual(phone.daemons, {})
        self.assertTrue(manager.release(), '已经让出：幂等')
        self.assertTrue(manager.release())  # 从没连接过也是放行

    def test_connect_records_the_daemon_the_driver_runs_on(self):
        phone = Phone(**{'30': SHARED})
        manager = DriverManager()
        manager._device_service = phone

        class FakeUiDriver:
            def __init__(self, connector, **kwargs):
                self.device_sn = kwargs.get('device_sn')

            @classmethod
            def connect(cls, connector, **kwargs):
                return cls(connector, **kwargs)

            def restore_sleep_time(self):
                pass

            def close(self):
                pass

        with mock.patch.object(dm, 'UiDriver', FakeUiDriver):
            manager.connect(device_sn='SN-1')
        self.assertEqual((manager._device_sn, manager._daemon_pid), ('SN-1', '30'))


class StaleDriverTests(unittest.TestCase):
    """保活的驱动在设备守护进程被别处结束后必须丢弃（投屏页「强制释放设备」跑在另一个进程里）。"""

    def test_daemon_killed_elsewhere_drops_the_driver_without_touching_the_device(self):
        phone = Phone()  # 设备上的守护进程已经被结束
        manager = connected_manager(phone, daemon='30')
        manager.begin_run()
        self.assertTrue(closed(manager))
        self.assertEqual(phone.kills, [], '丢弃驱动不是去杀进程')
        self.assertFalse(manager.lease_held)
        self.assertTrue(manager.run_active)

    def test_daemon_replaced_by_someone_else_drops_the_driver(self):
        phone = Phone(**{'77': SHARED, '80': EXTENSION})  # 别人重新起了一个，投屏也开着
        manager = connected_manager(phone, daemon='30')
        manager.begin_run()
        self.assertTrue(closed(manager))
        self.assertEqual(phone.kills, [])
        self.assertEqual(phone.daemons, {'77': SHARED, '80': EXTENSION})

    def test_same_daemon_keeps_the_driver(self):
        phone = Phone(**{'30': SHARED, '80': EXTENSION})
        manager = connected_manager(phone, daemon='30')
        driver = manager._driver
        manager.begin_run()
        self.assertIs(manager._driver, driver)

    def test_unknown_pid_is_recorded_not_dropped(self):
        phone = Phone(**{'30': SHARED})
        manager = connected_manager(phone, daemon=None)  # 连接时没记下来（那次查询失败）
        manager.begin_run()
        self.assertEqual(manager._daemon_pid, '30')
        self.assertTrue(manager.connected)

    def test_no_daemon_at_all_is_a_drop_even_if_the_pid_was_never_recorded(self):
        manager = connected_manager(Phone(), daemon=None)
        manager.begin_run()
        self.assertTrue(closed(manager))

    def test_device_that_cannot_be_queried_keeps_the_driver(self):
        phone = Phone(**{'30': SHARED})
        phone.offline = True
        manager = connected_manager(phone, daemon='30')
        driver = manager._driver
        manager.begin_run()
        self.assertIs(manager._driver, driver, '查不到就不动：交给接下来的工具调用去报设备错误')

    def test_without_a_driver_nothing_is_asked_of_the_device(self):
        phone = Phone(**{'30': SHARED})
        manager = DriverManager()
        manager._device_service = phone
        manager.begin_run()
        self.assertEqual(phone.calls, [])

    def test_exit_release_is_bounded_and_skips_an_unconnected_process(self):
        phone = Phone(**{'30': SHARED})
        manager = connected_manager(phone)
        with mock.patch.object(dm, '_manager', manager):
            self.assertTrue(dm.release_on_exit())
        self.assertTrue(closed(manager))
        self.assertEqual(phone.daemons, {})
        slow = DriverManager()

        def never_finish():
            time.sleep(30)

        slow._driver = SimpleNamespace(device_sn='SN-1', restore_sleep_time=never_finish, close=lambda: None)
        with mock.patch.object(dm, '_manager', slow):
            self.assertFalse(dm.release_on_exit(timeout=0.2))  # 限时返回，不拖住退出
        with mock.patch.object(dm, '_manager', DriverManager()):
            self.assertTrue(dm.release_on_exit(), '没有连接：什么都不做')


class ClientHookTests(unittest.TestCase):
    def test_base_hook_is_noop(self):
        from core.ai_module.runtime import ThreadedAIClient
        ThreadedAIClient()._on_run_finished()

    def test_claude_client_returns_all_tokens(self):
        from core.ai_module.claude.client import ClaudeAIClient
        tokens = []
        fake = SimpleNamespace(end_run=tokens.append)
        client = ClaudeAIClient()
        client._hypium_run_tokens = ['a', 'b']
        # client 从包命名空间取 get_driver_manager，补丁要打在包级绑定上
        with mock.patch('core.ai_module.mcp.hypium_tool.get_driver_manager',
                        return_value=fake):
            client._on_run_finished()
        self.assertEqual(tokens, ['a', 'b'])
        self.assertEqual(client._hypium_run_tokens, [])

    def test_claude_client_hook_without_tokens_skips_manager(self):
        from core.ai_module.claude.client import ClaudeAIClient
        client = ClaudeAIClient()
        with mock.patch('core.ai_module.mcp.hypium_tool.get_driver_manager',
                        side_effect=AssertionError):
            client._on_run_finished()  # 无令牌不应触碰单例


class ExitHookTests(unittest.TestCase):
    """main.py 在事件循环退出后把设备放干净。"""

    @staticmethod
    def log():
        return SimpleNamespace(info=mock.Mock())

    def test_the_device_is_released_after_the_event_loop(self):
        import main
        phone = Phone(**{'30': SHARED})
        manager = connected_manager(phone)
        log = self.log()
        with mock.patch.dict(sys.modules, {'core.ai_module.mcp.hypium_tool.driver_manager': dm}), \
                mock.patch.object(dm, '_manager', manager):
            main._release_device_on_exit(log)
        self.assertTrue(closed(manager))
        self.assertEqual(phone.daemons, {})
        log.info.assert_called_with('hypium_release_done finished=%s', True)

    def test_a_process_that_never_loaded_hypium_does_not_load_it_to_exit(self):
        import main
        log = self.log()
        with mock.patch.dict(sys.modules):
            sys.modules.pop('core.ai_module.mcp.hypium_tool.driver_manager', None)
            main._release_device_on_exit(log)
            self.assertNotIn('core.ai_module.mcp.hypium_tool.driver_manager', sys.modules,
                             '没装载过就不为退出去导入它')
        log.info.assert_not_called()

    def test_a_failing_release_never_breaks_exit(self):
        import main
        log = self.log()
        broken = SimpleNamespace(release_on_exit=mock.Mock(side_effect=OSError('hdc is gone')))
        with mock.patch.dict(sys.modules, {'core.ai_module.mcp.hypium_tool.driver_manager': broken}):
            main._release_device_on_exit(log)  # 不抛
        broken.release_on_exit.assert_called_once_with()
        self.assertEqual(log.info.call_args.args[0], 'hypium_release_failed error=%r')


class MirrorGateTests(unittest.TestCase):
    """投屏入口门禁 release_hypium_for_mirror：按「驱动是否还连着」判断，不按租约。"""

    def test_unoccupied_passes_without_dialog(self):
        from ui.start_work import release_hypium_for_mirror
        manager = SimpleNamespace(release=lambda: True)
        with mock.patch('ui.start_work.QMessageBox') as box:
            self.assertTrue(release_hypium_for_mirror(None, manager))
        box.information.assert_not_called()
        box.question.assert_not_called()

    def test_active_run_blocks(self):
        from ui.start_work import release_hypium_for_mirror
        manager = SimpleNamespace(release=lambda: False)
        with mock.patch('ui.start_work.QMessageBox') as box:
            self.assertFalse(release_hypium_for_mirror(None, manager))
        box.information.assert_called_once()
        box.question.assert_not_called()

    def test_idle_connection_is_released_without_asking(self):
        from ui.start_work import release_hypium_for_mirror
        released = []
        manager = SimpleNamespace(release=lambda: released.append(1) or True)
        with mock.patch('ui.start_work.QMessageBox') as box:
            self.assertTrue(release_hypium_for_mirror(None, manager))
        self.assertEqual(released, [1])
        # 连接随时可以重建、不结束它投屏就起不来：没有需要用户取舍的内容，不再询问
        box.question.assert_not_called()

    def test_gate_error_does_not_block_mirror(self):
        from ui.start_work import release_hypium_for_mirror
        manager = SimpleNamespace()  # release 缺失 → AttributeError
        self.assertTrue(release_hypium_for_mirror(None, manager))

    def test_idle_driver_after_a_run_is_what_the_gate_frees(self):
        from ui.start_work import release_hypium_for_mirror
        phone = Phone(**{'30': SHARED})
        manager = connected_manager(phone)
        manager.end_run(manager.begin_run())
        self.assertFalse(manager.lease_held, 'run 结束时租约已让出——旧门禁据此直接放行，投屏随后被占用检查拦下')
        self.assertTrue(release_hypium_for_mirror(None, manager))
        self.assertTrue(closed(manager))
        self.assertEqual(phone.daemons, {}, '设备上的守护进程结束了，投屏才起得来')


if __name__ == '__main__':
    unittest.main(verbosity=2)
