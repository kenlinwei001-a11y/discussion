# 可研报告场景：技术标准 JSONL 知识库与 MCP 检索架构方案

> **文档用途**：本文档整理了「AI 撰写可行性研究报告」场景下，Writing Agent 自动触发标准检索、构造结构化 Query，以及通过 MCP 访问已抽取的标准 JSONL 包（以 `GB 50099-2011` 样本包实测为准）的完整设计方案。
> **接力用法**：同事可直接阅读本方案，或将本 `.md` 文件直接拖入自己的 Antigravity / AI 对话框中作为上下文，接着讨论具体实现与代码落地。

---

## 1. 背景与核心问题

在 AI 撰写可研报告的过程中，Writing Agent 需要自动查询项目应遵循的国家/行业/地方技术标准，并精准引用具体条款、附表和计算公式。核心挑战在于：**不漏查、不幻觉、不引错版本、不丢失条款前提与附表**。

需要解决的 4 个核心环节：
1. **触发机制**：Writing Agent 何时、如何自动触发标准检索？
2. **Query 生成**：如何避免模糊自然语言查询，输出高精度的结构化检索参数？
3. **MCP 接入层**：如何高效索引并访问已抽取的 JSONL 标准库？
4. **条款级精准召回与扩展**：如何基于现有 JSONL Schema 做到条款、条文说明、附表、公式与例外条件的完整召回？

---

## 2. 现有技术标准 JSONL 包结构解析（基于 `GB 50099-2011` 样本）

实测样本包（`2. 中小学 - 建筑设计规范 - GB 50099—2011`）并非普通平铺切片，而是一套**原文与图谱分离（`SOURCE_SEPARATED_ONTOLOGY`）的运行时包（`STANDARD_JSONL_RUNTIME_V1`）**，共包含 14 个文件。

### 2.1 核心检索消费文件（6 类）

面向 MCP 检索与写作，核心只需消费以下 6 类文件（其余 `entities.jsonl` / `mappings.jsonl` / `evidence.jsonl` / `fragments.jsonl` / `clauses.jsonl` / `manifest.json` 作为底层溯源与完整性校验支撑）：

| 文件 | 样本规模 | 在检索链路中的角色 | 关键字段 |
| :--- | :--- | :--- | :--- |
| `standard.json` | 1 份 | 标准注册表 + 检索/写作/运行时契约 | `metadata.standard_code`、`retrieval_contract`、`report_contract`、`runtime_contract` |
| `mind_map.jsonl` | 465 行 | **目录导航树**（解决子条款脱离标题缺主语问题） | `business_path`（如 `4 场地和总平面→4.3 总平面→4.3.8`）、`parent_id`、`clause_no` |
| `sources.jsonl` | 515 行 | **唯一权威原文层**（正文 312 / 条文说明 166 / 表格 16 / 术语 11 / 封面前言 10） | `source_text_id`、`source_kind`、`normalized_text_candidate`、`pdf_pages`、`evidence_line_ids`、`writing_basis` |
| `rules.jsonl` | 508 行 | **约束等级与规则检索层** | `modality`（`MANDATORY` 19 / `REQUIRED` 226 / `PROHIBITED` 3 / `SHOULD_NOT` 76 / `RECOMMENDED` 53 等）、`semantic_group`、`clause_no` |
| `tables.jsonl` + `formulas.jsonl` | 16 + 8 行 | 表格与公式索引 | `table_no`、`formula_name`、`linear_expression`、`source_text_ids` |
| `relations.jsonl` | 15,880 行 | **图谱扩展引擎**（自动补全上下文与边界条件） | `EXPLAINS`(163)、`USES_TABLE`(16)、`USES_FORMULA`、`CONDITIONAL_ON`(71)、`HAS_EXCEPTION`(13)、`SUPPORTS_REPORT_SECTION`(2285) |

### 2.2 `standard.json` 自带的核心契约（MCP 与 Agent 必须遵守）

- **`retrieval_contract`**：
  - 精确检索键（`exact_keys`）：`standard_code`、`clause_no`、`source_part`、`object_id`。
  - 必扩关系边（`required_expansion_edges`）：`DERIVED_FROM`、`CONDITIONAL_ON`、`HAS_EXCEPTION`、`USES_TABLE`、`USES_FORMULA`。
  - 引文政策（`quote_policy`）：正式引文必须经对照回到原文、`pdf_pages` 与证据行并复核；检索文本不得直接作为已核正式引文。
  - 六态合规结果（`outcomes`）：`符合`、`不符合`、`资料不足`、`不适用`、`冲突`、`需人工复核`。
- **`report_contract`**：
  - 支持任务：`引用标准`、`按标准写内容`、`按标准计算`、`按标准分析`、`写入计算分析结果`。
  - 硬性红线（`prohibitions`）：不得将 OCR 检索文本当作已核引文；不得缺资料自动判不符合；不得混用标准版本或补造公式。
- **`runtime_contract`**：
  - `database: "DERIVED_NOT_STORED"`：运行期索引数据库由 JSONL 派生构建，不反向污染原 JSONL 事实包。

---

## 3. Writing Agent 自动触发机制与 Query 设计

不要仅靠模型“自觉”调工具，建议采用 **三层触发机制**：

### 3.1 三层自动触发
1. **写前章节规划触发（主机制，最稳妥）**
   - 在写某章节正文之前，先产出节级提纲/合规检查点，调用 `browse_mind_map` 浏览相关规范章节目录（`business_path`），并调用 `get_mandatory_clauses` 拉取对应章节下所有 `MANDATORY` / `PROHIBITED` 强条作为底线约束。
2. **写中 ReAct 条件触发（处理具体参数/公式/表格）**
   - 在 System Prompt 中写死硬约束：凡涉及标准号、定额指标、公式计算、强制性条文，**禁止凭模型记忆补全**，必须先通过 MCP 拿到 `source_text_id` 与原文；若缺项目事实，必须输出“资料不足”。
3. **写后引用核验兜底（防漏检）**
   - 正文生成后，扫描文中出现的所有标准号与条号，核对是否均存在对应的 MCP 检索记录与 `source_text_id`，存在“裸引”则触发精确回查。

### 3.2 结构化 Query 输出格式
通过 MCP Tool 的 JSON Schema，倒逼 Writing Agent 输出**语义问句 + 精确过滤条件**分离的结构化 Query（对齐 `exact_keys`）：

```json
{
  "query": "综合实验室 固定实验桌 开敞空间 面积要求",
  "standard_code": "GB 50099-2011",
  "source_part": "BODY",
  "source_kind": ["BODY_CLAUSE", "TABLE"],
  "modality": ["MANDATORY", "REQUIRED", "RECOMMENDED"],
  "top_k": 5
}
```

---

## 4. MCP Server 架构与工具设计

### 4.1 索引层设计（遵循 `DERIVED_NOT_STORED`）
- **不要每次调用都线性扫描 JSONL 文件**。
- MCP Server 启动时（或检测到 `manifest.json` 哈希变更时），自动扫描标准库根目录下的所有标准包，在本地临时 SQLite（`FTS5` 全文倒排索引 + 关系邻接表）和可选轻量 Embedding 向量库中派生构建索引，实现毫秒级查询。

### 4.2 建议暴露的 5 个高内聚 MCP Tools（“导航 → 粗检 → 精读扩展”）

| MCP Tool | 定位 | 核心逻辑与返回 |
| :--- | :--- | :--- |
| `list_standards(keyword?)` | 目录发现 | 读取各标准包 `standard.json`，返回标准号、名称、生效状态、专业复核状态。 |
| `browse_mind_map(standard_code, parent_id?)` | 树形导航 | 读取 `mind_map.jsonl` 按层展开 `business_path`，让 Agent 像翻规范目录一样精准定位章节。 |
| `search_clauses(query, standard_code?, source_part?, source_kind?, modality?, top_k=5)` | 混合粗检 | 在 `mind_map.business_path + sources.normalized_text_candidate` 上执行 **SQLite FTS5 (BM25) + 向量双路召回 → RRF 融合（可选 Reranker）**，仅返回摘要列表（`clause_no`、`business_path`、`modality`、`source_text_id`、片段）。 |
| `get_clause_bundle(standard_code, clause_no)` | **精读 + 图谱自动扩展（核心）** | 严格落实 `required_expansion_edges`，给定条号后沿 `relations.jsonl` 一次性打包返回：<br>1. **正文原文**（`sources.jsonl` 的 `BODY_CLAUSE`）<br>2. **条文说明**（沿 `EXPLAINS` 边或同条号 `COMMENTARY`）<br>3. **规则属性**（`rules.jsonl` 的 `modality`/`conditions`/`exceptions`）<br>4. **关联表格与公式**（沿 `USES_TABLE` / `USES_FORMULA` 拉取 `TABLE` 原文与 `formulas.jsonl`）<br>5. **前提与例外**（沿 `CONDITIONAL_ON` / `HAS_EXCEPTION` / `REFERENCES`）<br>6. **溯源标记**（`source_text_id`、`pdf_pages`、`evidence_line_ids`、`formal_citation_status`） |
| `get_mandatory_clauses(standard_code, chapter_prefix?)` | 强条底线检查 | 过滤 `rules.jsonl` 中 `modality in ["MANDATORY", "PROHIBITED"]` 并关联 `sources.jsonl` 原文返回。 |

### 4.3 端到端调用闭环示意

```text
1. [Writing Agent - 写前规划]
   确定本节为“教学用房建设方案”，需核查中小学建筑设计规范
        │
2. [MCP: browse_mind_map / get_mandatory_clauses]
   定位“5.3 专用教室与实验室”章节，拉取该章全部强制性条文
        │
3. [MCP: search_clauses]
   输出结构化 Query（query + standard_code + source_kind）→ 返回 Top-5 摘要
        │
4. [MCP: get_clause_bundle]
   选中关键条号（如 5.3.25），一次性获取：正文 + 条文说明 + 关联附表 + 前提例外 + PDF页码
        │
5. [Writing Agent - 生成正文]
   按条款原文与指标撰写，保留溯源（[GB 50099-2011 第5.3.25条, Pxx, 待核PDF]），缺项目事实时标“资料不足”
```

---

## 5. 样本实测发现的 2 个实战避坑点

1. **原文引用必须严格以 `sources.jsonl` 为准，不可直接返回 `rules.jsonl.statement`**
   - 样本中 `rules.jsonl` 存在局部 OCR 串条现象（例如 `RULE-BODY-6` 的 `statement` 将 `2.0.6`、`2.0.7`、`2.0.8` 拼接在了一起）。
   - **处理策略**：`rules.jsonl` 仅用于 `modality` 过滤和辅助召回；返回给 Writing Agent 的原文必须通过 `source_text_id` 回到 `sources.jsonl` 读取，并透传 `pdf_pages` 与 `formal_citation_status`（当前为 `CANDIDATE_REQUIRES_HUMAN_VERIFICATION`），严格满足 `quote_policy`。
2. **`attributes.jsonl` 不要单独作为检索入口返回给写作**
   - 样本中 `attributes.jsonl` 的 `name` 多为泛化的 `"数值"`，且明确标注了 `is_primary_basis_for_writing: false`（“数值须核对原表”）。
   - **处理策略**：涉及表格指标时，由 `get_clause_bundle` 沿 `USES_TABLE` 边直接把 `sources.jsonl` 中 `source_kind == "TABLE"` 的完整表格原文返回给 Agent 读表；`attributes.jsonl` 仅用于程序化计算槽位或辅助校验。

---

## 6. 给接力同事的下一步建议（可直接复制向 AI 提问）

同事将本文档发给 AI 后，可以直接从以下方向继续推进：
- **方向 A（代码原型）**：“请基于本文档的设计，用 Python (`FastMCP` + `SQLite FTS5`) 写一个可运行的标准库 MCP Server 原型，支持扫描多本标准的 JSONL 目录。”
- **方向 B（多标准路由）**：“如果库里有 50+ 本不同行业的标准（国标/行标/地标），如何设计前置路由层（按项目类型/地域/专业自动筛选适用标准清单）并处理新旧版本冲突？”
- **方向 C（Agent Prompt 与校验）**：“请帮我写一段可直接放入 Writing Agent 的 System Prompt 和写后引用校验脚本，确保严格遵守 `report_contract` 的六态结果与引文政策。”
