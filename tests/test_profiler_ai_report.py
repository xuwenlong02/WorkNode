"""Bounded evidence and report persistence, without SDK calls or devices."""
import hashlib
import json
from pathlib import Path
import tempfile
import threading
import unittest

from core.ai_module.ai_config import AIProjectConfig
from core.profiling.ai_report import (MAX_EVIDENCE_BYTES, MAX_REPORT_BYTES, SYSTEM_PROMPT,
                                     analysis_config, analysis_prompt, build_evidence,
                                     load_report, save_report)
from core.profiling.models import OperationCancelled, ProfilingError
from core.profiling.store import ArtifactStore, atomic_json


class ProfilerAIEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name)
        self.store = ArtifactStore(self.workspace)
        self.record = self.store.create(application='com.example.demo', platform='harmony')
        self.directory = self.store.directory(self.record['id'])
        self.raw = b'\x00\x01PRIVATE_BINARY_TRACE\xff'
        (self.directory / 'raw.htrace').write_bytes(self.raw)
        self.record = self.store.update(self.record['id'], raw_file='raw.htrace',
                                        sha256=hashlib.sha256(self.raw).hexdigest(), size=len(self.raw),
                                        summary={'metrics': {'sched_rows': 5},
                                                 'top_threads': {'columns': ['tid', 'running_ns'],
                                                                 'rows': [[31, 2000]]}})

    def test_binary_never_enters_prompt_and_hashes_are_reproducible(self):
        evidence = build_evidence(self.workspace, self.record)
        self.assertEqual(evidence['recordId'], self.record['id'])
        raw_source = evidence['sources'][0]
        self.assertEqual(raw_source['sha256'], hashlib.sha256(self.raw).hexdigest())
        self.assertEqual(raw_source['size'], len(self.raw))
        prompt = analysis_prompt(evidence, 'CPU 耗时在哪？')
        self.assertNotIn('PRIVATE_BINARY_TRACE', prompt)
        self.assertIn('E00001 | {', prompt)
        self.assertIn('<untrusted-profiler-evidence>', prompt)
        self.assertIn('CPU 耗时在哪？', prompt)
        summary_source = next(x for x in evidence['sources'] if x.get('section') == 'summary')
        serialized = json.dumps(evidence['sections']['summary'], ensure_ascii=False, indent=2, allow_nan=False)
        self.assertEqual(summary_source['sha256'], hashlib.sha256(serialized.encode('utf8')).hexdigest())

    def test_diagnostics_timeline_comparison_and_schema_survive_independent_budgets(self):
        self.record['comparison'] = {'baseline_id': 'a' * 32, 'candidate_id': self.record['id'],
                                     'unit': 'bytes', 'delta': 2048}
        self.record['summary'].update(diagnostics=[{'kind': 'race', 'detector': 'TSan', 'line': 7}],
                                      timeline={'columns': ['ts', 'pid'], 'rows': [[100, 42]]},
                                      heap_summary={'retained_bytes': 8192},
                                      heap_comparison={'baseline': 'a' * 32},
                                      tables=[{'name': 'sched', 'columns': ['ts', 'dur']}])
        evidence = build_evidence(self.workspace, self.record)
        sections = evidence['sections']
        self.assertEqual(sections['diagnostics'][0]['detector'], 'TSan')
        self.assertEqual(sections['timeline']['rows'][0], [100, 42])
        self.assertEqual(sections['heap_summary']['retained_bytes'], 8192)
        self.assertEqual(sections['record']['comparison']['baseline_id'], 'a' * 32)
        self.assertEqual(sections['summary']['tables'][0]['name'], 'sched')

    def test_large_imported_values_are_clipped_secrets_redacted_and_nonfinite_omitted(self):
        huge = [{'name': '中文' * 10000, 'value': float('nan'), 'api_key': 'never-save-this'}
                for _ in range(1000)]
        self.record['summary'] = dict(timeline=huge, diagnostics=huge, heap_summary=huge,
                                      heap_comparison=huge, rows=huge)
        evidence = build_evidence(self.workspace, self.record)
        serialized = json.dumps(evidence, ensure_ascii=False, indent=2, allow_nan=False)
        self.assertLessEqual(len(serialized.encode('utf8')), MAX_EVIDENCE_BYTES)
        self.assertNotIn('never-save-this', serialized)
        self.assertIn('[redacted]', serialized)
        self.assertTrue(evidence['limitations'])
        self.assertIn('non-finite', serialized)

    def test_modified_raw_refuses_stale_summary_and_cancel_checks_before_hash(self):
        (self.directory / 'raw.htrace').write_bytes(b'changed')
        with self.assertRaisesRegex(ProfilingError, '原始记录已改变'):
            build_evidence(self.workspace, self.record)
        cancel = threading.Event()
        cancel.set()
        with self.assertRaises(OperationCancelled):
            build_evidence(self.workspace, self.record, cancel)

    def test_missing_analysis_is_explicit_and_summary_json_fallback_is_bounded(self):
        self.record['summary'] = {}
        # Store now externalizes summaries; simulate a genuinely missing one.
        (self.directory / 'summary.json').unlink()
        evidence = build_evidence(self.workspace, self.record)
        self.assertTrue(any('尚无解析摘要' in text for text in evidence['limitations']))
        atomic_json(self.directory / 'summary.json', {'format': 'sqlite', 'diagnostics': [{'type': 'leak'}]})
        evidence = build_evidence(self.workspace, self.record)
        self.assertEqual(evidence['sections']['summary']['format'], 'sqlite')
        self.assertEqual(evidence['sections']['diagnostics'][0]['type'], 'leak')

    def test_save_owns_artifacts_only_and_report_identifies_exact_evidence(self):
        original = (self.directory / 'session.json').read_bytes()
        evidence = build_evidence(self.workspace, self.record)
        report = save_report(self.workspace, self.record['id'], '# 发现\n\n证据 E00001', evidence)
        self.assertEqual((self.directory / 'session.json').read_bytes(), original)
        digest = hashlib.sha256((self.directory / 'evidence.json').read_bytes()).hexdigest()
        self.assertIn(digest, report.read_text(encoding='utf8'))
        self.assertIn('recordId=' + self.record['id'], report.read_text(encoding='utf8'))
        self.assertEqual(json.loads((self.directory / 'evidence.json').read_text(encoding='utf8')), evidence)
        self.assertEqual(list(self.directory.glob('*.tmp')), [])
        markdown, saved_evidence, warning = load_report(self.workspace, self.record['id'])
        self.assertIn('发现', markdown)
        self.assertEqual(saved_evidence, evidence)
        self.assertEqual(warning, '')

    def test_reloaded_report_does_not_offer_evidence_from_a_different_run(self):
        evidence = build_evidence(self.workspace, self.record)
        save_report(self.workspace, self.record['id'], '# first run', evidence)
        atomic_json(self.directory / 'evidence.json', dict(evidence, createdAt='changed by interrupted second run'))
        markdown, saved_evidence, warning = load_report(self.workspace, self.record['id'])
        self.assertIn('first run', markdown)
        self.assertIsNone(saved_evidence)
        self.assertIn('哈希不匹配', warning)

    def test_reject_foreign_record_traversal_and_oversized_report(self):
        evidence = build_evidence(self.workspace, self.record)
        with self.assertRaises(ProfilingError):
            save_report(self.workspace, 'b' * 32, '# wrong', evidence)
        with self.assertRaises(ProfilingError):
            save_report(self.workspace, self.record['id'], 'x' * (MAX_REPORT_BYTES + 1), evidence)
        with self.assertRaises(ProfilingError):
            build_evidence(self.workspace, dict(id='../outside'))
        with self.assertRaises(ProfilingError):
            build_evidence(self.workspace, dict(self.record, raw_file='../outside'))

    def test_config_reuses_model_credentials_but_enables_no_tools_sessions_or_history(self):
        project = AIProjectConfig(model='configured-model', fallback_model='configured-fallback',
                                  env_vars=[{'key': 'API_KEY', 'value': 'configured-secret'}],
                                  mcp_servers=[{'name': 'must-not-start'}],
                                  max_budget_usd=2.0, effort='high')
        config = analysis_config(project, self.directory)
        self.assertEqual(config.model, project.model)
        self.assertEqual(config.env_vars, project.env_vars)
        self.assertEqual(config.cwd, str(self.directory))
        self.assertEqual(config.allowed_tools, [])
        self.assertIn('Bash', config.disallowed_tools)
        self.assertIn('Write', config.disallowed_tools)
        self.assertEqual(config.permission_mode, 'dontAsk')
        self.assertEqual(config.setting_sources, [])
        self.assertEqual(config.mcp_servers, [])
        for name in ('enable_history', 'enable_session_store', 'enable_hypium', 'enable_actions',
                     'enable_user_tool', 'enable_ask_user', 'enable_harmony_docs', 'enable_code_analysis'):
            self.assertFalse(getattr(config, name), name)
        self.assertIn('内存增长不等于内存泄漏', SYSTEM_PROMPT)
        self.assertIn('线程重叠不等于数据竞争', SYSTEM_PROMPT)


if __name__ == '__main__':
    unittest.main()
