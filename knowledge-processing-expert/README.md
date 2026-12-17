# 知识处理专家（Knowledge Processing Expert · Plugin Foundry）

本目录集中归档 **「知识处理专家」** 的完整交付资产。  
**严格输入边界**：仅处理 **3 份历史过会标杆报告 + 预置 304 法定大纲 JSON**（不越界处理国标/地标/政策 PDF）。

| 文件名 | 类型 | 说明 |
| :--- | :---: | :--- |
| [PRD-knowledge-studio-frontend.md](./PRD-knowledge-studio-frontend.md) | 前端 PRD（`v3.1` 定稿） | **个人极简 3-Tab 操作台规范**（`① 历史资料与目录` / `② 模板规则与范例` / `③ 检查与发布`）：砍掉 40% 后台图谱调试噪音、严禁暴露内部黑话、新增右侧原文对照高亮联动、个人四态冲突裁决（含自定义修正与个案忽略）、样板试跑验货与增量融合 |
| [knowledge-studio-workspace.html](./knowledge-studio-workspace.html) | HTML 交互原型 | 100% 视觉同源于 [推演写作工作台](../docs/writing-harness-workspace.html)（曜石黑 + 板岩钢蓝 + 赤陶橙 + Apple 液态磨砂玻璃 + SF 线性 SVG + 灵动岛），完整落地 `v3.1` 极简 3-Tab 与原文联动预览 |
| [plan-c-shape-pack-expert.md](./plan-c-shape-pack-expert.md) | 工程架构文档 | 胖底座（`core/`）+ 瘦垂类插件（`plugins/<id>/`）架构方案、`v2.0 → v2.5` 重构与实测记录 |
| [知识处理专家-方案C重构版-v2.5.zip](./知识处理专家-方案C重构版-v2.5.zip) | 专家包 ZIP（最新） | `v2.5` 交付级定稿包（经真实标注版报告冒烟修复：按 Word 样式识别章节、批注分类、写作属性色标、投资守恒校验、反同义词互斥，新增 `docx_role_miner.py`；已清理旧写作文字残留；含 `cross_doc_aligner.py` / `table_formula_miner.py` / `extract_docx_comments.py` + `ref_tree.json`；19 个底层 MCP Skill 100% 字节级未改；实测 **`14/14` E2E 100 分**） |

| [smoke-data/SMOKE-REPORT.md](./smoke-data/SMOKE-REPORT.md) | 真实抽取冒烟报告 | 将台乡完全中学标注版实抽结果、专家缺陷与修复、前端调整依据；数据 [jiangtai-smoke.json](./smoke-data/jiangtai-smoke.json) 已嵌入前端原型 |
