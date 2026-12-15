"""Editable plugin bundles, templates and AI authoring prompts."""
import ast
import json
from pathlib import Path, PurePosixPath
import re
from uuid import uuid4

from .registry import ID, KINDS, PluginRegistry


def template(kind, plugin_id='my-plugin', name='我的插件'):
    if kind not in KINDS or not ID.fullmatch(plugin_id):
        raise ValueError('请选择有效位置，插件 id 使用小写英文、数字和短横线')
    manifest = dict(api_version=1, id=plugin_id, name=name, version='0.1.0', kind=kind,
                    description='写下用途，把需要的能力接进笔记', entry='plugin.py:create')
    body = '''from ui.widgets.qt import QWidget, QVBoxLayout, QLabel, QPushButton


class Plugin(QWidget):
    def __init__(self, context):
        super().__init__(context.parent)
        self.context = context
        layout = QVBoxLayout(self)
        self.status = QLabel("把软件、网页或文件的能力接到这里。")
        layout.addWidget(self.status)
        button = QPushButton("运行示例")
        button.clicked.connect(lambda: self.status.setText("运行完成，结果留在当前工作台。"))
        layout.addWidget(button)
        layout.addStretch()

    def set_workspace(self, path):
        self.context.workspace = path

    def shutdown(self):
        # 停止自己创建的线程、进程和设备会话；未完成时返回 False。
        return True


def create(context):
    return Plugin(context)
'''
    if kind == 'project_action':
        body = '''from ui.widgets.qt import QPushButton, QMessageBox


def create(context):
    button = QPushButton("我的操作", context.parent)
    button.clicked.connect(lambda: QMessageBox.information(button, "运行结果", "能力已接入当前笔记。"))
    return button
'''
    if kind == 'ai_tool':
        body = '''from ui.widgets.qt import QWidget, QVBoxLayout, QCheckBox


class Plugin(QWidget):
    def __init__(self, context):
        super().__init__(context.parent)
        layout = QVBoxLayout(self)
        self.enabled = QCheckBox("启用我的扩展工具")
        layout.addWidget(self.enabled)
        context.config_dialog._hook_dirty(self.enabled)

    def load_config(self, config):
        self.enabled.setChecked(config.extensions.get("PLUGIN_ID", {}).get("enabled", False))

    def save_config(self, config):
        config.extensions.setdefault("PLUGIN_ID", {})["enabled"] = self.enabled.isChecked()


def create(context):
    return Plugin(context)
'''.replace('PLUGIN_ID', plugin_id)
    files = {'plugin.py': body, 'README.md': '# ' + name + '\n\n说明输入、输出、依赖和验证方式。\n'}
    if kind == 'ai_tool':
        manifest['mcp_servers'] = [{'name': plugin_id, 'type': 'stdio', 'command': '{{python}}',
                                    'args': ['{{plugin_dir}}/server.py']}]
        files['server.py'] = '''from mcp.server.fastmcp import FastMCP

mcp = FastMCP("PLUGIN_ID")


@mcp.tool()
def connection_status() -> str:
    """模板连通性检查；在这里接入真正的软件、网页或文件能力。"""
    return "PLUGIN_ID 的工具服务已连接"


if __name__ == "__main__":
    mcp.run(transport="stdio")
'''.replace('PLUGIN_ID', plugin_id)
    if kind == 'lesson':
        manifest['entry'] = plugin_id + '.md'
        files.pop('plugin.py')
        files[manifest['entry']] = ('---\ndescription: 一条可以执行的经验\nparameters:\n'
            '  message: {label: 内容, default: Hello WorkNode}\n---\n\n'
            '# ' + name + '\n\n在笔记中点击「运行」。\n\n```powershell {tag: 运行}\n'
            "Write-Output '{{message}}'\n```\n")
    return {'manifest': manifest, 'files': files, 'report': '模板已就绪，请按需求编辑后预览。'}


def parse_bundle(text):
    text = text.strip()
    if text.startswith('```'):
        match = re.fullmatch(r'```(?:json)?\s*\n([\s\S]*?)\n```', text)
        if match:
            text = match[1]
    if len(text.encode('utf-8')) > 2_000_000:
        raise ValueError('插件源码包超过 2 MB，请缩小范围')
    value = json.loads(text)
    if not isinstance(value, dict) or not isinstance(value.get('manifest'), dict) or not isinstance(value.get('files'), dict):
        raise ValueError('源码包需要 manifest 对象和 files（相对路径 → 文本）对象')
    if 'plugin.json' in value['files']:
        raise ValueError('plugin.json 由 manifest 生成，不能在 files 中重复提供')
    if not value['files']:
        raise ValueError('插件源码包不能为空')
    for name, content in value['files'].items():
        path = PurePosixPath(name)
        if (not isinstance(content, str) or not name or '\\' in name or ':' in name or path.is_absolute()
                or any(part in ('..', '.', '') or part.startswith('.') for part in name.split('/'))):
            raise ValueError('源码只能使用包内相对路径：' + str(name))
        if name.endswith('.py'):
            ast.parse(content, filename=name)
        if name.endswith('.json'):
            json.loads(content)
    return value


def write_bundle(text, drafts_root):
    bundle = parse_bundle(text)
    plugin_id = bundle['manifest'].get('id', '')
    if not isinstance(plugin_id, str) or not ID.fullmatch(plugin_id):
        raise ValueError('插件 id 无效')
    root = Path(drafts_root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    folder = root / ('draft-' + uuid4().hex) / plugin_id
    folder.mkdir(parents=True)
    for name, content in bundle['files'].items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
    (folder / 'plugin.json').write_text(json.dumps(bundle['manifest'], ensure_ascii=False, indent=2), encoding='utf-8')
    PluginRegistry.manifest(folder)
    (folder / 'authoring-report.md').write_text(str(bundle.get('report', '')), encoding='utf-8')
    return folder, bundle


def authoring_prompt(goal, bundle, *, source=''):
    return f'''你正在为 WorkNode 开发以笔记为中心的插件。需求：{goal}
目标软件或文件（用户选填）：{source or '请按需求寻找本机相关安装目录，只研究与需求有关的文件'}
挂载位置：{KINDS[bundle['manifest']['kind']]}。
当前可编辑源码包：
{json.dumps(bundle, ensure_ascii=False)}

扩展契约：plugin.json 的 api_version=1；kind 为 project_action/navigation/ai_tool/lesson。
UI 入口 plugin.py:create(context) 返回一个 QWidget；项目栏可返回 QPushButton 或复合 QWidget。
context 提供 parent、main_window、project_panel、workspace、config_dialog、preview，
以及 open_file(path)、log(text)、insert_lesson(name)。界面使用 ui.widgets.qt 原生控件，随宿主主题。
页面可实现 set_workspace(path)、close_workspace(path)、on_show()、on_leave()、confirm_close()、shutdown()。
shutdown 释放资源，未完成返回 False。预览和正式运行使用同一 create 接口。
AI 配置控件实现 load_config(config)、save_config(config)，写 config.extensions[插件id]，
变更控件调用 context.config_dialog._hook_dirty(control)。若要提供真正的 MCP 服务，
可在同一 plugin.json 声明 mcp_servers 列表（沿用 MCP stdio/http/sse 格式）；command 可用
{{{{python}}}}，args 可用 {{{{plugin_dir}}}}/server.py；宿主在项目扩展 enabled=true 时加载。
也可用现有 externals/mcp 的 host_api=1 清单。不能把一个开关声称为已经接入的工具。
lesson 入口为 <id>.md，沿用现有 lesson 围栏、YAML 参数与终端 tag；不要发明新的执行器。
项目无关的功能不得依赖 Git 或软件工程结构。所有源码、资源、README 均通过 files 返回。
优先复用本机和项目已有的公开文档、接口和工具；不可伪造已运行或已验证的结果。
对软件只读研究，不启动或修改目标程序，不操作设备，不复制账号、密钥或用户数据。
只输出一个完整 JSON 对象 {{"manifest":{{...}},"files":{{"plugin.py":"完整源码",...}},
"report":"研究证据、方案、依赖、实现、验证步骤、未验证事项"}}。不直接写入 externals，
由插件设计页提供可编辑草稿、预览调试和安装。若不能完成，明确说明，不返回占位功能冒充成品。
'''
