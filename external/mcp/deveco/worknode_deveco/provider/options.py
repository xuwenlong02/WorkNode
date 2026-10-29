import json
from dataclasses import replace

from core.ai_module.opencode_protocol.options import (
    process_environment as shared_environment,
    validate_options as shared_validate,
)


def validate_options(config):
    raw = config.provider_options
    if not isinstance(raw, dict):
        raise ValueError('DevEco 配置必须是对象')
    extra = set(raw) - {'cli_path', 'agent', 'variant', 'start_timeout', 'request_timeout', 'providers', 'studio_path'}
    if extra:
        raise ValueError('DevEco 不支持的配置项：' + ', '.join(sorted(extra)))
    if not isinstance(raw.get('studio_path', ''), str):
        raise ValueError('DevEco Studio 路径必须是字符串')
    try:
        options = shared_validate(replace(config, provider_options={key: value for key, value in raw.items() if key != 'studio_path'}))
    except ValueError as exc:
        raise ValueError(str(exc).replace('OpenCode', 'DevEco Code')) from None
    options['studio_path'] = raw.get('studio_path', '')
    return options


def process_environment(config, options):
    from ..environment import config_environment, directories
    current = config_environment(config)
    env = shared_environment(config, options, runtime='deveco', prefix='DEVECO', environment=current)
    # Host shell snapshots must not silently change storage mode or shadow login.
    for key in ('DEVECO_RUNTIME_MODE', 'DEVECO_STORAGE_ROOT', 'DEVECO_AUTH_CONTENT', 'DEVECO_PERMISSION'):
        env.pop(key, None)
    settings = dict(config.extensions.get('deveco', {}).get('tools', {}))
    if options.get('studio_path'):
        settings['studio_path'] = options['studio_path']
    resolved = directories(settings, current)
    studio = resolved['studio']['path']
    if studio:
        env['DEVECO_HOME'] = studio
        env['DEVECO_CLI_STUDIO_PATH'] = studio
    if resolved['clt']['path']:
        env['DEVECO_CLI_CLT_PATH'] = resolved['clt']['path']
    env['DEVECO_CLIENT'] = 'worknode'
    env['DEVECO_ENABLE_QUESTION_TOOL'] = 'true'
    env['DEVECO_DISABLE_AUTOUPDATE'] = 'true'
    env['DEVECO_DISABLE_PROJECT_CONFIG'] = 'true'
    env['DEVECO_PURE'] = 'true'
    env['DEVECO_DISABLE_EXTERNAL_SKILLS'] = 'true'
    native = json.loads(env['DEVECO_CONFIG_CONTENT'])
    # Native tools and arbitrary shell commands use the exclusive device scope.
    # Never claim that prompt instructions can enforce device isolation.
    native['share'] = 'disabled'
    env['DEVECO_CONFIG_CONTENT'] = json.dumps(native, ensure_ascii=False)
    return env
