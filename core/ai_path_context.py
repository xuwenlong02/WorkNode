"""Explicit path bases for all project AI entry points."""
from pathlib import Path


def with_path_context(system_prompt: str, project_root: str, execution_dir: str = '') -> str:
    if not project_root:
        return system_prompt
    root = Path(project_root).expanduser().resolve()
    cwd = Path(execution_dir).expanduser() if execution_dir else root
    if not cwd.is_absolute():
        cwd = root / cwd
    cwd = cwd.resolve()
    from core.project.product_settings import product_output_dir
    output = Path(product_output_dir(str(root))).as_posix()
    context = (
        '--- 本次任务的路径基准（必须遵守） ---\n'
        f'项目根目录（用户相对路径的默认基准）：{root.as_posix()}\n'
        f'本次工具初始执行目录（cwd）：{cwd.as_posix()}\n'
        f'项目产出目录（未指定其他位置时，交付文档保存于此）：{output}\n'
        '1. 用户提供的相对文件或目录路径，默认拼接到上述项目根目录，'
        '不能按当前 shell 目录、上一次会话目录、技能目录、知识库目录或另一个同名仓库解释。'
        '正斜杠和反斜杠均按路径分隔符理解。\n'
        '2. 绝对路径按原路径处理；只有用户明确指定其他基准（例如“相对于当前仓库”）时，'
        '才按该基准解析，并说明使用的基准。loop 容器项对应的仓库执行目录不自动改变用户路径的默认基准。\n'
        '3. 首次访问用户指定路径前，先确定并核实解析后的绝对路径；'
        '读写工具优先使用该绝对路径，命令显式指定工作目录并正确引用含空格的路径。'
        '进入子目录或切换工作目录后，仍须保持用户路径的原始基准。\n'
        '4. 指定路径不存在时，先报告按哪个基准解析、实际检查了哪个路径。'
        '可在项目范围内查找候选位置，但不能把其他目录中的同名文件当作目标，'
        '不能擅自切换到父目录、其他项目或扫描整盘；目标仍不明确时向用户确认，确认前不得修改候选文件。\n'
        '5. 将上述项目根目录、执行目录和路径解析规则传递给子代理或委派任务。'
        '历史会话中的目录只能作为背景，不能覆盖本次明确给出的路径基准。'
    )
    if context in system_prompt:
        return system_prompt
    return system_prompt + '\n\n' + context
