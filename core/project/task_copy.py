"""Copy the selected task's persisted state, remapping workspace-owned identities."""
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil

from core.analysis_owner import owner_key
from core.ai_module import flow_run_store
from core.md_plugins.task_list import document_flow_sites
from .schedule_edit import heading_spans
from .schedule_parser import normalize_title


def _step_at(lines, spans, line):
    path, (start, _, _) = max(((p, span) for p, span in spans.items()
        if span[0] <= line < span[1]), key=lambda item: len(item[0]))
    if not path:
        return ''
    title = re.sub(r'^#{1,3}\s+', '', lines[start]).strip()
    return normalize_title(re.sub(r'\s*\[(未开始|正在进行|已完成|阻塞)\]\s*$', '', title))


def copy_task_runtime(source, destination, document, path, child_document, target, on_log=None):
    """Prepare a staged task snapshot; no source file or source session is changed."""
    from .subproject import task_snapshot
    from .predefined_tasks import project_definition_document
    from core.md_plugins.loop import item_directory, loop_sites
    from core.md_plugins.params import parse_info_rest
    from core.md_plugins.loop_state import history_paths
    from core.md_plugins.workflow_library import named_template
    source, destination, target = Path(source), Path(destination), Path(target)
    source_meta, copied_meta = source / '.worknode', destination / '.worknode'
    spans, child_spans = heading_spans(document), heading_spans(child_document)
    lines, child_lines = document.splitlines(), child_document.splitlines()
    start, end, level = spans[tuple(path)]
    body_start = start + bool(level)
    snapshot = task_snapshot(document, path, include_title=False)
    lookup = project_definition_document(document, str(source))
    sessions, definitions, owners, flow_folders = {}, {}, {}, {}
    main_id = ''
    pointer = source_meta / 'session_id.txt'
    if pointer.is_file():
        from core.ai_module.session_services import transcript_path
        from core.ai_module.session_providers import session_provider
        from core.ai_module.session_maintenance import session_state
        candidate = pointer.read_text(encoding='utf-8').strip()
        provider = session_provider(str(source), candidate)
        if candidate and (provider or transcript_path(str(source), candidate)) and session_state(
                str(source), provider or 'claude', candidate) not in ('cleared', 'deleted'):
            main_id = candidate
            sessions[main_id] = (source, target)
    # build_subproject_schedule adds two lines before the body and keeps its line count.
    new_step = lambda line: _step_at(child_lines, child_spans, line - body_start + 2)
    step_map = {}
    for line in {body_start, *(span[0] for span in spans.values() if body_start <= span[0] < end)}:
        if line < end:
            step_map[_step_at(lines, spans, line)] = new_step(line)
    def remember_definition(kind, name):
        if (kind, name) in definitions:
            return
        try:
            raw = named_template(lookup, kind, name)
        except ValueError:
            return  # Preserve unresolved references without inventing a template.
        definitions[kind, name] = raw
        for dependency, _, _, _, _ in document_flow_sites(raw):
            remember_definition('flowchart', dependency)

    for name, task, _, line, _ in document_flow_sites(document):
        if not body_start <= line < end:
            continue
        old_site = '' if task else _step_at(lines, spans, line)
        site = '' if task else new_step(line)
        old_owner, new_owner = owner_key('flow', name, task, old_site), owner_key('flow', name, task, site)
        owners[old_owner] = new_owner
        if not old_site:
            owners[owner_key('flow', name, task)] = new_owner
        original = Path(flow_run_store.run_folder(str(source), name, task, old_site))
        copied = Path(flow_run_store.run_folder(str(destination), name, task, site))
        if original.is_dir():
            if copied in flow_folders and flow_folders[copied] != original:
                raise ValueError('复制后有多个工作流调用处合并为同一位置，请分别创建子项目')
            if copied in flow_folders:
                continue
            shutil.copytree(original, copied)
            flow_folders[copied] = original
            meta = copied / 'meta.json'
            data = json.loads(meta.read_text(encoding='utf-8')) if meta.is_file() else {}
            data.update(chart_name=name, task_title=task, site=site)
            if data.get('session_title') == old_site:
                data['session_title'] = site
            meta.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
        remember_definition('flowchart', name)
    for folder in flow_folders:
        for pointer in folder.rglob('session.txt'):
            sid = pointer.read_text(encoding='utf-8').strip()
            if sid:
                sessions[sid] = (source, target)

    loop_files = {}
    target_work_dir = None
    for _, match, spec in loop_sites(snapshot, lookup):
        if match['info'] == 'loopref':
            args, _ = parse_info_rest(match['args'])
            name = str(args.get('name') or '').strip()
            remember_definition('loop', name)
        for name, _, _, _, _ in document_flow_sites(spec.execution):
            remember_definition('flowchart', name)
        if spec.executor == 'flowchart' and spec.target:
            remember_definition('flowchart', spec.target)
        for original in history_paths(source, spec):
            relative = original.relative_to(source_meta)
            copied = copied_meta / relative
            if copied in loop_files:
                continue
            copied.parent.mkdir(parents=True, exist_ok=True)
            data = json.loads(original.read_text(encoding='utf-8'))
            data['active'] = False
            if target_work_dir is None:
                from .workflow_policy import working_directory
                target_work_dir = working_directory(target)
            for row in data['rows']:
                old_cwd = Path(row['cwd']) if row.get('cwd') else item_directory(source, row['item'])[0]
                cwd, _ = item_directory(target, row['item'], work_dir=target_work_dir)
                if row.get('session_id'):
                    sessions[row['session_id']] = (old_cwd, cwd)
                if row.get('status') == 'running':
                    row['status'] = 'cancelled'
                    row['recheck'] = True
                row.update(cwd=str(cwd), run_id='', in_flight=False, generation=0, restart_requested=False)
                key = owner_key('loop', spec.instance_id or spec.name, row['index'], row['item'])
                owners[key] = key
            previous = data.get('resumed_from')
            if previous and Path(previous).is_relative_to(source_meta):
                data['resumed_from'] = str(target / '.worknode' / Path(previous).relative_to(source_meta))
            copied.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
            stat = original.stat()
            loop_files[copied] = (stat.st_atime_ns, stat.st_mtime_ns)

    # Include task-owned analysis windows. Their scope is the heading, not its old line number.
    index_path = source_meta / 'source-analysis/index.json'
    index = json.loads(index_path.read_text(encoding='utf-8')) if index_path.is_file() else {}
    output_index = {}
    for owner, identity in index.items():
        parts = json.loads(owner)
        if parts[0] == 'task' and len(parts) == 3 and parts[2] in step_map:
            owners[owner] = owner_key('task', parts[1], step_map[parts[2]])
        elif parts[0] == 'loop' and len(parts) == 3:
            owners[owner] = owner   # keyed by item name (no position): valid as it is in the copy
    for old_owner, new_owner in owners.items():
        identity = index.get(old_owner, sha256(old_owner.encode()).hexdigest())
        if not re.fullmatch(r'[0-9a-f]{64}', identity):
            raise ValueError('任务 AI 分析记录索引无效')
        original = source_meta / 'source-analysis' / (identity + '.md')
        if original.is_file():
            copied = copied_meta / 'source-analysis' / (sha256(new_owner.encode()).hexdigest() + '.md')
            copied.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, copied)
            output_index[new_owner] = copied.stem
            for sid in re.findall(r'会话已建立[:：]\s*([A-Za-z0-9_-]{1,128})', original.read_text(encoding='utf-8')):
                sessions.setdefault(sid, (source, target))
    if output_index:
        (copied_meta / 'source-analysis/index.json').write_text(json.dumps(output_index, ensure_ascii=False), encoding='utf-8')

    async def copy_sessions():
        from core.ai_module.session_copy import copy_session
        result = {}
        for sid, (cwd, child_cwd) in sessions.items():
            if on_log:
                on_log(f'复制任务 AI 会话：{sid}\n')
            result[sid] = await copy_session(source, destination, sid, source_cwd=cwd, target_cwd=child_cwd)
        return result
    copied_ids = asyncio.run(copy_sessions())
    if main_id:
        from core.ai_module.main_sessions import remember_main_session
        (copied_meta / 'session_id.txt').write_text(copied_ids[main_id], encoding='utf-8')
        remember_main_session(str(destination), copied_ids[main_id])
    for folder in flow_folders:
        for pointer in folder.rglob('session.txt'):
            sid = pointer.read_text(encoding='utf-8').strip()
            if sid:
                pointer.write_text(copied_ids[sid], encoding='utf-8')
    for copied, times in loop_files.items():
        data = json.loads(copied.read_text(encoding='utf-8'))
        for row in data['rows']:
            if row.get('session_id'):
                row['session_id'] = copied_ids[row['session_id']]
        copied.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
        os.utime(copied, ns=times)  # history_paths uses mtime to select the resume checkpoint.
    # Definitions already embedded in the copied body must not be duplicated in
    # settings: chart lookup deliberately rejects ambiguous names.
    external = {}
    for (kind, name), raw in definitions.items():
        try:
            named_template(child_document, kind, name)
        except ValueError:
            external[kind, name] = raw
    return external
