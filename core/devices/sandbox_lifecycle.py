"""Initialize only the selected debug app when HDC rejects its uncreated mount."""
import json
import re
import time

from .hdc_errors import SandboxUnavailableError


def _parse_bundle_info(output):
    """从 bm dump -n 输出剥掉包名前缀行解析 JSON 本体；失败时带上可定位的原因。"""
    try:
        start = output.index('{')
    except ValueError:
        raise ValueError('bm dump 输出中没有 JSON（应用可能未安装）：' + str(output)[-200:]) from None
    try:
        info = json.loads(output[start:])
    except ValueError as exc:
        raise ValueError('bm dump 输出不是合法 JSON：' + str(exc)) from exc
    if not isinstance(info, dict) or not isinstance(info.get('applicationInfo'), dict):
        raise ValueError('bm dump 输出缺少 applicationInfo')
    return info


def _identity_name(info):
    app = info['applicationInfo']
    return info.get('name') or app.get('bundleName') or app.get('name')


def _is_debug_app(app):
    """DevEco 双源判定（docs/research/ide-worknode-tools 逆向）：SandboxUtil 看 appProvisionType，
    Insight AppProcessService 看 debug 布尔——真机上两源可能只报其一，命中任一即视为 debug 构建。"""
    if app.get('debug') is True or str(app.get('debug')).strip().lower() == 'true':
        return True
    return str(app.get('appProvisionType') or '').strip().lower() == 'debug'


def _entry_module(info):
    """入口模块解析（DevEco getMainAbilityName 语义）：entryModuleName 优先，否则首个 moduleType==1。"""
    modules = [m for m in info.get('hapModuleInfos') or [] if isinstance(m, dict)]
    entry_name = info.get('entryModuleName')
    entries = [m for m in modules if entry_name and (m.get('moduleName') or m.get('name')) == entry_name]
    if not entries:
        entries = [m for m in modules if m.get('moduleType') == 1]
    if not entries:
        raise ValueError('找不到入口模块：hapModuleInfos 中没有 entry（moduleType==1）模块')
    entry = entries[0]
    ability = entry.get('mainAbility') or entry.get('mainElementName')
    module = entry.get('moduleName') or entry.get('name')
    if not isinstance(ability, str) or len(ability) > 255 or not re.fullmatch(r'\.?[A-Za-z_][A-Za-z0-9_.$]*', ability):
        raise ValueError('入口 mainAbility 缺失或非法：' + repr(ability)[:120])
    if module is not None and (not isinstance(module, str) or len(module) > 255 or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.]*', module)):
        raise ValueError('入口模块名非法：' + repr(module)[:120])
    return ability, module


def _main_ability(output, bundle):
    """debug 门控版（供 ensure_debug_sandbox）：HDC 沙箱切换要求 debug 构建，未达标时给出具体原因。"""
    info = _parse_bundle_info(output)
    app = info['applicationInfo']
    name = _identity_name(info)
    if name != bundle:
        raise ValueError('bm dump 返回的是其他应用（' + repr(name)[:120] + '），与所选 ' + bundle + ' 不符')
    if app.get('enabled') is False:
        raise ValueError('应用已被停用（enabled=false），无法初始化调试沙箱：' + bundle)
    if not _is_debug_app(app):
        raise ValueError('应用不是 debug 构建（debug=' + repr(app.get('debug'))
                         + '，appProvisionType=' + repr(app.get('appProvisionType'))
                         + '），无法初始化所选调试应用沙箱：' + bundle)
    return _entry_module(info)


def launch_target(output, bundle):
    """启动目标解析（无 debug 门控，DevEco Insight 同语义）：性能采集的启动对象不要求可调试。"""
    info = _parse_bundle_info(output)
    name = _identity_name(info)
    if name != bundle:
        raise ValueError('bm dump 返回的是其他应用（' + repr(name)[:120] + '），与所选 ' + bundle + ' 不符')
    return _entry_module(info)


def ensure_debug_sandbox(service, device, bundle):
    """Probe first to avoid relaunching an app recovered by another queued worker."""
    try:
        service.shell(device, ['pwd'], timeout=3, bundle=bundle)
        return
    except SandboxUnavailableError as exc:
        if exc.bundle != bundle:
            raise
    ability, module = _main_ability(service.shell(device, ['bm', 'dump', '-n', bundle]), bundle)
    args = ['aa', 'start', '-a', ability, '-b', bundle]
    if module:
        args += ['-m', module]
    output = service.shell(device, args, timeout=15)
    if 'start ability successfully' not in output.lower():
        raise RuntimeError('调试应用启动未成功：' + bundle + '\n' + output[-2000:])
    for attempt in range(7):
        try:
            service.shell(device, ['pwd'], timeout=3, bundle=bundle)
            return
        except SandboxUnavailableError as exc:
            if exc.bundle != bundle:
                raise
            if attempt == 6:
                raise RuntimeError('已启动调试应用，但 HDC 沙箱仍不可用：' + bundle + '\n' + str(exc)) from exc
            time.sleep(.2)
