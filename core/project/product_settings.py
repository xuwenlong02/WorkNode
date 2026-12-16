"""工作产出的项目设置：产出目录、代码改动后自动同步产出文档。

用户原话（2026-12-08）：「生成的文档默认放在项目根目录的 output 目录，除非用户设置了其他目录」
「每次修改代码自动完善 output 下的产出文档」。两项都是项目自己的设置，存在
``<项目>/.worknode/product_settings.json``。

纯逻辑、零 Qt：读取永远不抛（读不到、损坏、类型不对一律回默认值），只有保存会抛
（:class:`OSError` / :class:`ValueError`），由界面提示。
"""
from dataclasses import dataclass
import json
import os
from pathlib import Path

from core.documents.working_copy import atomic_write, read_revision
from .product_document_sources import normalise_directories

SETTINGS_FILE = Path('.worknode') / 'product_settings.json'
#: 默认产出目录（相对项目根）。需求 / 设计 / 产物文档各在它下面的同名子目录里，
#: 按模板生成的文件直接放在它下面。
DEFAULT_OUTPUT_DIR = 'output'
#: 新项目默认开着「代码改动后自动同步产出文档」
DEFAULT_AUTO_SYNC = True


@dataclass(frozen=True)
class ProductSettings:
    output_dir: str    # 产出目录的绝对路径
    auto_sync: bool    # AI 改动项目文件后，自动把产出目录下的 Markdown 文档更新到最新


def settings_path(project_dir) -> Path:
    return Path(project_dir) / SETTINGS_FILE


def product_output_dir(project_dir: str) -> str:
    """产出目录：项目设置的，没有设置就是 ``<项目>/output``（没有项目时是空串）。"""
    return read_product_settings(project_dir).output_dir


def _stored_path(project: Path, path: str) -> str:
    """能写成相对项目的路径就写相对的（项目挪位置后仍然有效），否则写绝对路径。"""
    try:
        return Path(path).relative_to(project).as_posix()
    except ValueError:
        return path


def validate_output_dir(project_dir, output_dir):
    (resolved,) = normalise_directories(project_dir, [output_dir])
    if os.path.normcase(resolved) == os.path.normcase(str(Path(project_dir).resolve())):
        raise ValueError('产出目录不能是项目根目录，请选择项目里的一个子目录')
    if Path(resolved).exists() and not Path(resolved).is_dir():
        raise ValueError('产出目录不能是文件：' + resolved)
    return resolved


def save_product_settings(project_dir, *, output_dir: str | None = None,
                          auto_sync: bool | None = None) -> ProductSettings:
    """改一项或两项（没传的保持原值），返回保存后的设置。

    ``output_dir`` 可以是相对项目的路径；不能是项目根本身，也不能位于 .worknode / .claude 下
    （那两个目录会被清理，文档放进去会丢）。
    """
    if not project_dir:
        raise ValueError('请先选择项目')
    current = read_product_settings(project_dir)
    if output_dir is not None and output_dir.strip():
        resolved = validate_output_dir(project_dir, output_dir)
    else:
        resolved = current.output_dir
    sync = current.auto_sync if auto_sync is None else bool(auto_sync)
    project = Path(project_dir).resolve()
    data = (json.dumps(dict(version=1, output_dir=_stored_path(project, resolved), auto_sync=sync),
                       ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    path = settings_path(project)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(str(path), data, read_revision(str(path))[1])
    return ProductSettings(resolved, sync)


def read_product_settings(project_dir) -> ProductSettings:
    """项目的设置；没有项目、文件不存在或内容不对都回默认值（绝不抛）。"""
    if not project_dir:
        return ProductSettings('', DEFAULT_AUTO_SYNC)
    default = str(Path(project_dir).resolve() / DEFAULT_OUTPUT_DIR)
    raw, _revision = read_revision(str(settings_path(project_dir)))
    if not raw:
        return ProductSettings(default, DEFAULT_AUTO_SYNC)
    try:
        data = json.loads(raw.decode('utf-8-sig'))
        saved = data['output_dir'] if isinstance(data, dict) else None
        sync = data.get('auto_sync', DEFAULT_AUTO_SYNC) if isinstance(data, dict) else None
        if not isinstance(saved, str) or not saved.strip() or not isinstance(sync, bool):
            raise ValueError('产出目录或自动同步开关的类型不对')
        return ProductSettings(str(normalise_directories(project_dir, [saved])[0]), sync)
    except (ValueError, KeyError, TypeError, UnicodeError):
        return ProductSettings(default, DEFAULT_AUTO_SYNC)
