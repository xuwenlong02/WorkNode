"""Atomic local resource permits: capacity, sliding-window starts and availability.

FileLock owns liveness (including process crashes); SQLite commits all claims and
quota events together. A time limit requests cancellation, never steals a live lock.
"""
from dataclasses import dataclass
from contextlib import closing
from datetime import datetime, time as wall_time, timedelta
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import time
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from filelock import FileLock, Timeout


def normalize_requests(values):
    if not isinstance(values, list) or len(values) > 32:
        raise ValueError('节点资源必须是列表，最多 32 项')
    normalized, seen = [], set()
    allowed = {'name', 'capacity', 'units', 'starts_per_period', 'period_seconds', 'max_hold_seconds',
               'wait_timeout_seconds', 'timezone', 'windows'}
    for value in values:
        if not isinstance(value, dict) or set(value) - allowed:
            raise ValueError('资源配置包含未知字段或格式不正确')
        name = value.get('name', '')
        if not isinstance(name, str) or not name.strip() or len(name) > 128 or re.search(r'[<>\x00-\x1f]', name):
            raise ValueError('资源名称不能为空、超过 128 字符或包含控制符 / 尖括号')
        name = name.strip()
        if name in seen:
            raise ValueError('同一节点不能重复申请资源：' + name)
        seen.add(name)
        entry = dict(name=name)
        for key, default in [('capacity', 1), ('units', 1), ('starts_per_period', 0)]:
            number = value.get(key, default)
            if type(number) is not int or number < (0 if key == 'starts_per_period' else 1) or number > 100000:
                raise ValueError(f'{name} 的 {key} 必须是有效整数')
            entry[key] = number
        if entry['units'] > entry['capacity']:
            raise ValueError(name + ' 的申请数量不能超过资源总容量')
        for key, default in [('period_seconds', 60), ('max_hold_seconds', 0), ('wait_timeout_seconds', 0)]:
            number = value.get(key, default)
            if type(number) not in (int, float) or not math.isfinite(number) or number < 0 or number > 366 * 86400:
                raise ValueError(f'{name} 的 {key} 必须是有效秒数')
            entry[key] = number
        if entry['starts_per_period'] and not entry['period_seconds']:
            raise ValueError(name + ' 的限流时间窗口必须大于零')
        zone = value.get('timezone', 'Asia/Shanghai')
        try:
            ZoneInfo(zone)
        except (ZoneInfoNotFoundError, TypeError, ValueError) as exc:
            raise ValueError('无效时区：' + str(zone)) from exc
        entry['timezone'] = zone
        windows = value.get('windows', [])
        if not isinstance(windows, list) or len(windows) > 32:
            raise ValueError(name + ' 的可用时段必须是列表，最多 32 项')
        entry['windows'] = []
        for window in windows:
            if not isinstance(window, dict) or set(window) - {'days', 'start', 'end'}:
                raise ValueError(name + ' 的可用时段格式错误')
            days = window.get('days', list(range(7)))
            if not isinstance(days, list) or not days or any(type(day) is not int or day not in range(7) for day in days):
                raise ValueError('星期必须为 0（周一）到 6（周日）')
            for key in ('start', 'end'):
                if not isinstance(window.get(key), str) or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', window[key]):
                    raise ValueError('资源时段请使用 HH:MM 格式')
            entry['windows'].append(dict(days=sorted(set(days)), start=window['start'], end=window['end']))
        entry['windows'].sort(key=lambda window: (window['days'], window['start'], window['end']))
        normalized.append(entry)
    return normalized


def availability(request, now):
    """(seconds until available, end timestamp); overnight days name the starting day."""
    if not request['windows']:
        return 0, None
    zone = ZoneInfo(request['timezone'])
    local = datetime.fromtimestamp(now, zone)
    intervals = []
    for offset in range(-1, 9):
        date = local.date() + timedelta(days=offset)
        for window in request['windows']:
            if date.weekday() not in window['days']:
                continue
            start = datetime.combine(date, wall_time.fromisoformat(window['start']), zone)
            end = datetime.combine(date + timedelta(days=window['end'] <= window['start']),
                                   wall_time.fromisoformat(window['end']), zone)
            intervals.append((start.timestamp(), end.timestamp()))
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    for start, end in merged:
        if start <= now < end:
            # Repeating windows that cover a full week have no closing boundary.
            return 0, None if end - now >= 7 * 86400 else end
        if start > now:
            return start - now, None
    raise ValueError('没有找到下一次资源可用时段')


@dataclass(frozen=True)
class ResourceLease:
    token: str
    deadline: float | None
    names: tuple[str, ...]


class ResourcePool:
    def __init__(self, root=None, *, clock=time.time):
        base = Path(os.environ.get('LOCALAPPDATA') or Path.home() / '.local/share')
        self.root = Path(root) if root is not None else base / 'WorkNode/node-resources'
        self.clock, self.held = clock, {}

    def _connect(self):
        db = sqlite3.connect(self.root / 'resources.sqlite3', timeout=.1)
        db.executescript('''
            CREATE TABLE IF NOT EXISTS resources(name TEXT PRIMARY KEY, policy TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS leases(token TEXT, name TEXT, units INTEGER, owner TEXT);
            CREATE TABLE IF NOT EXISTS starts(name TEXT, at REAL);
            CREATE INDEX IF NOT EXISTS starts_by_name ON starts(name, at);
        ''')
        return db

    def _prune(self, db):
        for token, in db.execute('SELECT DISTINCT token FROM leases').fetchall():
            if not re.fullmatch(r'[0-9a-f]{32}', token):
                raise ValueError('资源占用记录损坏，未释放未知占用')
            if token in self.held:
                continue
            lock = FileLock(str(self.root / (token + '.lock')), thread_local=False)
            try:
                lock.acquire(timeout=0)
            except Timeout:
                continue
            else:
                db.execute('DELETE FROM leases WHERE token=?', (token,))
                lock.release()
                try:
                    (self.root / (token + '.lock')).unlink(missing_ok=True)
                except OSError:
                    pass

    def try_acquire(self, requests, owner=''):
        """Return (lease, wait reason); failed attempts consume no permits or quota."""
        requests = normalize_requests(requests)
        if not requests:
            return None, ''
        self.root.mkdir(parents=True, exist_ok=True)
        guard = FileLock(str(self.root / 'registry.lock'), thread_local=False)
        try:
            with guard.acquire(timeout=0):
                with closing(self._connect()) as db, db:
                    self._prune(db)
                    now, deadlines, reasons = self.clock(), [], []
                    policy_updates = []
                    for request in requests:
                        name = request['name']
                        policy = {key: request[key] for key in ('capacity', 'starts_per_period', 'period_seconds', 'timezone', 'windows')}
                        encoded = json.dumps(policy, sort_keys=True, ensure_ascii=False)
                        stored = db.execute('SELECT policy FROM resources WHERE name=?', (name,)).fetchone()
                        used = db.execute('SELECT COALESCE(SUM(units),0) FROM leases WHERE name=?', (name,)).fetchone()[0]
                        if stored and stored[0] != encoded and used:
                            raise ValueError('资源“' + name + '”的配置与正在使用的定义不同，请统一容量、限流和时段设置')
                        if not stored or stored[0] != encoded:
                            policy_updates.append((name, encoded))
                        if used + request['units'] > request['capacity']:
                            reasons.append(f'{name}：名额已占用（{used}/{request["capacity"]}）')
                        delay, closes = availability(request, now)
                        if delay:
                            opens = datetime.fromtimestamp(now + delay, ZoneInfo(request['timezone'])).strftime('%m-%d %H:%M')
                            reasons.append(f'{name}：等待可用时段 {opens}')
                        elif closes:
                            deadlines.append(closes)
                        limit, period = request['starts_per_period'], request['period_seconds']
                        if limit:
                            count, oldest = db.execute('SELECT COUNT(*), MIN(at) FROM starts WHERE name=? AND at>?',
                                                       (name, now - period)).fetchone()
                            if count >= limit:
                                reasons.append(f'{name}：频率限制，约 {max(1, math.ceil(oldest + period - now))} 秒后重试')
                        if request['max_hold_seconds']:
                            deadlines.append(now + request['max_hold_seconds'])
                    if reasons:
                        return None, '；'.join(reasons)
                    token = uuid4().hex
                    lock = FileLock(str(self.root / (token + '.lock')), thread_local=False)
                    lock.acquire(timeout=0)
                    try:
                        # A waiter must not rewrite unchanged policies or start a journal.
                        if policy_updates:
                            db.executemany('INSERT OR REPLACE INTO resources VALUES (?,?)', policy_updates)
                        for request in requests:
                            cutoff = now - max(request['period_seconds'], 86400)
                            db.execute('DELETE FROM starts WHERE name=? AND at<=?', (request['name'], cutoff))
                            db.execute('INSERT INTO leases VALUES (?,?,?,?)', (token, request['name'], request['units'], str(owner)))
                            db.execute('INSERT INTO starts VALUES (?,?)', (request['name'], now))
                        db.commit()
                    except BaseException:
                        lock.release()
                        raise
                    self.held[token] = lock
                    return ResourceLease(token, min(deadlines) if deadlines else None,
                                         tuple(request['name'] for request in requests)), ''
        except Timeout:
            return None, '资源调度器正在更新占用信息'
        except sqlite3.Error as exc:
            raise OSError('资源数据库读写失败：' + str(exc)) from exc

    def release(self, lease):
        """Only actual task completion releases liveness; stale DB rows are reclaimed later."""
        if lease is not None:
            lock = self.held.pop(lease.token, None)
            if lock is not None:
                lock.release()


_pool = None


def resource_pool():
    global _pool
    if _pool is None:
        _pool = ResourcePool()
    return _pool
