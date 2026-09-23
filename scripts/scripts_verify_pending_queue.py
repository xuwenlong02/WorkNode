"""Durable pause, automatic answer routing and session-aware queue draining."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ui.start_work import StartWorkPanel
from ui.main_window import MainWindow
from core.ai_module import pending_questions as pq


class QueueTests(unittest.TestCase):
    def test_unsubmitted_cards_stay_pending_across_restart_and_stale_queue(self):
        with tempfile.TemporaryDirectory() as root:
            pq.add_pending(root,pq.new_record('untouched','p','r',session_id='sid',questions=[dict(question='确认后续办',needs_ai_followup=True)]))
            pq.add_pending(root,pq.new_record('draft','p','r',session_id='sid',questions=[dict(question='确认后续办',needs_ai_followup=True)]))
            pq.update_pending(root,'draft',answer={'answered':True,'responses':['draft']})
            for q in ('untouched','draft'):
                pq.set_queue_paused(root,q,True)
                pq.set_queue_paused(root,q,False)
            before=pq.read_pending(root)
            calls=[]
            panel=SimpleNamespace(_pending_card_queue=['untouched','draft'],_pending_card_timer=None,
                _project=SimpleNamespace(local_path=root),_workspace=SimpleNamespace(runs={}),
                _arm_pending_card_drain=lambda:None,ai_output_signal=SimpleNamespace(emit=lambda _:None),
                _launch_pending_card=lambda *a:calls.append(a),_pending_session_busy=lambda _:False)
            for _ in range(3):StartWorkPanel._drain_pending_cards(panel)
            self.assertFalse(calls)
            self.assertEqual(pq.read_pending(root),before)
            self.assertTrue(all(r['status']=='pending' and not r['queue_requested'] for r in before))
            self.assertFalse(pq.unconsumed_answers(root))
            self.assertEqual(pq.render_answers_for_ai(before),'')
            self.assertFalse(pq.mark_consumed(root,['untouched','draft']))
            # Even a direct stale launch request must not create a run.
            StartWorkPanel._launch_pending_card(panel,['untouched','draft'],'sid')
            self.assertFalse(calls)

    def test_missing_submission_evidence_and_cancel_are_not_authorization(self):
        with tempfile.TemporaryDirectory() as root:
            pq.add_pending(root,pq.new_record('q','p','r'))
            self.assertFalse(pq.mark_answered(root,'q',{'answered':False,'reason':'closed'}))
            self.assertEqual(pq.find_pending(root,'q')['status'],'pending')
            pq.update_pending(root,'q',status='answered',answer={'answer':'old'})
            pq.set_queue_paused(root,'q',False)
            self.assertEqual(pq.unconsumed_answers(root),[])
            self.assertEqual(pq.render_answers_for_ai(pq.read_pending(root)),'')

    def test_submit_routes_and_pause_prevents_injection(self):
        with tempfile.TemporaryDirectory() as root:
            pq.add_pending(root, pq.new_record('q', 'p', 'run', session_id='sid',questions=[dict(question='确认后续办',needs_ai_followup=True)]))
            calls=[]
            panel=SimpleNamespace(handle_pending_answers=lambda *a, **kw:calls.append((a,kw)))
            host=SimpleNamespace(_pending_qid_project={'q':root}, _pending_nonblocking={'q'}, _pending_window=None,
                _refresh_pending_badge=lambda:None, _panel_for_project_dir=lambda _:panel)
            self.assertTrue(MainWindow._save_pending_answer(host,'q',{'answer':'yes'}))
            self.assertEqual(calls[0][1]['session_id'],'sid')
            self.assertTrue(pq.find_pending(root,'q')['queue_requested'])
            pq.set_queue_paused(root,'q',True)
            self.assertEqual(pq.unconsumed_answers(root),[])
            pq.set_queue_paused(root,'q',False)
            self.assertEqual(len(pq.unconsumed_answers(root)),1)

    def test_restart_recovers_queue_and_busy_session_does_not_block_other(self):
        with tempfile.TemporaryDirectory() as root:
            for q,sid in [('q1','busy'),('q2','idle'),('q3','paused')]:
                pq.add_pending(root,pq.new_record(q,'p','r',session_id=sid,questions=[dict(question='确认后续办',needs_ai_followup=True)]))
                pq.mark_answered(root,q,{'answer':'yes'})
            pq.set_queue_paused(root,'q3',True)
            calls=[]
            panel=SimpleNamespace(_pending_card_queue=[],_pending_card_timer=None,_project=SimpleNamespace(local_path=root),
                _workspace=SimpleNamespace(runs={'run':SimpleNamespace(session_id='busy')}),_pipelines={},
                _arm_pending_card_drain=lambda:None,ai_output_signal=SimpleNamespace(emit=lambda _:None),
                _launch_pending_card=lambda q,s:calls.append((q,s)),_any_run_alive=lambda:True)
            panel._pending_session_busy=StartWorkPanel._pending_session_busy.__get__(panel)
            StartWorkPanel._drain_pending_cards(panel)
            self.assertEqual(calls,[(['q2'],'idle')])
            self.assertIn('q1',panel._pending_card_queue)
            self.assertNotIn('q3',panel._pending_card_queue)

    def test_loop_gap_owns_its_session(self):
        row=dict(session_id='sid',status='running',in_flight=False)
        panel=SimpleNamespace(_workspace=SimpleNamespace(runs={}),_pipelines={},
            _loops=SimpleNamespace(runs={'r':{'runner':SimpleNamespace(active=True,rows=[row])}}),
            _any_run_alive=lambda:True)
        self.assertTrue(StartWorkPanel._pending_session_busy(panel,'sid'))
        self.assertFalse(StartWorkPanel._pending_session_busy(panel,'other'))
        row['status']='ai_done'
        self.assertFalse(StartWorkPanel._pending_session_busy(panel,'sid'))

    def test_pause_before_answer_keeps_answer_off_queue(self):
        with tempfile.TemporaryDirectory() as root:
            pq.add_pending(root,pq.new_record('q','p','r',session_id='sid',questions=[dict(question='确认后续办',needs_ai_followup=True)]))
            pq.set_queue_paused(root,'q',True)
            calls=[]
            host=SimpleNamespace(_pending_qid_project={'q':root},_pending_nonblocking=set(),_pending_window=None,
                _refresh_pending_badge=lambda:None,_panel_for_project_dir=lambda _:SimpleNamespace(handle_pending_answers=lambda *a,**kw:calls.append(a)))
            MainWindow._save_pending_answer(host,'q',{'answer':'yes'})
            self.assertFalse(calls)
            self.assertEqual(pq.find_pending(root,'q')['status'],'answered')
            self.assertTrue(pq.find_pending(root,'q')['queue_paused'])


if __name__=='__main__':unittest.main()
