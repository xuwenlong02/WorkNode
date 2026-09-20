"""MCP 子包：把宿主能力包装为进程内 MCP 服务器，暴露给 Claude agent。

WorkNode 的 ai_module 用 ``create_sdk_mcp_server`` 在宿主机内发布进程内 MCP
服务器（见 ask_user_tool.py / actions.py）。本子包按同一模式承载「鸿蒙 hypium
UI 自动化」工具：agent 以 ``mcp__hypium__<name>`` 调用，工具内部把 SKILL 里
的「防瞎跑规则、safe_wait、失败即停、finally 释放」写死，agent 只管拼测试流程。

- ``hypium_tool``：鸿蒙设备 UI 自动化，工具集与
  ``externals/skills/auto-testing/SKILL.md`` 能力一一对应（连接/启停应用/桌面启动/
  等控件/点按输入/滑动抛滑拖拽/下拉/属性读取/文本清单/前台应用/Toast/截图/断言/
  诊断/锁屏）；默认注意事项提示词即据 SKILL.md 改写成工具调用说法
  （``config/mcp_prompt_defaults.yaml`` 的 ``hypium.prompt``）。
- ``user_tool``：AI ↔ 用户互动工具集（``mcp__user__confirm`` 非阻塞确认；工具描述
  可配置，默认在 ``config/mcp_prompt_defaults.yaml``，每项目可在 AI 配置「MCP」页覆写）。
"""
