# 离线设备与连接图标

来源：[lucide-icons/lucide](https://github.com/lucide-icons/lucide)，固定提交 `e8f86fc2d2b35d62c8f7848f89068586755c73e7`。

本目录保留 10 个原始 SVG、原许可证与源文件 SHA-256。原许可证包含 Lucide ISC 许可，以及源自 Feather 的部分图标的 MIT 许可。

`../diagram_icons.json` 将 SVG 路径封装为 Mermaid 官方支持的 Iconify 格式，保留 `currentColor` 描边。`MarkdownPreview` 在按需加载 Mermaid 时注册本地图标包；无图表的文档不加载图标，无需联网获取图标，也没有新增图表布局算法。

支持 `lucide:smartphone`、`car-front`、`bluetooth`、`wifi`、`usb`、`router`、`cloud`、`server`、`database`、`monitor`，例如：

```mermaid
flowchart LR
  phone@{ icon: "lucide:smartphone", label: "手机", pos: "b", h: 56 }
  car@{ icon: "lucide:car-front", label: "车载系统", pos: "b", h: 56 }
  phone <-->|Wi-Fi · TCP/IP| car
```

图例定义在 `core/markdown/diagram_examples.py`，Markdown 文档示例、图例选择器与文档生成指引共用同一份数据。协议文字仅为示例，生成实际产品文档时按两端的规格和能力调整。
