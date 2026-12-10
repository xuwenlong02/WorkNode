# 鸿蒙虚拟手机回填：协议证据与真机验证

本次调查针对仍报「目标输入框未获得焦点」的 HarmonyOS Flutter 页面。Android scrcpy/UHID 的结论不能直接套到 HarmonyOS；整段字段编辑与电脑物理键盘转发也是两种不同操作。

## 制品与接口

- 本机制品：`D:/ProgramData/DevEco Studio/plugins/screen-mirroring/lib/hosScrcpy-1.0.20-beta.jar`，SHA-256 `62cba3701b635a9d9c906a70f18cbc43efd60b7bfd61e2bb18fb88b2c7dfb187`。
- REA 清单证据：`ev_0c2c2872701296198c07f1a1ecf9823121c61867f6d116370bd7e72ed7885f33`；本次同一制品摘要：`ev_302eb77ea5eaa8f50683caf9b2ab145474c476a76ff56da69f5c1f1839195961`。方法行为补证来自既有 [反编译源码](decompiled/hosScrcpy/com/huawei/hosscrcpy/api/b.java)，不是从清单推断。
- 库中的 `Captures/captureLayout` 与 `callHypiumApi` 复用 UiTest 代理。帧结构为固定 ASCII 头、两个大端 uint32（magic 1145141919、UTF-8 字节数）、JSON、固定 ASCII 尾。Python 另开客户端连接到当前会话记录的 forward，不创建新 Driver、代理或转发，也不调用会记录全文的库内私有发送方法。
- `On.type → Driver.findComponents → Component.getAccessibilityId/getText/inputText` 在当前代理可调用。直接使用完整大 ID 的 `On.accessibilityId` 查找实际返回空，因此生产代码按类型枚举并比较完整 ID 字符串，不以位置或顺序定位目标。
- 本次额外提取的 `uitest_agent_1.2.3.so` SHA-256 为 `5dfbaca7e274a85bece8f225148ceb759b94d7319b956b9a7ea40d37944e4a9b`。当前 REA 未配置可分析 ARM64 ELF 的深层提供者；没有声称反编译了代理内部实现，也没有修改设备系统库。

## 运行时观察

1. 当前页面的三个 TextInput 都返回 `focused=false`，实际点击并成功输入后仍然如此。这个标志不能作为当前 Flutter 页面的回填前置条件。
2. 输入节点的 bounds 包含整张播放器卡片；第三个 TextInput 实际对应可选择的结果文字。`Component.inputText` 内部仍会点击中心，不能单凭 API 名称认为它是按节点执行 ACTION_SET_TEXT。
3. 在真实输入框已被点中的情况下，ASCII 写入有效；中文/emoji 已进入设备剪贴板，但 Ctrl+V 没有修改字段。系统键盘显示了对应剪贴板候选。
4. 通过完整文字匹配定位系统键盘候选、确认其属于 WindowManager type 2105 的输入法窗口，再点击候选，中文和 emoji 完整进入第二个输入框。读回与待填文本一致。

第 4 步符合由当前系统 IME 提交文本的行为；未对 IME 内部 InputConnection 做运行时函数跟踪，不将其描述为已经实现的自建 IME RPC 或 Accessibility SET_TEXT。

## 最终架构与限制

- 通用事务负责身份、基线冲突、串行化和回读；原生节点接口与 IME 候选操作集中在独立的 `hypium_text.py`，会话负责既有连接资源的生命周期；Qt 只调度工作线程和呈现草稿。
- 默认原生控件模式按完整 ID 操作，XComponent 目标拒绝自动中心点击。兼容模式必须由用户勾选，目标含义明确为手机当前输入框，先点中真实目标再回填；没有静默切换目标或无限重试。
- IME 候选只在显式兼容模式、回读仍为空时尝试一次。要求已确认的输入法窗口、完整相等的文字、唯一候选；其他应用的相同文字、截断文字及多个候选均不能触发点击。
- 其他输入法没有可识别候选时仍可能失败；保留本地草稿并提示。密码不读取回值。未将 Android UHID/ADBKeyboard 安装到鸿蒙设备。
- RPC 请求有大小、超时、取消和帧校验；异常不转述可能含有字段值的代理消息。创建的 On/Component 引用在完成后释放，不释放既有 Driver#0。
- 后续修正将控件可编辑性统一到 `layout_tree.classify_nodes`，字段创建与逻辑标签绑定共享同一结果。只读标志及明确 `editable=false` 优先于类型名；XComponent 子树中缺少编辑标志的 `TextInput` 必须有可点击能力，只有长按选择或焦点的节点不生成编辑框。回填重新读取后的目标若变成不可编辑，即使开启当前焦点模式也拒绝写入。已有设备快照中的只读节点回归记录见 [mirror-input-classification.json](../../../validation/device-assistants/mirror-input-classification.json)。

## 验证与来源

真机脚本 [verify_mirror_focused_input.py](../../../../scripts/verify_mirror_focused_input.py) 使用生产事务、生产 Java 文本命令及生产 IME 回退；以只读原生快照代替正在运行应用私有的 bridge 检查管道，不能将这部分适配称为完整 GUI 端到端测试。报告见 [mirror-focused-input.json](../../../validation/device-assistants/mirror-focused-input.json)，不含用户字段值。测试结束恢复输入框原值，并检查其他输入框与现有转发未改变。

官方源码补证：

- [scrcpy 键盘模式](https://github.com/Genymobile/scrcpy/blob/master/doc/keyboard.md)：UHID 为 Android 键盘转发能力。
- [Component/Driver API](https://github.com/openharmony/testfwk_arkxtest/blob/master/uitest/core/frontend_api_defines.h) 与 [WidgetOperator](https://github.com/openharmony/testfwk_arkxtest/blob/master/uitest/core/widget_operator.cpp)：原生 component inputText 含点击/清空/输入步骤，不能等同于无焦点 SET_TEXT。
- [UiDriver 文本路径](https://github.com/openharmony/testfwk_arkxtest/blob/master/uitest/core/ui_driver.cpp)：非按键可表示文本及长文本可以走剪贴板粘贴。
- [WindowType 枚举](https://github.com/openharmony/window_window_manager/blob/master/interfaces/innerkits/wm/wm_common.h)：INPUT_METHOD_FLOAT 对应 2105，用于限制候选来源。
- [Flutter SelectableText](https://github.com/flutter/flutter/blob/master/packages/flutter/lib/src/material/selectable_text.dart)：内部使用 `EditableText(readOnly: true)`，说明编辑控件的实现类型和实际可编辑状态必须区分。
