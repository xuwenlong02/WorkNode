"""Timing for shared resource leases in both serial flows and concurrent loops."""
import time
from PyQt6.QtCore import QTimer


def wait_expired(requests, since):
    limits = [value['wait_timeout_seconds'] for value in requests if value.get('wait_timeout_seconds')]
    return bool(limits) and time.monotonic() - since >= min(limits)


def watch_deadline(pool, lease, valid, cancel):
    if lease is None or lease.deadline is None:
        return
    end = time.monotonic() + max(0, lease.deadline - pool.clock())

    def check():
        if not valid():
            return
        remaining = end - time.monotonic()
        if remaining <= 0:
            cancel()
        else:
            QTimer.singleShot(max(1, min(2147483647, int(remaining * 1000))), check)
    check()
