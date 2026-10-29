"""Read-only, bounded visual tracks and evidence-based diagnostic candidates."""
import math
import time

from .models import OperationCancelled, ProfilingError

MAX_TRACKS = 12
MAX_POINTS = 200
MAX_EVENTS = 200
KNOWN_TABLES = ('process_samples', 'process_sample_metadata', 'diagnostic_issues',
                'diagnostic_frames', 'sched', 'sched_slice', 'slice', 'callstack',
                'thread', 'process', 'thread_state', 'actual_frame_timeline_slice',
                'counter', 'counter_track', 'process_counter_track', 'measure',
                'process_measure_filter', 'cpu_measure_filter', 'sys_mem_measure_filter',
                'perf_sample', 'stack_profile_callsite', 'stack_profile_frame',
                'stack_profile_symbol', 'heap_profile_allocation')
KNOWN_TABLES += ('native_hook', 'native_hook_statistic', 'native_hook_frame', 'data_dict',
                 'process_measure', 'sys_mem_measure', 'frame_slice')


def _ident(name):
    return '"' + str(name).replace('"', '""') + '"'


class _Reader:
    def __init__(self, path, summary, cancel):
        self.path, self.cancel = path, cancel
        self.deadline = time.monotonic() + 12
        self.notes = []
        self.schema = {row['name']: set(row['columns']) for row in summary.get('tables', [])
                       if isinstance(row, dict) and row.get('name') in KNOWN_TABLES}
        # The general summary intentionally caps schema rows. Probe our finite allowlist
        # directly so a trace with hundreds of unrelated tables still gets its real tracks.
        literals = ','.join("'" + name + "'" for name in KNOWN_TABLES)
        names = self.query("SELECT name FROM sqlite_master WHERE type IN ('table','view') AND name IN (" + literals + ')', len(KNOWN_TABLES))
        actual = {row[0] for row in names['rows']}
        self.schema = {name: columns for name, columns in self.schema.items() if name in actual}
        for name in actual - self.schema.keys():
            self.schema[name] = set(self.optional('SELECT * FROM ' + _ident(name) + ' LIMIT 0')['columns'])

    def has(self, table, *columns):
        return set(columns) <= self.schema.get(table, set()) and table in self.schema

    def query(self, sql, limit=MAX_POINTS):
        if self.cancel and self.cancel.is_set():
            raise OperationCancelled('已取消可视化分析')
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise ProfilingError('可视化分析达到 12 秒预算；请使用只读 SQL 缩小范围')
        from .analysis import query_database
        return query_database(self.path, sql, row_limit=limit, timeout=min(1.5, remaining), cancel=self.cancel)

    def optional(self, sql, limit=MAX_POINTS):
        try:
            return self.query(sql, limit)
        except OperationCancelled:
            raise
        except ProfilingError as exc:
            self.notes.append(str(exc))
            return {'columns': [], 'rows': [], 'truncated': False}


def _points(reader, table, value, where='1'):
    # Group by row ordinal, retaining both endpoints, so tracks represent the full record.
    # All identifiers/WHERE fragments are internal or typed integer ids from query results.
    return reader.optional(f'''WITH points AS (
        SELECT ts,{value} AS value,ROW_NUMBER() OVER (ORDER BY ts) AS rn,
               COUNT(*) OVER () AS total FROM {_ident(table)}
        WHERE {where} AND ts IS NOT NULL AND {value} IS NOT NULL),
        chosen AS (SELECT ts,value FROM points WHERE rn=1 OR rn=total OR
                   ((rn-1)*198/CASE WHEN total>1 THEN total-1 ELSE 1 END) !=
                   ((rn-2)*198/CASE WHEN total>1 THEN total-1 ELSE 1 END))
        SELECT ts,value FROM chosen ORDER BY ts LIMIT 200''')


def _sample_points(reader, field):
    return reader.optional(f'''WITH points AS (
        SELECT ts_ns,{_ident(field)} AS value,ROW_NUMBER() OVER (ORDER BY ts_ns) AS rn,
               COUNT(*) OVER () AS total FROM process_samples WHERE {_ident(field)} IS NOT NULL)
        SELECT ts_ns,value FROM points WHERE rn=1 OR rn=total OR
          ((rn-1)*198/CASE WHEN total>1 THEN total-1 ELSE 1 END) !=
          ((rn-2)*198/CASE WHEN total>1 THEN total-1 ELSE 1 END)
        ORDER BY ts_ns LIMIT 200''')


def _valid_points(rows):
    return [[int(ts), value] for ts, value in rows
            if isinstance(ts, (int, float)) and math.isfinite(ts)
            and isinstance(value, (int, float)) and math.isfinite(value)]


def _memory_candidate(name, points, source):
    if len(points) < 4 or points[-1][0] - points[0][0] < 3_000_000_000:
        return None
    delta = points[-1][1] - points[0][1]
    increases = sum(b[1] >= a[1] for a, b in zip(points, points[1:]))
    if delta <= max(1024 * 1024, abs(points[0][1]) * .1) or increases / (len(points) - 1) < .8:
        return None
    return {'id': f'growth:{name}', 'kind': 'memory_growth', 'severity': 'warning',
            'title': f'{name} 在采样区间持续增长（泄漏候选）',
            'evidence': {'source': source, 'first_ts_ns': points[0][0], 'last_ts_ns': points[-1][0],
                         'first_bytes': points[0][1], 'last_bytes': points[-1][1],
                         'growth_bytes': delta, 'displayed_points': len(points)},
            'limitation': '内存增长也可能来自缓存、工作量或 GC 时机；需要堆快照引用链或检测器报告确认泄漏。'}


def _samples(reader, timeline, findings, result):
    if not reader.has('process_samples', 'ts_ns'):
        return
    fields = [('rss_bytes', 'bytes'), ('pss_bytes', 'bytes'), ('private_dirty_bytes', 'bytes'),
              ('native_heap_bytes', 'bytes'), ('java_heap_bytes', 'bytes'), ('ark_heap_pss_bytes', 'bytes'), ('cpu_percent', '%'),
              ('read_bytes_per_second', 'bytes/s'), ('write_bytes_per_second', 'bytes/s'),
              ('threads', 'count'), ('fd_count', 'count')]
    for field, unit in fields:
        if reader.has('process_samples', field):
            points = _valid_points(_sample_points(reader, field)['rows'])
            if points:
                timeline['tracks'].append({'name': field, 'unit': unit, 'points': points,
                                           'source': f'process_samples.{field}'})
                if unit == 'bytes':
                    candidate = _memory_candidate(field, points, f'process_samples.{field}')
                    if candidate:
                        findings.append(candidate)
    result['sample_statistics'] = reader.optional('''SELECT COUNT(*) AS samples,MIN(ts_ns) AS start_ns,
        MAX(ts_ns) AS end_ns FROM process_samples''')


def _counters(reader, timeline, findings):
    sources = (('counter', 'track_id', ('process_counter_track', 'counter_track')),
               ('process_measure', 'filter_id', ('process_measure_filter',)),
               ('measure', 'filter_id', ('cpu_measure_filter', 'process_measure_filter')),
               ('sys_mem_measure', 'filter_id', ('sys_mem_measure_filter',)))
    for table, key, filters in sources:
        if not reader.has(table, 'ts', 'value', key) or len(timeline['tracks']) >= MAX_TRACKS:
            continue
        named = {}
        for filter_table in filters:
            if reader.has(filter_table, 'id', 'name'):
                unit = 'unit' if reader.has(filter_table, 'unit') else "''"
                metadata = reader.optional(f'''SELECT id,name,{unit} AS unit FROM {_ident(filter_table)}
                    ORDER BY CASE WHEN lower(name) LIKE '%mem%' OR lower(name) LIKE '%rss%'
                    OR lower(name) LIKE '%heap%' THEN 0 ELSE 1 END,id LIMIT 12''', 12)
                for track_id, name, unit in metadata['rows']:
                    if isinstance(track_id, int):
                        named.setdefault(track_id, (str(name), str(unit or '')))
        preferred = ','.join(str(x) for x in named) or '-1'
        ids = reader.optional(f'''SELECT DISTINCT {key} FROM {_ident(table)}
            ORDER BY CASE WHEN {key} IN ({preferred}) THEN 0 ELSE 1 END,{key} LIMIT 12''', 12)['rows']
        for (track_id,) in ids:
            if not isinstance(track_id, int) or len(timeline['tracks']) >= MAX_TRACKS:
                continue
            name, unit = named.get(track_id, (f'{table} {track_id}', ''))
            points = _valid_points(_points(reader, table, 'value', f'{key}={track_id}')['rows'])
            if points:
                timeline['tracks'].append({'name': name, 'unit': unit or 'raw', 'points': points,
                                           'source': f'{table}.{key}={track_id}'})
                # Names alone do not establish byte units; never fabricate a memory leak heuristic.
                if unit.lower() in ('bytes', 'byte', 'b'):
                    candidate = _memory_candidate(name, points, f'{table}.{key}={track_id}')
                    if candidate:
                        findings.append(candidate)


def _events(reader, timeline, result):
    for table in ('sched', 'sched_slice'):
        if not reader.has(table, 'ts', 'dur', 'cpu'):
            continue
        tid = 'utid' if reader.has(table, 'utid') else 'itid' if reader.has(table, 'itid') else 'NULL'
        data = reader.optional(f'SELECT ts,dur,cpu,{tid} AS thread_id FROM {_ident(table)} WHERE dur>0 ORDER BY dur DESC LIMIT 100', 100)
        for ts, dur, cpu, thread in data['rows']:
            if isinstance(ts, (int, float)) and isinstance(dur, (int, float)):
                timeline['events'].append({'start_ns': ts, 'duration_ns': dur, 'name': f'thread {thread}',
                                           'track': f'CPU {cpu}', 'thread_id': thread, 'source': table})
        timeline['event_selection'] = '最长的至多 100 个调度片段和 100 个用户片段；不是完整时间线。'
        break
    for table in ('slice', 'callstack'):
        if reader.has(table, 'ts', 'dur', 'name'):
            track = 'track_id' if reader.has(table, 'track_id') else 'callid' if reader.has(table, 'callid') else "'slices'"
            data = reader.optional(f'SELECT ts,dur,name,{track} AS track FROM {_ident(table)} WHERE dur>0 ORDER BY dur DESC LIMIT 100', 100)
            for ts, dur, name, track_id in data['rows']:
                if len(timeline['events']) < MAX_EVENTS and isinstance(ts, (int, float)) and isinstance(dur, (int, float)):
                    timeline['events'].append({'start_ns': ts, 'duration_ns': dur, 'name': str(name),
                                               'track': f'{table} {track_id}', 'source': table})
            timeline['event_selection'] = '显示最长的片段，每种来源最多 100 条；片段总时长可能包含嵌套，不能视为独占 CPU 时间。'
            break
    timeline['events'].sort(key=lambda event: event['start_ns'])
    if reader.has('thread_state', 'state', 'dur'):
        result['thread_states'] = reader.optional('''SELECT state,COUNT(*) AS occurrences,
            SUM(dur) AS duration_ns FROM thread_state WHERE dur>0 GROUP BY state ORDER BY duration_ns DESC''')
        if reader.has('thread_state', 'blocked_function'):
            result['blocked_functions'] = reader.optional('''SELECT blocked_function,COUNT(*) AS occurrences,
                SUM(dur) AS duration_ns FROM thread_state WHERE dur>0 AND blocked_function IS NOT NULL
                AND blocked_function!='' GROUP BY blocked_function ORDER BY duration_ns DESC LIMIT 30''', 30)
    elif reader.has('sched_slice', 'end_state', 'dur'):
        result['thread_state_limitations'] = ['仅有 sched_slice.end_state（运行结束状态），不能把调度片段时长当作等待时长。']


def _frames(reader, result, findings, timeline):
    table = 'actual_frame_timeline_slice'
    if not reader.has(table, 'dur'):
        _harmony_frames(reader, result, findings, timeline)
        return
    result['frame_analysis'] = {'duration_statistics': reader.optional('''SELECT COUNT(*) AS frames,
        AVG(dur) AS average_duration_ns,MAX(dur) AS max_duration_ns FROM actual_frame_timeline_slice WHERE dur>=0'''),
        'limitations': ['帧耗时按记录原值统计；显示帧和 Surface 帧可能同时存在，未按设备刷新率推断卡顿。']}
    if reader.has(table, 'jank_type'):
        data = reader.optional('''SELECT jank_type,COUNT(*) AS frames,SUM(dur) AS total_duration_ns
            FROM actual_frame_timeline_slice WHERE dur>=0 GROUP BY jank_type ORDER BY frames DESC''')
        result['frame_analysis']['jank_types'] = data
        flagged = [row for row in data['rows'] if row[0] and str(row[0]).lower() not in ('none', 'unknown', 'unspecified')]
        if flagged:
            findings.append({'id': 'frame_jank', 'kind': 'frame_jank', 'severity': 'warning',
                             'title': 'FrameTimeline 记录了卡顿标签',
                             'evidence': {'source': table + '.jank_type', 'columns': data['columns'], 'rows': flagged},
                             'limitation': '标签由采集系统提供，需要结合应用与合成器片段定位原因。'})
    if reader.has(table, 'ts') and len(timeline['tracks']) < MAX_TRACKS:
        points = _valid_points(_points(reader, table, 'dur', 'dur>=0')['rows'])
        if points:
            timeline['tracks'].append({'name': 'actual_frame_duration_ns', 'unit': 'ns', 'points': points,
                                       'source': 'actual_frame_timeline_slice.dur'})


def _harmony_frames(reader, result, findings, timeline):
    if not reader.has('frame_slice', 'dur'):
        return
    # Official TraceStreamer render_service_stdtype: ACTURAL_SLICE=0, EXPECT_SLICE=1;
    # SetEndTimeAndFlag compares the real end timestamp to the recorded expected end.
    # flag 2 is an erased row, flag 3 an abnormal start/end sequence.
    condition = 'dur>=0'
    if reader.has('frame_slice', 'type'):
        condition += ' AND type=0'
    if reader.has('frame_slice', 'flag'):
        condition += ' AND (flag IS NULL OR flag!=2)'
    analysis = {'source': 'frame_slice', 'duration_statistics': reader.optional(f'''SELECT
        COUNT(*) AS frames,AVG(dur) AS average_duration_ns,MAX(dur) AS max_duration_ns
        FROM frame_slice WHERE {condition}'''),
        'limitations': ['按 frame_slice 实际帧记录统计；flag=1 表示实际结束晚于记录的预期截止，不使用固定 16 ms 阈值。',
                        '同一次显示可能含应用帧与 RenderService 帧，需要按进程和 vsync 对照；异常/未知标记不视为卡顿。']}
    if reader.has('frame_slice', 'ipid'):
        analysis['per_process'] = reader.optional(f'''SELECT ipid,COUNT(*) AS frames,AVG(dur) AS average_duration_ns,
            MAX(dur) AS max_duration_ns FROM frame_slice WHERE {condition} GROUP BY ipid ORDER BY frames DESC''')
    if reader.has('frame_slice', 'flag'):
        data = reader.optional(f'''SELECT flag,CASE flag WHEN 0 THEN '按期结束' WHEN 1 THEN '超过预期截止'
            WHEN 3 THEN '开始结束异常' ELSE '未知' END AS flag_label,COUNT(*) AS frames,SUM(dur) AS total_duration_ns
            FROM frame_slice WHERE {condition} GROUP BY flag ORDER BY frames DESC''')
        analysis['jank_types'] = data
        flagged = [row for row in data['rows'] if row[0] == 1]
        if flagged:
            findings.append({'id': 'harmony_frame_jank', 'kind': 'frame_jank', 'severity': 'warning',
                             'title': 'Harmony 帧记录超过预期截止',
                             'evidence': {'source': 'frame_slice.flag=1', 'columns': data['columns'], 'rows': flagged},
                             'limitation': '按 TraceStreamer 实际/预期时间比较结果展示，需要结合应用、合成器和调度记录定位原因。'})
    result['frame_analysis'] = analysis
    if reader.has('frame_slice', 'ts') and len(timeline['tracks']) < MAX_TRACKS:
        points = _valid_points(_points(reader, 'frame_slice', 'dur', condition)['rows'])
        if points:
            timeline['tracks'].append({'name': 'actual_frame_duration_ns', 'unit': 'ns', 'points': points,
                                       'source': 'frame_slice.dur'})


def _profile_samples(reader, result, timeline):
    joins, name = '', "'callsite ' || p.callsite_id"
    if reader.has('stack_profile_callsite', 'id', 'frame_id') and reader.has('stack_profile_frame', 'id', 'name'):
        joins = ' LEFT JOIN stack_profile_callsite c ON c.id=p.callsite_id LEFT JOIN stack_profile_frame f ON f.id=c.frame_id'
        name = "COALESCE(NULLIF(f.name,''),'callsite ' || p.callsite_id)"
    if reader.has('perf_sample', 'callsite_id'):
        result['cpu_sample_hotspots'] = reader.optional(f'''SELECT p.callsite_id,{name} AS function_name,
            COUNT(*) AS samples FROM perf_sample p {joins} WHERE p.callsite_id IS NOT NULL
            GROUP BY p.callsite_id ORDER BY samples DESC LIMIT 100''', 100)
        result['cpu_sample_limitations'] = ['Native CPU 热点为栈顶采样次数，未换算为精确耗时；缺少符号时保留 callsite id。']
    if not reader.has('heap_profile_allocation', 'callsite_id', 'count', 'size'):
        return
    result['heap_allocation_sites'] = reader.optional(f'''SELECT p.callsite_id,{name} AS function_name,
        SUM(p.size) AS net_sampled_bytes,SUM(p.count) AS net_allocations,
        SUM(CASE WHEN p.size>0 THEN p.size ELSE 0 END) AS allocated_sampled_bytes,
        SUM(CASE WHEN p.size<0 THEN -p.size ELSE 0 END) AS freed_sampled_bytes
        FROM heap_profile_allocation p {joins} GROUP BY p.callsite_id
        ORDER BY net_sampled_bytes DESC LIMIT 100''', 100)
    result['heap_statistics'] = reader.optional('''SELECT COUNT(*) AS allocation_records,
        SUM(size) AS net_sampled_bytes,SUM(count) AS net_allocations,
        SUM(CASE WHEN size>0 THEN size ELSE 0 END) AS allocated_sampled_bytes,
        SUM(CASE WHEN size<0 THEN -size ELSE 0 END) AS freed_sampled_bytes FROM heap_profile_allocation''')
    result['heap_limitations'] = ['heapprofd 是原生堆采样；字节数和计数按导出的记录汇总，不是精确的完整堆，也不能据此确诊泄漏。',
                                  '站点按栈顶函数分组，未符号化时显示 callsite id；分配/释放可能跨越采集边界。']
    if reader.has('heap_profile_allocation', 'ts') and len(timeline['tracks']) < MAX_TRACKS:
        series = reader.optional('''WITH totals AS (
            SELECT ts,SUM(size) AS delta FROM heap_profile_allocation WHERE ts IS NOT NULL GROUP BY ts),
            points AS (SELECT ts,SUM(delta) OVER (ORDER BY ts) AS bytes,
                ROW_NUMBER() OVER (ORDER BY ts) AS rn,COUNT(*) OVER () AS total FROM totals)
            SELECT ts,bytes FROM points WHERE rn=1 OR rn=total OR
                ((rn-1)*198/CASE WHEN total>1 THEN total-1 ELSE 1 END) !=
                ((rn-2)*198/CASE WHEN total>1 THEN total-1 ELSE 1 END) ORDER BY ts LIMIT 200''')
        if series['rows']:
            timeline['tracks'].append({'name': 'native_heap_net_sampled_bytes', 'unit': 'sampled bytes',
                                       'points': _valid_points(series['rows']), 'source': 'heap_profile_allocation.size'})


def _native_hook(reader, result, timeline):
    """TraceStreamer NativeHook records, whose statistic counters are cumulative.

    This distinction follows OpenHarmony StackPreprocess::FlushRecordStatistics:
    only statisticsPeriodData_ is cleared, not recordStatisticsMap_'s counters.
    Summing repeated statistic snapshots would overcount allocation and retention.
    """
    has_events = reader.has('native_hook', 'callchain_id', 'event_type', 'heap_size', 'start_ts', 'end_ts')
    has_stats = reader.has('native_hook_statistic', 'callchain_id', 'apply_size', 'release_size', 'ts')
    if not has_events and not has_stats:
        return
    name = "'callchain ' || p.callchain_id"
    if reader.has('native_hook_frame', 'callchain_id', 'depth', 'symbol_id') and reader.has('data_dict', 'id', 'data'):
        name = "COALESCE((SELECT d.data FROM native_hook_frame f JOIN data_dict d ON d.id=f.symbol_id WHERE f.callchain_id=p.callchain_id ORDER BY f.depth LIMIT 1),'callchain ' || p.callchain_id)"
        file = 'file_id' if reader.has('native_hook_frame', 'file_id') else 'NULL'
        result['heap_frames'] = reader.optional(f'''SELECT f.callchain_id,f.depth,d.data AS function_name,
            {file} AS file_id FROM native_hook_frame f LEFT JOIN data_dict d ON d.id=f.symbol_id
            ORDER BY f.callchain_id,f.depth LIMIT 200''')
    source, series_sql = '', ''
    # An exported database can contain an empty native_hook alongside statistics.
    count = reader.optional('SELECT COUNT(*) AS records FROM native_hook') if has_events else {'rows': []}
    if count['rows'] and count['rows'][0][0]:
        source = 'native_hook'
        result['heap_allocation_sites'] = reader.optional(f'''SELECT p.callchain_id AS callsite_id,{name} AS function_name,
            SUM(CASE WHEN p.end_ts IS NULL OR p.end_ts=0 THEN p.heap_size ELSE 0 END) AS unfreed_sampled_bytes,
            COUNT(*) AS recorded_allocations,SUM(p.heap_size) AS allocated_sampled_bytes
            FROM native_hook p WHERE p.event_type='AllocEvent' AND p.heap_size>0
            GROUP BY p.callchain_id ORDER BY unfreed_sampled_bytes DESC LIMIT 100''', 100)
        result['heap_statistics'] = reader.optional('''SELECT COUNT(*) AS recorded_allocations,
            SUM(heap_size) AS allocated_sampled_bytes,
            SUM(CASE WHEN end_ts IS NULL OR end_ts=0 THEN heap_size ELSE 0 END) AS unfreed_sampled_bytes,
            SUM(CASE WHEN end_ts IS NULL OR end_ts=0 THEN 1 ELSE 0 END) AS unfreed_allocations
            FROM native_hook WHERE event_type='AllocEvent' AND heap_size>0''')
        series_sql = '''WITH deltas AS (
            SELECT start_ts AS ts,CASE WHEN event_type='AllocEvent' THEN heap_size ELSE -heap_size END AS delta
            FROM native_hook WHERE event_type IN ('AllocEvent','FreeEvent') AND heap_size>0),
            totals AS (SELECT ts,SUM(delta) AS delta FROM deltas GROUP BY ts),
            points AS (SELECT ts,SUM(delta) OVER (ORDER BY ts) AS bytes,
                ROW_NUMBER() OVER (ORDER BY ts) AS rn,COUNT(*) OVER () AS total FROM totals)'''
    elif has_stats:
        source = 'native_hook_statistic'
        parts = ','.join(_ident(x) for x in ('ipid', 'callchain_id', 'type', 'sub_type_id')
                         if reader.has(source, x))
        kind_filter = 'WHERE type=0' if reader.has(source, 'type') else ''
        count_columns = ',apply_count,release_count' if reader.has(source, 'apply_count', 'release_count') else ''
        count_select = ',SUM(apply_count-release_count) AS net_allocations' if count_columns else ''
        cte = f'''WITH latest AS (SELECT *,ROW_NUMBER() OVER (PARTITION BY {parts} ORDER BY ts DESC) AS latest_row
            FROM native_hook_statistic {kind_filter})'''
        result['heap_allocation_sites'] = reader.optional(cte + f''' SELECT p.callchain_id AS callsite_id,{name} AS function_name,
            SUM(p.apply_size-p.release_size) AS net_sampled_bytes,
            SUM(p.apply_size) AS allocated_sampled_bytes,SUM(p.release_size) AS freed_sampled_bytes
            FROM latest p WHERE latest_row=1 GROUP BY p.callchain_id ORDER BY net_sampled_bytes DESC LIMIT 100''', 100)
        result['heap_statistics'] = reader.optional(cte + f''' SELECT COUNT(*) AS allocation_sites,
            SUM(apply_size-release_size) AS net_sampled_bytes,SUM(apply_size) AS allocated_sampled_bytes,
            SUM(release_size) AS freed_sampled_bytes{count_select} FROM latest WHERE latest_row=1''')
        series_sql = f'''WITH snapshots AS (SELECT ts,apply_size-release_size AS bytes,
            LAG(apply_size-release_size,1,0) OVER (PARTITION BY {parts} ORDER BY ts) AS prior
            FROM native_hook_statistic {kind_filter}),
            totals AS (SELECT ts,SUM(bytes-prior) AS delta FROM snapshots GROUP BY ts),
            points AS (SELECT ts,SUM(delta) OVER (ORDER BY ts) AS bytes,
                ROW_NUMBER() OVER (ORDER BY ts) AS rn,COUNT(*) OVER () AS total FROM totals)'''
    if not source:
        return
    result['heap_limitations'] = ['NativeHook 显示采样得到的 malloc-family 分配，不包含完整 Dart/ArkTS 托管堆；采样、丢包和采集边界影响结果。',
                                  '采集结束仍未观察到释放的内存可能是正常存活对象或缓存，不等同于泄漏；需要业务生命周期对照与引用链验证。',
                                  '非阻塞客户端不会等待写入缓冲区，繁忙时可能丢记录；不把剩余字节当精确堆大小。']
    result['heap_source'] = source
    if series_sql and len(timeline['tracks']) < MAX_TRACKS:
        series = reader.optional(series_sql + ''' SELECT ts,bytes FROM points WHERE rn=1 OR rn=total OR
            ((rn-1)*198/CASE WHEN total>1 THEN total-1 ELSE 1 END) !=
            ((rn-2)*198/CASE WHEN total>1 THEN total-1 ELSE 1 END) ORDER BY ts LIMIT 200''')
        points = _valid_points(series['rows'])
        if points:
            timeline['tracks'].append({'name': 'native_hook_net_sampled_bytes', 'unit': 'sampled bytes',
                                       'points': points, 'source': source})


def enrich_summary(db, summary, cancel=None):
    """Return mergeable fields only; actual SQL columns determine each feature."""
    reader = _Reader(db, summary, cancel)
    timeline = {'tracks': [], 'events': [], 'point_limit_per_track': MAX_POINTS,
                'track_limit': MAX_TRACKS, 'event_limit': MAX_EVENTS,
                'sampling': '计数器按时间顺序均匀抽取最多 200 个原始点，保留首尾；未对缺失数据补零。'}
    findings, limitations, result = [], [], {}
    if reader.has('diagnostic_issues', 'id', 'kind', 'title', 'severity', 'message'):
        data = reader.optional('SELECT id,kind,title,severity,message FROM diagnostic_issues ORDER BY id')
        result['diagnostic_issues'] = data
        result['diagnostic_findings'] = data
        for issue_id, kind, title, severity, message in data['rows']:
            findings.append({'id': issue_id, 'kind': kind, 'title': title, 'severity': severity,
                             'evidence': {'source': 'diagnostic_issues', 'message': message},
                             'limitation': '这是外部检测器报告中的结论，WorkNode 未重新执行检测器。'})
        if reader.has('diagnostic_frames', 'issue_id', 'thread_id', 'frame_index', 'function', 'file', 'line'):
            result['diagnostic_frames'] = reader.optional('SELECT * FROM diagnostic_frames ORDER BY issue_id,frame_index')
        if data.get('truncated'):
            limitations.append('诊断展示达到 200 行上限；原始报告和 SQLite 保留全部导入问题。')
    _samples(reader, timeline, findings, result)
    _profile_samples(reader, result, timeline)
    _native_hook(reader, result, timeline)
    _frames(reader, result, findings, timeline)
    _counters(reader, timeline, findings)
    _events(reader, timeline, result)
    if not any(item['kind'] == 'data_race' for item in findings):
        limitations.append('当前记录未提供可解析的 ThreadSanitizer 数据竞争诊断；调度 Trace 无法证明有或没有数据竞争。')
    if not any(item['kind'] in ('memory_leak', 'memory_error') for item in findings):
        limitations.append('当前记录未提供泄漏检测器或内存错误报告；内存曲线只用于寻找候选，不能确诊泄漏。')
    if not timeline['tracks'] and not timeline['events']:
        limitations.append('记录中未发现可支持的时间线或数值采样表；保留原始记录，可通过只读 SQL 查看实际结构。')
    limitations.extend(reader.notes)
    result.update(timeline=timeline, diagnostics={'findings': findings, 'limitations': limitations})
    return result
