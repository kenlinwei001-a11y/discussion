# 行业规则工坊（知识处理专家 · 纯类别级形包系统 `foundry_db`）

本目录专职负责 **「行业规则工坊（类别共性形包系统）」**。  
> **双系统物理分离说明**：单篇历史过会终稿的目录树索引、时间筛选与判例检索系统（`vault_db`）已彻底剥离至独立目录 [../pageindex](../pageindex)。本目录不再包含任何 `PageIndex` 或 `ref_tree` 目录树资产。

| 文件名 | 类型 | 说明 |
| :--- | :---: | :--- |
| [PRD-knowledge-studio-frontend.md](./PRD-knowledge-studio-frontend.md) | 研发级 PRD（`v5.0` 定稿） | **纯形包系统独立工程规格书**：含 `foundry_db` PostgreSQL DDL、从判例库选取样本求交集 API、全量行内 CRUD、左栏划词补录与 13 项完整性校验规范 |
| [knowledge-studio-workspace.html](./knowledge-studio-workspace.html) | HTML 交互原型 | 纯规则工坊双栏工作台（`① 样本与指标` / `② 公式、范例与批注` / `③ 冲突与模板属性`），已剥离章节目录树与单篇判例筛选，内置《将台乡完全中学》真机抽取规则数据 |
| [plan-c-shape-pack-expert.md](./plan-c-shape-pack-expert.md) | 工程架构文档 | 胖底座（`core/`）+ 瘦垂类插件（`plugins/<id>/`）架构方案、`v2.0 → v2.8` 重构记录 |
| [知识处理专家-方案C重构版-v2.8.zip](./知识处理专家-方案C重构版-v2.8.zip) | 专家包 ZIP（最新） | `v2.8` 纯净形包定稿包（已 100% 物理剥离 `PageIndex` 与 `ref_tree`；含五刀提速编排器、第3章规模推导链、第5章选型规则、要件过渡表述与建设性质串台检测；19 个底层 Skill 字节级未改；实测 **`13/13` E2E 100 分**） |
| [smoke-data/SMOKE-REPORT.md](./smoke-data/SMOKE-REPORT.md) | 真实抽取冒烟报告 | 将台乡完全中学标注版实抽结果与缺陷修复记录 |
