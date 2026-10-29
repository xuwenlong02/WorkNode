"""One connected MCP session per test window, cancellable batches off the GUI."""
import asyncio
from copy import deepcopy
import fnmatch
import threading
import time
from datetime import datetime,timezone

from .discovery import discover,as_dict
from .report import Redactor,compact
from .schema import validator,check_arguments,validate_definition,assert_result
from .transport import connect


async def execute(session,operation,case,gateway=False,timeout=30,contract=False):
    start = time.monotonic()
    record = dict(name=operation['name'],kind=operation['kind'],status='失败',arguments=deepcopy(case.get('arguments',{})),
        timestamp=datetime.now(timezone.utc).isoformat(timespec='seconds'))
    record.update(case_metadata(case))
    try:
        validate_definition(operation)
        if contract:
            record.update(status='定义通过',message='接口 Schema 合法；未执行调用')
            return record
        arguments = case.get('arguments',{})
        pending = [name for name in case.get('needs_input',[]) if name not in arguments
                   or arguments[name] is None or (isinstance(arguments[name],str) and not arguments[name].strip())]
        if pending:
            record.update(status='待补参数',message='请填写实际业务参数：'+', '.join(pending))
            return record
        errors = check_arguments(operation['inputSchema'],arguments)
        if errors:
            record.update(status='待补参数',message='；'.join(errors))
            return record
        # Validate assertions before a call that could have effects.
        assert_result({'isError':False},case.get('expect',{}))
        async with asyncio.timeout(timeout):
            if operation['kind']=='tool':
                response = await session.call_tool('call',{'name':operation['name'],'arguments':arguments}) if gateway else await session.call_tool(operation['name'],arguments)
            elif operation['kind'] in ('resource','template'):
                if '{' in arguments['uri'] or '}' in arguments['uri']:
                    record.update(status='待补参数',message='请填写模板变量替换后的完整 URI')
                    return record
                response = await session.read_resource(arguments['uri'])
            else:
                response = await session.get_prompt(operation['name'],arguments=arguments)
        result = as_dict(response)
        record['result'] = compact(result)
        if operation.get('outputSchema') is not None and not result.get('isError'):
            validator(operation['outputSchema']).validate(result.get('structuredContent'))
        failures = assert_result(result,case.get('expect',{}))
        record.update(status='失败' if failures else '通过',message='；'.join(failures) if failures else
            ('协议与配置断言通过' if case.get('expect') else '调用完成；未配置业务断言'))
    except asyncio.CancelledError:
        record.update(status='已取消',message='已取消本次请求；远端已发生的操作不会自动回滚')
    except TimeoutError:
        record.update(status='超时',message=f'单项调用超过 {timeout:g} 秒')
    except Exception as exc:
        record.update(status='失败',message=exception_text(exc))
    finally:
        record['elapsed_ms'] = round((time.monotonic()-start)*1000)
    return record


def case_metadata(case):
    return {target:deepcopy(case[source]) for source,target in
            [('id','case_id'),('title','case_title'),('expected','expected'),('expect','expect')] if source in case}


def exception_text(exc):
    nested = getattr(exc,'exceptions',None)
    return '; '.join(exception_text(child) for child in nested) if nested else type(exc).__name__+': '+str(exc)


class TestSession:
    __test__ = False

    def __init__(self,target,notify,connector=connect):
        self.target,self.notify,self.connector = target,notify,connector
        self.done = threading.Event()
        self._closed = threading.Event()
        self._cancel_batch = threading.Event()
        self._loop = None
        self._main_task = None
        self._operation_task = None
        self._queue = None
        self._ready = False
        self._timeout = False
        self.redactor = Redactor({**target.config,'env':{**target.env,**target.config.get('env',{})}})
        self.thread = threading.Thread(target=self._thread,name='mcp-test-'+target.name,daemon=True)

    def emit(self,kind,**payload):
        try:
            self.notify({'kind':kind,**payload})
        except RuntimeError:
            pass  # The host window has already been destroyed.

    def start(self):
        self.thread.start()

    def _thread(self):
        try:
            asyncio.run(self._main())
        except asyncio.CancelledError:
            if self._timeout:
                self.emit('error',message='连接或接口发现超过 60 秒')
        except Exception as exc:
            self.emit('error',message=self.redactor.clean(exception_text(exc)))
        finally:
            self.done.set()
            self.emit('closed')

    async def _main(self):
        self._loop = asyncio.get_running_loop()
        self._main_task = asyncio.current_task()
        self._queue = asyncio.Queue(maxsize=2)
        if self._closed.is_set():
            return
        def watchdog():
            if not self._ready:
                self._timeout = True
                self._main_task.cancel()
        timer = self._loop.call_later(60,watchdog)
        try:
            async with self.connector(self.target,self._question,self._elicit) as (session,gateway):
                initialized = await session.initialize()
                operations = await discover(session,initialized,gateway)
                self._ready = True
                timer.cancel()
                self.emit('catalog',operations=operations,connection=self.redactor.clean(as_dict(initialized)))
                while not self._closed.is_set():
                    command = await self._queue.get()
                    if command['kind']=='refresh':
                        self._operation_task = asyncio.create_task(discover(session,initialized,gateway))
                        try:
                            async with asyncio.timeout(60):
                                operations = await self._operation_task
                            self.emit('catalog',operations=operations,connection=self.redactor.clean(as_dict(initialized)))
                        except asyncio.CancelledError:
                            if self._closed.is_set():
                                raise
                        finally:
                            self._operation_task = None
                            self.emit('idle')
                    elif command['kind']=='run':
                        await self._batch(session,gateway,command)
        finally:
            timer.cancel()

    async def _batch(self,session,gateway,command):
        try:
            for operation,case in command['cases']:
                if self._cancel_batch.is_set() or self._closed.is_set():
                    record = dict(name=operation['name'],kind=operation['kind'],status='已取消',message='未执行',elapsed_ms=0)
                elif operation['kind']=='tool' and any(fnmatch.fnmatchcase('mcp__'+self.target.name+'__'+operation['name'],rule)
                        or rule==operation['name'] or rule=='mcp__'+self.target.name for rule in self.target.denied):
                    record = dict(name=operation['name'],kind=operation['kind'],status='已禁止',message='AI 配置中已禁止此工具',elapsed_ms=0)
                else:
                    self.emit('running',name=operation['name'],**case_metadata(case))
                    self.redactor.learn(case.get('arguments',{}),operation['inputSchema'])
                    self._operation_task = asyncio.create_task(execute(session,operation,case,gateway,
                        command.get('timeout',30),command.get('contract',False)))
                    try:
                        record = await self._operation_task
                    finally:
                        self._operation_task = None
                record.update(case_metadata(case))
                self.emit('result',record=self.redactor.clean(record))
        finally:
            self.emit('idle')

    def _question(self,bridge,question_id,payload):
        self.emit('interaction',payload=self.redactor.clean(payload),reply=lambda value:bridge.resolve(question_id,value),blocking=payload.get('_blocking',True))

    async def _elicit(self,context,params):
        from mcp.types import ElicitResult
        future = self._loop.create_future()
        def reply(value):
            def finish():
                if not future.done():
                    future.set_result(value)
            if not self._loop.is_closed():
                try:
                    self._loop.call_soon_threadsafe(finish)
                except RuntimeError:
                    pass
        self.emit('interaction',payload=as_dict(params),reply=reply,blocking=True)
        value = await future
        return ElicitResult(action=value.get('action','decline'),content=value.get('content'))

    def submit(self,command):
        if not self._ready or self._closed.is_set() or self.done.is_set():
            raise RuntimeError('MCP 尚未连接')
        self._cancel_batch.clear()
        command = deepcopy(command)
        def enqueue():
            try:
                self._queue.put_nowait(command)
            except asyncio.QueueFull:
                self.emit('error',message='测试请求队列已满')
        try:
            self._loop.call_soon_threadsafe(enqueue)
        except RuntimeError as exc:
            raise RuntimeError('MCP 会话已结束，请重新连接') from exc

    def cancel(self):
        self._cancel_batch.set()
        loop = self._loop
        if loop and not loop.is_closed():
            def cancel():
                if self._operation_task and not self._operation_task.done():
                    self._operation_task.cancel()
            try:
                loop.call_soon_threadsafe(cancel)
            except RuntimeError:
                pass

    def stop(self):
        self._closed.set()
        self._cancel_batch.set()
        loop = self._loop
        if loop and not loop.is_closed():
            def cancel():
                if self._main_task and not self._main_task.done():
                    self._main_task.cancel()
            try:
                loop.call_soon_threadsafe(cancel)
            except RuntimeError:
                pass
