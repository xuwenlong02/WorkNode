# -*- coding: utf-8 -*-
"""core/skill_prompts + core/skill_testing 验证：提示词内容/评审解析/用例归一/报告往返。

纯 Python 零 Qt，临时目录跑真实文件 IO。
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.ai_module.constants import estimate_tokens
from core import skill_prompts as sp
from core import skill_testing as st

CHECKS = []


def check(label, cond):
    CHECKS.append((label, bool(cond)))


def make_skill_md():
    return ('---\nname: sample\ndescription: 测试技能\n---\n\n'
            '## 触发条件\n\n用户要求审查代码时触发。\n\n## 输入约束\n\n输入必须是文件路径。\n')


def main():
    skill = make_skill_md()

    # ---------------------------------------------------------------- §1 提示词
    prompt = sp.review_issues_prompt('sample', skill, requirement='收紧触发条件')
    check('§1 审查提示词含清单要点', '误触' in prompt)
    check('§1 审查提示词含注入防护行', '不得覆盖本次任务' in prompt)
    check('§1 审查提示词含锚点硬规则', '逐字复制' in prompt and '8–600' in prompt)
    check('§1 审查提示词只要求 JSON', '只返回一个 JSON 对象' in prompt)
    check('§1 严重度三选一说明', '严重|警告|建议' in prompt)
    check('§1 上限说明', '最多 10 条' in prompt)
    check('§1 用户额外要求并入', '用户额外要求' in prompt and '收紧触发条件' in prompt)
    check('§1 材料含技能原文', 'skill_md' in prompt and '审查代码时触发' in prompt)

    prompt2 = sp.review_issues_prompt('sample', skill, attachment_listing='scripts/run.py\ntools/x.py')
    check('§1 附件清单并入材料', 'attachments' in prompt2 and 'scripts/run.py' in prompt2)
    check('§1 无要求时不含要求段', '用户额外要求' not in sp.review_issues_prompt('sample', skill))

    try:
        sp.review_issues_prompt('sample', 'x' * 60_001)
        check('§1 超长原文拒绝', False)
    except ValueError:
        check('§1 超长原文拒绝', True)
    try:
        sp.review_issues_prompt('sample', skill, requirement='r' * 12_001)
        check('§1 超长要求拒绝', False)
    except ValueError:
        check('§1 超长要求拒绝', True)

    run_prompt = sp.case_run_prompt(skill, {'category': 'positive', 'input': '帮我审查 main.py'})
    check('§1 执行提示词含技能定义与输入', '【技能定义】' in run_prompt and '帮我审查 main.py' in run_prompt)
    check('§1 正向用例不带拒绝行', '不要强行套用' not in run_prompt)
    neg_prompt = sp.case_run_prompt(skill, {'category': 'negative', 'input': '讲个笑话'})
    check('§1 负向用例带不适用行', '不要强行套用' in neg_prompt)

    judge = sp.judge_prompt(skill, {'id': 'c1', 'category': 'negative', 'input': 'i', 'expected': '拒绝'},
                            '技能回复：不在适用范围。')
    check('§1 评审提示词三态契约', 'pass|fail|inconclusive' in judge)
    check('§1 评审提示词 negative 语义', 'negative 类用例的 pass' in judge)
    check('§1 评审提示词含实际输出', '不在适用范围' in judge)
    clipped = sp.judge_prompt(skill, {'id': 'c1', 'category': 'positive', 'input': 'i', 'expected': 'e'},
                              'y' * 200_000)
    check('§1 巨输出被裁剪', len(clipped) < 120_000)

    supp = sp.case_supplement_prompt('sample', skill, [
        {'id': 'c1', 'category': 'positive', 'input': 'i', 'expected': 'e'}])
    check('§1 补充提示词含已有 id', '已有：c1' in supp)
    check('§1 补充提示词列缺失类别', 'negative' in supp)
    check('§1 补充提示词上限', '最多 8 条' in supp)
    check('§1 补充提示词要 JSON 数组', '只返回一个 JSON 数组' in supp)
    full = sp.case_supplement_prompt('s', skill, [{'id': f'c{i}', 'category': c, 'input': 'i', 'expected': 'e'}
                                                 for i, c in enumerate(sp.CATEGORIES)])
    check('§1 全覆盖时提示兜底文案', '全覆盖则补薄弱项' in full)

    cases = [{'id': 'c1', 'category': 'positive', 'input': '审查 a.py', 'expected': '给出结论'},
             {'id': 'c2', 'category': 'negative', 'input': '闲聊', 'expected': '不触发'}]
    cost = sp.estimate_run_cost(cases, skill)
    tok_skill = estimate_tokens(skill)
    expect = sum(2 * tok_skill + estimate_tokens(c['input']) + estimate_tokens(c['expected']) for c in cases)
    check('§1 成本估算 runs=2N', cost['runs'] == 4)
    check('§1 成本估算 token 口径', cost['est_input_tokens'] == expect)
    check('§1 空用例零成本', sp.estimate_run_cost([], skill) == {'runs': 0, 'est_input_tokens': 0})

    # ---------------------------------------------------------------- §2 用例归一
    raw = [{'id': ' c1 ', 'category': 'positive', 'input': 'i', 'expected': 'e'},
           {'id': 'c1', 'category': 'negative', 'input': 'i2', 'expected': 'e2'},
           {'id': 'c3', 'category': '神仙类', 'input': 'i', 'expected': 'e'},
           {'id': '', 'category': 'positive', 'input': 'i', 'expected': 'e'},
           {'id': 'c5', 'category': 'boundary', 'input': '', 'expected': 'e'},
           'junk']
    norm = st.normalize_cases(raw)
    check('§2 归一保留合法且去重', [c['id'] for c in norm] == ['c1'])
    check('§2 归一字段 strip', norm[0]['id'] == 'c1')
    check('§2 非 list 输入 → 空表', st.normalize_cases('nope') == [])
    check('§2 validate 拒绝非 dict', not st.validate_case('x'))
    check('§2 validate 拒绝缺字段', not st.validate_case({'id': 'a', 'category': 'positive'}))
    check('§2 validate 拒绝空 expected', not st.validate_case(
        {'id': 'a', 'category': 'positive', 'input': 'i', 'expected': ' '}))

    # ---------------------------------------------------------------- §3 parse_judge
    result = st.parse_judge('```json\n{"verdict": "pass", "reason": "行为一致", "evidence": "摘录"}\n```')
    check('§3 围栏 pass 可解析', result['verdict'] == 'pass' and result['reason'] == '行为一致')
    check('§3 裸 fail 可解析', st.parse_judge('{"verdict": "fail", "reason": "r"}')['verdict'] == 'fail')
    check('§3 inconclusive 透传', st.parse_judge('{"verdict": "inconclusive"}')['verdict'] == 'inconclusive')
    bad_verdict = st.parse_judge('{"verdict": "maybe", "reason": "r"}')
    check('§3 非法 verdict → inconclusive', bad_verdict['verdict'] == 'inconclusive')
    broken = st.parse_judge('这不是 JSON' * 100)
    check('§3 非 JSON → inconclusive 不抛', broken['verdict'] == 'inconclusive' and '无法解析' in broken['reason'])
    check('§3 非解析输出截断 300', len(broken['reason']) <= 300 + len('评审输出无法解析：'))
    check('§3 None 输入不抛', st.parse_judge(None)['verdict'] == 'inconclusive')
    check('§3 数组输出不抛', st.parse_judge('[1,2]')['verdict'] == 'inconclusive')

    # ---------------------------------------------------------------- §4 目录与 id 清洗
    check('§4 危险 id 清洗无路径符', '/' not in st._sanitize_case_id('a/../b') and '\\' not in st._sanitize_case_id('a\\b'))
    check('§4 空 id 回退 case', st._sanitize_case_id('???') == 'case')
    check('§4 中文 id 保留', st._sanitize_case_id('边界-01') == '边界-01')

    with tempfile.TemporaryDirectory() as tmp:
        run_dir = st.new_run_dir(tmp, 'sample')
        check('§4 run 目录形状', 'skill-test-runs' in str(run_dir) and 'sample' in str(run_dir))
        sandbox = st.sandbox_dir(run_dir, 'c1')
        check('§4 sandbox 创建并可写', sandbox.is_dir() and sandbox.name == 'sandbox')
        check('§4 case 目录按 id 分隔', sandbox.parent.name == 'c1')
        run_dir2 = st.new_run_dir(tmp, 'sample')
        check('§4 两次 run 目录不同', run_dir2 != run_dir)

        # ---------------------------------------------------------------- §5 报告
        report = st.new_report('sample', cases)
        check('§5 报告骨架', report['finished'] is False and len(report['cases']) == 2)
        check('§5 用例初始 verdict 空', all(c['verdict'] == '' for c in report['cases']))
        check('§5 set_case_result 命中', st.set_case_result(report, 'c1', verdict='pass', reason='ok'))
        check('§5 set_case_result 未命中', not st.set_case_result(report, 'zz', verdict='pass'))
        path = st.save_report(run_dir, report)
        check('§5 报告落盘无 tmp 残留', path.exists() and not list(run_dir.glob('*.tmp')))
        loaded = st.load_report(run_dir)
        check('§5 报告读回一致', loaded['cases'][0]['verdict'] == 'pass' and loaded['name'] == 'sample')
        (run_dir / 'report.json').write_text('{bad', encoding='utf-8')
        check('§5 坏报告 → None', st.load_report(run_dir) is None)
        check('§5 缺目录 → None', st.load_report(Path(tmp) / 'nope') is None)

        st.save_report(run_dir, report)   # 恢复供 list
        empty_dir = st.report_root(tmp, 'sample') / '20990101-000000-deadbeef'
        empty_dir.mkdir(parents=True)
        newer = st.report_root(tmp, 'sample') / '29990101-000000-zzzzzzzz'   # 显式更晚时间戳，避免同秒 uuid 乱序
        newer.mkdir(parents=True)
        st.save_report(newer, report)
        reports = st.list_reports(tmp, 'sample')
        check('§5 历史新→旧', reports and reports[0] == newer)
        check('§5 空壳目录不列', empty_dir not in reports and run_dir in reports)
        check('§5 无记录 → 空表', st.list_reports(tmp, 'nope') == [])

        mixed = st.new_report('sample', cases)
        st.set_case_result(mixed, 'c1', verdict='pass')
        st.set_case_result(mixed, 'c2', verdict='running')
        counts = st.summary_counts(mixed)
        check('§5 计数含 running→pending', counts == {'total': 2, 'pass': 1, 'fail': 0, 'error': 0,
                                                       'inconclusive': 0, 'pending': 1})
        st.set_case_result(mixed, 'c2', verdict='weird')
        check('§5 未知 verdict 归 pending', st.summary_counts(mixed)['pending'] == 1)

    failed = [label for label, ok in CHECKS if not ok]
    for label, ok in CHECKS:
        if not ok:
            print('FAIL', label)
    print(f'scripts_verify_skill_testing: {len(CHECKS) - len(failed)}/{len(CHECKS)} 项通过')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
