"""OS-backed leases coordinate WorkNode's device clients across processes."""
import json
import os
from pathlib import Path
import uuid

from filelock import FileLock, Timeout

from .models import DeviceLease, DeviceRef, DeviceBusyError


def lease_conflicts(existing, requested, *, same_client):
    left, right = existing.device, requested.device
    if left.platform != right.platform or (left.serial != right.serial and '*' not in (left.serial, right.serial)):
        return False
    pair = {existing.purpose, requested.purpose}
    share_terminal = (same_client and existing.owner == requested.owner and left.key == right.key
        and len(pair) == 2 and '设备终端' in pair
        and pair <= {'设备终端', '设备投屏', 'screenshot', 'install', 'recording', 'command'})
    return not share_terminal


def lease_directory():
    # Common to source and installed copies, even with different project/data roots.
    base = Path(os.environ.get('LOCALAPPDATA') or Path.home()/'.local/share')
    return base/'WorkNode/device-leases'


class DeviceLeaseRegistry:
    def __init__(self, root=None):
        self.root = Path(root) if root is not None else lease_directory()
        self.client = uuid.uuid4().hex
        self.held = {}

    def _guard(self):
        self.root.mkdir(parents=True, exist_ok=True)
        return FileLock(str(self.root/'registry.lock'), timeout=.2, thread_local=False)

    def acquire(self, lease):
        try:
            with self._guard():
                for path in self.root.glob('*.json'):
                    if len(path.stem) != 32 or any(c not in '0123456789abcdef' for c in path.stem):
                        continue
                    probe = FileLock(str(path.with_suffix('.lock')), thread_local=False)
                    try:
                        probe.acquire(timeout=0)
                    except Timeout:
                        try:
                            row = json.loads(path.read_text(encoding='utf-8'))
                        except FileNotFoundError:
                            continue  # Its owner finished between the lock probe and metadata read.
                        other = DeviceLease(row['id'], DeviceRef(**row['device']), row['owner'], row['purpose'])
                        if lease_conflicts(other, lease, same_client=row['client'] == self.client):
                            # pid 是 Windows 本机进程号（os.getpid()），不是设备端
                            # 进程——标明「本机」防用户拿它去 hdc shell kill。
                            raise DeviceBusyError(
                                f'设备正由 {other.owner} 使用（{other.purpose}，本机进程 {row["pid"]}），请先停止该会话')
                    else:
                        # A crashed process leaves metadata; its OS lock is already released.
                        path.unlink(missing_ok=True)
                        probe.release()
                        path.with_suffix('.lock').unlink(missing_ok=True)
                lock = FileLock(str(self.root/(lease.id+'.lock')), thread_local=False)
                lock.acquire(timeout=0)
                try:
                    (self.root/(lease.id+'.json')).write_text(json.dumps(
                        dict(id=lease.id, device=dict(platform=lease.device.platform, serial=lease.device.serial),
                             owner=lease.owner, purpose=lease.purpose, client=self.client, pid=os.getpid()),
                        ensure_ascii=False), encoding='utf-8')
                except BaseException:
                    lock.release()
                    raise
                self.held[lease.id] = lock
        except Timeout as error:
            raise DeviceBusyError('其他设备进程正在更新占用信息，请稍后重试') from error

    def release(self, lease):
        lock = self.held.get(lease.id)
        if lock is None:
            return
        # Release never waits for a foreign process and cannot kill its session.
        try:
            (self.root/(lease.id+'.json')).unlink(missing_ok=True)
        except OSError:
            pass  # An unlocked leftover is reclaimed on the next acquisition.
        finally:
            lock.release()
            self.held.pop(lease.id, None)
            try:
                (self.root/(lease.id+'.lock')).unlink(missing_ok=True)
            except OSError:
                pass  # A concurrent stale-record probe may still have the file open on Windows.

