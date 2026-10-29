"""工作产出包（拆分自旧 ui/work_products.py 单文件，职责单一化）。

- ``panel`` —— 薄 hub：项目选择 + 三页卡片入口 + 懒构造子页路由；
- ``doc_page`` —— 文档页骨架（requirements/design/artifacts 共用）；
- ``artifacts_page`` —— 开发产物四标签（产物文档/PR 记录/PR 检视/运行产出）；
- ``pr_table`` / ``pr_loader`` —— PR 表格与抓取链（整段搬移，行为不变）。

对外只暴露 ``WorkProductsPanel``（main_window 的 import 与用法不变）。
"""

from ui.work_products.panel import WorkProductsPanel

__all__ = ["WorkProductsPanel"]
