# -*- coding: utf-8 -*-
"""验证：schedule.md 的步骤解析是**围栏成对感知**的（勿回退）。

用户报的 bug（可执行复现，勿删）：

> 围栏插件的解析我认为是有 bug 的，它应该是成对的解析，在中间的任何内容，
> 都要按围栏插件内部的语法解析。比如 ```gitbash 里的 `# 其他`，结果被解析成
> 一级标题步骤来处理，硬生生把围栏语法切断了。

修复（2026-09）：`parse_schedule`（任务树）与 `ScheduleEditor` 的定位/切片族
（`_find_heading_range`/`_locate_title_range`/`slice_step_text`/
`_extract_heading_from_raw`）全部经 `core.md_plugins.task_list._FenceState`（等长同种
反引号才关闭，嵌套不误判）跳过围栏内部行；围栏边界行与内部一切（含 `#` 注释、
`>`/`@SKILLS` 行、空行）原样落进步骤 content。`extract_outputs_from_schedule`
与 `extract_prs_from_schedule` 同步围栏感知（围栏内是代码内容，不是文档声明）。

零 Qt / 零 WebEngine：编辑器走 `ScheduleEditor.__new__` 桩（只设被测方法触碰的
纯属性，照 scripts_verify_local_tasks.py 先例）。
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from core.project.schedule_parser import (  # noqa: E402
    extract_outputs_from_schedule,
    extract_prs_from_schedule,
    find_step_by_title,
    parse_schedule,
)
from models.data_models import WorkStep  # noqa: E402
from ui.components.schedule_editor import ScheduleEditor  # noqa: E402

PASSED = 0


def check(cond, msg):
    global PASSED
    assert cond, msg
    PASSED += 1
    print(f"[OK] {msg}")


_TMP = tempfile.mkdtemp(prefix="wb_fence_")
_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _write(name: str, text: str) -> str:
    path = os.path.join(_TMP, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


# ============================================================
# 1. parse_schedule：围栏内的 # 不是标题步骤
# ============================================================
print("== 1. parse_schedule：围栏成对解析 ==")

DOC1 = """# 步骤一 构建脚本

```gitbash
# 其他
cd /d/project && build.sh
```

# 步骤二 验证

内容二
"""
root = parse_schedule(_write("t1.md", DOC1))
assert root is not None
titles = [c.title for c in root.children]
check(titles == ["步骤一 构建脚本", "步骤二 验证"],
      f"围栏内 # 其他 不成步骤，树 = {titles}")
check(find_step_by_title(root, "其他") is None, "没有名为「其他」的伪步骤")

step1 = root.children[0]
check("```gitbash" in step1.content, "围栏开行留在步骤 content")
check("# 其他" in step1.content, "围栏内 # 注释行留在步骤 content")
check("cd /d/project && build.sh" in step1.content, "围栏内命令行留在步骤 content")
check(step1.content.count("```") == 1, "围栏闭行留在步骤 content")

# 1b. 围栏内的 > / @SKILLS / @OUTPUT / 空行都是代码内容，不是指令
DOC1B = """# 步骤甲

```wsl
@SKILLS fake-skill
> 不是评论
@OUTPUT /fake/x.md

中间空行也是代码
```

@SKILLS real-skill
@OUTPUT /real/y.md
> 真评论
"""
root1b = parse_schedule(_write("t1b.md", DOC1B))
s = root1b.children[0]
check(s.skills == ["real-skill"], f"围栏内 @SKILLS 不进技能表，skills = {s.skills}")
check(s.output_files == ["/real/y.md"],
      f"围栏内 @OUTPUT 不进产出表，output_files = {s.output_files}")
check(s.comments == ["真评论"], f"围栏内 > 不进评论表，comments = {s.comments}")
check("" in s.content, "围栏内空行保留在 content（round-trip）")
check("@SKILLS fake-skill" in s.content, "围栏内 @SKILLS 行原样在 content")

# 1c. 嵌套：4 反引号载体里的 3 反引号围栏内的 # 不切断（等长才关闭）
DOC1C = """# 载体步骤

````tasklist
- [ ] 任务甲

```flow_status { name: "X", task: "任务甲" }
- [ ] 节点
```
# 嵌套里的假标题
````

# 真步骤
"""
root1c = parse_schedule(_write("t1c.md", DOC1C))
titles1c = [c.title for c in root1c.children]
check(titles1c == ["载体步骤", "真步骤"],
      f"嵌套围栏内的 # 不切断，树 = {titles1c}")
check("# 嵌套里的假标题" in root1c.children[0].content,
      "嵌套围栏内的 # 行留在载体步骤 content")

# 1d. 未闭合围栏：其后所有行归当前步骤，不产生伪步骤
DOC1D = """# 步骤甲

```python
# 没闭合的注释
# 假步骤
"""
root1d = parse_schedule(_write("t1d.md", DOC1D))
check([c.title for c in root1d.children] == ["步骤甲"], "未闭合围栏不产生伪步骤")
check("# 假步骤" in root1d.children[0].content, "未闭合围栏内容归步骤甲")

# 1e. 回归：标题末尾 [状态] 与层级结构照旧
DOC1E = """# 父步骤 [已完成]

正文

## 子步骤 [正在进行]

```gitbash
# 注释
```
"""
root1e = parse_schedule(_write("t1e.md", DOC1E))
parent = root1e.children[0]
check(parent.title == "父步骤", "标题末尾 [状态] 照旧剥离")
check([c.title for c in parent.children] == ["子步骤"], "子步骤层级照旧")
check("# 注释" in parent.children[0].content, "子步骤内围栏照旧归 content")

# ============================================================
# 2. extract_outputs / extract_prs：围栏内不扫
# ============================================================
print("== 2. extract_*：围栏内是代码内容 ==")

DOC2 = """# 总览

@OUTPUT out/a.md

```gitbash
# 假标题
@OUTPUT fake.md
```

## 子节
"""
out2 = extract_outputs_from_schedule(_write("t2.md", DOC2))
check("# 假标题" not in out2, "围栏内 # 不进产出摘要")
check("@OUTPUT fake.md" not in out2, "围栏内 @OUTPUT 不进产出摘要")
check("# 总览" in out2 and "@OUTPUT out/a.md" in out2 and "## 子节" in out2,
      "围栏外的标题/产出照旧保留")

DOC2B = """# PR 汇总

https://gitcode.com/o/r/pull/1

```gitbash
git clone https://gitcode.com/o/r/pull/2
```
"""
prs = extract_prs_from_schedule(_write("t2b.md", DOC2B))
check(len(prs) == 1 and prs[0].number == 1, "围栏内 PR 链接不提取，围栏外照旧")

# ============================================================
# 3. ScheduleEditor 定位/切片族：围栏内的 # 不收边界
# ============================================================
print("== 3. ScheduleEditor 定位/切片族 ==")

DOC3 = """# 步骤一 准备

```gitbash
  # 假步骤标题（缩进）
echo hi
```

# 步骤二 执行

正文
"""
lines3 = DOC3.splitlines(keepends=True)

se = ScheduleEditor.__new__(ScheduleEditor)
se._current_step = None
se._schedule_path = ""


class _FakeEdit:
    def __init__(self, text):
        self._t = text

    def toPlainText(self):
        return self._t


se.detail_edit = _FakeEdit(DOC3)

step_one = WorkStep(level=1, title="步骤一 准备")
start, end = se._find_heading_range(lines3, step_one)
check(start == 0 and end == 7,
      f"_find_heading_range 不在围栏内收边界（0..7，实际 {start}..{end}）")

start2, end2 = se._locate_title_range(lines3, "步骤二 执行")
check(start2 == 7 and end2 == -1,
      f"_locate_title_range 按标题定位到 EOF（7,-1，实际 {start2},{end2}）")
check(se._locate_title_range(lines3, "假步骤标题（缩进）") == (-1, -1),
      "围栏内缩进 # 行定位不到（不是标题）")

sliced = se.slice_step_text("步骤一 准备")
check(sliced is not None and "# 假步骤标题（缩进）" in sliced and "echo hi" in sliced,
      "slice_step_text 切出的步骤文本含完整围栏")
check("步骤二" not in sliced, "slice_step_text 不吞下一个步骤")

heading = se._extract_heading_from_raw(
    "```bash\n# 假标题\n```\n\n# 真标题\n正文\n")
check(heading == "真标题", f"_extract_heading_from_raw 跳过围栏内 #（得 {heading!r}）")

# 3b. 回归：围栏感知不破坏既有定位（无围栏文档照旧）
DOC3B = "# A 步\n\n正文\n\n# B 步\n"
lines3b = DOC3B.splitlines(keepends=True)
check(se._find_heading_range(lines3b, WorkStep(level=1, title="A 步")) == (0, 4),
      "无围栏文档 _find_heading_range 照旧")
check(se._locate_title_range(lines3b, "B 步") == (4, -1),
      "无围栏文档 _locate_title_range 照旧")

# ============================================================
# 4. 源码守卫（防回退）
# ============================================================
print("== 4. 源码守卫 ==")

with open(os.path.join(_REPO, "core", "project", "schedule_parser.py"), encoding="utf-8") as f:
    src_parser = f.read()
with open(os.path.join(_REPO, "ui", "components", "schedule_editor.py"),
          encoding="utf-8") as f:
    src_editor = f.read()

check("_FenceState" in src_parser, "schedule_parser 用 _FenceState（勿回退成裸扫）")
check("_FenceState" in src_editor, "schedule_editor 用 _FenceState（勿回退成裸扫）")
check("_scan_heading_range(lines, step.title" in src_editor,
      "_find_heading_range 委托 _scan_heading_range")
check("return _scan_heading_range(lines, title)" in src_editor,
      "_locate_title_range 委托 _scan_heading_range")
check(src_editor.count("list(_iter_step_headings(lines))") == 1,
      "标题扫描单点实现（_iter_step_headings 只在 _scan_heading_range 落地一次）")

print(f"\n=== ALL {PASSED} VERIFICATIONS PASSED ===")
