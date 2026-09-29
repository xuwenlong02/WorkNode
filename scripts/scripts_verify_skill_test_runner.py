# -*- coding: utf-8 -*-
"""技能测试串行执行器（ui/skill_test_runner.py）验证 —— 零真实 AI、零 WebEngine。

launch 由假件注入（可自动按脚本回调 on_done，或手动驱动使 WAITING 可观测）。
调度不靠事件循环：把 skill_test_runner.QTimer 换成假件，singleShot 只入队、
由 pump() 同步派发（对齐 scripts_verify_pipeline_runner 的既定做法）。

覆盖（对应计划第 4 组断言）：
  §1 exec→judge 串行序 / 输出喂给评审 / 报告与 exec.txt·judge.txt 落盘
  §2 单用例 exec 失败 → error、跳过评审、**继续整批**
  §3 空输出 → error、跳过评审
  §4 评审 run 失败 → inconclusive（不断整批）
  §5 评审输出不可解析 → parse_judge 兜底 inconclusive
  §6 generation 守卫：迟到/重复回调被忽略
  §7 WAITING 态停止：立即收尾、迟到的 code 0 无效、running 回落 pending
  §8 RUNNING 间隙停止：立即收尾（PipelineRunner 锁死事故的专项回归）
  §9 IDLE 态停止 / start 幂等 / 完成后再停为 no-op
  §10 空用例直接收尾、零 launch
  §11 提示词超 token 预算 → 不烧 run、标记后继续
  §12 报告增量重写（中途可读）+ run_id 登记/清空
  §13 报告目录不可写（run_dir 是文件）→ best-effort 整批照常完成
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ui.skill_test_runner as tr
from core import skill_testing as st

CHECKS = []


def check(label, cond):
    CHECKS.append((label, bool(cond)))


# ----------------------------------------------------------------------
# 假 QTimer：singleShot 只入队，由 pump() 同步派发（不依赖事件循环）
# ----------------------------------------------------------------------
class _FakeQTimer:
    pending = []

    @classmethod
    def singleShot(cls, ms, cb):
        cls.pending.append(cb)


tr.QTimer = _FakeQTimer  # 调度改由 pump() 同步派发


def pump(limit=200):
    n = 0
    while _FakeQTimer.pending and n < limit:
        cb = _FakeQTimer.pending.pop(0)
        cb()
        n += 1
    return n


def make_cases(n=2):
    return [{'id': f'c{i}', 'category': 'positive', 'input': f'输入{i}', 'expected': f'期望{i}'}
            for i in range(1, n + 1)]


class FakeLab:
    """假宿主：记录 launch/结果，auto 模式按脚本同步回调 on_done(code, output, err)。"""

    def __init__(self, script=None, *, auto=True, huge_exec_ids=(), huge_judge=False):
        self.launches = []       # [(kind, case_id, prompt)]
        self.case_results = []   # [(case_id, verdict)]
        self.progress_calls = []
        self.finished = []
        self.logs = []
        self._script = script or {}
        self._auto = auto
        self._huge_exec_ids = set(huge_exec_ids)
        self._huge_judge = huge_judge
        self._cb = None
        self._n = 0

    def compose_exec(self, case):
        return '巨' * 100_000 if case['id'] in self._huge_exec_ids else f"EXEC<{case['id']}>"

    def compose_judge(self, case, exec_output):
        return '巨' * 100_000 if self._huge_judge else f"JUDGE<{case['id']}>::{exec_output}"

    def launch(self, kind, case, prompt, on_done):
        self._n += 1
        self.launches.append((kind, case['id'], prompt))
        self._cb = on_done
        if self._auto:
            code, out, err = self._script.get((kind, case['id']), (0, '', ''))
            on_done(code, err, out)
        return f'rid-{self._n}'

    def on_case_result(self, report, case_id):
        verdict = next(e['verdict'] for e in report['cases'] if e['id'] == case_id)
        self.case_results.append((case_id, verdict))

    def log(self, text):
        self.logs.append(text)

    def progress_cb(self, done, total, case_id):
        self.progress_calls.append((done, total, case_id))

    def finished_cb(self, summary, stopped):
        self.finished.append((summary, stopped))


def make_runner(lab, cases, run_dir, name='sample'):
    return tr.SkillTestRunner(name, cases, run_dir,
                              compose_exec=lab.compose_exec,
                              compose_judge=lab.compose_judge,
                              launch=lab.launch,
                              on_case_result=lab.on_case_result,
                              log=lab.log,
                              progress=lab.progress_cb,
                              finished=lab.finished_cb)


def verdict_of(run_dir, case_id):
    report = st.load_report(run_dir)
    return next((e['verdict'] for e in report['cases'] if e['id'] == case_id), None)


def main():
    cases = make_cases()
    pass_json = '{"verdict": "pass", "reason": "行为一致", "evidence": "e"}'
    fail_json = '{"verdict": "fail", "reason": "行为不符", "evidence": "e"}'

    # ---------------------------------------------------------------- §1 成功路径
    with tempfile.TemporaryDirectory() as tmp:
        lab = FakeLab(script={('exec', 'c1'): (0, '输出一', ''), ('judge', 'c1'): (0, pass_json, ''),
                              ('exec', 'c2'): (0, '输出二', ''), ('judge', 'c2'): (0, fail_json, '')})
        runner = make_runner(lab, cases, Path(tmp))
        runner.start()
        pump()
        check('§1 exec→judge 串行序', [(k, i) for k, i, _ in lab.launches]
              == [('exec', 'c1'), ('judge', 'c1'), ('exec', 'c2'), ('judge', 'c2')])
        check('§1 评审提示词只吃本用例输出', 'JUDGE<c1>::输出一' in lab.launches[1][2]
              and 'JUDGE<c2>::输出二' in lab.launches[3][2] and '输出一' not in lab.launches[3][2])
        check('§1 用例结果顺序', lab.case_results == [('c1', 'pass'), ('c2', 'fail')])
        check('§1 进度回调顺序', lab.progress_calls == [(1, 2, 'c1'), (2, 2, 'c2')])
        check('§1 finished 恰好一次且非停止', lab.finished == [(lab.finished[0][0], False)]
              and '✅ 1 · ❌ 1' in lab.finished[0][0])
        check('§1 报告落盘终态', verdict_of(Path(tmp), 'c1') == 'pass'
              and st.load_report(Path(tmp))['finished'] is True
              and st.load_report(Path(tmp))['stopped'] is False)
        check('§1 exec.txt/judge.txt 落盘',
              (Path(tmp) / 'cases' / 'c1' / 'exec.txt').read_text(encoding='utf-8') == '输出一'
              and pass_json in (Path(tmp) / 'cases' / 'c1' / 'judge.txt').read_text(encoding='utf-8'))
        check('§1 收尾态', runner.phase == tr.DONE and not runner.is_active
              and runner.current_run_id == '')

    # ---------------------------------------------------------------- §2 exec 失败继续整批
    with tempfile.TemporaryDirectory() as tmp:
        lab = FakeLab(script={('exec', 'c1'): (1, '', 'boom 网络错'), ('judge', 'c1'): (0, pass_json, ''),
                              ('exec', 'c2'): (0, '输出二', ''), ('judge', 'c2'): (0, pass_json, '')})
        runner = make_runner(lab, cases, Path(tmp))
        runner.start()
        pump()
        check('§2 c1 失败跳过其评审', [(k, i) for k, i, _ in lab.launches]
              == [('exec', 'c1'), ('exec', 'c2'), ('judge', 'c2')])
        report = st.load_report(Path(tmp))
        entry = next(e for e in report['cases'] if e['id'] == 'c1')
        check('§2 c1 记 error 带错误文本', entry['verdict'] == 'error'
              and '退出码 1' in entry['reason'] and 'boom' in entry['reason'])
        check('§2 c1 无 judge.txt 有 exec.txt', not (Path(tmp) / 'cases' / 'c1' / 'judge.txt').exists()
              and (Path(tmp) / 'cases' / 'c1' / 'exec.txt').exists())
        check('§2 c2 照常完成', verdict_of(Path(tmp), 'c2') == 'pass')
        check('§2 整批 finished 一次', len(lab.finished) == 1 and '⚠️ 1' in lab.finished[0][0])

    # ---------------------------------------------------------------- §3 空输出跳评审
    with tempfile.TemporaryDirectory() as tmp:
        lab = FakeLab(script={('exec', 'c1'): (0, '   \n', ''), ('judge', 'c1'): (0, pass_json, ''),
                              ('exec', 'c2'): (0, 'ok', ''), ('judge', 'c2'): (0, pass_json, '')})
        runner = make_runner(lab, cases, Path(tmp))
        runner.start()
        pump()
        check('§3 空输出记 error 且无评审', [(k, i) for k, i, _ in lab.launches]
              == [('exec', 'c1'), ('exec', 'c2'), ('judge', 'c2')])
        report = st.load_report(Path(tmp))
        entry = next(e for e in report['cases'] if e['id'] == 'c1')
        check('§3 空输出 reason 说明', entry['verdict'] == 'error' and '未产生任何输出' in entry['reason'])

    # ---------------------------------------------------------------- §4 评审 run 失败
    with tempfile.TemporaryDirectory() as tmp:
        lab = FakeLab(script={('exec', 'c1'): (0, 'out', ''), ('judge', 'c1'): (2, '', '网关超时'),
                              ('exec', 'c2'): (0, 'out2', ''), ('judge', 'c2'): (0, pass_json, '')})
        runner = make_runner(lab, cases, Path(tmp))
        runner.start()
        pump()
        report = st.load_report(Path(tmp))
        entry = next(e for e in report['cases'] if e['id'] == 'c1')
        check('§4 评审失败 → inconclusive 带原因', entry['verdict'] == 'inconclusive'
              and '退出码 2' in entry['reason'] and '网关超时' in entry['reason'])
        check('§4 失败评审也落 judge.txt', '网关超时' in (Path(tmp) / 'cases' / 'c1' / 'judge.txt').read_text(encoding='utf-8'))
        check('§4 整批继续完成', verdict_of(Path(tmp), 'c2') == 'pass' and len(lab.finished) == 1)

    # ---------------------------------------------------------------- §5 评审输出不可解析
    with tempfile.TemporaryDirectory() as tmp:
        lab = FakeLab(script={('exec', 'c1'): (0, 'out', ''), ('judge', 'c1'): (0, '我觉得还行', ''),
                              ('exec', 'c2'): (0, 'out2', ''), ('judge', 'c2'): (0, pass_json, '')})
        runner = make_runner(lab, cases, Path(tmp))
        runner.start()
        pump()
        entry = next(e for e in st.load_report(Path(tmp))['cases'] if e['id'] == 'c1')
        check('§5 不可解析 → inconclusive 不炸', entry['verdict'] == 'inconclusive'
              and '无法解析' in entry['reason'])

    # ---------------------------------------------------------------- §6 generation 守卫
    with tempfile.TemporaryDirectory() as tmp:
        lab = FakeLab(auto=False)
        runner = make_runner(lab, cases, Path(tmp))
        runner.start()
        pump()
        cb_exec = lab._cb
        check('§6 起跑后 WAITING 且活跃', runner.phase == tr.WAITING and runner.is_active
              and runner.current_run_id == 'rid-1')
        cb_exec(0, '', '输出一')            # exec c1 完成 → 排队 judge
        pump()
        cb_judge = lab._cb
        check('§6 第二步已 launch', len(lab.launches) == 2)
        cb_exec(0, '', '迟到的输出')        # 旧代号迟到回调
        cb_exec(0, '', '重复的输出')
        check('§6 迟到/重复回调被忽略', len(lab.launches) == 2 and runner.phase == tr.WAITING)
        cb_judge(0, '', pass_json)
        cb_judge(0, '', pass_json)          # 重复完成
        check('§6 重复完成只记录一次', len(lab.case_results) == 1
              and verdict_of(Path(tmp), 'c1') == 'pass')
        runner.notify_stop()
        check('§6 收尾恰好一次', len(lab.finished) == 1)

    # ---------------------------------------------------------------- §7 WAITING 态停止
    with tempfile.TemporaryDirectory() as tmp:
        lab = FakeLab(auto=False)
        runner = make_runner(lab, cases, Path(tmp))
        runner.start()
        pump()
        cb = lab._cb
        runner.notify_stop('用户已停止')
        check('§7 WAITING 停止立即收尾', runner.phase == tr.DONE and not runner.is_active
              and lab.finished == [('用户已停止', True)])
        report = st.load_report(Path(tmp))
        check('§7 报告记 stopped 且 running 回落', report['stopped'] is True
              and verdict_of(Path(tmp), 'c1') == '' and verdict_of(Path(tmp), 'c2') == '')
        cb(0, '', '迟到的 code 0')          # 用户停止常以 code 0 到达
        check('§7 迟到 code 0 无效', len(lab.launches) == 1 and len(lab.case_results) == 0
              and len(lab.finished) == 1)
        runner.notify_stop('再停一次')
        check('§7 完成后再停为 no-op', len(lab.finished) == 1)

    # ---------------------------------------------------------------- §8 RUNNING 间隙停止
    with tempfile.TemporaryDirectory() as tmp:
        lab = FakeLab(auto=False)
        runner = make_runner(lab, cases, Path(tmp))
        runner.start()
        check('§8 start 后先落 RUNNING 间隙', runner.phase == tr.RUNNING and runner.is_active)
        pump()
        lab._cb(0, '', '输出一')            # exec c1 完成 → 置回 RUNNING、排队 judge
        check('§8 步间正是 RUNNING 间隙', runner.phase == tr.RUNNING and len(lab.launches) == 1)
        runner.notify_stop('间隙停止')
        check('§8 间隙停止立即收尾不锁死', runner.phase == tr.DONE
              and lab.finished == [('间隙停止', True)])
        pump()                              # 排队的 _launch_current 迟到触发
        check('§8 排队的 launch 触发后被守卫挡下', len(lab.launches) == 1 and len(lab.finished) == 1)

    # ---------------------------------------------------------------- §9 IDLE 停止 / start 幂等
    with tempfile.TemporaryDirectory() as tmp:
        lab = FakeLab(auto=False)
        runner = make_runner(lab, cases, Path(tmp))
        runner.notify_stop('还没开始就停')
        check('§9 IDLE 停止不炸不 launch', runner.phase == tr.DONE
              and lab.finished == [('还没开始就停', True)] and lab.launches == [])
        runner.start()
        pump()
        check('§9 停止后 start 无效', len(lab.launches) == 0 and len(lab.finished) == 1)

        lab2 = FakeLab(script={('exec', 'c1'): (0, 'o', ''), ('judge', 'c1'): (0, pass_json, ''),
                               ('exec', 'c2'): (0, 'o', ''), ('judge', 'c2'): (0, pass_json, '')})
        runner2 = make_runner(lab2, cases, Path(tmp) / 'two', name='two')
        runner2.start()
        runner2.start()                     # 幂等
        pump()
        check('§9 重复 start 只跑一批', len(lab2.launches) == 4 and len(lab2.finished) == 1)

    # ---------------------------------------------------------------- §10 空用例
    with tempfile.TemporaryDirectory() as tmp:
        lab = FakeLab()
        runner = make_runner(lab, [], Path(tmp))
        runner.start()
        pump()
        check('§10 空用例直接收尾', runner.phase == tr.DONE and lab.launches == []
              and lab.finished == [('没有可执行的测试用例', False)])

    # ---------------------------------------------------------------- §11 提示词超预算预检
    with tempfile.TemporaryDirectory() as tmp:
        lab = FakeLab(script={('exec', 'c2'): (0, '输出二', '')},
                      huge_exec_ids=('c1',), huge_judge=True)
        runner = make_runner(lab, cases, Path(tmp))
        runner.start()
        pump()
        check('§11 超预算步零 launch', [(k, i) for k, i, _ in lab.launches] == [('exec', 'c2')])
        report = st.load_report(Path(tmp))
        e1 = next(e for e in report['cases'] if e['id'] == 'c1')
        e2 = next(e for e in report['cases'] if e['id'] == 'c2')
        check('§11 执行超预算 → error 连评审一起跳', e1['verdict'] == 'error' and 'token 预算' in e1['reason'])
        check('§11 评审超预算 → inconclusive', e2['verdict'] == 'inconclusive'
              and '评审提示词超过 token 预算' in e2['reason'])
        check('§11 预检后整批照常收尾', len(lab.finished) == 1)

    # ---------------------------------------------------------------- §12 增量报告 + run_id
    with tempfile.TemporaryDirectory() as tmp:
        lab = FakeLab(auto=False)
        runner = make_runner(lab, cases, Path(tmp))
        runner.start()
        pump()
        check('§12 用例起跑即置 running', verdict_of(Path(tmp), 'c1') == 'running'
              and verdict_of(Path(tmp), 'c2') == '')
        check('§12 在飞 run_id 已登记', runner.current_run_id == 'rid-1')
        lab._cb(0, '', '输出一')
        pump()
        check('§12 评审步在飞 run_id 更新', runner.current_run_id == 'rid-2')
        lab._cb(0, '', pass_json)
        check('§12 每步落盘可中途读', verdict_of(Path(tmp), 'c1') == 'pass'
              and verdict_of(Path(tmp), 'c2') == '')
        check('§12 中途仍在跑', runner.is_active and runner.phase == tr.RUNNING)
        runner.notify_stop()
        check('§12 收尾清 run_id', runner.current_run_id == '')

    # ---------------------------------------------------------------- §13 报告目录不可写
    with tempfile.TemporaryDirectory() as tmp:
        blocker = Path(tmp) / 'blocker'
        blocker.write_text('我是个文件', encoding='utf-8')
        lab = FakeLab(script={('exec', 'c1'): (0, 'o', ''), ('judge', 'c1'): (0, pass_json, ''),
                              ('exec', 'c2'): (0, 'o', ''), ('judge', 'c2'): (0, pass_json, '')})
        runner = make_runner(lab, cases, blocker)
        runner.start()
        pump()
        check('§13 目录不可写整批照常完成', len(lab.case_results) == 2 and len(lab.finished) == 1)
        check('§13 落盘失败记日志不抛', any('写入失败' in text for text in lab.logs))

    failed = [label for label, ok in CHECKS if not ok]
    for label, ok in CHECKS:
        if not ok:
            print('FAIL', label)
    print(f'scripts_verify_skill_test_runner: {len(CHECKS) - len(failed)}/{len(CHECKS)} 项通过')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
