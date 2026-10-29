"""Load model catalogs off the UI thread and reject stale service/context replies."""
import hashlib
import json
import os
import time
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

from PyQt6 import sip
from PyQt6.QtCore import QObject

from core.ai_module.config import AIConfig
from core.ai_module.model_catalog import list_model_choices
from utils.async_worker import run_cpu


class AIModelCatalog(QObject):
    CACHE_SECONDS = 300

    def __init__(self, owner, view=None):
        super().__init__(owner)
        self._view = view
        self._configs = {}
        self._config = None
        self._identity = None
        self._generation = 0
        self._active_key = None
        self._cache = {}
        self._workers = {}

    def _window(self):
        if sip.isdeleted(self):
            return None
        window = self._view if self._view is not None else self.parent()._ai_window
        return window if window is not None and not sip.isdeleted(window) else None

    def set_context(self, project, config):
        from core.ai_module.service_profiles import config_for_service
        self._configs = {}
        from core.ai_module.providers import SPECS, available_providers, refresh_providers
        refresh_providers()
        for provider in SPECS:
            resolved = config_for_service(config, provider) if hasattr(config, 'service_profiles') else config
            self._configs[provider] = AIConfig(provider=provider, cwd=project or str(Path.cwd()),
                model=resolved.model, effort=resolved.effort, env_vars=deepcopy(resolved.env_vars or []),
                permission_mode=resolved.permission_mode,
                codex_cli_path=getattr(resolved, 'codex_cli_path', None),
                opencode_options=deepcopy(getattr(resolved, 'opencode_options', {})),
                provider_options=deepcopy(getattr(resolved, 'provider_options', {})),
                extensions=deepcopy(getattr(resolved, 'extensions', {})))
        self._config = self._configs['claude']
        window = self._window()
        if window and hasattr(window, 'set_available_providers'):
            window.set_available_providers(available_providers(config))
        material = {'cwd': self._config.cwd, 'services': [vars(item) for item in self._configs.values()],
                    'environment': dict(os.environ)}
        identity = hashlib.sha256(json.dumps(material, sort_keys=True).encode()).hexdigest()
        if identity != self._identity:
            self._identity = identity
            self._generation += 1
            self._cache.clear()
            window = self._window()
            if window:
                window.reset_model_catalog()
        self.refresh()

    def _credential_stamp(self, provider):
        env = {**os.environ, **{item['key']: str(item.get('value', '')) for item in self._configs[provider].env_vars or [] if item.get('key')}}
        from core.ai_module.providers import provider_family
        if provider_family(provider) == 'opencode':
            return ()
        if provider == 'chatgpt':
            if env.get('CODEX_API_KEY') or env.get('OPENAI_API_KEY'):
                return ()  # Key identity is already included; login writes its own isolated cache.
            home = Path(env.get('CODEX_HOME') or Path.home() / '.codex')
            files = [home / 'auth.json', home / 'config.toml']
        else:
            home = Path(env.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude')
            files = [home / '.credentials.json', home / 'settings.json']
        result = []
        for path in files:
            try:
                stat = path.stat()
                result.append((str(path), stat.st_mtime_ns, stat.st_size))
            except OSError:
                result.append((str(path), None, None))
        return tuple(result)

    def refresh(self, force=False):
        window = self._window()
        if window is None or self._config is None:
            return
        provider = window.get_run_options()['provider']
        if hasattr(window, 'set_service_model_defaults'):
            resolved = self._configs[provider]
            window.set_service_model_defaults(provider, resolved.model or '', resolved.effort or '', resolved.permission_mode)
        if hasattr(window, 'set_service_options'):
            from core.ai_module.providers import native_options
            window.set_service_options(provider, native_options(self._configs[provider]))
        key = (self._generation, provider, self._credential_stamp(provider))
        self._active_key = key
        cached = self._cache.get(key)
        if cached and not force and time.monotonic() - cached[0] < self.CACHE_SECONDS:
            window.set_model_catalog(provider, cached[1])
            return
        window.set_model_catalog_loading(provider)
        if key in self._workers:
            return
        config = replace(self._configs[provider])

        def ready(choices):
            self._workers.pop(key, None)
            if key[0] != self._generation:
                return
            self._cache[key] = (time.monotonic(), choices)
            view = self._window()
            if view is not None and self._active_key == key:
                view.set_model_catalog(provider, choices)

        def failed(error):
            self._workers.pop(key, None)
            view = self._window()
            if view is not None and self._active_key == key:
                view.set_model_catalog_error(provider, str(error))

        self._workers[key] = None
        worker = run_cpu(lambda: list_model_choices(config), ready, failed)
        if key in self._workers:
            self._workers[key] = worker
