"""Phone-safe projections and edits of the existing project AI service profiles."""
from copy import deepcopy
import re

from core.ai_module import ai_config
from core.ai_module.config import AIConfig
from core.ai_module.model_catalog import list_model_choices
from core.ai_module.providers import SPECS, available_providers
from core.ai_module.service_profiles import config_for_service, store_service_config

from .projects import contains

FIELDS = {'provider', 'model', 'effort', 'thinking', 'enable_code_analysis'}
MODEL = re.compile(r'[^\s\x00-\x1f\x7f]{1,200}')


def efforts(provider):
    if SPECS[provider].claude_options:
        return ['low', 'medium', 'high', 'xhigh', 'max']
    return ['low', 'medium', 'high', 'xhigh'] if provider == 'chatgpt' else []


def checked_options(value) -> dict:
    if not isinstance(value, dict) or set(value) - FIELDS:
        raise ValueError('AI 配置字段不正确')
    if not value:
        return {}
    provider = value.get('provider')
    if not isinstance(provider, str) or provider not in SPECS:
        raise ValueError('请选择有效的 AI 服务')
    if 'model' in value and (not isinstance(value['model'], str) or not MODEL.fullmatch(value['model'])):
        raise ValueError('模型编号须为 1–200 个非空白字符')
    if 'effort' in value and value['effort'] not in efforts(provider):
        raise ValueError('该 AI 服务不支持此推理强度')
    for name in ('thinking', 'enable_code_analysis'):
        if name in value and type(value[name]) is not bool:
            raise ValueError('AI 配置开关须为布尔值')
    if 'thinking' in value and not SPECS[provider].claude_options:
        raise ValueError('该 AI 服务不支持扩展思考开关')
    return dict(sorted(value.items()))


def _config(path):
    if not contains(path, '.worknode/settings.yaml'):
        raise ValueError('项目 AI 配置文件不在共享项目内')
    return ai_config.load_config(str(path))


def validate_for_project(path, options):
    options = checked_options(options)
    if options and options['provider'] not in available_providers(_config(path)):
        raise ValueError('该 AI 服务尚未在项目中启用，请在电脑端启用后重试')
    return options


def snapshot(path):
    config = _config(path)
    services = []
    for provider in available_providers(config):
        resolved = config_for_service(config, provider)
        services.append(dict(id=provider, label=SPECS[provider].label,
            defaults=dict(model=resolved.model, effort=resolved.effort,
                          thinking=bool(resolved.thinking), enable_code_analysis=bool(config.enable_code_analysis)),
            efforts=efforts(provider), supports_thinking=SPECS[provider].claude_options))
    return dict(services=services)


def models(path, provider):
    validate_for_project(path, {'provider': provider})
    config = config_for_service(_config(path), provider)
    fields = ('model', 'effort', 'permission_mode', 'env_vars', 'codex_cli_path',
              'opencode_options', 'provider_options', 'extensions')
    query = AIConfig(provider=provider, cwd=str(path),
                     **{name: deepcopy(getattr(config, name)) for name in fields})
    return [dict(id=m.id, label=m.label, description=m.description) for m in list_model_choices(query)][:300]


def save_defaults(path, options):
    options = validate_for_project(path, options)
    if not options:
        raise ValueError('请先选择 AI 配置')
    config = _config(path)
    provider = options['provider']
    draft = config_for_service(config, provider)
    for name, value in options.items():
        if name != 'provider':
            setattr(draft, name, value)
    ai_config.save_config(str(path), store_service_config(config, draft, provider))


def describe(options):
    labels = {'provider': 'AI 服务', 'model': '模型', 'effort': '推理强度',
              'thinking': '扩展思考', 'enable_code_analysis': '代码分析'}
    return '\n'.join(f'{labels[name]}：{("开启" if value else "关闭") if type(value) is bool else value}'
                     for name, value in options.items())
