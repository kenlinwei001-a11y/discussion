# 历史判例库（Precedent Vault · `vault_db`）

> **核心消费者**：方案 C「推演写作 Agent」。Agent 在撰写**每一个子章节**时，从本库读取对应历史过会判例的**三维写作参考契约**：
> 1. **覆盖的关键内容**（段落推进要点清单 + 必配业务表头列结构 + 本节引用规范）
> 2. **字数与段落配比**（判例实写字数、建议写作字数区间 `±15%`、段落数、平均段长、附表数、全篇占比）
> 3. **文体措辞与句式骨架**（工程咨询语体分类、标志性公文/工程句式骨架、高频专业动词与术语搭配、反网文套话禁令，以及物理剥离 `<case_val>` 旧项目专有值后的完整脱敏文体母版）

## 目录清单

- **[PRD-pageindex-precedent-vault.md](./PRD-pageindex-precedent-vault.md)**（`v2.0`）：面向推演写作 Agent 的子章节三维参考契约、`vault_db` PostgreSQL DDL 与治理台规格说明书。
- **[precedent-vault-workspace.html](./precedent-vault-workspace.html)**：历史判例库管理与三维参考检视前端（完整内置 221 页《朝阳区将台乡 1016-031 地块完全中学》全部 **105 个子章节三维参考契约 + 41 张真实业务原表**，支持判例启停开关、105 节目录树浏览、三维参考卡片加高编辑与 `⤢` 放大编辑）。
- **[scripts/build_case_index.py](./scripts/build_case_index.py)**：纯标准库确定性单篇判例建库引擎（`<1 秒` 提取 105 节目录树、关键内容要点、字数配比、文体措辞句式、41 张双态原表与净单方造价基准）。
- **[scripts/search_case_index.py](./scripts/search_case_index.py)**：4-Tool 只读检索与读取引擎（`read_section` 直接输出 `agent_reference_contract: {1_key_content_points, 2_length_guide, 3_style_and_diction}`）。
- **[scripts/patch_vault_frontend.py](./scripts/patch_vault_frontend.py)**：将 `cases/case-jiangtai-202511/` 全量真实判例注入前端原型的自动化构建脚本。
- **[cases/case-jiangtai-202511/](./cases/case-jiangtai-202511/)**：实测生成的《将台乡完全中学》单篇判例档案（`case_manifest.json`、`case_tree.json`、`case_chunks.jsonl`）。
