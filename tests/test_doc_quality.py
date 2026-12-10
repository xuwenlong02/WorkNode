"""文档体检：图 / 表 / 重复 / 套话的统计与发现，以及它进提示词的方式（零 Qt、零模型）。"""
import os
import tempfile
import unittest
from pathlib import Path

from core.documents.doc_quality import inspect_file, inspect_markdown, format_report
from core.documents.doc_style import LIMITS
from core.documents.file_tasks import build_file_task_prompt, document_checks

THREE_FLOWS = '''flowchart TD
    A[getDisplayMedia → Init] --> B[SetupCapture]
    B --> C{ohosScreenCaptureAutoRotation<br/>默认 true}
    C -- true --> D[SetCanvasRotation true<br/>失败：error 日志，帧角度回退 CVO 差值]:::changed
    C -- false --> E
    K[track.applyConstraints w,h]:::trigger --> L{IsScreencast}
    L -- 是 --> M[ChangeCaptureFormat]
    R[显示旋转 OnDisplayChange] --> S[仅 info 日志<br/>画布、角度不变]:::changed
    classDef changed fill:#f6ffed
    linkStyle 0 stroke:#333'''

BEFORE_AFTER = '''flowchart LR
    subgraph before["修改前"]
        B1["Init：先按配置尺寸建 Surface"] --> B2["SetupCapture：引擎 Init"] --> B3["Start：绑定 Surface"]
    end
    subgraph after["修改后"]
        A1["SetupCapture：SetCanvasRotation → ResolveCanvasSize"] --> A2["Start：再确认 Surface 尺寸"]
    end'''


def found_in(text):
    """[(类别, 行号, 说明)]，按行号排序（同一行上的多条按出现顺序）。"""
    return [(finding.kind, finding.line, finding.detail) for finding in inspect_markdown(text).findings]


def fenced(source, language='mermaid'):
    return f'```{language}\n{source.strip()}\n```\n'


class FlowTests(unittest.TestCase):
    def test_three_unrelated_flows_in_one_diagram_are_pointed_out(self):
        found = found_in('# 标题\n\n' + fenced(THREE_FLOWS))
        kinds = [kind for kind, _, _ in found]
        self.assertEqual(kinds, ['diagram_nodes', 'diagram_parts', 'diagram_label'],
                         '10 个节点超过 diagram-design 的 9 个上限，还拼了三段流程、文字太长')
        self.assertEqual(found[1][1:], (3, '有 3 段互不相连的流程画在同一张图里 → 拆成 3 张图'))
        self.assertEqual(found[2][1], 3, '行号指向围栏起始行')
        self.assertIn(f"7 个节点的文字超过 {LIMITS['diagram_label_chars']} 个字", found[2][2])
        self.assertIn('→ 缩成短语，细节写进正文', found[2][2])
        self.assertNotIn('「SetupCapture」', found[1][2], '正好 12 个字的不算超')

    def test_a_small_connected_diagram_with_short_labels_passes(self):
        text = fenced('''flowchart LR
            采集["采集"] -->|"原始帧"| 校验["校验去重"]
            校验 -->|有效| 转换["格式转换"]
            校验 -.->|无效| 记录["错误记录"]''')
        self.assertEqual(inspect_markdown(text).findings, ())

    def test_vague_labels_and_duplicate_edges_are_pointed_out(self):
        # diagram-design：每个节点是一个独立的意思；「其他」「业务处理」说明没想清楚要画什么
        text = fenced('''flowchart LR
            输入["采集输入"] --> 业务["业务处理"]
            业务 --> 其他["其他模块"]
            业务 --> 其他
            缓存["缓存模块"] --> 网关["请求网关"]''')
        found = found_in(text)
        self.assertEqual([kind for kind, _, _ in found], ['diagram_vague', 'diagram_duplicate_edges'])
        self.assertIn('2 个节点的文字太宽泛（「业务处理」、「其他模块」）→ 写成项目里具体的模块或动作', found[0][2])
        self.assertEqual(found[1][2], '1 条重复的连线 → 两个节点之间只留一条')
        # 「缓存模块」是具体内容：只认确定的宽泛说法，不按字面猜
        concrete = fenced('flowchart LR\n    缓存["缓存模块"] --> 解码["解码处理"]')
        self.assertFalse(any(kind == 'diagram_vague' for kind, _, _ in found_in(concrete)))

    def test_arrows_with_text_pipe_labels_chains_and_invisible_links(self):
        text = fenced('''flowchart TB
            A -- 同意 --> B
            A -->|拒绝| C
            B ==> D --> E
            C -.-> E
            E ~~~ F''')
        self.assertEqual(inspect_markdown(text).findings, ())
        # 连线刚好到上限不报，多一条就报（节点数保持在限内，免得两条规则一起响）
        pairs = [(a, b) for a in range(6) for b in range(6) if a < b] + [(5, 0)]
        at_limit = 'flowchart TB\n' + '\n'.join(f'  n{a}["x{a}"] --> n{b}["x{b}"]' for a, b in pairs[:LIMITS['diagram_edges']])
        self.assertEqual(found_in(fenced(at_limit)), [])
        over = at_limit + '\n  n5["x5"] --> n1["x1"]'
        self.assertEqual([kind for kind, _, _ in found_in(fenced(over))], ['diagram_edges'])

    def test_before_after_comparison_is_not_mistaken_for_unrelated_flows(self):
        self.assertFalse(any(kind == 'diagram_parts' for kind, _, _ in found_in(fenced(BEFORE_AFTER))))

    def test_subgraph_titles_styling_and_icon_nodes_are_not_counted_as_labels(self):
        text = fenced('''flowchart LR
            phone@{ icon: "lucide:smartphone", label: "手机", pos: "b", h: 64 } <-->|音频| car@{ icon: "lucide:car-front", label: "车载系统", pos: "b", h: 64 }
            subgraph NET["这是一个标题很长的分组名称，不应该当成节点文字来统计"]
                router["路由器"] --> cloud["云端 API"]
            end
            phone <--> router
            style NET fill:#eff6ff''')
        report = inspect_markdown(text)
        self.assertEqual((report.diagrams, report.findings), (1, ()))

    def test_node_limit_comes_from_one_place(self):
        chain = lambda count: 'flowchart TB\n' + '\n'.join(f'  n{i}["节点{i}"] --> n{i + 1}' for i in range(count - 1))
        self.assertEqual(found_in(fenced(chain(LIMITS['diagram_nodes']))), [])
        over = found_in(fenced(chain(LIMITS['diagram_nodes'] + 1)))
        self.assertEqual([kind for kind, _, _ in over], ['diagram_nodes'], '节点数超限、连线数还在限内：只报节点数')


class SequenceAndStateTests(unittest.TestCase):
    def test_sequence_diagram_counts_participants_and_messages_ignoring_keywords(self):
        messages = ''.join(f'    Phone->>Car: 消息{i}\n' for i in range(LIMITS['sequence_messages']))
        text = fenced('sequenceDiagram\n    actor User as 用户\n    title 发现设备\n'
                      '    participant Phone as 手机\n    participant Car as 车载系统\n' + messages
                      + '    Note over Phone,Car: 提示\n    alt 已连接\n        Car-->>Phone: 就绪\n    end')
        self.assertEqual(found_in(text), [
            ('sequence_messages', 1, f"{LIMITS['sequence_messages'] + 1} 条消息（上限 {LIMITS['sequence_messages']}）")])
        crowd = ''.join(f'    P{i}->>Car: 消息\n' for i in range(LIMITS['sequence_participants']))
        self.assertIn(('sequence_actors', 1, f"{LIMITS['sequence_participants'] + 1} 个参与方（上限 {LIMITS['sequence_participants']}）"),
                      found_in(fenced('sequenceDiagram\n' + crowd)))
        small = fenced('sequenceDiagram\n    A->>B: 请求\n    B-->>A: 响应\n    Note over A,B: 说明')
        self.assertEqual(inspect_markdown(small).findings, ())

    def test_state_diagram_counts_states_not_the_start_marker(self):
        transitions = ''.join(f'    S{i} --> S{i + 1}: 事件{i}\n' for i in range(LIMITS['states']))
        over = fenced('stateDiagram-v2\n    [*] --> S0\n' + transitions + f'    S{LIMITS["states"]} --> [*]')
        self.assertEqual(found_in(over), [('states', 1, f"{LIMITS['states'] + 1} 个状态（上限 {LIMITS['states']}）")])
        small = fenced('stateDiagram-v2\n    [*] --> 空闲\n    空闲 --> 共享中: 开始共享\n    共享中 --> 空闲: 停止\n    空闲 --> [*]')
        self.assertEqual(inspect_markdown(small).findings, ())


class ProseTests(unittest.TestCase):
    PARAGRAPH = '录屏画布在启动共享时一次性确定，之后不再随手机旋转而改变，接收端按普通正向视频显示即可。'
    OTHER = '横屏启动时先按配置尺寸创建 Surface，再把它绑定给引擎；这一步发生在采集资源创建之前。'
    REPEAT = '中途调用 applyConstraints 调整分辨率时，只有码流尺寸会变化，画布本身保持不变。'

    def test_identical_paragraphs_and_repeated_sentences_are_reported_with_lines(self):
        text = ('# 方案\n\n## 1. 背景与问题\n\n' + self.PARAGRAPH + '\n\n' + self.OTHER + '\n\n' + self.REPEAT + '\n\n'
                '## 2. 设计\n\n- ' + self.PARAGRAPH + '\n\n' + self.REPEAT + ' 这一点在验收时核对。\n\n'
                '## 3. 验证\n\n' + self.REPEAT + '验证时重点看这一项。\n')
        report = inspect_markdown(text)
        self.assertEqual((report.lines, report.headings, report.chars), (len(text.splitlines()), 4, len(text)))
        found = [(finding.kind, finding.line) for finding in report.findings]
        self.assertEqual(found, [('duplicate_paragraph', 13), ('repeated_sentence', 15)],
                         '整段重复的只报段落、不再逐句再报；同一句出现在不同段落里才报句子')
        listed = format_report(report, '方案.md')
        self.assertIn(f'方案.md：{report.lines} 行 / {report.chars} 字，标题 4 个，表格 0 个，图 0 张。', listed)
        self.assertIn('段落原样重复（共 2 处，首次在 L5）：', listed)
        self.assertIn('同一句话出现 3 次（L9、L15、L19）：', listed)

    def test_fillers_summary_sections_and_duplicate_numbering(self):
        text = ('## 1. 概述\n\n随着互联网技术的不断发展，综上所述，方案可行。值得注意的是这一点。\n\n'
                '综上所述，再做一次。\n\n## 2. 设计\n\n正文。\n\n## 2. 设计（续）\n\n正文二。\n\n'
                '## 3.2 整体流程\n\n## 3.2 改动一\n\n## 4. 总结\n\n重复前面的话。\n')
        found = found_in(text)
        self.assertIn(('filler', 3, '「综上所述」出现 2 次（L3、L5）'), found)
        self.assertIn(('filler', 3, '「随着…的发展」这类句式出现 1 次（L3）'), found)
        self.assertIn(('filler', 3, '「值得注意的是」出现 1 次（L3）'), found)
        self.assertIn(('heading_number', 11, '章节编号 2 出现 2 次（L7、L11）'), found)
        self.assertIn(('heading_number', 17, '章节编号 3.2 出现 2 次（L15、L17）'), found)
        self.assertIn(('summary_section', 19, '「4. 总结」一节：确认它给出了正文没有的结论，否则删除'), found)
        self.assertFalse(any(kind == 'summary_section' and line == 1 for kind, line, _ in found), '「概述」不算总结')

    def test_code_blocks_and_tables_are_not_read_as_prose(self):
        text = ('```text\n综上所述，综上所述\n| a | b |\n|---|---|\n```\n'
                '```mermaid\nflowchart TB\n    A --> B\n```\n'
                '```python\n# 这不是标题\nprint("综上所述")\n```\n\n'
                '| 项目 | 值 | 备注 |\n|---|---|---|\n| a | 1 | x |\n| b | 2 | y |\n| c | 3 | z |\n\n'
                '| 只有 | 两行 |\n|---|---|\n| a | 1 |\n| b | 2 |\n')
        report = inspect_markdown(text)
        self.assertEqual((report.diagrams, report.tables, report.headings), (1, 2, 0))
        self.assertEqual(found_in(text), [('table_small', 21, '表格只有 2 行数据：可以写成一句话或列表')])
        self.assertEqual(inspect_markdown('正文。\n').findings, ())
        self.assertIn('没有发现重复或超限的图表', format_report(inspect_markdown('正文。\n'), '短.md'))

    def test_too_many_diagrams_and_untyped_fences(self):
        small = fenced('flowchart LR\n    A["开始"] --> B["结束"]')
        text = small * LIMITS['document_diagrams'] + '```\nsequenceDiagram\n    A->>B: 请求\n```\n'
        report = inspect_markdown(text)
        self.assertEqual(report.diagrams, LIMITS['document_diagrams'] + 1)
        self.assertEqual(found_in(text), [('diagram_count', 1, f'全文 {report.diagrams} 张图（通常 1–3 张）：检查有没有可以用一句话或一张表代替的')])


class PromptIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='wb-doc-check-')
        self.addCleanup(self.folder.cleanup)

    def write(self, name, text):
        path = os.path.join(self.folder.name, name)
        Path(path).write_text(text, encoding='utf-8')
        return path

    def test_non_markdown_or_missing_files_are_not_inspected(self):
        self.assertIsNone(inspect_file(self.write('说明.docx', 'x')))
        self.assertIsNone(inspect_file(os.path.join(self.folder.name, '不存在.md')))
        self.assertIsNone(inspect_file(self.write('空.md', '  \n')))
        self.assertEqual(document_checks([self.write('说明.docx', 'x')]), '')

    def test_file_task_prompt_carries_the_style_rules_and_the_check_of_existing_documents(self):
        bloated = self.write('报告.md', '# 报告\n\n综上所述，可行。综上所述，仍可行。\n\n' + fenced(THREE_FLOWS))
        prompt = build_file_task_prompt(self.folder.name, '把第二章的接口名改成 X', [bloated])
        self.assertIn('## 写作与配图规范', prompt)
        self.assertIn('### 修改既有文档', prompt)
        self.assertNotIn('精简这份文档', prompt, '没要求瘦身时不追加精简清单')
        self.assertIn('## 文档体检（宿主自动统计，供参考）', prompt)
        self.assertIn('按规则数出来的线索（判断后再改，不要求全部处理）：', prompt)
        self.assertIn('报告.md：', prompt)
        self.assertIn('3 段互不相连的流程', prompt)
        self.assertIn('「综上所述」出现 2 次', prompt)
        self.assertLess(prompt.index('完成后逐文件列出实际修改和未完成项'), prompt.index('## 写作与配图规范'),
                        '写法要求放在任务约定之后')
        self.assertLess(prompt.index('## 写作与配图规范'), prompt.index('## 文档体检'))

    def test_a_diet_request_adds_the_tightening_checklist(self):
        prompt = build_file_task_prompt(self.folder.name, '这份报告太啰嗦，精简一下', [])
        self.assertIn('精简这份文档', prompt)
        self.assertNotIn('## 文档体检', prompt, '没有目标文件就没有体检')

    def test_new_files_and_office_files_get_rules_but_no_check(self):
        missing = os.path.join(self.folder.name, '新建.md')
        office = self.write('手册.docx', 'x')
        prompt = build_file_task_prompt(self.folder.name, '写一份手册', [missing, office])
        self.assertIn('## 写作与配图规范', prompt)
        self.assertNotIn('## 文档体检', prompt)

    def test_the_check_is_capped_for_long_documents_and_many_files(self):
        paragraph = lambda index: (f'第 {index} 项的说明文字需要足够长才能算作一个完整的段落，'
                                  f'这一段讲的是第 {index} 项的背景、做法和预期效果。\n\n')
        pairs = ''.join(paragraph(index) * 2 for index in range(14))
        text = document_checks([self.write('长.md', '# 长\n\n' + pairs)])
        self.assertEqual(text.count('段落原样重复'), 12)
        self.assertIn('- （另有 2 条，处理时按同样标准检查全文）', text)
        files = [self.write(f'文档{index}.md', f'# 文档{index}\n\n正文。') for index in range(9)]
        text = document_checks(files)
        self.assertEqual(text.count('行 /'), 6)
        self.assertNotIn('文档6.md', text)


if __name__ == '__main__':
    unittest.main()
