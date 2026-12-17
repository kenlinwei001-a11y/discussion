# 「知识处理专家」前端产品需求文档（PRD）

> **文档版本**：`v3.0（100% 基于 v2.4 ZIP 真实 20 Skill + 27 脚本反向推导定稿版）` ｜ **编制日期：2026-12-17**  
> **唯一设计真相源**：[知识处理专家-方案C重构版-v2.4.zip](./知识处理专家-方案C重构版-v2.4.zip)（含 20 个 Skill、27 个 `core/scripts/`、8 类图谱节点、七族关系、五级证据充分性、五类冲突待审与 14 项 E2E 门禁）  
> **视觉基线**：100% 同源于 [推演写作工作台](../docs/writing-harness-workspace.html)（曜石黑 `#141515` + 板岩钢蓝 `#648695` + 赤陶橙 `#D86843` + Apple 液态磨砂玻璃 + SF 线性 SVG 图标 + 灵动岛）。

---

## 0. 第一性原则：ZIP 真实能力 ↔ 前端 4 工作面 1:1 映射表

本 PRD 严禁脱离后端凭空造界面；每一个页面模块都严格对应 `v2.4.zip` 内部真实存在的 Skill、脚本与产物契约：

| 前端工作面 | 1:1 绑定的 ZIP 内真实 Skill（共 20 个） | 1:1 绑定的 `core/scripts/`（共 27 个） | 真实数据产物 |
| :--- | :--- | :--- | :--- |
| **工作面 ①：语料解析与 PageIndex 树** | `document-parsing` · `semantic-chunking` · `sentence-segmentation` · `knowledge-processing-toolchain` | `corpus.py` · `cross_doc_aligner.py` · `intake_scan.py` · `pipeline_runner.py` | 带稳定 ID 的 Chunk / Sentence IR、4 维分类标签 `taxonomy_tags`、单篇/合并 PageIndex 树 |
| **工作面 ②：语义图谱与证据冲突审计台** | `entity-extraction` · `entity-resolution` · `ontology-resolution` · `fact-extraction` · `relation-extraction`（七族）· `reasoning-extraction` · `claim-extraction` · `evidence-extraction` · `claim-evidence-binding`（五级）· `claim-validation` · `provenance-binding` · `conflict-detection`（五类）· `extraction-quality-audit` · `semantic-graph-compilation` | `audit.py` · `chain.py` · `claim_derive.py` · `reconcile.py` · `impact.py` · `validators.py` · `schema.py` | 统一语义图谱 **8 类节点**（`entities / facts / relations / reasoning / claims / evidence / conflicts / validations`）、五级证据表、七族跨章关系网、五类冲突待审台、孤立节点/污染审计表 |
| **工作面 ③：知识泛化与瘦插件精修** | `knowledge-generalization` · `feasibility-report-edu-research`（垂类插件入口） | `table_formula_miner.py` · `shape_to_pack.py` · `snippet_desensitizer.py` · `extract_docx_comments.py` · `plugin_resolver.py` | `shape-extraction.yaml`（含 `anti_aliases`）、`pack.yaml`（4 类逻辑自验真 + 逆向条款绑定）、`gold_snippets/ch01-10`、`rejections.yaml`、`ref_tree.json` |
| **工作面 ④：E2E 门禁与不可变发布** | 全包完整性校验（含 19 个底层 MCP Skill 字节级锁定） | `eval_plugin_e2e.py`（14 项）· `gate_cli.py` · `pre_outbound_sanitize.py` · `post_submit_gate.py` | `14/14` 回归评测报告、不可变版本包 `releases/vX.Y/`、在途项目版本保护清单 |

> **严格输入边界**：仅处理 **3 份历史过会标杆报告（含标注版）+ 预置 `gov-304-2023.json` 法定大纲**，不越界处理国标/地标/政策 PDF（仅通过只读标准 MCP 做逆向条款绑定）。

---

## 1. 视觉与交互一致性规范（95 分 Apple HIG 标准）

- **三色克制体系**：曜石黑 `#141515`（主字/徽标/灵动岛/主操作）、板岩钢蓝 `#648695`（就绪/PASS/SUPPORT/强交集）、赤陶橙 `#D86843`（待审/冲突/翻红/泄露/INSUFFICIENT）；**全站零彩色系统 Emoji**，统一使用 `1.5px` SF 线性 SVG 图标与 Apple iOS 滑动开关；
- **标志性组件**：`56px` 悬浮液态顶栏（左角含「前店推演写作 ↔ 后厂知识工坊」App Switcher）、曜石黑灵动岛（实时聚合 E2E 与待审冲突数）、顶部 `.nba-capsule` 引导胶囊、三栏悬浮玻璃布局（`254px` 左侧栏 + 中央主画布 + `348px` 右侧 **实时对象透视镜 Inspector**）。

---

## 2. 四大工作面功能详述

### 工作面 ①：语料解析与 PageIndex 树（工具层确定性入口）
1. **真实上传弹窗 + 4 维自动分类标签（`taxonomy_tags`）**：
   - 上传 `.docx/.pdf`（支持标记 `会上标注版` 触发 `extract_docx_comments.py`），自动打标并支持人工修正：`sector_path`（如 `教育/基础教育/小学`）、`building_subtypes[]`（如 `建筑工程-教学楼`、`建筑工程-食堂`）、`region_tag`（如 `北京-朝阳`）、`doc_role`；
   - 顶部默认挂载预置只读基线 `core/outlines/gov-304-2023.json`，零重复上传大纲。
2. **PageIndex 树形结果浏览页（Master-Detail）**：
   - 切换查看 `合并脱敏树 / 单篇报告树`，左侧展示带页码区间的 10 章可折叠目录树与稳定 `chunk_id / sentence_id` 统计；
   - 右侧展示选中节点的 `summary`、`coverage_topics`（可人工增删）、`cited_policies`、`extracted_tables` 与 **`确认签收本节点`** 按钮。

---

### 工作面 ②：语义图谱与证据冲突审计台（ZIP 灵魂核心 · 8 类节点全覆盖）
本工作面直接映射 `v2.4.zip` 最厚重的 14 个语义抽取与审计 Skill，包含 4 个子 Tab：

1. **子 Tab 2.1：8 类图谱节点总览与溯源链检查（`semantic-graph-compilation` + `provenance-binding`）**
   - 顶部 8 格紧凑指标卡实时展示图谱 8 类对象计数：`Entities` / `Facts` / `Relations(七族)` / `Reasoning` / `Claims` / `Evidence` / `Conflicts` / `Validations`；
   - 下方展示可点击的 **`Decision → Claim → Reasoning → Fact → Evidence → Sentence → Document` 溯源链检查表**（由 `chain.py` 校验，标出 `0 悬空引用` 或一键定位断链）。
2. **子 Tab 2.2：论断与五级证据充分性（`claim-extraction` + `claim-evidence-binding` + `claim-validation`）**
   - 按 ZIP 原生 **五级证据充分性** 精准分类展示每条 Claim 的绑定状态：
     - `SUPPORT（充分支持）` / `PARTIAL_SUPPORT（部分支持）` → **🔵 板岩蓝实心 / 描边**；
     - `CONTEXT（背景参考）` → **浅灰胶囊**；
     - `CONTRADICT（证据矛盾）` / `INSUFFICIENT（证据不足）` → **🟠 赤陶橙告警**；
   - 点击任意 Claim，右侧透视镜展示其绑定的 `Reasoning` 推导步骤、逐字 `Evidence` 原文摘录与 `Quote-Before-Value` 存在性验真结果，支持总工人工签收或退回。
3. **子 Tab 2.3：七族跨章关系网（`relation-extraction`）**
   - 完整支持 ZIP 定义的 **七族开放词表过滤**：**A 推理 / B 结构(`sum`) / C 借用引用 / D 对齐消歧 / E 资产治理 / F 规则超边(`n→1`) / G 约束**；
   - 上方渲染交互式 SVG 跨章拓扑图，下方展示带 **必需载荷（Payload）** 校验的三元组表，支持逐条 **`确认签收 / 驳回`**。
4. **子 Tab 2.4：五类冲突待审台与质量审计（`conflict-detection` + `extraction-quality-audit` + `audit.py`）**
   - 严格遵守 ZIP 铁律 **“冲突只登记「待审」而不擅自裁决”**，按 **5 类冲突**（`数字冲突` / `时间冲突` / `实体消歧冲突` / `Claim 冲突` / `版本冲突`）列出双方原文出处，交专家手动拍板（`采纳 A` / `采纳 B` / `保留待审`）；
   - 右侧抽屉实时输出 `audit.py` 质量审计指标：`证据覆盖率`、`孤立节点数`、`跨项目污染检查（0）`、`Schema 校验通过率`。

---

### 工作面 ③：知识泛化与瘦插件精修（`knowledge-generalization` + 造包 5 大活资产）
将工作面 ② 审完的图谱按 **形值分离（`3/3 强交集` / `2/3 准交集` / `1/3 个案剥离`）** 泛化沉淀为瘦插件 5 大活资产（5 个子 Tab）：
1. **抽取形包（`shape-extraction.yaml`）**：含 `aliases`、`anti_aliases` 伪同义词互斥黑名单、8 要素事实契约与必填开关；
2. **四类逻辑与自验真（`pack.yaml`）**：确定性公式 / 声明式分段函数 / 量化硬约束 / 跨章规则，3 份报告反代验真 + 只读标准 MCP 逆向条款绑定 + 右侧 AST 实时试算翻红；
3. **10 章 `[SLOT]` 脱敏切片（`gold_snippets/ch01-10`）**：双栏对照 + 黑曜石划词悬浮气泡（`.sel-bubble`）实现漏脱敏修复与法定常数防误杀还原；
4. **历史退审雷区（`rejections.yaml`）**：点击卡片在右侧溯源 `extract_docx_comments.py` 抽出的原始 Word 批注；
5. **PageIndex 脱敏参考树（`ref_tree.json`）**：供 WorkDSH PageIndex 插件通过 2-Tool MCP（`pageindex_get_node` / `pageindex_search_tree`）对外只读检索，右侧内置 MCP 试查沙盒。

---

### 工作面 ④：14 项 E2E 门禁与不可变发布（`eval_plugin_e2e.py` + `gate_cli.py`）
- 运行 `P1–P6` + `E1–E8` 全部 14 项真数据流 E2E 门禁（必须 `14/14 · 100分` + `0 未裁决阻断冲突` + `0 实体泄露` 才解锁发布）；
- 实行 **不可变版本锁定发布**：存量在途项目默认锁定原版本绝不中断，新建项目自动加载最新版本，支持秒级回滚。

---

## 3. 后端支撑度透明清单（75% 已有脚本 + 25% 待封装）

- **✅ 已有确定性脚本并实跑验真（75%）**：`corpus.py`、`cross_doc_aligner.py`、`table_formula_miner.py`、`extract_docx_comments.py`、`shape_to_pack.py`、`snippet_desensitizer.py`、`audit.py`、`chain.py`、`reconcile.py`、`validators.py`、`pipeline_runner.py`、`gate_cli.py`、`eval_plugin_e2e.py`（14/14 全绿）。
- **🟡 待后端工程封装（25%）**：FastAPI REST/SSE 网关、4 维 `taxonomy_tags` 自动打标入库接口、逆向条款绑定脚本（只读调 `std_search`）、不可变版本发布服务、WorkDSH PageIndex MCP Server。
