"""Whole-field text operations on the mirror's existing Hypium agent.

This opens a client socket on an owned forward, never another driver/daemon.
Component handles bind edits to native accessibility IDs, not screen positions.
"""
import json
import re
import socket
import struct
import time
from contextlib import AbstractContextManager, contextmanager

HEAD = b'_uitestkit_rpc_message_head_'
TAIL = b'_uitestkit_rpc_message_tail_'
MAGIC = 1145141919
MAX_REPLY = 2 * 1024 * 1024


class HypiumRpc(AbstractContextManager):
    def __init__(self, host, port, cancelled, *, timeout=90):
        self.cancelled, self.timeout = cancelled,timeout
        self.deadline = time.monotonic()+timeout
        self.usable = True
        self.socket = socket.create_connection((host,port),timeout=3)
        self.socket.settimeout(.2)

    def __exit__(self, *_):
        self.socket.close()

    def _receive(self, size, deadline):
        data = bytearray()
        while len(data) < size:
            if self.cancelled.is_set():
                raise RuntimeError('设备已断开，回填已取消')
            if time.monotonic() >= deadline:
                raise RuntimeError('鸿蒙控件接口响应超时，请手动同步确认设备内容')
            try:
                chunk = self.socket.recv(size-len(data))
            except socket.timeout:
                continue
            if not chunk:
                raise RuntimeError('鸿蒙控件输入连接已关闭')
            data.extend(chunk)
        return bytes(data)

    def call(self, api, args, caller, *, timeout=None):
        if self.cancelled.is_set():
            raise RuntimeError('设备已断开，回填已取消')
        if not self.usable:
            raise RuntimeError('鸿蒙控件输入连接已失效')
        if time.monotonic() >= self.deadline:
            raise RuntimeError('鸿蒙控件回填超时，请手动同步确认设备内容')
        payload = json.dumps(dict(module='com.ohos.devicetest.hypiumApiHelper',method='callHypiumApi',
            params=dict(api=api,args=args,this=caller)),ensure_ascii=False,separators=(',',':')).encode('utf-8')
        if len(payload) > MAX_REPLY:
            raise ValueError('鸿蒙控件请求过大')
        # Requests contain at most one bounded field; never log their contents.
        self.usable = False
        self.socket.settimeout(3)
        self.socket.sendall(HEAD+struct.pack('>II',MAGIC,len(payload))+payload+TAIL)
        self.socket.settimeout(.2)
        deadline = min(self.deadline,time.monotonic()+(timeout or self.timeout))
        if self._receive(len(HEAD),deadline) != HEAD:
            raise RuntimeError('鸿蒙控件接口响应头无效')
        magic,size = struct.unpack('>II',self._receive(8,deadline))
        if magic != MAGIC or not 0 < size <= MAX_REPLY:
            raise RuntimeError('鸿蒙控件接口响应长度无效')
        try:
            reply = json.loads(self._receive(size,deadline))
        except (ValueError,UnicodeError):
            raise RuntimeError('鸿蒙控件接口响应格式无效') from None
        if self._receive(len(TAIL),deadline) != TAIL or not isinstance(reply,dict):
            raise RuntimeError('鸿蒙控件接口响应无效')
        self.usable = True
        if reply.get('exception'):
            error = reply['exception']
            code = error.get('code') if isinstance(error,dict) else None
            # Agent messages may echo the submitted field; expose code only.
            detail = f'（代码 {code}）' if type(code) is int else ''
            raise RuntimeError(f'鸿蒙 {api} 接口失败{detail}')
        if 'result' not in reply:
            raise RuntimeError('鸿蒙控件接口缺少执行结果')
        return reply['result']

    def release(self, refs):
        if refs and self.usable and not self.cancelled.is_set():
            try:
                self.call('BackendObjectsCleaner',refs,'',timeout=2)
            except (RuntimeError,OSError,ValueError):
                # Older agents may lack GC. Never hide the verified edit result.
                pass


def input_port(resources):
    for entry in resources.get('forwards',()):
        if entry.get('remote') in ('localabstract:uitest_socket','tcp:8012'):
            match = re.fullmatch(r'tcp:(\d+)',str(entry.get('local','')))
            if match and 0 < int(match[1]) <= 65535:
                return int(match[1])
    raise RuntimeError('当前投屏尚未提供控件输入通道，请重新启动投屏')


@contextmanager
def _components(rpc, api, args):
    refs = []
    try:
        selector = rpc.call(api,args,'On#seed')
        if not isinstance(selector,str) or not re.fullmatch(r'On#\d+',selector):
            raise RuntimeError('设备返回的控件选择器无效')
        refs.append(selector)
        components = rpc.call('Driver.findComponents',[selector],'Driver#0') or []
        if not isinstance(components,list) or len(components) > 2000 or any(
                not isinstance(ref,str) or not re.fullmatch(r'Component#\d+',ref) for ref in components):
            raise RuntimeError('设备返回的输入控件列表无效')
        refs.extend(components)
        yield components
    finally:
        rpc.release(refs)


def replace_node_text(rpc, target, text):
    if target.native_surface:
        raise ValueError('嵌入式页面的控件范围可能包含整张卡片；请在投屏中点击真实输入框，待虚拟输入框出现后输入并点击“确认”')
    if not target.native_id:
        raise ValueError('目标没有原生控件标识，无法按控件回填')
    with _components(rpc,'On.type',[target.kind]) as components:
        return _replace_component(rpc,components,target,text)


def ime_windows(raw):
    """Accept only WindowManager's typed INPUT_METHOD_FLOAT (2105) rows."""
    if not re.search(r'WindowName\s+DisplayId\s+Pid\s+WinId\s+Type\b',raw):
        return set()
    return {match.groups() for line in raw.splitlines()
            if (match := re.match(r'^\s*\S+\s+(\d+)\s+\d+\s+(\d+)\s+2105\s',line))}


def paste_ime_candidate(rpc, text, windows):
    # Some Flutter ports ignore Ctrl+V. The system IME can commit its clipboard
    # candidate through its real InputConnection, without another coordinate tap
    # in the app. Never choose arbitrary app text or a partial/truncated label.
    if not text or not windows:
        return False
    with _components(rpc,'On.text',[text]) as components:
        matches = []
        for ref in components:
            attrs = rpc.call('Component.getAllProperties',[],ref)
            if not isinstance(attrs,dict):
                continue
            key = str(attrs.get('displayId','')),str(attrs.get('hostWindowId',''))
            if key in windows and attrs.get('type') == 'Text' and str(attrs.get('clickable')).lower() == 'true' \
                    and attrs.get('text') == text:
                matches.append(ref)
        if len(matches) != 1:
            return False
        rpc.call('Component.click',[],matches[0])
        return True


def _replace_component(rpc, components, target, text):
    # On.accessibilityId truncates virtual node IDs on some releases. Enumerate
    # handles and compare getAccessibilityId without any numeric narrowing.
    matches = [ref for ref in components
               if str(rpc.call('Component.getAccessibilityId',[],ref)) == target.native_id]
    if len(matches) != 1:
        raise ValueError('无法唯一定位目标原生输入框，请手动更新同步')
    component = matches[0]
    if not target.password:
        before = rpc.call('Component.getText',[],component)
        if before == text:
            return text
        if target.text is not None and before != target.text:
            raise ValueError('设备内容已变化，请手动更新同步后确认')
    # The native component API locates/focuses/replaces the same node internally.
    # A false accessibility "focused" attribute does not veto this operation.
    rpc.call('Component.inputText',[text],component)
    if target.password:
        return None
    actual = rpc.call('Component.getText',[],component)
    if actual != text:
        raise ValueError('原生控件回读与输入不一致，请手动同步确认')
    return actual
