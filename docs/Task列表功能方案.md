## 完整方案：三层分离实现任务列表实时显示

---

### 一、整体架构

```
Claude SDK (PostToolUse hook) 
    → ai_module._AIOutputBridge.emit_task_event(tool_name, resp, agent_id)
    → Qt 主线程 slot (on_task_event)
    → TaskTracker (中间业务层) 
        → 维护 _tasks: dict[str, StructuredListItem]
        → 调用 MarkdownPreview.update_structured_list(items)
            → JS 替换 #structured-list-container 内容
```

- **ai_module**：只负责通过 hook 捕获 Task 工具事件，通过信号发射出去，不含业务逻辑。
- **TaskTracker**：独立业务类，接收事件、维护任务状态、转换成通用列表数据。
- **MarkdownPreview**：纯 UI 组件，只渲染通用结构化列表，不感知任务概念。

---

### 二、ai_module.py 修改（事件发射层）

#### 2.1 _AIOutputBridge 增加信号和方法

```python
class _AIOutputBridge(QObject):
    # 原有信号...
    task_event_received = pyqtSignal(str, dict, str)  # (tool_name, response, agent_id)

    def __init__(self, ..., on_task_event=None):
        # ...
        self._on_task_event = on_task_event
        if on_task_event:
            self.task_event_received.connect(on_task_event, type=Qt.ConnectionType.QueuedConnection)

    def emit_task_event(self, tool_name: str, resp: dict, agent_id: str = ""):
        if self._has_qt_app():
            self.task_event_received.emit(tool_name, resp, agent_id)
        elif self._on_task_event:
            self._on_task_event(tool_name, resp, agent_id)
```

#### 2.2 ClaudeConfig 增加回调参数

```python
@dataclass
class ClaudeConfig:
    # ... 原有字段 ...
    on_task_event: Optional[Callable[[str, dict, str], None]] = None
```

#### 2.3 ClaudeAIClient.run 透传

```python
def run(self, user_prompt, config, *, on_output=None, on_error=None, on_finished=None,
        on_session_id=None, on_status=None, on_usage=None):
    # ...
    bridge = _AIOutputBridge(
        on_output, on_error, on_finished,
        on_session_id=on_session_id,
        on_status=on_status,
        on_usage=on_usage,
        on_task_event=config.on_task_event,  # 透传
    )
```

#### 2.4 _run_with_sdk 注册 PostToolUse hook

```python
async def _run_with_sdk(self, user_prompt, config, bridge):
    # ... 原有代码 ...
    
    # 注册 Task 工具 hook
    if not config.strict:
        from claude_agent_sdk import HookMatcher

        async def _task_post_hook(input_data, tool_use_id, ctx):
            tn = input_data.get("tool_name", "")
            if tn in ("TaskCreate", "TaskUpdate", "TaskGet", "TaskList"):
                resp = input_data.get("tool_response", {})
                agent_id = input_data.get("agent_id", "")
                if bridge:
                    bridge.emit_task_event(tn, resp, agent_id)
            return {}

        opts.setdefault("hooks", {})
        opts["hooks"].setdefault("PostToolUse", []).append(
            HookMatcher(matcher="TaskCreate|TaskUpdate|TaskGet|TaskList",
                        hooks=[_task_post_hook])
        )
    
    # ... 继续原有 opts 构建 ...
```

---

### 三、中间业务层（新建 task_tracker.py）

```python
"""任务跟踪器：接收 AI 的 Task 事件，维护状态，刷新 UI"""

from dataclasses import dataclass
from typing import Optional

from ui.markdown_preview import MarkdownPreview, StructuredListItem


class TaskTracker:
    """将 Task 工具事件转换为结构化列表数据，驱动 MarkdownPreview 更新"""

    def __init__(self, preview: MarkdownPreview):
        self._preview = preview
        self._items: dict[str, StructuredListItem] = {}

    def on_task_event(self, tool_name: str, resp: dict, agent_id: str = "") -> None:
        """接收 ai_module 发射的 task 事件"""
        if tool_name == "TaskCreate":
            self._handle_create(resp, agent_id)
        elif tool_name == "TaskUpdate":
            self._handle_update(resp)
        elif tool_name == "TaskList":
            self._handle_list(resp)
        # TaskGet 可忽略，因为 Get 不改变状态
        self._refresh()

    def _handle_create(self, resp: dict, agent_id: str):
        t = resp.get("task", {})
        item = StructuredListItem(
            id=t.get("id", ""),
            label=t.get("subject", ""),
            status="pending",
            meta=f"agent:{agent_id}" if agent_id else "",
        )
        self._items[item.id] = item

    def _handle_update(self, resp: dict):
        tid = resp.get("taskId", "")
        if tid not in self._items:
            return
        item = self._items[tid]
        sc = resp.get("statusChange", {})
        if "to" in sc:
            item.status = sc["to"]
        if "subject" in resp and resp["subject"]:
            item.label = resp["subject"]
        if "owner" in resp and resp["owner"]:
            item.meta = f"owner:{resp['owner']}"

    def _handle_list(self, resp: dict):
        """全量同步 TaskList 结果"""
        incoming = {t["id"]: t for t in resp.get("tasks", [])}
        # 新增或更新
        for tid, t in incoming.items():
            if tid not in self._items:
                self._items[tid] = StructuredListItem(
                    id=tid,
                    label=t.get("subject", ""),
                    status=t.get("status", "pending"),
                    meta=f"agent:{t.get('owner','')}" if t.get('owner') else "",
                )
            else:
                it = self._items[tid]
                it.status = t.get("status", it.status)
                it.label = t.get("subject", it.label)
        # 删除已不存在的任务
        for stale in set(self._items.keys()) - set(incoming.keys()):
            del self._items[stale]

    def _refresh(self):
        """排序并刷新 UI"""
        items = sorted(self._items.values(), key=lambda x: x.sort_order)
        self._preview.update_structured_list(items)

    def clear(self):
        self._items.clear()
        self._preview.clear_structured_list()
```

---

### 四、MarkdownPreview 修改（纯 UI 层）

#### 4.1 新增通用数据类（放在 markdown_preview.py 顶部）

```python
@dataclass
class StructuredListItem:
    """通用结构化列表项，MarkdownPreview 只渲染这个，不关心业务"""
    id: str
    label: str
    status: str = "pending"   # 状态标签字符串，如 "pending"/"running"/"done"/"failed"
    meta: str = ""
    sort_order: int = 0
```

#### 4.2 HTML 模板增加容器

在 `_html_template` 的 `#content-container` 上方插入：

```html
<div id="structured-list-container" class="structured-list-area"></div>
```

并在 CSS 部分追加样式：

```css
.structured-list-area {
    margin: 0 0 12px 0;
    border: 1px solid #e0e0e0;
    border-radius: 6px;
    overflow: hidden;
}
.structured-list-area .list-header {
    background: #e9ecef;
    padding: 6px 12px;
    font-size: 13px;
    font-weight: bold;
    display: flex;
    align-items: center;
    gap: 8px;
}
.structured-list-area .list-body {
    padding: 6px 12px;
    font-size: 13px;
}
.structured-list-item {
    display: flex;
    align-items: baseline;
    gap: 6px;
    padding: 2px 0;
}
.structured-list-item .item-status-icon { flex-shrink: 0; width: 18px; }
.structured-list-item .item-label { flex: 1; }
.structured-list-item .item-meta { flex-shrink: 0; color: #888; font-size: 11px; }
.item-status-pending .item-status-icon { color: #999; }
.item-status-running .item-status-icon { color: #f0ad4e; }
.item-status-done .item-status-icon { color: #5cb85c; }
.item-status-failed .item-status-icon { color: #d9534f; }
```

#### 4.3 新增方法

```python
import json
import html as _html

def update_structured_list(self, items: list[StructuredListItem]) -> None:
    """更新结构化列表区域（完全替换）"""
    js = self._build_list_update_js(items)
    self.web.page().runJavaScript(js)

def clear_structured_list(self) -> None:
    js = "document.getElementById('structured-list-container').innerHTML = '';"
    self.web.page().runJavaScript(js)

def _build_list_update_js(self, items: list[StructuredListItem]) -> str:
    status_emoji = {
        "pending": "⚪",
        "running": "🟡",
        "done": "✅",
        "failed": "❌",
    }
    rows = []
    for item in sorted(items, key=lambda x: x.sort_order):
        emoji = status_emoji.get(item.status, "⬜")
        meta_html = _html.escape(item.meta) if item.meta else ""
        label_html = _html.escape(item.label)
        cls = f"structured-list-item item-status-{item.status}"
        row = f'<div class="{cls}"><span class="item-status-icon">{emoji}</span><span class="item-label">{label_html}</span><span class="item-meta">{meta_html}</span></div>'
        rows.append(row)
    html = f'<div class="list-header">📋 列表 <span id="list-count">{len(items)}</span></div><div class="list-body">{"".join(rows)}</div>'
    escaped = json.dumps(html)
    return f"document.getElementById('structured-list-container').innerHTML = {escaped};"
```

#### 4.4 注意

- 不要修改 `set_markdown`、`append_markdown` 等方法，它们只负责 `#content-container`。
- `StructuredListItem` 是纯数据类，不含业务逻辑。
- `_build_list_update_js` 中的 `status_emoji` 映射可根据需要扩展（例如增加 `"blocked"` 等状态），但 `MarkdownPreview` 不定义业务状态枚举，完全由外部传入的字符串决定。

---

### 五、接入方式（StartWorkPanel 示例）

```python
# 创建组件
self.preview = MarkdownPreview()
self.task_tracker = TaskTracker(self.preview)

# 配置 ClaudeConfig
config = ClaudeConfig(
    on_task_event=self.task_tracker.on_task_event,  # 绑定回调
    # ... 其他配置
)

# 启动 AI
run_claude(prompt, config, on_output=..., on_finished=...)
```

---

### 六、数据流完整示例

1. Claude 调 `TaskCreate({"subject": "扫描项目结构"})` → SDK hook 捕获 → bridge 发射 `task_event_received("TaskCreate", {"task": {"id": "t1", "subject": "扫描项目结构"}}, "")`
2. `TaskTracker.on_task_event` 收到 → 创建 `StructuredListItem(id="t1", label="扫描项目结构", status="pending")` → 调用 `preview.update_structured_list(items)`
3. MarkdownPreview 执行 JS → 列表区域显示：
   ```
   📋 列表 1
   ⚪ 扫描项目结构
   ```
4. Claude 调 `TaskUpdate({"taskId": "t1", "status": "in_progress"})` → hook 捕获 → bridge 发射 `("TaskUpdate", {"taskId": "t1", "statusChange": {"from": "pending", "to": "in_progress"}}, "")`
5. `TaskTracker` 更新状态为 `"running"` → 刷新 UI → 列表变为：
   ```
   📋 列表 1
   🟡 扫描项目结构
   ```
6. 最终 `TaskUpdate({"taskId": "t1", "status": "completed"})` → 变为：
   ```
   📋 列表 1
   ✅ 扫描项目结构
   ```

---

### 七、扩展性

- **新增状态**：只需在 `TaskTracker` 中处理新的 `status` 值，`MarkdownPreview` 的 `status_emoji` 字典相应增加映射即可。
- **排序**：通过 `StructuredListItem.sort_order` 控制，例如 `in_progress` 设为 0，`pending` 设为 1，`completed` 设为 2。
- **子代理任务**：`agent_id` 非空时，`TaskTracker` 可在 `meta` 中添加 `"agent:explore"` 等标识，UI 会显示在右侧元信息区。
- **全量校正**：`TaskList` 事件触发时，`TaskTracker` 会同步所有任务，删除已消失的条目，确保 UI 与 Claude 侧一致。

---

### 八、文件修改清单

| 文件 | 修改内容 |
|---|---|
| `markdown_preview.py` | 增加 `StructuredListItem` 数据类；模板增加 `#structured-list-container` 和 CSS；增加 `update_structured_list`、`clear_structured_list`、`_build_list_update_js` 方法 |
| `ai_module.py` | `_AIOutputBridge` 增加 `task_event_received` 信号和 `emit_task_event` 方法；`ClaudeConfig` 增加 `on_task_event` 字段；`ClaudeAIClient.run` 透传；`_run_with_sdk` 注册 PostToolUse hook |
| 新建 `task_tracker.py` | `TaskTracker` 类，包含 `on_task_event` 方法和内部状态管理 |

这样，三个层次完全分离，各自职责清晰，且不影响现有的 Markdown 渲染功能。