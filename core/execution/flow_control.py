"""Bound bytes in flight until xterm's parser acknowledges a write."""
import threading
from itertools import count


_tickets = count(1)
_ticket_lock = threading.Lock()


class OutputCredits:
    def __init__(self, limit=256 * 1024):
        self.limit = limit
        self.pending = 0
        self._tickets = {}
        self._closed = False
        self._condition = threading.Condition()

    def reserve(self, size):
        if size > self.limit:
            raise ValueError("Output chunk exceeds the credit window")
        with self._condition:
            while not self._closed and self.pending + size > self.limit:
                self._condition.wait(.25)
            if self._closed:
                return None
            # A late Chromium callback from a closed session must never acknowledge
            # an unrelated write in the next session.
            with _ticket_lock:
                ticket = next(_tickets)
            self._tickets[ticket] = size
            self.pending += size
            return ticket

    def acknowledge(self, ticket):
        with self._condition:
            self.pending -= self._tickets.pop(ticket, 0)
            self._condition.notify_all()

    def close(self):
        with self._condition:
            self._closed = True
            self._tickets.clear()
            self.pending = 0
            self._condition.notify_all()

    def reopen(self):
        with self._condition:
            self._closed = False
            self._condition.notify_all()
