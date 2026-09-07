- ## 基本信息

该技能是**鸿蒙（HarmonyOS）手机自动化测试技能**，基于 **hypium 框架（版本 6.0.7.210）** 构建。

- **功能定位**：指导 AI 根据测试用例文档，按照操作步骤编写 hypium UI 自动化测试脚本，在鸿蒙手机/设备上执行应用操作（启动应用、查找控件、点击、输入、滑动、下拉框选择、截图、断言等），最终完成测试并将结果（PASS / Failed）写回测试用例。
- **技能类型**：知识参考型技能（API 使用规范 + 脚本编写模板），不是可执行命令型技能。
- **核心约束**：所有 hypium 接口调用必须遵守 **RPC 传参规则** —— 标注 `@frontend_api` 的方法（如 `BY.text()`、`driver.touch()` 等）**只能按位置顺序传参，不支持 `key=value` 关键字传参**。
- **依赖环境**：需要通过 hdc 连接鸿蒙设备，使用 `hypium` Python 库。

- ## 用法

1. **提供输入**：给定一份测试用例文档（含操作步骤与预期结果）。
2. **触发技能**：由 AI 按 SKILL.md 中的操作步骤模板，将测试用例翻译为 hypium Python 测试脚本。
3. **脚本固定骨架**：

```python
from hypium import UiDriver, BY, Gesture
from hypium.model import UiParam, MatchPattern, InputTextMode
from hypium.checker import Assert

driver = UiDriver.connect()          # 连接第一台可用设备（可指定 device_sn）
try:
    # 测试步骤（启动应用 → 操作控件 → 断言）
finally:
    driver.close()                   # 必须释放 hdc 连接
```

4. **执行并回写结果**：运行脚本执行测试，将 PASS / Failed 写入测试用例结果。

**编写时的关键注意事项**：
- 优先使用 `wait_for_component()` 而非 `find_component()`，避免控件未加载导致失败；
- `Launcher` 桌面图标启动方式仅支持手机，PC/平板需用其他方式；
- 测试结束必须调用 `driver.close()` 释放资源。

- ## 参数

该技能无命令行参数，其“参数”为文档内规范的 hypium API 及参数：

**1. 环境连接**
| 接口 | 说明 |
|---|---|
| `UiDriver.connect()` / `UiDriver.connect(device_sn)` | 连接第一台或指定序列号的设备 |
| `driver.close()` | 释放资源、断开 hdc 连接 |

**2. 启动应用**
| 接口 | 参数 |
|---|---|
| `driver.start_app(package_name, page_name=None, params="", wait_time=1)` | 包名（bundle name）、页面名（ability name，可选） |
| `Launcher.start_app(driver, "设置")` | 通过桌面图标（应用名）启动，仅手机 |

**3. 查找控件**
| 接口 | 说明 |
|---|---|
| `driver.find_component(by)` | 返回第一个匹配控件（`UiComponent`） |
| `driver.wait_for_component(by, timeout=10)` | 等待控件出现（推荐） |
| `driver.find_all_components(by, index=None)` | 返回列表或指定索引控件 |

**选择器 `BY`（链式调用，可组合）**：`BY.text("文本", match_pattern)`（match_pattern 取 `MatchPattern.EQUALS/CONTAINS/STARTS_WITH/ENDS_WITH/REGEXP`）、`BY.key()`、`BY.type()`、`BY.id()`。

**4. 点击**
| 接口 | 参数 |
|---|---|
| `driver.touch(target, mode="normal", scroll_target=None, wait_time=0.1, offset=None)` | target：`By`/`UiComponent`/坐标 `(x,y)`；mode：`"normal"`/`"long"`/`"double"`；scroll_target：滚动查找后点击 |
| `driver.click / double_click / long_click(target, ...)` | 其他点击方式，`long_click` 可指定 `press_time=2` |

**5. 输入文本**
| 接口 | 参数 |
|---|---|
| `driver.input_text(component, text, mode=None)` | mode：`InputTextMode().paste(True)`（剪贴板粘贴，长文本推荐）、`.addition(True)`（追加不清空）；默认清空后输入 |
| `driver.clear_text(component)` | 清空文本 |

**6. 滑动**
| 接口 | 参数 |
|---|---|
| `driver.slide(start, end, area=None, slide_time=0.3)` | 精准滑动：起点/终点（控件或坐标） |
| `driver.swipe(direction, distance=60, area=None, side=None, ...)` | 方向滑动：direction 为 `UiParam.UP/DOWN/LEFT/RIGHT`；distance 为百分比 1~100 |
| `driver.fling(direction, distance=50, area=None, speed="fast")` | 抛滑 |
| `driver.drag(start, end, area=None, press_time=1.5, drag_time=1)` | 拖拽 |

**7. 截图 / Toast / 断言 / 窗口**
| 接口 | 说明 |
|---|---|
| `driver.capture_screen(save_path, in_pc=True, area=None)` | 截屏保存到 PC 或设备 |
| `driver.take_screenshot(mode="key")` | 模拟用户截屏 |
| `driver.start_listen_toast()` / `get_latest_toast(timeout=3)` / `check_toast(expect_text, fuzzy="equal", timeout=3)` | Toast 监听与断言 |
| `Assert(driver).equal/is_true/contains(...)` | 断言对象 |
| `driver.get_current_window()`、`window.getBundleName()/focus()/maximize()/minimize()/close()` | 窗口操作 |

- ## 示例

**示例 1：基本流程（启动应用 → 等待控件 → 点击）**
```python
from hypium import UiDriver, BY

driver = UiDriver.connect()
try:
    driver.start_app("com.huawei.hmos.settings", "MainAbility")   # 启动设置应用
    btn = driver.wait_for_component(BY.text("确认"), timeout=10)  # 等待控件出现
    driver.touch(btn)                                             # 点击
finally:
    driver.close()
```

**示例 2：点击的各种方式**
```python
driver.touch(BY.text("确认"))                                   # 普通点击
driver.touch(BY.text("删除"), mode="long")                      # 长按
driver.touch(BY.text("图片"), mode="double")                    # 双击
driver.touch((100, 200))                                        # 坐标点击
driver.touch(BY.text("退出"), scroll_target=BY.type("Scroll"))  # 滚动查找后点击
```

**示例 3：文本输入与清空**
```python
driver.input_text(BY.type("TextInput"), "hello")
driver.input_text(BY.type("TextInput"), "world",
                  mode=InputTextMode().paste(True).addition(True))  # 粘贴 + 追加
driver.clear_text(BY.type("TextInput"))
```

**示例 4：滑动与拖拽**
```python
driver.swipe(UiParam.UP, distance=40)                            # 全屏上滑
driver.swipe(UiParam.DOWN, distance=30, area=BY.type("Scroll"))  # 在 Scroll 内下滑
driver.slide((100, 200), (300, 400), slide_time=2)               # 精准滑动
driver.drag(BY.text("文件"), BY.text("文件夹"))                   # 拖拽
```

**示例 5：下拉框选择**
```python
driver.touch(BY.text("请选择"))                                  # 点击下拉框
option = driver.wait_for_component(BY.text("选项B"), timeout=5)  # 等待选项出现
driver.touch(option)                                             # 点击选项
# 选项需滚动查找时：
driver.touch(BY.text("选项B"), scroll_target=BY.type("Scroll"))
```

**示例 6：断言与 Toast 检查**
```python
assert_obj = Assert(driver)
assert_obj.equal(actual, expected, fail_msg)
assert_obj.is_true(condition)
assert_obj.contains(text, substring)

driver.start_listen_toast()
driver.check_toast("保存成功", fuzzy="equal", timeout=3)
```

**传参规则对照（关键）**：
```python
# ✅ 正确：位置传参
BY.text("确认", MatchPattern.EQUALS)
# ❌ 错误：关键字传参（RPC 不支持）
BY.text("确认", mp=MatchPattern.EQUALS)
```