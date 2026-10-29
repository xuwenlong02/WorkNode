```flowchart { name: "分支与汇合布局", direction: "LR" }
[✓] 提交修复: 提交修复结果
[✓] CodeCheck: 检查代码
[✓] 分支发布: 发布目标分支
[✓] 仓库检测: 验证仓库状态
[✓] 输出结论: 汇总所有检查结论
提交修复 --> CodeCheck
CodeCheck --> 分支发布
分支发布 --> 仓库检测
仓库检测 --> 输出结论
CodeCheck --> 输出结论
```
