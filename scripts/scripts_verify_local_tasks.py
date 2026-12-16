# -*- coding: utf-8 -*-
"""验证：本地执行任务（`- ()` 小括号家族）—— 解析/写回/AI 剔除/渲染/执行链。

方案②（用户拍板「按默认选择来做」）：小括号里放**状态字符**（`-( )` → `-(▶)`
→ `-(✓)`，五态/别名与中括号完全一致、写状态不换括号），**整条不提交给 AI**
（用户原话「小括号就不要交给AI了。提供一个按钮执行就行了」）——卡片上的
「▶ 本地执行」按钮由宿主按顺序串行跑正文里的 exec 围栏，全部跑完写回 `-(✓)`。

九段（零 WebEngine；preview 用 __new__ 桩，照 scripts_verify_task_states.py 先例）：
1. `()` 解析（五态/别名/local 标记/纯 local 章节/围栏内不算）
2. 写回保括号形态 + keepends（LF/CRLF/EOF 三连）
3. tasks_for_ai 剔除与剥净（本地整条剔除；@FLOW/flowchart_ai/flow_status 剥净；
   普通任务正文逐字节不变）
4. 渲染（徽章/按钮有无/选择器契约）+ builtins 与 markdown_preview 双文件同构
5. extract_exec_fences（别名映射/保序/OUT: 剥除/容器跳过/未闭合到 EOF）
6. 执行链源码断言（按钮 → task_run_requested → 面板链 → 预览内部执行
   run_exec_internal 的真实退出码回执；gen 守卫防重启链后旧回执虚假推进；
   TerminalWidget 本体一行不改——direct_command_finished 仍在但链不再接线）
7. 插件模板含 `- ()` 示例行
8. goal 回归（两任务同绑：带 T2 标题拿 T2、空标题拿首个、非空未命中落 ③ 不回退）
9. 小括号任务的清单物化（真机 bug：`- (▶)` 点 ▶ 后 flow_status 插不进去——
   insert_flow_state_fence 追踪当前任务曾用 parse_task_line 中括号-only）
"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 标签里带 ▶/✓/🤖 等状态字符，GBK 控制台会 UnicodeEncodeError——统一转 UTF-8 输出
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

PASSED = 0
FAILED = 0


def check(label: str, cond: bool, detail: str = "") -> None:
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


def read(rel: str) -> str:
    return open(
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     *rel.split("/")),
        encoding="utf-8",
    ).read()


from core.md_plugins import task_list as tl
from core.md_plugins.exec_fences import EXEC_TERMINAL_ALIASES, extract_exec_fences, strip_out_lines
from core.md_plugins.flowchart_ai import build_flow_state_fence, default_flow_state_entries, find_flow_state, insert_flow_state_fence, parse_flowchart_fences, resolve_pipeline_goal
from core.ai_module.task_prompt import tasks_for_ai
import core.md_plugins.builtins as bi
from ui.widgets import markdown_preview as mp

print("=" * 70)
print("1. `()` 解析（五态/别名/local 标记/纯 local 章节/围栏内不算）")
print("=" * 70)
md_states = (
    "#### 任务\n"
    "- ( ) A-pending\n"
    "- (▶) B-prog\n"
    "- (~) C-prog2\n"
    "- (🤖) D-ai\n"
    "- (✓) E-done\n"
    "- (x) F-done2\n"
    "- (!) G-blocked\n"
)
_tasks = tl.parse_task_sections(md_states)
got = {t.title.split("-")[0]: (t.status, t.local) for t in _tasks}
check("五态解析：空括号=未解决", got["A"] == ("pending", True), str(got))
check("五态解析：▶=进行中+local", got["B"] == ("in_progress", True))
check("五态解析：~ 别名", got["C"] == ("in_progress", True))
check("五态解析：🤖=AI完成+local", got["D"] == ("ai_done", True))
check("五态解析：✓=已完成+local", got["E"] == ("done", True))
check("五态解析：x 别名", got["F"] == ("done", True))
check("五态解析：!=阻塞+local", got["G"] == ("blocked", True))
check("全部条目 local=True", all(t.local for t in _tasks))
# 非状态字符不是任务；纯 local 章节也要成立（否则整段漏成正文）
check("非状态字符不算任务",
      tl.parse_task_sections("#### 任务\n- (待办) X\n") == [])
check("纯 local 章节成立（无中括号条目）",
      [t.title for t in tl.parse_task_sections("#### 任务\n- ( ) 甲\n\n  正文\n")] == ["甲"])
check("`*` 前缀也认", tl.match_task_item("* ( ) X") is not None)
check("match_task_item 判型 API 公开",
      tl.match_task_item("- ( ) X").re is tl._LOCAL_TASK_ITEM_RE
      and tl.match_task_item("- [ ] X").re is tl._TASK_ITEM_RE)
# 围栏内的 `- ( )` 不算任务（正文/清单里的字面文本）
_md_fence = "#### 任务\n- ( ) 真\n\n  ```gitbash\n  - ( ) 代码里的假任务\n  ```\n"
_t = tl.parse_task_sections(_md_fence)
check("代码围栏内的 `- ( )` 不算任务",
      [t.title for t in _t] == ["真"] and "代码里的假任务" in _t[0].body)
# tasklist 围栏载体里的 local 条目同样解析
_tl_fence = "````tasklist { name: \"清单\" }\n- ( ) 本地项\n- [ ] AI 项\n````"
_tl_tasks = tl.parse_tasklist_fences(_tl_fence)
check("```tasklist``` 载体里 local 标记传递",
      [(t.title, t.local) for t in _tl_tasks] == [("本地项", True), ("AI 项", False)],
      str([(t.title, t.local) for t in _tl_tasks]))
# 第六状态彻底删除（方案②：括号内是五态字符本身，无独立 status）
check("STATUS_LOCAL 已删（无第六状态）", not hasattr(tl, "STATUS_LOCAL"))

print("=" * 70)
print("2. 写回保括号形态 + keepends")
print("=" * 70)
check("写状态不换括号：( ) → (▶)", tl.replace_task_mark("- ( ) T", "in_progress") == "- (▶) T")
check("写状态不换括号：(x) → (✓)", tl.replace_task_mark("- (x) T", "done") == "- (✓) T")
check("写状态不换括号：(▶) → ( )", tl.replace_task_mark("- (▶) T", "pending") == "- ( ) T")
check("写状态不换括号：中括号仍是中括号",
      tl.replace_task_mark("- [▶] T", "done") == "- [✓] T")
check("非任务行原样返回", tl.replace_task_mark("- 普通行", "done") == "- 普通行")
# keepends 三连（LF / CRLF / 无末尾换行）——本地执行链每步写两次，吃换行=脏 diff
_lf = "# s\n\n```tasklist { name: \"T\" }\n- ( ) a\n```\n"
check("LF：写回只改目标行、保末尾换行",
      tl.toggle_task_status_in_text(_lf, "a", "in_progress")
      == "# s\n\n```tasklist { name: \"T\" }\n- (▶) a\n```\n")
_crlf = "# s\r\n\r\n```tasklist { name: \"T\" }\r\n- ( ) a\r\n```\r\n"
check("CRLF：行尾逐字保留",
      tl.toggle_task_status_in_text(_crlf, "a", "done")
      == "# s\r\n\r\n```tasklist { name: \"T\" }\r\n- (✓) a\r\n```\r\n")
_eof = "# s\n\n```tasklist { name: \"T\" }\n- ( ) a\n```"
check("EOF：无末尾换行不凭空补",
      tl.toggle_task_status_in_text(_eof, "a", "done")
      == "# s\n\n```tasklist { name: \"T\" }\n- (✓) a\n```")
check("未命中原样返回",
      tl.toggle_task_status_in_text(_lf, "不存在", "done") == _lf)

print("=" * 70)
print("3. tasks_for_ai：剔除与剥净（AI 投递唯一入口）")
print("=" * 70)
_md_mix = (
    "#### 任务列表\n"
    "- [ ] 普通任务\n\n  普通正文一段\n\n"
    "- ( ) 本地任务\n\n  ```gitbash\n  npm run build\n  ```\n\n"
    "- [ ] 流程任务\n\n  @FLOW 适配测试流程\n\n  流程任务的补充说明\n\n"
    "  ```flow_status { name: \"适配测试流程\", task: \"流程任务\" }\n  - [ ] 适配补全\n  ```\n"
    "```flowchart_ai { name: \"适配测试流程\" }\n[ ] 适配补全: 内容\n```\n"
)
_ai = tasks_for_ai(_md_mix)
_titles = [t.title for t in _ai]
check("本地任务整条剔除（连标题都不给）", "本地任务" not in _titles, str(_titles))
check("普通/流程任务保留", _titles == ["普通任务", "流程任务"], str(_titles))
_flow_t = next(t for t in _ai if t.title == "流程任务")
check("@FLOW 行整行剥离", "@FLOW" not in _flow_t.body, _flow_t.body)
check("flow_status 清单围栏剥净", "flow_status" not in _flow_t.body
      and "适配补全" not in _flow_t.body, _flow_t.body)
check("流程围栏外的正文保留", "流程任务的补充说明" in _flow_t.body, _flow_t.body)
# 普通任务正文逐字节不变（tasks_for_ai 不得顺手改写无关内容）
_plain = next(t for t in _ai if t.title == "普通任务")
_plain_raw = tl.parse_task_sections(_md_mix)[0]
check("普通任务正文逐字节不变", _plain.body == _plain_raw.body)
# 文档级 flowchart_ai 定义在任务之外 → 不影响任务清单本身
check("全部本地：tasks_for_ai 返回空",
      tasks_for_ai("#### 任务\n- ( ) A\n- (✓) B\n") == [])

print("=" * 70)
print("4. 渲染：徽章/按钮/选择器契约 + 双文件同构")
print("=" * 70)
_md_card = (
    "#### 任务\n"
    "- ( ) 有命令的本地任务\n\n  ```gitbash\n  npm install\n  ```\n\n"
    "- ( ) 没命令的本地任务\n\n  纯文字\n\n"
    "- [ ] AI 任务\n"
)
# 4a. builtins（```tasklist``` 围栏插件路径；body 是原文，按钮判定直接可用）
_bi_html = bi.build_tasklist_html(tl.parse_task_sections(_md_card), heading_text="任务")
check("builtins：本地徽章", "task-local-badge" in _bi_html and "💻 本地执行" in _bi_html)
check("builtins：有 exec 围栏才有按钮",
      'class="local-run-btn" data-task-title="有命令的本地任务"' in _bi_html
      and 'data-task-title="没命令的本地任务"' not in _bi_html, _bi_html[:400])
check("builtins：选择器契约（task-item/select/details）",
      'class="task-item task-status-pending" data-title=' in _bi_html
      and 'select class="task-toggle"' in _bi_html
      and 'details class="task-item-body" open>' in _bi_html)
check("builtins：无第六状态选项/类",
      '<option value="local">' not in _bi_html and "task-status-local" not in _bi_html)
# 4b. markdown_preview（`####` 旧路径；token 化正文 → 按钮判定用 raw_section 原文）
_m = mp.MarkdownPreview.__new__(mp.MarkdownPreview)
_m.web = None
_mp_html = _m._build_task_list_html(
    tl.parse_task_sections(_md_card), {}, heading_text="任务", raw_section=_md_card)
check("preview：本地徽章", "task-local-badge" in _mp_html)
check("preview：有 exec 围栏才有按钮",
      'data-task-title="有命令的本地任务"' in _mp_html
      and 'data-task-title="没命令的本地任务"' not in _mp_html)
check("preview：无 raw_section 时按钮判定无原料（不渲染、不崩）",
      "local-run-btn" not in _m._build_task_list_html(
          tl.parse_task_sections(_md_card), {}, heading_text="任务"))
# 4c. 双文件同构：按钮 HTML 由同一函数产出（勿两处手写）
_bi_src = read("core/md_plugins/builtins.py")
_mp_src = read("ui/widgets/markdown_preview.py")
check("build_local_run_button 唯一实现（preview 引 builtins 的）",
      "def build_local_run_button(" in _bi_src
      and "build_local_run_button" in _mp_src
      and "local_badge = '<span class=\"task-local-badge\">" in _bi_src
      and "task-local-badge" in _mp_src)
check("两处按钮行序一致（badge 与标题同行、在 run_btn/local_btn 之前）",
      _bi_src.count(
          "f'<span class=\"task-item-title\">{title} {local_badge}</span>'") == 1
      and _mp_src.count(
          "f'<span class=\"task-item-title\">{title} {local_badge}</span>'") == 1)
check("按钮类名勿复用 flow-run-btn（update_flow_pipeline_state 会误碰）",
      "local-run-btn" in _bi_src and "flow-run-btn" in _bi_src)

print("=" * 70)
print("5. extract_exec_fences（别名/保序/OUT:/容器跳过/未闭合）")
print("=" * 70)
eq = check  # 别名清晰一点（这里都是相等型断言）
_fences = extract_exec_fences(
    "```wsl\nls\n```\n"
    "```ps\nGet-A\n```\n"
    "```pwsh\nGet-B\n```\n"
    "```bash\nnpm i\n```\n"
    "```git_bash\nmake\n```\n"
)
eq("别名映射到三类终端（保序）",
   [t for t, _ in _fences] == ["wsl", "powershell", "powershell", "gitbash", "gitbash"],
   str(_fences))
eq("命令全文按围栏序返回",
   [c for _, c in _fences] == ["ls", "Get-A", "Get-B", "npm i", "make"], str(_fences))
eq("含旧 OUT: 标注行的围栏整段跳过（产出声明走 { output: } 参数区）",
   extract_exec_fences("```gitbash\nnpm run build\nOUT: dist/app\n```\n") == [])
eq("纯 OUT: 围栏（剥后为空）跳过",
   extract_exec_fences("```gitbash\nOUT: only-annotation\n```\n") == [])
eq("普通代码块不提取",
   extract_exec_fences("```python\nprint(1)\n```\n") == [])
eq("未注册别名（如 json）不提取",
   extract_exec_fences("```json\n{}\n```\n") == [])
eq("文档级 4 反引号容器（tasklist 载体）整段跳过",
   extract_exec_fences(
       "````tasklist { name: \"清单\" }\n- ( ) 任务\n```gitbash\nnpm i\n```\n````\n") == [])
eq("未闭合围栏取到文件末尾",
   extract_exec_fences("```gitbash\nline1\nline2\n") == [("gitbash", "line1\nline2")])
eq("嵌套形态：任务正文级提取（按钮调用形态）",
   extract_exec_fences("```gitbash\nnpm i\n```\n中间普通行\n```wsl\nls\n```\n")
   == [("gitbash", "npm i"), ("wsl", "ls")])
eq("新语法 exec 围栏（{ output } 参数区）照常提取命令",
   extract_exec_fences('```wsl { output: "build.log" }\nls -la\n```\n')
   == [("wsl", "ls -la")])
# strip_out_lines 直测
eq("strip_out_lines 无 OUT: 原样返回",
   strip_out_lines("npm i\n# 注释\n") == "npm i\n# 注释\n")
eq("strip_out_lines 剥后压缩连续空行 + 去首尾空白",
   strip_out_lines("npm i\n\n\nOUT: a\n\n\nls\n") == "npm i\n\nls")
# 注册表同构：builtins exec 插件按 EXEC_TERMINAL_ALIASES 序生成（唯一事实源）
_exec_plugin_infos = [p.name for p in bi.BUILTIN_PLUGINS
                      if p.name in EXEC_TERMINAL_ALIASES]
eq("BUILTIN_PLUGINS exec 注册序 == EXEC_TERMINAL_ALIASES 序",
   _exec_plugin_infos == list(EXEC_TERMINAL_ALIASES),
   str(_exec_plugin_infos))

print("=" * 70)
print("6. 执行链信号源码断言（按钮 → 宿主 → 完成回执 → 链推进）")
print("=" * 70)
_sw_src = read("ui/start_work.py")
_mw_src = read("ui/main_window.py")
_tw_src = read("ui/terminal_widget.py")
_se_src = read("ui/components/schedule_editor.py")
check("preview：_JsBridge + 控件两处 task_run_requested 信号",
      _mp_src.count("task_run_requested = pyqtSignal(str)") == 2)
check("preview：桥槽 onTaskRun 挂 pyqtSlot", "def onTaskRun(" in _mp_src)
check("preview：模板 JS onTaskRunClick", "function onTaskRunClick(" in _mp_src)
check("preview：模板 CSS local-run-btn / task-local-badge",
      ".local-run-btn" in _mp_src and ".task-local-badge" in _mp_src)
check("schedule_editor：同名信号纯转发", "task_run_requested" in _se_src
      and _se_src.count("task_run_requested") >= 2)
check("start_work：连接 task_run_requested → _on_task_run_requested",
      "self.editor.task_run_requested.connect(self._on_task_run_requested)" in _sw_src)
check("start_work：LocalTaskRun 数据类 + 面板单链字段",
      "class LocalTaskRun" in _sw_src and "self._local_task_run" in _sw_src)
for fn in ("_on_task_run_requested", "_send_next_local_command", "_on_local_command_done"):
    check(f"start_work：{fn} 定义", f"def {fn}(" in _sw_src)
check("start_work：完成置 -(✓) 用 STATUS_DONE",
      "set_task_status(run.title, STATUS_DONE)" in _sw_src)
check("start_work：起跑置 -(▶) 用 STATUS_IN_PROGRESS",
      "self.editor.set_task_status(title, STATUS_IN_PROGRESS)" in _sw_src)
check("start_work：_on_preview_execute_command 已删（改预览内部执行）",
      "_on_preview_execute_command" not in _sw_src)
check("start_work：发送走 run_exec_internal（预览内部一次性执行）",
      "self.editor.detail_preview.run_exec_internal(" in _sw_src)
check("start_work：on_finished 回执闭包绑定命令文本与链代号 gen",
      "on_finished=lambda code, path, _c=command, _g=run.gen:" in _sw_src)
check("start_work：_on_local_command_done 新签名（command, exit_code, gen）",
      "def _on_local_command_done(self, command: str, exit_code: int = 0, gen: int = -1)"
      in _sw_src)
check("start_work：gen 守卫（旧链迟到回执丢弃）+ 链代号自增",
      "gen != run.gen" in _sw_src and "self._local_task_seq += 1" in _sw_src
      and "gen=self._local_task_seq" in _sw_src)
check("start_work：LocalTaskRun 带 gen 字段",
      "class LocalTaskRun" in _sw_src and "gen: int = 0" in _sw_src)
check("start_work：非零退出码（含 ⏹ 的 -1）中断链保持 ▶",
      "exit_code != 0" in _sw_src and "命令执行失败" in _sw_src)
check("terminal：TerminalWidget 本体一行不改（direct_command_finished 仍在）",
      "direct_command_finished = pyqtSignal(str)" in _tw_src
      and "def execute_command_directly(self, command: str) -> bool:" in _tw_src)
check("main_window：终端路由/完成转发已删（链不再经 Dock 终端）",
      "route_command_to_terminal" not in _mw_src
      and "_on_direct_command_finished" not in _mw_src
      and "execute_command_directly" not in _mw_src)
check("preview：run_exec_internal 定义（受理返回 bool）",
      "def run_exec_internal(" in _mp_src)
check("start_work：发送失败中断链（保持 ▶ 不清状态）",
      "命令发送失败" in _sw_src and "_local_task_run = None" in _sw_src)
check("start_work：链内按索引取终端（勿按命令文本反查——重复命令拿错终端）",
      "run.fences[idx]" in _sw_src)

print("=" * 70)
print("7. 插件模板含 `- ()` 示例行")
print("=" * 70)
from core.md_plugins.templates import TEMPLATES, template_for  # noqa: E402
_tpl = template_for("tasklist")
check("tasklist 模板存在且含 `- ( )` 行", _tpl is not None and "- ( )" in _tpl.fence,
      _tpl.fence if _tpl else "None")
check("模板说明提到小括号=本地执行", "本地执行" in _tpl.summary or "小括号" in _tpl.summary)
_tpl_body = _tpl.fence.strip().removeprefix("```tasklist").removesuffix("```")
if "\n" in _tpl_body and _tpl_body.lstrip().startswith("{"):
    _tpl_body = _tpl_body.split("\n", 1)[1]      # 剥掉 info 参数行，只留正文
_tpl_tasks = tl.parse_tasklist_content(_tpl_body.strip("\n"))[1]
check("模板围栏可解析出 local 条目",
      any(t.local for t in _tpl_tasks), str([(t.title, t.local) for t in _tpl_tasks]))

print("=" * 70)
print("8. goal 回归（两任务同绑：标题命中 / 空标题首个 / 未命中落 ③）")
print("=" * 70)
_doc8 = (
    "#### 任务列表:\n"
    "- [ ] 任务甲\n\n  @FLOW 适配补全流程\n\n  甲的路径: proj_a\n\n"
    "- [ ] 任务乙\n\n  @FLOW 适配补全流程\n\n  乙的路径: proj_b\n\n"
    "```flowchart_ai { name: \"适配补全流程\" }\n[ ] 适配补全: 内容\n```\n"
)
_chart8 = parse_flowchart_fences(
    "```flowchart_ai { name: \"适配补全流程\" }\n[ ] 适配补全: 内容\n```")[0]
check("带 T2 标题 → 拿 T2 正文",
      resolve_pipeline_goal(_doc8, _chart8, "", task_title="任务乙") == "任务乙\n\n乙的路径: proj_b",
      resolve_pipeline_goal(_doc8, _chart8, "", task_title="任务乙"))
check("空标题 → 首个绑定任务（块头 ▶ 回退语义）",
      resolve_pipeline_goal(_doc8, _chart8, "") == "任务甲\n\n甲的路径: proj_a")
_miss = resolve_pipeline_goal(_doc8, _chart8, "", task_title="不存在的标题")
check("非空未命中 → 落 ③ 不回退首个", _miss == "" and "proj_a" not in _miss, repr(_miss))
_titled8 = parse_flowchart_fences(
    "```flowchart_ai { name: \"某流程\" }\n围栏标题行\n[ ] A: 甲\n```")[0]
check("非空未命中 → 围栏标题兜底",
      resolve_pipeline_goal(_doc8, _titled8, "", task_title="不存在的标题") == "围栏标题行")

print("=" * 70)
print("9. 小括号任务的清单物化（真机 bug：`- (▶)` 点 ▶ 后 flow_status 插不进去）")
print("=" * 70)
# 形态照用户真机文档：4 反引号 tasklist 载体，任务1（中括号）已带清单块，
# 任务2（小括号本地）还没物化。旧代码在任务2的 @FLOW 行上做标题匹配时，
# 「当前任务」停在上一个中括号行（任务1清单块里的节点行）→ 永远插不进去。
_doc9 = (
    "````tasklist { name: \"任务列表\" }\n"
    "- [🤖] T1甲\n"
    "@FLOW 测试流程\n"
    "```flow_status { name: \"测试流程\", task: \"T1甲\" }\n"
    "- [🤖] 适配补全\n"
    "- [🤖] 修复文档\n"
    "```\n"
    "\n"
    "- (▶) T2本地\n"
    "路径: p2\n"
    "@FLOW 测试流程\n"
    "````\n"
    "```flowchart_ai { name: \"测试流程\" }\n"
    "[] 适配补全: 补\n"
    "适配补全 --> 修复文档\n"
    "```\n"
)
_chart9 = parse_flowchart_fences(
    "```flowchart_ai { name: \"测试流程\" }\n[] 适配补全: 补\n适配补全 --> 修复文档\n```")[0]
_block9 = build_flow_state_fence(
    "测试流程", _chart9, "T2本地", default_flow_state_entries(_chart9))
check("T2本地 起初没有清单块", find_flow_state(_doc9, "测试流程", "T2本地") is None)
_new9 = insert_flow_state_fence(_doc9, "测试流程", "T2本地", _block9)
check("小括号任务也能插入清单块（真机 bug 回归）", _new9 != _doc9,
      _new9[_new9.find("- (▶) T2本地"):][:160])
check("块插在 T2 的 @FLOW 行之后且归属标题正确",
      "@FLOW 测试流程\n```flow_status { name: 测试流程, task: T2本地 }" in _new9)
check("插入后 find_flow_state 命中（物化闭环）",
      find_flow_state(_new9, "测试流程", "T2本地") is not None)
check("幂等：已有块再插原样返回",
      insert_flow_state_fence(_new9, "测试流程", "T2本地", _block9) == _new9)
_br9 = _doc9.replace("- (▶) T2本地", "- [▶] T2本地")
check("中括号对照行为不变",
      insert_flow_state_fence(_br9, "测试流程", "T2本地", _block9) != _br9)
_fa_src = read("core/md_plugins/flowchart_ai.py")
_ins9 = _fa_src[_fa_src.index("def insert_flow_state_fence"):]
_ins9 = _ins9[: _ins9.index("\ndef ", 1)]
check("insert_flow_state_fence 站点归属经 document_flow_sites（勿内联第二份扫描）",
      "document_flow_sites(" in _ins9 and "parse_task_line(" not in _ins9)
_tl_src = read("core/md_plugins/task_list.py")
_tl9 = _tl_src[_tl_src.index("def document_flow_sites"):]
_tl9 = _tl9[: _tl9.index("\ndef ", 1)]
check("document_flow_sites 追踪当前任务用 match_task_item（两种括号都认）",
      "match_task_item(" in _tl9)
_sw_src9 = read("ui/start_work.py")
check("面板检查 materialize 返回值（False → 提示并取消，不静默跑无清单流水线）",
      "if not self.editor.materialize_flow_state(name, task_title):" in _sw_src9)

print()
print(f"=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'}"
      f" ({PASSED} passed) ===")
sys.exit(1 if FAILED else 0)
