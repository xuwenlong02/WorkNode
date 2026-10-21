"""Specification review on the existing per-run question/stop routing."""
import asyncio
import time
import uuid

from .ask_user import AskUserBridge, _set_future_result

REVIEW_TIMEOUT_SECONDS = 300


class SpecificationBridge(AskUserBridge):
    def __init__(self):
        super().__init__()
        self._reviews = {}

    async def review(self, payload, default_answer, timeout=REVIEW_TIMEOUT_SECONDS):
        question_id = str(uuid.uuid4())
        loop = asyncio.get_running_loop()
        future = loop.create_future()
        changed = asyncio.Event()
        state = {'draft': {}, 'deadline': loop.time() + timeout, 'changed': changed, 'timeout': timeout}
        self._pending[question_id] = future
        self._reviews[question_id] = state
        payload = {**payload, '_kind': 'specification', 'timeout_seconds': timeout,
                   'deadline': time.time() + timeout, '_blocking': True}
        outcome = 'cancelled'
        try:
            if not self._push(question_id, payload):
                raise RuntimeError('规格确认卡片未连接到界面，尚未开始执行。')
            while not future.done():
                changed.clear()
                waiter = asyncio.create_task(changed.wait())
                try:
                    done, _ = await asyncio.wait((future, waiter),
                        timeout=max(0, state['deadline'] - loop.time()), return_when=asyncio.FIRST_COMPLETED)
                finally:
                    waiter.cancel()
                    await asyncio.gather(waiter, return_exceptions=True)
                if not done:
                    outcome = 'timeout'
                    return default_answer(state['draft'])
            outcome = 'submitted'
            return future.result()
        finally:
            self._reviews.pop(question_id, None)
            self._pending.pop(question_id, None)
            if not future.done():
                future.cancel()
            self._push(question_id, {**payload, '_closed': True, 'outcome': outcome})

    def resolve(self, question_id, answer):
        state = self._reviews.get(question_id)
        if state is None:
            return super().resolve(question_id, answer)
        future = self._pending.get(question_id)
        if future is None or future.done():
            return False

        def apply():
            if future.done():
                return
            if answer.get('_spec_draft'):
                state['draft'] = answer
                state['deadline'] = future.get_loop().time() + state['timeout']
                state['changed'].set()
            else:
                _set_future_result(future, answer)

        future.get_loop().call_soon_threadsafe(apply)
        return True
