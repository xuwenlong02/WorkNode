"""设备会话管理：单例 UiDriver + 跨 run 串行锁。

hypium 的 ``UiDriver`` 有状态（连接 / 休眠 / 前台应用），而 MCP 是无状态工具
调用，所以所有工具共用一个 driver 单例。多项目并行时多个 run 可能同时调 hypium
工具，设备操作必须串行（一台设备同时执行两条 touch/shell 会互相干扰），故用
``threading.RLock`` 把「驱动下的设备操作」串行化：锁定粒度是整条工具函数
（在 ``asyncio.to_thread`` 的 worker 线程里持锁，天然覆盖该调用）。
"""

from __future__ import annotations

import os
import threading
from typing import Optional

from .config import default_report_dir

try:
    from hypium import UiDriver
except Exception:  # noqa: BLE001 - hypium 未装 / 缺 hdc 依赖时仍可 import 本模块
    UiDriver = None  # type: ignore[assignment,misc]


class DriverManager:
    """进程级单例：连接 / 取用 / 释放 UiDriver，并对设备操作加串行锁。"""

    def __init__(self) -> None:
        self._driver: Optional["UiDriver"] = None
        self._device_sn: Optional[str] = None
        self._connector: str = "hdc"
        # 设备操作串行锁；工具在 to_thread worker 线程里获取，天然跨 run 串行
        self.lock = threading.RLock()

    @property
    def available(self) -> bool:
        """hypium 已安装（UiDriver 可 import）时才能连接。"""
        return UiDriver is not None

    def connect(self, device_sn: Optional[str] = None, connector: str = "hdc",
                **kwargs) -> "UiDriver":
        """连接设备（幂等：已连接则直接返回现有 driver）。"""
        if self._driver is not None:
            return self._driver
        if not self.available:
            raise RuntimeError(
                "hypium 未安装或依赖缺失，无法连接设备：先 `pip install hypium` "
                "并确保 hdc（HarmonyOS Device Connector）可执行。"
            )
        self._connector = connector or "hdc"
        with self.lock:
            # 二次检查：锁内再判断，避免并发 connect 造出两个 driver
            if self._driver is None:
                kwargs.pop("device_sn", None)  # 由具名参数传入
                if device_sn:
                    kwargs["device_sn"] = device_sn
                # 报告/连接日志收进 .worknode/hypium_reports，勿在仓库根落 reports/
                kwargs.setdefault("report_path", default_report_dir())
                os.makedirs(kwargs["report_path"], exist_ok=True)
                self._driver = UiDriver.connect(self._connector, **kwargs)
                # 取真实 device_sn（driver 已连上才拿得到，不信任入参）
                self._device_sn = getattr(self._driver, "device_sn", None) or device_sn
        return self._driver

    @property
    def driver(self) -> "UiDriver":
        """取用已连接 driver；未连接时报错（提示先调用 connect 工具）。"""
        if self._driver is None:
            raise RuntimeError("设备未连接：先调用 hypium_connect。")
        return self._driver

    @property
    def device_sn(self) -> Optional[str]:
        return self._device_sn

    def close(self) -> None:
        """恢复休眠并关闭 driver（幂等）。释放后下次 connect 重连。"""
        with self.lock:
            if self._driver is not None:
                try:
                    self._driver.restore_sleep_time()
                except Exception:  # noqa: BLE001
                    pass
                try:
                    self._driver.close()
                except Exception:  # noqa: BLE001
                    pass
                finally:
                    self._driver = None
                    self._device_sn = None


# 全局单例
_manager = DriverManager()


def get_driver_manager() -> DriverManager:
    """获取全局 DriverManager 单例。"""
    return _manager
