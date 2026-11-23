# WorkNode Profiler 实装与验证

2026-10-17。入口为“开发助手 → Profiler / 性能分析”。设备采集与本地分析独立运行；用户点击「AI 分析」时复用项目模型配置生成证据报告，不接入 AI 工作流。

本日扩展：加入应用与进程选择、9 种采集入口、CPU/内存/I/O 趋势、Native 分配、Java/ArkTS 堆与双快照比较、TSan/ASan/LSan/LeakCanary 诊断、时间线与显式 AI 分析。时长现在为 2–300 秒。当前操作与边界见[设备与开发助手](../../../设备与开发助手.md#开发助手与-profiler)。下方保留首次接入时的采集与验证记录；扩展回归记录见[390 项模块检查](../../../validation/profiler-expanded-regression-20261017.json)，真机扩展见[Native 分配/帧记录](../../../validation/profiler-expanded-device-20261017.json)与 [Ark 单次取流和连续采集边界](../../../validation/profiler-expanded-ark-20261017.json)。

## 已接入的操作

选择项目，刷新并选择设备，选择系统 Trace 或 Harmony Native CPU，设置2～60秒时长后点击“开始采集”。应用自动探测工具、生成配置、录制、拉取、解析并保存记录。Native CPU 填应用包名或明确 PID；系统 Trace 不启动用户应用。

“概览”直接绘制记录内已有的CPU运行时长、线程运行时长、切片累计时长、CPU采样热点，可用指标下拉切换。时间范围取实际记录，不用请求的采集时长冒充覆盖范围。双击热点行会定位对应只读 SQL 明细。切片累计时长与采样事件占比都有明确标签，不显示伪造的整机 CPU 利用率。

“导入记录”支持 Perfetto、Chrome Trace JSON、htrace/ftrace、cpuprofile、HiPerf文本报告及独立SQLite数据库。perf.data走HiPerf报告路径，不假设Trace Streamer能直接解析。真实原始文件保存在项目 `.worknode/profiler/<sessionId>/`，与摘要、命令、采集配置、工具版本/哈希和日志关联；分析器缺失时保留原始数据并显示“待分析”，配置工具路径后可重新分析。

设备管理中的全局工具路径支持 `trace_processor`、`trace_streamer` 和 `hiperf`；项目可用 `.worknode/profiler-tools.json` 覆盖同名路径。Perfetto必须是SQL CLI `trace_processor_shell`，Android Studio私有 `trace_processor_server/trace-processor.exe`不是同一CLI。

## 实现边界

| 能力 | 实现 | 本轮验证 |
| --- | --- | --- |
| Android系统Trace | 生成二进制Perfetto TraceConfig，设备perfetto录制，拉取后公开SQL CLI导出SQLite | 传输/停止/清理假设备测试；真实Perfetto v58.2处理公开格式小fixture，逐条核对切片值。未连接Android真机 |
| Harmony系统Trace | hiprofiler_cmd + ftrace-plugin，独立随机目录，Trace Streamer转DB | 真机API24完整2秒采集、拉取、解析和清理成功 |
| Harmony Native CPU | 独立hiperf -p/-d/-o采样，同次连接自动生成设备report；离线可用hiperf_host | 假设备验证命令、原始归档、report路由和清理；真实文本fixture解析为热点。没有自行选择用户进程采集 |
| 离线cpuprofile/SQLite | 原始拷贝和SHA-256身份，采样/表结构/摘要查询 | 真实fixture、真实SQLite文件验证 |
| 可视化/项目归属 | 原生PyQt控件与QPainter；项目切换保留原任务owner，关闭项目仅取消该owner | 原生离屏UI测试、宿主导航与退出测试；无真实WebEngine实例 |
| Flutter Dart / ArkTS堆 / Java分配 | 尚未接入 | 界面明确显示能力边界，不以native采样代替语言堆/帧 |

SQL只读，最多200行、128列、512KiB总输出、单格4096字符、默认2秒上限；SQLite写入/ATTACH/扩展加载被拒绝，递归超时会中断。解析器在后台运行，原始数据不经Qt文本流或AI事件流传输。

## 停止与资源归属

Android Perfetto及hiperf只向本次随机路径匹配的PID发送停止信号。Harmony hiprofiler使用有界会话；提前停止或取消会等该短会话正常结束，避免以全局kill破坏其它IDE会话。已有完整或部分Profiler服务、已有采集客户端均不接管，进程查询失败也不能当成“没有服务”。

本次从无服务状态启动的hiprofiler守护进程会保存PID和starttime；只有当前所有守护进程都匹配、无其他采集客户端时，才通过设备受托命令关闭，并核对退出。设备私有目录只按随机sessionId清理。设备断连时保留清理警告，不声称已经清理。HDC传输退出码0不表示远端命令成功，调用方和共享设备层均验证远端退出码。

真机发现并修复了两处只能靠实际执行发现的问题：hiprofilerd以独立UID运行，shell默认0755目录导致客户端打印DONE但没有文件；现在仅将本次临时目录设为0733。该版本 `hiprofiler_cmd -k` 成功关闭服务仍可能返回1，因此服务的启动/关闭以经过身份核对的实际进程状态为准，文件成功以非空真实文件和解析结果为准。

## 验证结果

`tests.test_profiling` 25项、`tests.test_profiler_ui` 5项通过；加上宿主 `tests.test_development_pages` 5项，共35项通过。其中包含真实Perfetto工具执行，不只是模拟解析器。真实Harmony系统采集得到331,821字节htrace，解析出1362条sched_slice、194条callstack、1258条measure、64条process、280条thread；完成时lease为0、两个守护进程及采集客户端均已退出、随机远端目录不存在。仅匿名统计与命令模板保存于仓库；设备原始记录和过程日志留在仓库外的本地验证目录。[匿名验证记录](implementation-validation.json)

## 扩展接口

`ui/development_assistants.py` 提供 `AssistantSpec(id,title,description,factory)`、全局 `register_assistant` 和页面级 `register_assistant`。factory延迟创建QWidget；创建应用时不枚举设备。宿主调用 `on_show()`进入首工具，调用 `set_workspace(path)`传入当前真实项目，项目关闭调用 `close_workspace(path)`，应用退出调用 `shutdown()`异步请求清理。

`ProfilerPanel`保持同一生命周期接口；后台任务绑定创建时的项目路径，切换当前项目不重定向已有任务。`ProfilerService`提供同步的worker操作 `import_trace`、`capture`、`analyze_record`、`query`、`list_records`，便于新界面或测试独立复用。测试不连接真实用户设备。
