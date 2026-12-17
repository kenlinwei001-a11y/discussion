# 知识处理专家（Knowledge Processing Expert · Plugin Foundry）

本目录集中归档 **「知识处理专家」** 的完整交付资产。  
**严格输入边界**：仅处理 **3 份历史过会标杆报告 + 预置 304 法定大纲 JSON**（不越界处理国标/地标/政策 PDF）。

| 文件名 | 类型 | 说明 |
| :--- | :---: | :--- |
| [PRD-knowledge-studio-frontend.md](./PRD-knowledge-studio-frontend.md) | 前端 PRD（`v3.4` 定稿） | **个人极简 3-Tab 操作台规范**：左侧原件划词补录、目录调度树 v2（篇幅预算/写作路由/前置提资/表头骨架）、第5章选型规则、五刀提速 80% 架构、自动入库与可配置标签体系 |
| [knowledge-studio-workspace.html](./knowledge-studio-workspace.html) | HTML 交互原型 | 100% 视觉同源于 [推演写作工作台](../docs/writing-harness-workspace.html)，内置《将台乡完全中学（会上标注版）》100% 真机抽取冒烟数据 |
| [plan-c-shape-pack-expert.md](./plan-c-shape-pack-expert.md) | 工程架构文档 | 胖底座（`core/`）+ 瘦垂类插件（`plugins/<id>/`）架构方案、`v2.0 → v2.6` 重构与实测记录 |
| [知识处理专家-方案C重构版-v2.6.zip](./知识处理专家-方案C重构版-v2.6.zip) | 专家包 ZIP（最新） | `v2.6` 交付级定稿包（含 `ref_tree v2`、百分比算式反推、第5章工程选型规则挖掘、`fast_extract_orchestrator.py` 五刀提速编排器；19 个底层 MCP Skill 字节级未改；实测 **`14/14` E2E 100 分**） |

| [smoke-data/SMOKE-REPORT.md](./smoke-data/SMOKE-REPORT.md) | 真实抽取冒烟报告 | 将台乡完全中学标注版实抽结果、专家缺陷与修复、前端调整依据；数据 [jiangtai-smoke.json](./smoke-data/jiangtai-smoke.json) 已嵌入前端原型 |
