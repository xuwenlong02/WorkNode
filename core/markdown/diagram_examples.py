"""Small, renderable examples; diagrams use Mermaid's layouts and local Lucide icons."""
from dataclasses import dataclass


@dataclass(frozen=True)
class DiagramExample:
    id: str
    title: str
    category: str
    description: str
    source: str

    @property
    def markdown(self):
        return '```mermaid\n'+self.source.strip()+'\n```'


DIAGRAM_GUIDANCE = '''内联示意图、架构图或时序图使用可渲染的 ```mermaid 围栏，不用 ASCII 字符拼框图替代；正式交互图按宿主提供的绘图方式生成。
一张图只表达一个意思：互不相连的几段流程、不同抽象层级（架构 / 模块 / 函数调用）的内容分开画；一句话或一张表能说清的不画图。
设备连接示意图可使用 Mermaid 图标节点，例如 phone@{ icon: "lucide:smartphone", label: "手机", pos: "b" }。
内置离线图标：lucide:smartphone、car-front、bluetooth、wifi、usb、router、cloud、server、database、monitor。
连线标注连接方式、协议和用途；分清物理/无线链路与上层协议，未知协议标注 [待确认]，不编造兼容性。
框架图按层或职责使用 subgraph 分组，组与组之间连「组」而不是连组里的单个节点；节点文字用短语，细节写进正文；单图保持紧凑，复杂图拆分；普通 mermaid 图仅用于表达，不替代可执行 flowchart 插件。
紧凑按 diagram-design 规范：单图节点不超过 9 个、连线不超过 12 条，超了拆成「总览 + 细节」；先做减法——总是同时出现的节点合成一个，关系从布局就能看出来的连线删掉；节点文字写项目里具体的内容，不写「其他」「相关处理」这类宽泛的说法；强调色只给 1–2 个关键节点。'''

EXAMPLES = (
    DiagramExample('phone-car','手机与车载系统连接','连接示意图',
        '用设备图标区分手机与车机，用不同路径表达经典蓝牙、BLE、Wi-Fi 和 USB。协议为常见示例，是否支持取决于两端实现；Wi-Fi 是链路，TCP/IP、HTTPS 等运行在其上。',
        '''flowchart LR
    phone@{ icon: "lucide:smartphone", label: "手机", pos: "b", h: 64 }
    car@{ icon: "lucide:car-front", label: "车载系统", pos: "b", h: 64 }
    audio["经典蓝牙<br/>A2DP：媒体音频<br/>HFP：语音通话"]
    ble["低功耗蓝牙 BLE<br/>GATT：状态 / 控制数据"]
    wifi["Wi-Fi 网络<br/>TCP/IP<br/>可选 HTTPS / WebSocket"]
    usb["USB 有线连接<br/>数据协议按具体系统定义"]
    phone <-->|音频 / 通话| audio <--> car
    phone <-.->|小量数据| ble <-.-> car
    phone <-->|网络数据| wifi <--> car
    phone <-->|数据线| usb <--> car
    classDef wireless fill:#eff6ff,stroke:#60a5fa,color:#1e3a5f
    classDef cable fill:#ecfdf5,stroke:#34d399,color:#14532d
    class audio,ble,wifi wireless
    class usb cable
    linkStyle 0,1 stroke:#3b82f6,stroke-width:2px
    linkStyle 2,3 stroke:#8b5cf6,stroke-width:2px
    linkStyle 4,5 stroke:#0891b2,stroke-width:2px
    linkStyle 6,7 stroke:#16a34a,stroke-width:2px'''),
    DiagramExample('network','设备与云端网络连接','连接示意图',
        '区分局域网连接、互联网入口与云端服务，连接上直接说明链路和应用协议。',
        '''flowchart LR
    phone@{ icon: "lucide:smartphone", label: "移动设备", pos: "b", h: 56 }
    screen@{ icon: "lucide:monitor", label: "桌面客户端", pos: "b", h: 56 }
    router@{ icon: "lucide:router", label: "局域网路由器", pos: "b", h: 56 }
    cloud@{ icon: "lucide:cloud", label: "云端 API", pos: "b", h: 56 }
    phone <-->|Wi-Fi| router
    screen <-->|以太网 / Wi-Fi| router
    router <-->|互联网 · HTTPS / TLS| cloud'''),
    DiagramExample('data-flow','数据采集与处理','数据流示意图',
        '用节点说明处理职责，用带文字的箭头说明数据流向；适合解释功能原理。',
        '''flowchart LR
    input["采集输入"] -->|原始事件| check["校验与去重"]
    check -->|有效数据| process["业务处理"]
    check -.->|无效数据| reject["错误记录"]
    process -->|结构化结果| storage[("数据存储")]
    process -->|状态通知| view["界面反馈"]
    classDef main fill:#eef2ff,stroke:#818cf8,color:#312e81
    class input,check,process,view main'''),
    DiagramExample('layers','应用分层架构','框架图',
        '按界面、业务、基础设施分层，箭头表达依赖方向；适合需求设计和架构说明。',
        '''flowchart TB
    subgraph ui["界面层"]
        page["页面 / 组件"]
        state["界面状态"]
    end
    subgraph business["业务层"]
        service["业务服务"]
        rules["领域规则"]
    end
    subgraph infra["基础设施层"]
        repository["数据仓库"]
        api["网络接口"]
        local[("本地存储")]
    end
    page --> state --> service --> rules
    service --> repository
    repository --> api
    repository --> local
    style ui fill:#eff6ff,stroke:#93c5fd,color:#1e3a5f
    style business fill:#f5f3ff,stroke:#c4b5fd,color:#4c1d95
    style infra fill:#ecfdf5,stroke:#6ee7b7,color:#14532d'''),
    DiagramExample('modules','模块关系与扩展点','框架图',
        '展示模块之间的输入、调用和可扩展适配关系，帮助快速理解职责边界。',
        '''flowchart LR
    editor["文档编辑"] -->|Markdown| preview["预览渲染"]
    preview -->|图表围栏| diagrams["Mermaid 图表"]
    preview -->|执行围栏| runner["执行调度"]
    runner --> adapter["工具适配接口"]
    adapter --> flutter["Flutter"]
    adapter --> native["原生工具"]
    adapter -.->|扩展| other["其他工具"]'''),
    DiagramExample('deployment','客户端与服务部署','部署架构图',
        '用设备、服务和数据库图标表达部署位置，在连线上标注协议与用途。',
        '''flowchart LR
    client@{ icon: "lucide:monitor", label: "客户端", pos: "b", h: 56 }
    gateway@{ icon: "lucide:server", label: "API 网关", pos: "b", h: 56 }
    service@{ icon: "lucide:server", label: "业务服务", pos: "b", h: 56 }
    db@{ icon: "lucide:database", label: "数据库", pos: "b", h: 56 }
    client <-->|HTTPS| gateway
    gateway -->|内部 HTTP / RPC| service
    service <-->|数据库驱动协议| db'''),
    DiagramExample('sequence','设备发现与连接','调用时序图',
        '表达参与方之间先后发生的交互；这是通用业务时序示例，具体握手过程按实际协议调整。',
        '''sequenceDiagram
    actor User as 用户
    participant Phone as 手机
    participant Car as 车载系统
    User->>Phone: 选择连接方式
    Phone->>Car: 发现设备 / 请求连接
    Car-->>Phone: 返回设备与能力信息
    Phone->>User: 请求确认配对 / 授权
    User-->>Phone: 确认
    Phone->>Car: 建立已授权连接
    Car-->>Phone: 连接就绪
    Phone->>Car: 按协商协议传输数据'''),
)


def examples_document():
    parts = ['# 示意图与框架图图例',
        '在 MarkdownPreview 中，使用 `mermaid` 围栏可直接显示图形。设备图标由离线 Lucide 图标包提供。',
        '可编辑正文右键选择“插入图表 / 示意图”，先看图例再插入；预览普通右键菜单也可打开图例并复制源码。插入后双击图形修改节点、连线与协议文字。']
    for example in EXAMPLES:
        parts += ['## '+example.title,example.description,example.markdown]
    return '\n\n'.join(parts)+'\n'
