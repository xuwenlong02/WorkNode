"""Local report delivery, isolation, recovery and main-run prompt wiring."""
import json
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import patch
from core.ai_module import session_reports as reports, pending_questions as cards
from ui.main_window import MainWindow


class Tests(unittest.TestCase):
    def test_receipts_retry_and_new_session_replay(self):
        with tempfile.TemporaryDirectory() as root:
            reports.publish(root, 'one', parent='main1', source='child', content='用户要求保留数据', status='完成')
            reports.publish(root, 'one', content='重复')
            text, batch = reports.collect(root, 'main1', main=True)
            self.assertIn('用户要求保留数据', text)
            self.assertEqual(batch, ['one'])
            self.assertEqual(reports.collect(root, 'main1', main=True)[1], batch)
            reports.acknowledge(root, 'main1', batch)
            self.assertEqual(reports.collect(root, 'main1', main=True), ('', []))
            self.assertEqual(reports.collect(root, 'main2', main=True)[1], batch)

    def test_parent_and_project_isolation(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as other:
            reports.bind(root, 'child', parent='flow')
            reports.publish(root, 'a', parent='flow', source='child', content='修复结果')
            self.assertEqual(reports.collect(root, 'flow')[1], ['a'])
            self.assertEqual(reports.collect(root, 'unrelated'), ('', []))
            self.assertEqual(reports.collect(other, 'main', main=True), ('', []))

    def test_human_only_card_publishes_without_queuing_ai(self):
        with tempfile.TemporaryDirectory() as root:
            cards.add_pending(root, cards.new_record('q', 'p', 'run', session_id='flow',
                                                   questions=[{'question': '确认现象'}]))
            cards.mark_answered(root, 'q', {'answered': True, 'responses': [{'question': '确认现象', 'answers': ['黑屏']} ]})
            self.assertFalse(cards.unconsumed_answers(root))
            text, batch = reports.collect(root, 'main1', main=True)
            self.assertIn('黑屏', text)
            self.assertEqual(batch, ['card:q:answer'])
            reports.acknowledge(root, 'main', batch)
            self.assertIn('1 / 1', reports.card_sync_status(root, 'q'))

    def test_recover_result_after_crash_and_bounded_batches(self):
        with tempfile.TemporaryDirectory() as root:
            cards.add_pending(root, cards.new_record('q', 'p', 'r', questions=[]))
            cards.update_pending(root, 'q', answered_at='now', answer={'answered': True},
                status='interrupted', processing_started_at='now', processing_error='运行被中断')
            text, batch = reports.collect(root, 'main', main=True)
            self.assertIn('运行被中断', text)
            self.assertIn('card:q:result', batch)
            for i in range(10):
                reports.publish(root, str(i), content='长输出' * 20000)
            text, batch = reports.collect(root, 'main', main=True)
            self.assertLess(len(text), 7700)
            self.assertIn('未同步', text)

    def test_concurrent_publication_does_not_drop_events(self):
        with tempfile.TemporaryDirectory() as root:
            with ThreadPoolExecutor(4) as pool:
                list(pool.map(lambda i: reports.publish(root, str(i), content=str(i)), range(20)))
            self.assertEqual(len(reports.collect(root, 'main', main=True)[1]), 20)

    def test_main_run_receives_reports_but_card_run_does_not(self):
        with tempfile.TemporaryDirectory() as root:
            reports.publish(root, 'report', content='child-result-marker')
            for role, expected in [('main', True), ('card', False)]:
                rs = SimpleNamespace(run_id='test')
                ctx = SimpleNamespace(key='workspace', begin_run=lambda **kw: rs)
                host = SimpleNamespace(_workspaces={'workspace': ctx},
                    _project_dir_of=lambda ctx: root, _begin_run_group=lambda *a: None)
                with patch('ui.main_window.run_claude') as dispatch:
                    MainWindow.run_ai(host, 'current-user-task', workspace_key='workspace', report_role=role)
                self.assertEqual('child-result-marker' in dispatch.call_args.kwargs['user_prompt'], expected)

    def test_reports_are_read_on_demand(self):
        """回报库再大，一次同步也只读用得上的那几条：先看信封（不含正文）排预算，正文只取进批次的几条
        加做概览的最新三条，预算一满就不再往下走。2026-12-04 之前是一份 JSON，每次调用整份读写，
        长到 4 MB 时把界面线程占住（真机 ui-freeze.log 记到 5 秒多）。"""
        import sqlite3
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as root:
            for n in range(1, 61):
                reports.publish(root, f'run:{n}:result', parent='flow', source=f's-{n}', title=f'节点 {n}',
                                status='完成', content=f'结论 {n} ' + 'x' * 3000, task=f'任务 {n}', evidence=f'E:/out/{n}.md')
            size = (Path(root) / '.worknode/session_reports/reports.db').stat().st_size
            self.assertGreater(size, 150_000)
            original = reports.store.candidate_headers
            pulled = []
            def counting(connection, session_id, main):
                for row in original(connection, session_id, main):
                    pulled.append(row['seq'])
                    yield row
            with patch.object(reports.store, 'bodies', wraps=reports.store.bodies) as bodies, \
                 patch.object(reports.store, 'candidate_headers', counting):
                text, ids = reports.collect(root, 'flow')
            # 每条排出来约 1260 字符（3000 字的结论按规则截成首尾摘录），7500 的预算装得下 5 条
            self.assertEqual(ids, [f'run:{n}:result' for n in range(1, 6)])
            self.assertEqual(pulled, [1, 2, 3, 4, 5, 6])                   # 第 6 条一看放不下就停，后面的不看
            self.assertEqual(sorted({seq for call in bodies.call_args_list for seq in call.args[1]}),
                             [1, 2, 3, 4, 5, 58, 59, 60])                   # 正文：批次的 5 条 + 概览的最新 3 条
            self.assertIn('最新回报概览', text)
            self.assertIn('[run:60:result] 完成：结论 60', text)          # 概览带最新 3 条
            self.assertIn('### 节点 1 · 完成', text)
            self.assertNotIn('### 节点 6 · 完成', text)
            self.assertIn('另有 55 条未同步', text)
            self.assertLessEqual(len(text), 7500 + 120)
            # 主会话：收全部未确认的，同样只拿最旧的 5 条 + 最新 3 条
            pulled.clear()
            with patch.object(reports.store, 'candidate_headers', counting):
                text, ids = reports.collect(root, 'main', main=True)
            self.assertEqual((ids, pulled), ([f'run:{n}:result' for n in range(1, 6)], [1, 2, 3, 4, 5, 6]))
            # 确认过的不再送；自己发出去的不算
            reports.acknowledge(root, 'flow', ids)
            reports.publish(root, 'run:own', parent='flow', source='flow', content='自己发的')
            self.assertEqual(reports.collect(root, 'flow')[1], [f'run:{n}:result' for n in range(6, 11)])
            with reports.store.reading(root) as connection:
                self.assertEqual(reports.store.count_candidates(connection, 'flow', False), 55)   # 自己发的那条不在候选里

    def test_block_length_from_the_header_equals_the_rendered_block(self):
        """预算是按信封里的字符数算的：它必须和真正排出来的那段一样长（短的、被截成长摘录的、带任务的）。"""
        with tempfile.TemporaryDirectory() as root:
            cases = [('短结论', '', ''), ('长' * 5000, '任务' * 2000, ''), ('  带首尾空白  ', '   ', 'E:/x.md'),
                     ('', '只有任务', '')]
            for n, (content, task, evidence) in enumerate(cases):
                reports.publish(root, f'k{n}', parent='p', title='t', status='s', content=content, task=task, evidence=evidence)
            with reports.store.reading(root) as connection:
                headers = list(reports.store.candidate_headers(connection, 'p', False))
                texts = reports.store.bodies(connection, [h['seq'] for h in headers])
                for header in headers:
                    content, task = texts[header['seq']]
                    self.assertEqual(reports._block_length(header), len(reports._report(header, content, task)), header['id'])
            # 四条都进批次时文本总长不超过预算（另加结尾的说明行）
            text, ids = reports.collect(root, 'p')
            self.assertEqual((len(ids), len(text) <= 7500 + 150), (4, True))

    def test_legacy_document_is_imported_once_and_kept(self):
        """以前的全量 JSON：第一次用到时整份导入（接收记录、顺序、会话归属照旧），原文件改名留在库里
        （legacy.json），之后不再读它；同时启动的多个调用也只导一次。"""
        from concurrent.futures import ThreadPoolExecutor
        events = [dict(id=f'e{n}', parent='flow' if n < 3 else 'main', source=f's{n}', title=str(n), status='完成',
                       content=f'结论{n}', evidence='', task='' if n % 2 else '任务', at=f'2026-09-29T10:00:0{n}')
                  for n in range(1, 9)]
        document = dict(sessions={'child': {'parent': 'flow', 'main': False}},
                        events=events, receipts={'flow': ['e1'], 'main': ['e7', 'e8']})
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / '.worknode/session_reports.json'
            path.parent.mkdir(parents=True)
            original = json.dumps(document, ensure_ascii=False, indent=2)
            path.write_text(original, encoding='utf-8')
            with ThreadPoolExecutor(6) as pool:
                list(pool.map(lambda n: reports.publish(root, f'new:{n}', parent='flow', content='新回报'), range(12)))
            kept = Path(root) / '.worknode/session_reports/legacy.json'
            self.assertEqual(kept.read_text(encoding='utf-8'), original)
            self.assertFalse(path.exists())
            self.assertEqual(reports.card_sync_status(root, 'q'), '尚无会话回报')
            text, ids = reports.collect(root, 'flow')
            self.assertEqual((ids[0], sorted(ids[1:])), ('e2', sorted(f'new:{n}' for n in range(12))))   # e1 在旧文件里已确认
            self.assertIn('证据：', text)
            with reports.store.reading(root) as connection:
                self.assertEqual(reports.store.count_candidates(connection, 'main', True), 18)   # 8 + 12 - 2 条已确认
                self.assertEqual(connection.execute('SELECT COUNT(*) FROM sessions').fetchone()[0], 1)
            self.assertEqual(reports.collect(root, 'main', main=True)[1][:6], ['e1', 'e2', 'e3', 'e4', 'e5', 'e6'])

    def test_binding_the_same_session_again_rewrites_nothing(self):
        """每次落盘都是一次磁盘同步（界面线程上约 10 ms）：会话归属没变就不再写。"""
        with tempfile.TemporaryDirectory() as root:
            reports.bind(root, 'child', parent='flow')
            database = Path(root) / '.worknode/session_reports/reports.db'
            before = database.read_bytes()
            reports.bind(root, 'child', parent='flow')
            self.assertEqual(database.read_bytes(), before)
            reports.bind(root, 'child', parent='other', main=True)
            with reports.store.reading(root) as connection:
                self.assertEqual([tuple(row) for row in connection.execute(
                    'SELECT session_id, parent, main FROM sessions')], [('child', 'other', 1)])

    def test_failed_write_stores_nothing(self):
        """写到一半出错：整条回滚，不留「有信封没正文」的半条回报。"""
        import sqlite3
        with tempfile.TemporaryDirectory() as root:
            reports.publish(root, 'one', parent='flow', content='第一条')
            with patch.object(reports.store, 'add_event', side_effect=sqlite3.OperationalError('disk I/O error')):
                with self.assertRaises(sqlite3.OperationalError):
                    reports.publish(root, 'two', parent='flow', content='第二条')
            self.assertEqual(reports.collect(root, 'flow')[1], ['one'])
            with reports.store.reading(root) as connection:
                self.assertEqual(connection.execute('SELECT COUNT(*) FROM bodies').fetchone()[0], 1)

    def test_unreadable_store_is_moved_aside_and_reports_start_over(self):
        """库文件坏了（被截断、被别的程序覆写）：挪到一边重建，不让它一直挡着回报；坏文件留着。"""
        with tempfile.TemporaryDirectory() as root:
            reports.publish(root, 'one', parent='flow', content='第一条')
            database = Path(root) / '.worknode/session_reports/reports.db'
            database.write_bytes(b'not a database at all' * 100)
            self.assertEqual(reports.collect(root, 'flow'), ('', []))
            reports.publish(root, 'two', parent='flow', content='第二条')
            self.assertEqual(reports.collect(root, 'flow')[1], ['two'])
            aside = list(database.parent.glob('reports.corrupt-*.db'))
            self.assertEqual(len(aside), 1)
            self.assertTrue(aside[0].read_bytes().startswith(b'not a database'))

    def test_reading_a_project_without_reports_leaves_no_files(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(reports.collect(root, 'main', main=True), ('', []))
            self.assertEqual(reports.card_sync_status(root, 'q'), '尚无会话回报')
            self.assertFalse((Path(root) / '.worknode').exists())

    def test_writes_from_elsewhere_are_seen_by_the_next_call(self):
        """没有内存里的副本了：别的进程写进库里的回报，下一次调用就读得到。"""
        import sqlite3
        from contextlib import closing
        with tempfile.TemporaryDirectory() as root:
            reports.publish(root, 'a', parent='flow', content='first')
            self.assertEqual(reports.collect(root, 'flow')[1], ['a'])
            database = Path(root) / '.worknode/session_reports/reports.db'
            with closing(sqlite3.connect(database, isolation_level=None)) as other:
                other.row_factory = sqlite3.Row
                other.execute('BEGIN IMMEDIATE')
                reports.store.add_event(other, dict(id='outside', parent='flow', source='other', content='written elsewhere', at='now'))
                other.execute('COMMIT')
            self.assertEqual(reports.collect(root, 'flow')[1], ['a', 'outside'])


if __name__ == '__main__':
    unittest.main()
