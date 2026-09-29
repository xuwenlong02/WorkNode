# -*- coding: utf-8 -*-
"""core/skill_issues 验证：审查解析/锚点定位/补丁应用/静态结构化/外部映射/落盘往返。

纯 Python 零 Qt，临时目录跑真实文件 IO。
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import skill_issues as si
from core.skill_authoring import static_report

CHECKS = []


def check(label, cond):
    CHECKS.append((label, bool(cond)))


def make_skill_md(name='sample'):
    return (f'---\nname: {name}\ndescription: 测试技能\n---\n\n'
            '## 触发条件\n\n用户要求审查代码时触发。\n\n## 输入约束\n\n输入必须是文件路径。\n\n'
            '## 失败与恢复\n\n读取失败时立即停止并报告。\n\n## 验证步骤\n\n复查结论与证据。\n')


def review_json(items, note=''):
    payload = {'issues': items}
    if note:
        payload['note'] = note
    return json.dumps(payload, ensure_ascii=False)


def item(severity='严重', anchor='用户要求审查代码时触发。', problem='触发条件过于宽泛', section='触发条件',
         suggestions=None):
    data = {'severity': severity, 'anchor': anchor, 'problem': problem, 'section': section,
            'evidence': '证据文本'}
    if suggestions is not None:
        data['suggestions'] = suggestions
    return data


def main():
    skill = make_skill_md()

    # ---------------------------------------------------------------- §1 parse_review_issues
    issues, note = si.parse_review_issues('```json\n' + review_json([item()]) + '\n```', skill)
    check('§1 围栏 JSON 可解析', len(issues) == 1)
    check('§1 中文严重度映射为 high', issues[0].severity == 'high')
    check('§1 解析时即算 span', issues[0].span == (skill.find('用户要求审查代码时触发。'),) + (skill.find('用户要求审查代码时触发。') + 12,))
    check('§1 evidence 保留', issues[0].evidence == '证据文本')

    issues, _ = si.parse_review_issues(review_json([item(severity='警告')]), skill)
    check('§1 警告→medium', issues[0].severity == 'medium')
    issues, _ = si.parse_review_issues(review_json([item(severity='low')]), skill)
    check('§1 英文 low→low', issues[0].severity == 'low')

    issues, note = si.parse_review_issues(review_json([item(severity='未知级别')]), skill)
    check('§1 未知严重度丢弃', issues == [])
    check('§1 丢弃记入 note', '丢弃 1 条' in note)

    issues, note = si.parse_review_issues(review_json([
        {'severity': '严重', 'anchor': '', 'problem': 'x'}, {'severity': '严重', 'anchor': 'a', 'problem': ''},
        '不是dict', item()]), skill)
    check('§1 缺 anchor/problem/坏条目丢弃只剩 1', len(issues) == 1)
    check('§1 坏条目计数 3', '丢弃 3 条' in note)

    issues, note = si.parse_review_issues(review_json([item(), item()]), skill)
    check('§1 同 (anchor, problem) 去重', len(issues) == 1 and '丢弃 1 条' in note)

    issues, note = si.parse_review_issues(review_json(
        [item(problem=f'问题{i}', anchor=f'用户要求审查代码时触发。{i}') for i in range(15)]), skill)
    check('§1 上限 12 条', len(issues) == si.MAX_ISSUES == 12)
    check('§1 超限计数 3', '丢弃 3 条' in note)

    issues, _ = si.parse_review_issues(review_json([
        item(severity='建议', problem='低', anchor='输入必须是文件路径。11'),
        item(problem='高', anchor='用户要求审查代码时触发。22')]), skill)
    check('§1 按严重度排序重编号', [i.problem for i in issues] == ['高', '低'] and issues[0].issue_id == 'ISS-001')

    issues, _ = si.parse_review_issues(review_json([item(suggestions=[
        {'label': '收紧', 'new_text': '仅审查 Python。', 'note': '收窄范围'},
        {'label': '坏建议', 'note': '缺 new_text'}])]), skill)
    check('§1 建议解析 + 坏建议跳过', len(issues[0].suggestions) == 1
          and issues[0].suggestions[0].new_text == '仅审查 Python。')

    issues, note = si.parse_review_issues('这不是 JSON', skill)
    check('§1 非 JSON → 空 + note', issues == [] and '无法解析' in note)
    issues, note = si.parse_review_issues('{"note": "x"}', skill)
    check('§1 缺 issues → 空 + note', issues == [] and '缺少 issues' in note)
    issues, note = si.parse_review_issues(review_json([item()], note='模型备注'), skill)
    check('§1 数据 note 保留', note.startswith('模型备注'))

    issues, _ = si.parse_review_issues(review_json([item(anchor='原文中不存在的锚点片段……')]), skill)
    check('§1 锚点未命中 → span None', issues[0].span is None)

    # ---------------------------------------------------------------- §2 locate_anchor
    span = si.locate_anchor(skill, '用户要求审查代码时触发。')
    check('§2 唯一精确命中', span is not None and skill[span[0]:span[1]] == '用户要求审查代码时触发。')

    text = '## A\n\n重复片段重复片段重复片段。\n\n## B\n\n重复片段重复片段重复片段。\n'
    check('§2 多命中无 section → None', si.locate_anchor(text, '重复片段重复片段重复片段。') is None)
    anchor_dup = '重复片段重复片段重复片段。'
    hit_b = text.rfind(anchor_dup)
    check('§2 多命中 + section 限定', si.locate_anchor(text, anchor_dup, 'B') == (hit_b, hit_b + len(anchor_dup)))
    check('§2 多命中 + 不存在 section → None', si.locate_anchor(text, '重复片段重复片段重复片段。', 'C') is None)

    indented = '步骤一：\n    先读取文件，\n    再解析内容。\n'
    span = si.locate_anchor(indented, '先读取文件， 再解析内容。')
    check('§2 空白归一化回退命中', span is not None and indented[span[0]:span[1]] == '先读取文件，\n    再解析内容。')

    dup_ws = '字段一\t字段二字段三 一\n字段一\t字段二字段三 二\n'
    check('§2 归一化回退多命中 → None', si.locate_anchor(dup_ws, '字段一 字段二字段三') is None)
    check('§2 锚点过短 → None', si.locate_anchor(skill, '太短') is None)
    check('§2 锚点过长 → None', si.locate_anchor(skill, 'x' * 601) is None)

    bounds = si._section_bounds(skill, '触发条件')
    check('§2 小节区间止于下一标题', bounds is not None and '输入约束' not in skill[bounds[0]:bounds[1]])
    check('§2 不存在的 section → None', si._section_bounds(skill, '不存在') is None)

    # ---------------------------------------------------------------- §3 apply_patches
    issues, _ = si.parse_review_issues(review_json([item(suggestions=[
        {'label': '收紧', 'new_text': '用户要求审查 Python 代码时触发。'}])]), skill)
    new_md, applied, conflicts = si.apply_patches(skill, issues, {'ISS-001': {'action': 'accept', 'suggestion': 0}})
    check('§3 accept 应用建议文本', applied == ['ISS-001'] and 'Python 代码时触发' in new_md
          and '用户要求审查代码时触发。' not in new_md)

    new_md, applied, _ = si.apply_patches(skill, issues, {'ISS-001': {'action': 'modify', 'text': '自定义替换文本。'}})
    check('§3 modify 应用自定义文本', applied == ['ISS-001'] and '自定义替换文本。' in new_md)

    two = si.parse_review_issues(review_json([
        item(problem='P1', anchor='用户要求审查代码时触发。', suggestions=[{'label': 'a', 'new_text': 'AAAA触发。'}]),
        item(problem='P2', anchor='输入必须是文件路径。', suggestions=[{'label': 'b', 'new_text': 'BBBB路径。'}],
             severity='警告', section='输入约束')]), skill)[0]
    new_md, applied, conflicts = si.apply_patches(skill, two, {
        'ISS-001': {'action': 'accept', 'suggestion': 0}, 'ISS-002': {'action': 'accept', 'suggestion': 0}})
    check('§3 两条互不重叠都应用', applied == ['ISS-001', 'ISS-002'] and 'AAAA触发。' in new_md and 'BBBB路径。' in new_md)
    check('§3 applied 按原文位置升序', conflicts == [])

    overlap_anchor = '用户要求审查代码时触发。\n\n## 输入约束\n\n输入必须是文件路径。'
    # 构造重叠：两条 issue 的锚点区间相交（同锚 + 建议改写后第二条定位区间跨入第一条）
    a = si.Issue('ISS-001', 'high', '', overlap_anchor, None, 'P1', '', [si.Suggestion('a', '替换一')], 'ai')
    b = si.Issue('ISS-002', 'high', '', '审查代码时触发。', None, 'P2', '', [si.Suggestion('b', '替换二')], 'ai')
    b_anchor_span = si.locate_anchor(skill, '审查代码时触发。')
    # 让 ISS-002 的补丁区间覆盖 ISS-001 区间的中段：直接用 modify 覆盖更大区间
    new_md, applied, conflicts = si.apply_patches(skill, [a, b], {
        'ISS-001': {'action': 'accept', 'suggestion': 0},
        'ISS-002': {'action': 'modify', 'text': 'X'}})
    # a 的锚点在 skill 中唯一命中；b 的锚点 '审查代码时触发。'（8字）落在 a 区间内部 → 重叠
    check('§3 区间重叠双双冲突', applied == [] and len(conflicts) == 2 and new_md == skill)

    edited = skill.replace('用户要求审查代码时触发。', '已被人改过的句子……')
    _, applied2, conflicts2 = si.apply_patches(edited, issues, {'ISS-001': {'action': 'accept', 'suggestion': 0}})
    check('§3 脏源锚点失效 → 冲突行', applied2 == [] and '锚点未在当前原文命中' in conflicts2[0])
    check('§3 未知 issue_id 被忽略', si.apply_patches(skill, issues, {'ISS-404': {'action': 'accept', 'suggestion': 0}})[1] == [])
    check('§3 忽略动作不应用', si.apply_patches(skill, issues, {'ISS-001': {'action': 'ignore'}})[1] == [])
    check('§3 accept 越界建议索引不应用', si.apply_patches(skill, issues, {'ISS-001': {'action': 'accept', 'suggestion': 9}})[1] == [])

    # ---------------------------------------------------------------- §4 static_issues / static_report 回归
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / 'sample'
        folder.mkdir()
        (folder / 'SKILL.md').write_text(make_skill_md(), encoding='utf-8')
        (folder / 'skill-tests.json').write_text(
            json.dumps([{'id': 'c1', 'category': 'positive', 'input': 'i', 'expected': 'e'}]), encoding='utf-8')
        (folder / 'broken.py').write_text('def broken(', encoding='utf-8')
        (folder / '.hidden.py').write_text('def broken(', encoding='utf-8')
        issues, checked = si.static_issues_with_checked('sample', folder)
        high = [i for i in issues if i.severity == 'high']
        low = [i for i in issues if i.severity == 'low']
        check('§4 broken.py 语法问题为 high', any(i.file == 'broken.py' and i.line >= 1 for i in high))
        check('§4 隐藏文件未检查', '.hidden.py' not in checked and not any(i.file == '.hidden.py' for i in issues))
        check('§4 已检查附件清单含 broken.py', 'broken.py' in checked)
        check('§4 覆盖建议为 low', any('未覆盖' in i.problem for i in low))

        report = static_report('sample', folder)
        check('§4 static_report 回归：附件名可见', 'broken.py' in report)
        check('§4 static_report 回归：未运行声明', '没有运行' in report)

        issues2 = si.static_issues('sample', folder, draft=type('D', (), {'name': 'sample', 'skill_md': '无', 'cases': []})())
        check('§4 缺 frontmatter 为 high', any('frontmatter' in i.problem and i.severity == 'high' for i in issues2))
        check('§4 空用例为 high 错误', any('至少需要一条测试用例' in i.problem and i.severity == 'high' for i in issues2))

    # ---------------------------------------------------------------- §5 code_severity / findings_to_issues
    check('§5 F821→high', si.code_severity('F821') == 'high')
    check('§5 F811→high', si.code_severity('F811') == 'high')
    check('§5 E9→high', si.code_severity('E999') == 'high')
    check('§5 E501→medium', si.code_severity('E501') == 'medium')
    check('§5 W291→medium', si.code_severity('W291') == 'medium')
    check('§5 C0301→low', si.code_severity('C0301') == 'low')
    check('§5 R1705→low', si.code_severity('R1705') == 'low')
    check('§5 SC2086→medium', si.code_severity('SC2086') == 'medium')
    check('§5 空 code→medium', si.code_severity('') == 'medium')

    found = si.findings_to_issues([
        {'file': 'scripts/run.py', 'line': 12, 'code': 'F821', 'message': "Undefined name 'x'"},
        {'file': 'a.py', 'line': 3, 'code': 'E501', 'message': 'line too long'},
        {'file': 'b.py', 'line': 0, 'code': '', 'message': ''},
        'junk'], 'ruff')
    check('§5 findings→issues 数量', len(found) == 2)
    check('§5 source 标记 external:ruff', all(i.source == 'external:ruff' for i in found))
    check('§5 file/line 保留', found[0].file == 'scripts/run.py' and found[0].line == 12)
    check('§5 问题文本带 code 前缀', found[0].problem.startswith('F821:'))

    # ---------------------------------------------------------------- §6 审查 run 落盘
    with tempfile.TemporaryDirectory() as tmp:
        parsed = si.parse_review_issues(review_json([item(suggestions=[
            {'label': '收紧', 'new_text': '仅审查 Python。'}])]), skill)[0]
        run = si.new_review_run('sample', skill, requirement='收紧触发', issues=parsed, note='n')
        path = si.save_review_run(tmp, 'sample', run)
        check('§6 run 文件落盘且无 tmp 残留', path.exists() and not list(path.parent.glob('*.tmp')))
        payload, _ = si.load_latest_review_run(tmp, 'sample')
        check('§6 最近 run 可读回', payload is not None and payload['name'] == 'sample')
        check('§6 payload 不含 span', all('span' not in i for i in payload['issues']))

        rebuilt = si.issues_from_payload(payload, skill)
        check('§6 重建 Issue 并重算 span', bool(rebuilt) and rebuilt[0].span is not None
              and rebuilt[0].suggestions[0].new_text == '仅审查 Python。')
        rebuilt2 = si.issues_from_payload(payload, '完全不同的文本……')
        check('§6 换文本后 span 未命中', bool(rebuilt2) and rebuilt2[0].span is None)

        # 第二份 run 落盘后，把「最新」那份写坏 → 回退到第一份。
        # 「收紧触发」那份改名成明确更早的时间戳：同秒内 ts-uuid8 文件名排序随机，勿依赖。
        path.rename(path.parent / '20000101-000000-old000001.json')
        si.save_review_run(tmp, 'sample', si.new_review_run('sample', skill))
        _, latest_path = si.load_latest_review_run(tmp, 'sample')
        latest_path.write_text('{bad json', encoding='utf-8')
        payload, _ = si.load_latest_review_run(tmp, 'sample')
        check('§6 坏 run 跳过回退上一份', payload is not None and payload.get('requirement') == '收紧触发')
        payload, _ = si.load_latest_review_run(tmp, 'nope')
        check('§6 无 run → None', payload is None)

    # ---------------------------------------------------------------- §7 健康徽章
    check('§7 无健康数据 → grey', si.health_badge(None, skill) == 'grey')
    health = si.build_health(skill_md=skill)
    check('§7 全零 → green', si.health_badge(health, skill) == 'green')
    check('§7 sha 过期 → grey', si.health_badge(health, skill + '改动') == 'grey')
    for field in ('static_errors', 'review_high', 'test_failed'):
        check(f'§7 {field} → red', si.health_badge(si.build_health(skill_md=skill, **{field: 1}), skill) == 'red')
    for field in ('static_warnings', 'review_medium', 'external_high'):
        check(f'§7 {field} → orange', si.health_badge(si.build_health(skill_md=skill, **{field: 2}), skill) == 'orange')
    with tempfile.TemporaryDirectory() as tmp:
        saved = si.save_health(tmp, 'sample', si.build_health(skill_md=skill, review_high=1))
        loaded = si.load_health(tmp, 'sample')
        check('§7 健康 JSON 往返', saved.exists() and loaded['review_high'] == 1
              and si.health_badge(loaded, skill) == 'red')
        (si.health_path(tmp, 'sample')).write_text('{bad', encoding='utf-8')
        check('§7 坏健康文件 → None', si.load_health(tmp, 'sample') is None)

    failed = [label for label, ok in CHECKS if not ok]
    for label, ok in CHECKS:
        if not ok:
            print('FAIL', label)
    print(f'scripts_verify_skill_issues: {len(CHECKS) - len(failed)}/{len(CHECKS)} 项通过')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
