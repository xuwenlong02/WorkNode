"""Shared automatic tool resolution for device feature pages."""


def mirror_options(service):
    options = {'android_embedded': True}
    for tool, option in [('scrcpy', 'scrcpy_path'), ('deveco_home', 'deveco_home')]:
        try:
            options[option] = service.tool(tool)
        except RuntimeError:
            pass
    if service.paths.overrides().get('java'):
        options['java_path'] = service.tool('java')
    return options
