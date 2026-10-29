"""Resolve SDK directories and present discovery results without running tools."""
import shutil
from pathlib import Path

from core.devices.tools import deveco_homes, system_environment
from .launchers import find_entry


def config_environment(config):
    env = system_environment()
    env.update({str(row['key']): str(row.get('value', '')) for row in config.env_vars or [] if row.get('key')})
    return env


def _directory(configured, variables, env):
    if configured:
        path = Path(configured).expanduser()
        if not path.is_dir():
            raise RuntimeError('所选目录不存在：' + str(path))
        return str(path.resolve()), '手动选择'
    for key in variables:
        if env.get(key) and (path := Path(env[key].strip('"'))).is_dir():
            return str(path.resolve()), '环境变量 ' + key
    return '', ''


def directories(settings, env):
    studio, studio_source = _directory(settings.get('studio_path'),
        ('DEVECO_CLI_STUDIO_PATH', 'DEVECO_HOME', 'DEVECO_STUDIO_HOME'), env)
    clt, clt_source = _directory(settings.get('clt_path'),
        ('DEVECO_CLI_CLT_PATH', 'HOS_CLT_PATH', 'DEVECO_CLT_HOME'), env)
    if not studio:
        for executable in ('hvigorw', 'ohpm', 'hdc'):
            found = shutil.which(executable, path=env.get('PATH', ''))
            if found:
                for root in list(Path(found).resolve().parents)[:5]:
                    if (root / 'jbr').is_dir() and (root / 'tools').is_dir():
                        studio, studio_source = str(root), '系统 PATH'
                        break
            if studio:
                break
    if not studio:
        for root in deveco_homes(env):
            if (root / 'jbr').is_dir() and (root / 'tools').is_dir():
                studio, studio_source = str(root), '系统安装记录 / SDK 目录'
                break
    return {'studio': {'path': studio, 'source': studio_source},
            'clt': {'path': clt, 'source': clt_source}}


def tool_environment(config, settings):
    env = config_environment(config)
    resolved = directories(settings, env)
    for key, variable in (('studio', 'DEVECO_CLI_STUDIO_PATH'), ('clt', 'DEVECO_CLI_CLT_PATH')):
        if resolved[key]['path']:
            env[variable] = resolved[key]['path']
    env['DEVECO_CLI_DISABLE_UPDATE'] = 'all'
    return env


def inspect_environment(config, settings):
    env = config_environment(config)
    result = {}
    for key, field in (('studio', 'studio_path'), ('clt', 'clt_path')):
        try:
            result[key] = directories({field: settings.get('tools', {}).get(field, '')}, env)[key]
        except (OSError, RuntimeError) as exc:
            result[key] = {'error': str(exc)}
    for key, name, configured in (
        ('tool_cli', 'devecocli', settings.get('tools', {}).get('cli_path')),
        ('agent_cli', 'deveco', getattr(config, 'provider_options', {}).get('cli_path')),
    ):
        try:
            path, source = find_entry(name, configured, env)
            result[key] = {'path': str(path), 'source': source}
        except (OSError, RuntimeError) as exc:
            result[key] = {'error': str(exc)}
    return result
