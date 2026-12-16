"""Phone accounts. A phone applies with the name and password it wants; only this desktop approves.

The basics only: passwords are stored as PBKDF2 digests, sessions are random tokens stored as
digests, and repeated attempts are slowed down. Everything lives in one JSON file next to the settings.
"""
from collections import deque
from dataclasses import dataclass
import hashlib
import hmac
import re
import secrets
import threading
import time

from . import store

USERNAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{2,31}')
PASSWORD_LENGTH = (8, 128)
NOTE_LENGTH = 80
PENDING_LIMIT, REJECTED_LIMIT = 10, 20
SESSION_DAYS = 30
SESSIONS_PER_ACCOUNT = 8
ATTEMPTS_PER_MINUTE = 30
FAILURES_BEFORE_LOCK, LOCK_SECONDS = 5, 300
FAILURE_MEMORY = 1000
MINUTE = 60
ACCOUNTS_FILE = store.directory() / 'accounts.json'


def open_local_accounts() -> 'Accounts':
    """Open the computer's account store independently of the relay connection."""
    return Accounts(ACCOUNTS_FILE)


class AccountError(Exception):
    """A refusal the phone should see; `status` is the HTTP status to answer with."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class Account:
    username: str
    state: str          # pending | approved | rejected
    note: str
    applied_at: float
    decided_at: float | None


def _digest(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 310000).hex()


def _hash(password: str) -> str:
    salt = secrets.token_hex(16)
    return f'pbkdf2:310000:{salt}:{_digest(password, salt)}'


def _matches(password: str, encoded: str) -> bool:
    try:
        algorithm, iterations, salt, expected = encoded.split(':')
        return (algorithm == 'pbkdf2' and int(iterations) == 310000
                and hmac.compare_digest(_digest(password, salt), expected))
    except (ValueError, TypeError):
        return False


def _checked(username, password, note='') -> tuple[str, str, str]:
    if not isinstance(username, str) or not USERNAME.fullmatch(username):
        raise AccountError(400, '账号须为 3–32 位，可用字母、数字、点、下划线和横线，并以字母或数字开头')
    if not isinstance(password, str) or not PASSWORD_LENGTH[0] <= len(password) <= PASSWORD_LENGTH[1]:
        raise AccountError(400, '密码长度须为 8–128 位')
    if any(ord(c) < 32 for c in username + password):
        raise AccountError(400, '账号和密码不能包含换行或控制字符')
    if not isinstance(note, str) or len(note) > NOTE_LENGTH or any(ord(c) < 32 and c != '\n' for c in note):
        raise AccountError(400, '备注最多 80 字')
    return username, password, note.strip()


class Accounts:
    """Every method is safe to call from any thread; each one saves the file before returning."""

    def __init__(self, path, clock=time.time):
        self._path, self._clock = path, clock
        self._lock = threading.RLock()
        self._attempts, self._failures = deque(), {}   # failure count and lock-until time per username
        data = store.read(path, {'accounts': {}, 'sessions': {}})
        records, sessions = data['accounts'], data['sessions']
        self._records = records if isinstance(records, dict) else {}
        self._sessions = sessions if isinstance(sessions, dict) else {}

    def _save(self):
        store.write(self._path, {'version': 1, 'accounts': self._records, 'sessions': self._sessions})

    @staticmethod
    def _view(name, record) -> Account:
        return Account(name, record['state'], record.get('note', ''), record.get('applied_at', 0), record.get('decided_at'))

    def _list(self, state) -> list[Account]:
        records = sorted((item for item in self._records.items() if item[1].get('state') == state),
                         key=lambda item: item[1].get('applied_at', 0))
        return [self._view(name, record) for name, record in records]

    def pending(self) -> list[Account]:
        with self._lock:
            return self._list('pending')

    def approved(self) -> list[Account]:
        with self._lock:
            return self._list('approved')

    def _admit(self):
        now = self._clock()
        while self._attempts and self._attempts[0] <= now - MINUTE:
            self._attempts.popleft()
        if len(self._attempts) >= ATTEMPTS_PER_MINUTE:
            raise AccountError(429, '尝试次数太多，请一分钟后再试')
        self._attempts.append(now)
        if len(self._failures) > FAILURE_MEMORY:
            # Names whose lock has run out are forgotten, so a flood of made-up names cannot grow the table.
            self._failures = {name: item for name, item in self._failures.items() if item[1] > now}

    def apply(self, username, password, note='') -> None:
        username, password, note = _checked(username, password, note)
        with self._lock:
            self._admit()
            record = self._records.get(username)
            if record and record.get('state') != 'rejected':
                raise AccountError(409, '这个账号已提交过申请，正在等电脑确认' if record.get('state') == 'pending'
                                   else '这个账号已被使用，请换一个')
            if len(self._list('pending')) >= PENDING_LIMIT:
                raise AccountError(429, '等待确认的申请太多，请稍后再试')
            self._records[username] = {'hash': _hash(password), 'state': 'pending', 'note': note,
                                       'applied_at': self._clock(), 'decided_at': None}
            rejected = [item for item in self._list('rejected')][:-REJECTED_LIMIT]
            for item in rejected:
                del self._records[item.username]
            self._save()

    def decide(self, username: str, approve: bool) -> bool:
        """Desktop only: the person at this computer clicked 同意 or 拒绝."""
        with self._lock:
            record = self._records.get(username)
            if not record or record.get('state') != 'pending':
                return False
            record.update(state='approved' if approve else 'rejected', decided_at=self._clock())
            self._save()
            return True

    def remove(self, username: str) -> bool:
        """Desktop only: the account and its logins are gone; the phone has to apply again."""
        with self._lock:
            if self._records.pop(username, None) is None:
                return False
            self._sessions = {key: value for key, value in self._sessions.items() if value.get('username') != username}
            self._save()
            return True

    def login(self, username, password) -> tuple[str, float]:
        username, password, _ = _checked(username, password)
        with self._lock:
            self._admit()
            record = self._records.get(username)
            if record and record.get('state') == 'pending':
                raise AccountError(403, '申请还在等电脑确认，同意后才能登录')
            if record and record.get('state') == 'rejected':
                raise AccountError(403, '申请没有通过，可以重新申请')
            failures, locked_until = self._failures.get(username, (0, 0))
            now = self._clock()
            if locked_until > now:
                raise AccountError(429, f'密码错误次数太多，请 {max(1, int((locked_until - now) // MINUTE) + 1)} 分钟后再试')
            if not record or not _matches(password, record.get('hash', '')):
                failures += 1
                self._failures[username] = (failures, now + LOCK_SECONDS if failures >= FAILURES_BEFORE_LOCK else 0)
                raise AccountError(401, '账号或密码不正确')
            self._failures.pop(username, None)
            return self._open(username)

    def _open(self, username) -> tuple[str, float]:
        token = secrets.token_urlsafe(32)
        expires = self._clock() + SESSION_DAYS * 86400
        self._sessions = {key: value for key, value in self._sessions.items()
                          if value.get('expires_at', 0) > self._clock() and isinstance(value.get('username'), str)}
        mine = sorted(key for key, value in self._sessions.items() if value['username'] == username)
        for key in mine[SESSIONS_PER_ACCOUNT - 1:]:
            del self._sessions[key]
        self._sessions[hashlib.sha256(token.encode()).hexdigest()] = {'username': username, 'expires_at': expires}
        self._save()
        return token, expires

    def session(self, token) -> str | None:
        """The account a session token belongs to, or None when it is unknown or expired."""
        if not isinstance(token, str) or not 16 <= len(token) <= 128:
            return None
        with self._lock:
            found = self._sessions.get(hashlib.sha256(token.encode()).hexdigest())
            if found and found.get('expires_at', 0) > self._clock():
                return found['username']
            return None

    def logout(self, token) -> bool:
        if not isinstance(token, str) or not 16 <= len(token) <= 128:
            return False
        with self._lock:
            if self._sessions.pop(hashlib.sha256(token.encode()).hexdigest(), None) is None:
                return False
            self._save()
            return True
