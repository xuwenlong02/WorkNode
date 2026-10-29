"""Run native account setup interactively using the exact managed environment."""
import argparse
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--project', required=True)
    parser.add_argument('action', choices=('login', 'consent', 'logout', 'list'))
    args = parser.parse_args()
    from core.ai_module.ai_config import load_config
    from core.ai_module.config import AIConfig
    from core.ai_module.service_profiles import config_for_service
    from .provider.options import validate_options, process_environment
    from .launchers import agent_command
    project = config_for_service(load_config(args.project), 'deveco')
    config = AIConfig(provider='deveco', cwd=args.project, model=project.model or None,
                      env_vars=project.env_vars, provider_options=project.provider_options,
                      extensions=project.extensions)
    options = validate_options(config)
    env = process_environment(config, options)
    # Inherit the terminal for native login/consent. Never synthesize acceptance.
    result = subprocess.run(agent_command(options.get('cli_path'), env) + ['auth', args.action],
                            cwd=config.cwd, env=env)
    return result.returncode


if __name__ == '__main__':
    raise SystemExit(main())
