"""In-process execution observation. Never starts a task or enables an AI tool."""
import os
import threading
import weakref

_lock = threading.Lock()
_subscribers = {}


def subscribe(workspace, callback):
    token = object()
    with _lock:
        _subscribers[token] = (os.path.normcase(os.path.realpath(workspace)), weakref.WeakMethod(callback))
    return token


def unsubscribe(token):
    with _lock:
        _subscribers.pop(token, None)


def publish(cwd, event):
    path = os.path.normcase(os.path.realpath(cwd))
    with _lock:
        candidates = []
        for root, ref in _subscribers.values():
            callback = ref()
            if callback and (path == root or path.startswith(root + os.sep)):
                candidates.append((len(root), callback))
    # A nested workspace owns its output; never publish it into a parent too.
    if candidates:
        longest = max(length for length, _ in candidates)
        for length, callback in candidates:
            if length == longest:
                callback(dict(event, cwd=cwd))
