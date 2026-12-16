# WorkNode 桌面通用控件

`ui/widgets` 是桌面端的控件库，处理布局、外观和控件自身的交互。`ui/components` 保留项目、设备、工作流、模型配置等业务组件，由它们组装这里的控件。Android 客户端使用 Flutter，不依赖本目录。

| 需要什么 | 从哪里拿 |
| --- | --- |
| 普通按钮、输入框、弹窗、列表、树、表格、菜单和布局 | [qt.py](qt.py)：保留 Qt 原生类型，统一走应用主题，原生的子菜单、对话框按钮、下拉视图也遵守同一套规则 |
| 突出当前首要动作 | [buttons.py](buttons.py)：`primary_button()` 创建按钮，`set_primary()` 用于已有按钮，例如 `QDialogButtonBox` 的确定按钮 |
| 下拉框、可编辑选择框和单选弹窗 | 统一使用 [ChoiceBox 和 choose_item](combo_box.py)。投屏、AI 配置和其他桌面页面共用同一套箭头、文本省略和弹层布局。业务页不直接创建 `QComboBox`，也不调用 `QInputDialog.getItem` |
| 单行列表和树 | 使用 `qt.py` 中的列表和树，继承 [theme.py](theme.py) 的行距、留白、悬停和选中态。对话框导航和记录表格可使用 [list_style.py](list_style.py) 的变体 |
| 可逐项编辑且支持批量粘贴的列表 | [LineItemsEditor](line_items_editor.py)：同一份逐行文本支持添加、移除、修改和排序，围栏插件不用各自实现一套 |
| 双行说明、批量勾选文件 | [described_item_delegate.py](described_item_delegate.py) 的 `configure_described_list()`；[checkable_file_list.py](checkable_file_list.py) 的 `CheckableFileList` |
| 上下文菜单或工具按钮菜单 | 使用 `QMenu`；[popup_menu_style.py](popup_menu_style.py) 统一绘制，左侧图标与文字对齐，右侧留给快捷键、状态和子菜单。新动作按需要设 `menuIconKind`；动态路径或用户命名设 `menuLiteralLabel=True`。文件通用动作使用 [file_menu.py](file_menu.py) |
| Markdown 预览、就地编辑、只读文档 | [markdown_preview.py](markdown_preview.py) 的 `MarkdownPreview` / `MarkdownTextEdit`；只读文档容器用 [markdown_document.py](markdown_document.py) 的 `MarkdownDocument` |
| 其他通用部件 | [scroll_wrap.py](scroll_wrap.py)（可滚动内容）、[collapsible_section.py](collapsible_section.py)（收合区域）、[elided_label.py](elided_label.py)（省略标签）、[count_badge.py](count_badge.py)（数字角标） |

```python
from ui.widgets.buttons import primary_button
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import QListWidget, QMenu

projects = QListWidget()
device = ChoiceBox()
device.addItem('HarmonyOS', 'harmony')
run = primary_button('开始执行')
menu = QMenu(projects)
action = menu.addAction('打开目录')
action.setProperty('menuIconKind', 'folder')
```

- 普通列表统一留白和选中配色，不在各页单设同类样式。导航有略高的行距，双行说明按内容定高且整行只画一次选中背景；首页卡片、任务树和带内嵌控件的行保留自己的布局。`LineItemsEditor` 统一保留可见列表高度，使用 Qt 的行间距，焦点描边只画在列表外缘，不在选中行里再画一框。
- 应用入口调用 `apply_theme()`，页面不各自安装主题；可复用的新变体加到控件库。独立投屏只打包它用到的原生控件，不能为了复用一个按钮而导入 AI 模块或 Markdown 预览。
- 有状态的 Markdown 预览块继续就地刷新；不能用整页 `set_markdown()` 代替状态更新。预览、主题和已迁移控件的旧路径只是兼容别名，没有第二份实现；新代码统一从本目录导入。
- 「开始工作」任务树使用主题的 `widgetRole="hierarchy"`：树枝缩进区与文字区共享连续的选中底色，不能套用普通列表的圆角和行边距。
- 回归：`python -m unittest tests.test_widget_library tests.test_menu_icons tests.test_work_tree_style tests.test_standalone_mirror`。
