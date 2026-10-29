"""Synchronous worker operations; widgets decide which background executor to use."""
import json
from pathlib import Path
import threading

from .analysis import Analyzer, query_database
from .capture import CaptureControl, RemoteCapture
from .process_capture import ProcessCapture
from .models import OperationCancelled, ProfilingError
from .store import ArtifactStore, file_digest


class ProfilerService:
    def __init__(self, workspace, device_service=None):
        if device_service is None:
            from core.devices.service import get_device_service
            device_service = get_device_service()
        self.devices = device_service
        self.store = ArtifactStore(workspace)
        self.analyzer = Analyzer(self.tool)

    def tool(self, name):
        path = self.store.workspace / '.worknode' / 'profiler-tools.json'
        if path.is_file():
            if path.stat().st_size > 16 * 1024:
                raise ProfilingError('项目 Profiler 工具配置超过上限')
            values = json.loads(path.read_text(encoding='utf8'))
            if isinstance(values, dict) and values.get(name):
                candidate = Path(values[name]).expanduser()
                if not candidate.is_absolute():
                    candidate = self.store.workspace / candidate
                if not candidate.is_file():
                    raise ProfilingError('项目分析器路径不存在：' + str(candidate))
                return str(candidate.resolve())
        return self.devices.tool(name)

    def list_records(self):
        return self.store.list()

    def _analyze(self, record, cancel=None, emit=None):
        session_id = record['id']
        raw = self.store.file(session_id, record.get('raw_file', ''))
        if not raw.is_file():
            raise ProfilingError('该记录没有可分析的原始文件')
        try:
            if emit:
                emit(dict(phase='analyzing', message='正在解析实际记录', session_id=session_id))
            self.store.update(session_id, status='analyzing')
            summary = self.analyzer.analyze(raw, self.store.directory(session_id), cancel)
            return self.store.update(session_id, status='ready', summary=summary, error='')
        except OperationCancelled as exc:
            return self.store.update(session_id, status='cancelled', error=str(exc))
        except Exception as exc:
            # Captured data is still useful and can be reanalyzed after tool configuration changes.
            return self.store.update(session_id, status='needs_analysis', error=str(exc))

    def import_trace(self, source, cancel=None, emit=None):
        source = Path(source)
        record = self.store.create(origin='import', source_name=source.name)
        try:
            self.store.ingest(record['id'], source, cancel)
            return self._analyze(self.store.read(record['id']), cancel, emit)
        except OperationCancelled as exc:
            return self.store.update(record['id'], status='cancelled', error=str(exc))
        except Exception as exc:
            return self.store.update(record['id'], status='failed', error=str(exc))

    def capture(self, device, options, control=None, emit=None):
        options.validate(device.platform)
        record = self.store.create(origin='device', platform=device.platform, device=device.key,
                                   application=options.application, requested_pid=options.pid,
                                   mode=options.mode, duration=options.duration)
        control = control or CaptureControl()
        try:
            collector = ProcessCapture if options.mode in ('memory', 'cpu_usage', 'io', 'heap_snapshot', 'race_log') else RemoteCapture
            collector(self.devices, self.store, record['id'], control, emit).run(device, options)
            return self._analyze(self.store.read(record['id']), control.cancel, emit)
        except OperationCancelled as exc:
            return self.store.update(record['id'], status='cancelled', error=str(exc))
        except Exception as exc:
            return self.store.update(record['id'], status='failed', error=str(exc))

    def analyze_record(self, session_id, cancel=None, emit=None):
        record = self.store.read(session_id)
        raw = self.store.file(session_id, record.get('raw_file', ''))
        digest, size = file_digest(raw, cancel)
        if record.get('sha256') != digest or record.get('size') != size:
            raise ProfilingError('原始记录已被外部修改，不能以旧身份重新分析，请重新导入')
        return self._analyze(record, cancel, emit)

    def query(self, session_id, sql, cancel=None):
        record = self.store.read(session_id)
        summary = record.get('summary') or {}
        database = self.store.file(session_id, summary.get('database', ''))
        if not database.is_file():
            raise ProfilingError('记录尚未生成分析数据库，请先分析')
        return query_database(database, sql, cancel=cancel)

    def _heap_database(self, session_id, cancel=None):
        record = self.store.read(session_id)
        raw = self.store.file(session_id, record.get('raw_file', ''))
        digest, size = file_digest(raw, cancel)
        if digest != record.get('sha256') or size != record.get('size'):
            raise ProfilingError('原始堆记录已变化，请重新导入')
        summary = record.get('summary') or {}
        if 'heap_objects' not in {t['name'] for t in summary.get('tables', [])}:
            raise ProfilingError('请选择已分析的 Java / ArkTS / V8 堆快照')
        return record, self.store.file(session_id, summary.get('database', ''))

    def heap_path(self, session_id, object_id, cancel=None):
        from .heap_snapshot import heap_path
        record, database = self._heap_database(session_id, cancel)
        path = heap_path(database, object_id, cancel)
        summary = dict(record.get('summary') or {})
        summary['heap_reference_path'] = dict(path, selected_object_id=str(object_id))
        self.store.update(session_id, summary=summary)
        return path

    def compare_records(self, before_id, after_id, cancel=None, emit=None):
        from .heap_snapshot import compare_heaps
        from .store import atomic_json
        if before_id == after_id:
            raise ProfilingError('基线与当前快照不能相同')
        before, before_db = self._heap_database(before_id, cancel)
        after, after_db = self._heap_database(after_id, cancel)
        if before['summary'].get('heap_statistics', {}).get('format') != after['summary'].get('heap_statistics', {}).get('format'):
            raise ProfilingError('不能比较不同运行时格式的堆快照')
        before_producer = before['summary'].get('heap_statistics', {}).get('producer')
        after_producer = after['summary'].get('heap_statistics', {}).get('producer')
        if before_producer and after_producer and before_producer != after_producer:
            raise ProfilingError('不能比较不同运行时格式的堆快照')
        if before.get('application') and after.get('application') and before['application'] != after['application']:
            raise ProfilingError('请选择同一应用的基线堆快照')
        comparison = compare_heaps(before_db, after_db, cancel)
        comparison['baseline'] = dict(id=before_id, sha256=before['sha256'], source=before.get('source_name'))
        comparison['current'] = dict(id=after_id, sha256=after['sha256'], source=after.get('source_name'))
        summary = dict(after.get('summary') or {})
        summary.update(comparison)
        atomic_json(self.store.directory(after_id) / 'summary.json', summary)
        return self.store.update(after_id, summary=summary, comparison=comparison)
