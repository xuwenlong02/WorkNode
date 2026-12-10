# Cytoscape.js

- 上游：https://github.com/cytoscape/cytoscape.js
- 版本：3.33.1（固定的稳定版；地图离线加载，不请求 CDN）
- 许可证：MIT，完整许可证见同目录 LICENSE。
- 来源：https://cdn.jsdelivr.net/npm/cytoscape@3.33.1/dist/cytoscape.min.js
- SHA-256：`f55947f3daa3bae53209d4b885c195c157f595c225e508a6b382598d9452d6e2`

map.js / map.css / index.html 是 WorkNode 的界面适配。布局、图形渲染、拾取、平移和缩放使用 Cytoscape.js。

## D3 hierarchy

- 上游：https://github.com/d3/d3-hierarchy
- 固定版本：3.1.2；ISC，见随版本核对的 LICENSE-d3-hierarchy。
- 来源：https://cdn.jsdelivr.net/npm/d3-hierarchy@3.1.2/dist/d3-hierarchy.min.js
- SHA-256：`a8771380454be89ec5ffe9a6396ba7c247081e348ae740dc9cb9629abd4c0e43`
- 使用 treemapResquarify 在已固定的父区域内分配子区域，只对首次出现的子区域布局；地图缩放不触发布局。
- 依赖已随界面资源本地提供，不需要 CDN、Node.js 或额外 Python 依赖。
