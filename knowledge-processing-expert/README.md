# 知识处理专家（Knowledge Processing Expert · Plugin Foundry）

本目录集中归档 **「知识处理专家」** 的完整交付资产。  
**严格输入边界**：仅处理 **3 份历史过会标杆报告 + 预置 304 法定大纲 JSON**（不越界处理国标/地标/政策 PDF）。

| 文件名 | 类型 | 说明 |
| :--- | :---: | :--- |
| [PRD-knowledge-studio-frontend.md](./PRD-knowledge-studio-frontend.md) | 研发级 PRD（`v4.0` 定稿） | **可直接开工的工程规格书**：含全组件 UI 交互规格、PostgreSQL 建表 DDL、REST+SSE API 契约、显式报告时间/建设性质三级判例检索与净单方造价对标算法、四色防串台消费协议及 QA 验收用例 |
| [knowledge-studio-workspace.html](./knowledge-studio-workspace.html) | HTML 交互原型 | 100% 视觉同源于 [推演写作工作台](../docs/writing-harness-workspace.html)，内置《将台乡完全中学（会上标注版）》真机抽取数据（含报告时间/建设性质筛选、净口径造价基准、规模推导链、要件过渡表述与性质串台检测） |
| [plan-c-shape-pack-expert.md](./plan-c-shape-pack-expert.md) | 工程架构文档 | 胖底座（`core/`）+ 瘦垂类插件（`plugins/<id>/`）架构方案、`v2.0 → v2.7` 重构与实测记录 |
| [知识处理专家-方案C重构版-v2.7.zip](./知识处理专家-方案C重构版-v2.7.zip) | 专家包 ZIP（最新） | `v2.7` 交付级定稿包（含 `ref_tree v2`、第3章规模推导链、第5章选型规则、要件过渡表述、净造价四件套拆算、建设性质串台检测及 `fast_extract_orchestrator.py` 五刀提速编排器；19 个底层 Skill 字节级未改；实测 **`14/14` E2E 100 分**） |

| [smoke-data/SMOKE-REPORT.md](./smoke-data/SMOKE-REPORT.md) | 真实抽取冒烟报告 | 将台乡完全中学标注版实抽结果、专家缺陷与修复、前端调整依据；数据 [jiangtai-smoke.json](./smoke-data/jiangtai-smoke.json) 已嵌入前端原型 |
