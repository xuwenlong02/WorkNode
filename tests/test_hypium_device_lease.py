"""hypium 设备租约的 run 生命周期 + 投屏入口门禁（Fake 服务/驱动，零 hypium/hdc）。

覆盖（对应 driver_manager「租约按 run 让出」设计，勿回退成 connect 后持有到退出）：
- end_run 最后一个令牌归还时让出租约、驱动保活；多 run 并存时租约保持。
- 让出后 ensure_lease / connect 复用路径自动重取；设备被占时报可读错误。
- ClaudeAIClient._on_run_finished 归还全部令牌；基类钩子为 no-op。
- 投屏门禁三分支：未占用放行 / run 活跃拦截 / 空闲占用询问后断开。
"""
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


def connected_manager(service):
    """构造「已连接 + 已持租约」的 manager（不触真 hypium / 真设备服务）。"""
    manager = DriverManager()
    manager._driver = SimpleNamespace(device_sn='SN-1', restore_sleep_time=lambda: None,
                                      close=lambda: None)
    manager._device_sn = 'SN-1'
    manager._device_service = service
    manager._device_lease = service.acquire(
        SimpleNamespace(platform='harmony', serial='SN-1'), 'Hypium', 'hypium')
    return manager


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

    def test_close_releases_lease_and_driver(self):
        service = FakeDeviceService()
        manager = connected_manager(service)
        manager.close()
        self.assertIsNone(manager._driver)
        self.assertFalse(manager.lease_held)

    def test_release_failure_does_not_raise(self):
        class Boom(FakeDeviceService):
            def release(self, lease):
                raise OSError('locked')
        service = Boom()
        manager = connected_manager(service)
        manager.end_run(manager.begin_run())  # 不抛
        self.assertFalse(manager.lease_held)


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


class MirrorGateTests(unittest.TestCase):
    def test_unoccupied_passes_without_dialog(self):
        from ui.start_work import release_hypium_for_mirror
        manager = SimpleNamespace(lease_held=False, run_active=False)
        self.assertTrue(release_hypium_for_mirror(None, manager))

    def test_active_run_blocks(self):
        from PyQt6.QtWidgets import QMessageBox
        from ui.start_work import release_hypium_for_mirror
        manager = SimpleNamespace(lease_held=True, run_active=True, close=lambda: None)
        with mock.patch.object(QMessageBox, 'information') as info:
            self.assertFalse(release_hypium_for_mirror(None, manager))
        self.assertEqual(info.call_count, 1)

    def test_idle_occupation_confirmed_then_disconnected(self):
        from PyQt6.QtWidgets import QMessageBox
        from ui.start_work import release_hypium_for_mirror
        closed = []
        manager = SimpleNamespace(lease_held=True, run_active=False,
                                  close=lambda: closed.append(1))
        with mock.patch.object(QMessageBox, 'question',
                               return_value=QMessageBox.StandardButton.Yes):
            self.assertTrue(release_hypium_for_mirror(None, manager))
        self.assertEqual(closed, [1])

    def test_idle_occupation_declined_keeps_session(self):
        from PyQt6.QtWidgets import QMessageBox
        from ui.start_work import release_hypium_for_mirror
        closed = []
        manager = SimpleNamespace(lease_held=True, run_active=False,
                                  close=lambda: closed.append(1))
        with mock.patch.object(QMessageBox, 'question',
                               return_value=QMessageBox.StandardButton.No):
            self.assertFalse(release_hypium_for_mirror(None, manager))
        self.assertEqual(closed, [])

    def test_gate_error_does_not_block_mirror(self):
        from ui.start_work import release_hypium_for_mirror
        manager = SimpleNamespace()  # lease_held 读取即抛 AttributeError
        self.assertTrue(release_hypium_for_mirror(None, manager))


if __name__ == '__main__':
    unittest.main(verbosity=2)
