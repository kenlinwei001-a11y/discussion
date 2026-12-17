# 历史判例库（Precedent Vault · 单篇 PageIndex 引擎）

本目录是与 [../knowledge-processing-expert](../knowledge-processing-expert)（**行业规则工坊 / 类别形包库**）彻底解耦的 **独立系统与独立数据库**：
- **颗粒度**：**1 份历史过会终稿 = 1 份独立 PageIndex 判例档案**（高频批量自动入库、`0.6 秒/篇` 确定性建树、零人工算式精修）；
- **核心能力**：对标 Harvey Vault，支撑 **按报告时间/建设性质/地区/难点标签筛选相似终稿**、**跨行业按建筑单体（如食堂/人防）搜局部小节**、**净口径工程费单方横向对标预警**、以及 **借骨不借肉（`<case_val>` 防串台标记）同屏对照与骨架借用**。

## 目录资产清单

| 文件 / 目录 | 类型 | 说明 |
| :--- | :---: | :--- |
| [PRD-pageindex-precedent-vault.md](./PRD-pageindex-precedent-vault.md) | 研发级 PRD（`v1.0`） | 独立数据库 `vault_db` PostgreSQL DDL、4-Tool 只读检索契约、三级漏斗评分公式、`<case_val>` 防串台协议、与「行业规则工坊」双系统协同接口及验收标准 |
| [precedent-vault-workspace.html](./precedent-vault-workspace.html) | 前端交互原型 | 100% 视觉同源于 [可研写作台](../docs/writing-harness-workspace.html) 与 [行业规则工坊](../knowledge-processing-expert/knowledge-studio-workspace.html)（对用户展示为「历史判例库」，隐藏底层技术黑话），内置将台中学真机实抽判例树与 `<case_val>` 原文对照 |
| [scripts/build_case_index.py](./scripts/build_case_index.py) | 单篇建库引擎 | 纯 Python 标准库：输入单篇过会终稿 `.docx`，`< 1 秒` 产出 `case_manifest.json` + `case_tree.json` + `case_chunks.jsonl`（自动包裹 `<case_val>` 与生成 `skeleton_text`） |
| [scripts/search_case_index.py](./scripts/search_case_index.py) | 三级检索与对标引擎 | 纯 Python 标准库：实现 `search_cases`、`locate_sections`、`read_section`（`sidecar_view` / `skeleton_only` 双模式）与 `benchmark_cost` |
| [cases/case-jiangtai-202511/](./cases/case-jiangtai-202511) | 真机判例档案样本 | 基于 221 页《朝阳区将台乡 1016-031 地块完全中学可研（会上标注版）》实跑生成的完整单篇 PageIndex 档案（`105` 个章节节点、`7,171 元/m²` 净工程费单方、`10` 个单体与难点标签） |

## 快速命令行验证

```bash
# 1. 将单篇过会终稿编译入判例库（实测 221 页耗时 ~0.64 秒）
python3 pageindex/scripts/build_case_index.py \
  --docx <历史过会终稿.docx> \
  --out-dir pageindex/cases/<case_id> \
  --report-date 2025-11 \
  --build-nature 新建

# 2. 三级漏斗检索相似终稿 + 定位具体难点小节 + 净口径单方偏离预警
python3 pageindex/scripts/search_case_index.py \
  --cases-dir pageindex/cases \
  --build-nature 新建 \
  --date-from 2024-01 \
  --query "绿建三星 保温" \
  --proposed-cost 10500
```
