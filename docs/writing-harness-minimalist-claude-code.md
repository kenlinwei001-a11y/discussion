# 新模式：写作版 Claude Code 极简原生架构设计（工程落地规范）

> **定位说明**：本文档是**极简原生模式的完整工程规范**（与原有强编排方案 [writing-harness-architecture.md](./writing-harness-architecture.md) 并列，互不覆盖）。
> **目标**：不仅讲原则，而是给出可直接编码落地的 **文件 Schema、CLI 接口契约、`calc.py` 缺失值传播机制、`CLAUDE.md` 模板、`harness verify` 6 条确定性校验算法、局部修改全局联动 Runbook 以及 Word 双向编译回读方案**。

---

## 1. 为什么要做“极简减法”？（5 个核心取舍）

| 维度 | 传统强编排模式（方案 A） | 极简原生模式（方案 B） | 工程本质差异 |
| :--- | :--- | :--- | :--- |
| **局部修改全局推演** | 手写 4 层 JSON DAG + `Change Classifier` | **可编译文档（`facts.yaml` + `calc.py` + `{{变量}}`）** + 全文 `grep` 局部 `Edit` | 数字联动靠确定性代码 0.1s 编译；文字联动靠极速全文检索 + 强推理，零 DAG 维护债 |
| **Agent 组织** | 4 个固定串联 Subagent + 6 份中间 JSON | **1 个强主循环 + 按需临时 `Explore` Subagent** | 写作是非线性的；避免多层 JSON 交接丢失上下文，仅对大 PDF/网页做脏活隔离 |
| **工具接口** | 几十个细碎业务 MCP Tools | **6 个原子原语**（`Read/Edit/Grep/Glob/Bash/Web`）+ 3 个极简 CLI（`std`/`kb`/`web`） | 工具越少选型越准；让模型在 `Bash` 中自由组合 `grep + python + std` |
| **合规防幻觉** | 事前 3 层漏斗 + 写前填表 | **事前少管，事后严查：`harness verify` 确定性校验器** | 复杂事前规则半年即过时；铁面无私的 Verifier 随模型进化指数增值 |
| **人机协同** | OA 式 Gate 1/2/3 审批弹窗 | **文档内 `<!-- @agent -->` 批注 + Git Diff（类 PR 审校）** | 顺应工程师直接改稿和画线批注的直觉，一键 Accept / `git revert` |

---

## 2. 极简原生“3 件套”总体架构

![写作版 Claude Code 极简原生架构图](./writing-harness-minimalist-claude-code.svg)

---

## 3. 核心文件与数据契约（可直接建库编码）

### 3.1 工作区目录规范

```text
project-workspace/
├── CLAUDE.md                     # 1 页纸写作宪章（Agent 启动必读）
├── inputs/                       # 客户原始文件（只读，绝不修改）
├── facts.yaml                    # 唯一原始事实表（带出处与 MISSING 显式标记）
├── calc.py                       # 唯一确定性计算脚本（面积/容积率/投资/IRR）
├── sources/
│   ├── web_evidence.yaml         # Explore 落盘的 Tier 2/4 政策与统计证据
│   └── kb_evidence.yaml          # Explore 落盘的 Tier 3 内部案例/参考单价
├── drafts/
│   ├── ch01_overview.md          # 带 {{变量}}、[^std:...]、<!-- lock --> 的正文
│   └── ch05_scheme.md
├── build/                        # 编译产物（由 harness build 自动生成，可随时重建）
│   ├── computed.json             # calc.py 输出的派生数值与缺失依赖链
│   ├── tables/                   # calc.py 自动生成的标准 Markdown 附表
│   ├── pdf_check_list.md         # 自动汇总的待人工核对原 PDF 条款清单
│   └── report.docx               # 政府报批排版 Word 交付件
└── .harness/
    ├── tool_audit.jsonl          # 自动记录所有 std get / kb / web 调用日志（防裸引）
    └── verify.py                 # 确定性校验器（harness verify 入口）
```

### 3.2 `facts.yaml` 精确 Schema（含缺口与冲突处理）

每条项目事实必须携带**状态与出处**；客户未提供的关键参数必须显式登记为 `MISSING`；两份客户文件打架或用户手改突破规划红线时，写入 `conflicts` 列表，**严禁静默覆盖**。

```yaml
project_meta:
  project_name: "XX市第一实验中学新建工程"
  project_type: "完全中学"
  location: "浙江省杭州市"
  active_standards:
    - code: "GB 50099-2011"
      priority: 1
    - code: "建标 156-2016"
      priority: 2

facts:
  class_count:
    value: 36
    unit: "班"
    status: "CONFIRMED"           # CONFIRMED | MISSING | USER_OVERRIDE | CONFLICT
    source: { file: "inputs/项目需求书.pdf", page: 2, quote: "规划办学规模36个教学班" }
  students_per_class:
    value: 50
    unit: "人/班"
    status: "CONFIRMED"
    source: { file: "inputs/项目需求书.pdf", page: 2, quote: "每班按50人计" }
  site_area:
    value: 32000
    unit: "m²"
    status: "CONFIRMED"
    source: { file: "inputs/规划条件书.pdf", page: 1, quote: "总用地面积3.2万平方米" }
  above_ground_area:
    value: 28000
    unit: "m²"
    status: "CONFIRMED"
    source: { file: "inputs/规划条件书.pdf", page: 1, quote: "地上计容建筑面积不超过28000m²" }
  teaching_building_floors:
    value: null
    unit: "层"
    status: "MISSING"             # 显式缺口：后续 calc.py 与 verify 会据此拦截脑补
    needed_by: ["GB 50099-2011#5.1.16", "疏散与电梯配置核查"]
  unit_construction_cost:
    value: 5500
    unit: "元/m²"
    status: "CONFIRMED"
    source: { file: "sources/kb_evidence.yaml#cost-2025-hz", note: "杭州同类中学参考单价" }

conflicts:
  # 示例：若用户强行把建面改为 31000m²，与规划条件书 28000m² 冲突，自动登记于此
  []
```

### 3.3 `calc.py` 与缺失值传播契约（Missing Value Propagation）

`calc.py` 是**纯确定性 Python 脚本**，核心设计是**遇到 `MISSING` 优雅传播，绝不崩溃也绝不自动填 0**：

```python
# calc.py 核心结构示意
def safe_div(num_fact, den_fact):
    missing = [k for k, f in [("num", num_fact), ("den", den_fact)] if f["status"] == "MISSING"]
    if missing:
        return {"value": None, "status": "MISSING", "missing_deps": missing}
    return {"value": round(num_fact["value"] / den_fact["value"], 2), "status": "COMPUTED"}
```

运行 `python calc.py` 后生成两类产物：
1. `build/computed.json`：所有派生指标（如 `total_students: 1800`、`area_per_student: 15.56`、`far: 0.88`、`construction_cost_wan: 15400.0`），供正文 `{{ computed.xxx }}` 引用和 `verify` 核对；
2. `build/tables/*.md`：自动生成的《主要技术经济指标表》《投资估算汇总表》《财务现金流量表》，正文只需用 `<!-- include: build/tables/tech_econ_summary.md -->` 引入。

### 3.4 `drafts/*.md` 写作语法约定（变量 + 引文锚点 + 用户保护锁）

```markdown
### 5.2 教学及实验用房建设方案

本项目办学规模为 {{ facts.class_count }}（在校生 {{ computed.total_students }} 人），
规划地上建筑面积 {{ computed.above_ground_area }}，生均地上建筑面积为
{{ computed.area_per_student }} m²/人，满足《中小学校设计规范》相关指标要求[^std:GB50099-2011#4.2.3]。

<!-- lock:user-edited -->
结合场地南低北高的自然坡度，教学区采用庭院式半围合布局，兼顾冬季日照与夏季自然通风。
<!-- /lock -->

关于教学楼层数与垂直交通配置：因当前阶段尚未明确教学楼具体层数（`teaching_building_floors` 资料不足），
针对《中小学校设计规范》第 5.1.16 条关于层数上限与无障碍电梯设置的合规性暂判定为**资料不足**[^std:GB50099-2011#5.1.16]，
建议在初步设计阶段补充确认。

<!-- include: build/tables/tech_econ_summary.md -->
```

---

## 4. 极简 CLI 工具契约（取代几十个细碎业务 MCP）

主 Agent 只需在 `Bash` 中调用 3 个极简 CLI（若接入 IDE 也可薄封装为 3 个同名 MCP Tool），**每次查询都会自动追加一行记录到 `.harness/tool_audit.jsonl`**，作为 `harness verify` 防裸引的铁证：

### 4.1 技术标准 CLI (`std`) — 直接对接 `STANDARD_JSONL_RUNTIME_V1`
- `std list [--keyword 中小学]`：读各包 `standard.json`，返回标准号、版本、现行状态。
- `std toc <STD_CODE> [--prefix 5.3]`：读 `mind_map.jsonl`，返回树形 `business_path` 目录。
- `std search "<query>" [--std GB50099-2011] [--modality MANDATORY,REQUIRED] [--top 5]`：在派生的 SQLite FTS5 + 向量索引上混合召回，返回紧凑 JSON 摘要（`clause_no`、`business_path`、`modality`、`source_text_id`、命中片段）。
- `std get <STD_CODE> <CLAUSE_NO>`：**核心精读命令**，沿 `relations.jsonl` 自动打包返回：
  - 正文原文（严格取自 `sources.jsonl`，**绝不取 `rules.jsonl.statement`**）；
  - 条文说明（`EXPLAINS`）；
  - 关联整表与公式（`USES_TABLE` / `USES_FORMULA`，**绝不单独返回 `attributes.jsonl`**）；
  - 前提条件与例外（`CONDITIONAL_ON` / `HAS_EXCEPTION`）；
  - 溯源元数据（`source_text_id`、`pdf_pages`、`formal_citation_status`）。

### 4.2 内部知识库 CLI (`kb`) 与公网搜索 CLI (`web`)
- `kb search "<query>" [--kind skeleton|cost_benchmark|case]`：返回结果强制附带 `source_tier: "TIER_3"` 与 `usage_policy: "ONLY_REUSE_STRUCTURE_OR_UNIT_RANGE_NEVER_COPY_PROJECT_VALUES"`。
- `web search "<query>" [--gov-only] [--since 2023]`：自动落盘到 `sources/web_evidence.yaml`，强制提取 `source_tier`（`.gov.cn` 为 `TIER_2`，其余为 `TIER_4`）、`url`、`publish_date` 与 `retrieved_at`。

---

## 5. `Explore` Subagent 隔离契约与 `CLAUDE.md` 模板

### 5.1 何时派发临时 `Explore` Subagent？
主 Agent 遵循 3 条硬阈值，命中即派发无状态只读 `Explore`（带回 ≤800 字结构化摘要后立刻销毁，不污染主上下文）：
1. 读取单份客户 PDF 超过 **15 页** 或一次解析 **≥3 份** 原始资料；
2. 需要搜索并交叉比对 **≥3 个** 外部网页/政策文件；
3. 不确定适用标准，需要跨 **≥2 本** 规范做大范围粗筛。

### 5.2 项目根目录 `CLAUDE.md` 可直接复用的 1 页纸宪章

```markdown
# 可研写作宪章 (CLAUDE.md)

1. 唯一真相源：所有原始事实在 `facts.yaml`，所有派生数字和表格由 `python calc.py` 生成。
   正文 `drafts/*.md` 中严禁手写计算数值，一律写 `{{ computed.xxx }}` 或 `<!-- include: ... -->`。
2. 引文铁律：写任何标准条号前必须先运行 `std get <标准号> <条号>` 核验原文，并用 `[^std:标准号#条号]` 标注。
   严禁凭记忆写条号，严禁引用 `attributes.jsonl` 代替原表。
3. 缺口诚实性：凡 `facts.yaml` 中标记 `MISSING` 的字段，严禁脑补数值，相关合规判断必须写“资料不足”。
4. 权威度顺序：Tier 1 (客户原件+现行国标) > Tier 2 (.gov.cn官方) > Tier 3 (内库仅复用形与单价区间) > Tier 4 (一般公网)。
   低级来源与 Tier 1 冲突时，写入 `facts.yaml` 的 `conflicts`，严禁覆盖 Tier 1。
5. 保护用户修改：严禁改写 `<!-- lock:user-edited -->` 区间内的文字表述。
6. 交付门禁：每次编辑 `drafts/*.md` 后，必须执行 `python .harness/verify.py`，直到返回 0 Error 才能汇报完成。
```

---

## 6. `harness verify` 确定性校验器：6 条可执行规则

`.harness/verify.py` 是整套架构的**核心护城河**（纯 Python 实现，运行耗时 < 1 秒，退出码 `0` 表示通过，`1` 表示存在 Error 必须自愈）：

| 规则编号 | 检查对象 | 确定性代码逻辑 | 报错级别与修复指令 |
| :--- | :--- | :--- | :--- |
| **V1 引文已核验** | `drafts/*.md` 中所有 `[^std:...]` 及正则匹配到的 `GB/JGJ/建标` 条号 | 检查：① 条号存在于对应标准包 `sources.jsonl`；② `.harness/tool_audit.jsonl` 中存在该条号的 `std get` 记录 | `[ERROR]` 禁止裸引，请先运行 `std get <STD> <NO>` 核验 |
| **V2 严禁硬编码派生数** | 正文中带单位的数值（`m²`/`万元`/`%`/`人`） | 若数值与 `build/computed.json` 中任一派生指标匹配（±1%容差），但源码未写 `{{ computed.xxx }}` | `[ERROR]` 发现硬编码派生值，请替换为模板变量 |
| **V3 缺口诚实性** | `facts.yaml` 中所有 `status == MISSING` 的字段及其 `needed_by` 条款 | 扫描引用了这些条款的段落：若出现“符合/满足/达标”且未出现“资料不足/待补充” | `[ERROR]` 关键事实缺失，禁止判定符合/不符合，须标“资料不足” |
| **V4 Quote Policy 与 OCR 边界** | `[^std:...]` 对应的 `sources.jsonl` 元数据 | 拦截直接引用 `attributes` 候选；若 `formal_citation_status` 为待核 OCR，自动写入 `build/pdf_check_list.md` | `[ERROR]` / 自动生成待核 PDF 页码清单 |
| **V5 多源权威度与防串值** | `[^web:...]` 与 `facts.yaml` | 检查所有 `web` 引用具备 `url` + `publish_date`；检查 `facts.yaml` 中不得出现来源仅为 `TIER_3` 历史案例的项目专属面积/投资额 | `[ERROR]` 缺少官方出处或疑似历史案例串值 |
| **V6 用户手工锁保护** | `git diff drafts/` | 解析本次 diff 涉及行号，若改动落在 `<!-- lock:user-edited -->` 块内且修改了非 `{{...}}` 文本 | `[ERROR]` 触发用户文笔保护锁，请还原该段表述 |

---

## 7. 实战 Runbook：局部修改 → 全局联动全流程（精确到命令）

**场景**：初稿已写完（36 班、地上建面 28000 m²、层数未定），客户突然通知：“**规划局同意扩至 48 班，教学楼定为 5 层，限高 24 米**”，用户在 `drafts/ch03_demand.md` 留下批注 `<!-- @agent 扩至48班，教学楼5层，限高24m，联动更新全篇 -->`。

1. **Step 1 更新事实单源**：主 Agent 编辑 `facts.yaml`，将 `class_count` 更新为 `48`、`teaching_building_floors` 从 `MISSING` 更新为 `5`、`max_height` 新增 `24m`；若 48 班按定额算出的建面（如 36000 m²）超过原《规划条件书》上限 28000 m²，**自动在 `facts.yaml` 的 `conflicts` 登记冲突**。
2. **Step 2 确定性全局重算**：
   ```bash
   python calc.py
   # 0.1s 内重新生成 build/computed.json 与全篇所有 Markdown 汇总表
   ```
3. **Step 3 全文 Grep + 标准复查**：
   ```bash
   grep -rn "教学楼\|层数\|class_count\|资料不足" drafts/
   std search "教学楼 层数 5层 限高 电梯" --std GB50099-2011
   std get GB50099-2011 5.1.16
   ```
   主 Agent 精准定位到全篇只有 `ch03_demand.md`、`ch05_scheme.md`、`ch07_finance.md` 3 处文字逻辑受影响（其余 7 章只需变量自动重算，零改动！）。
4. **Step 4 最小化局部修补 + 校验自愈**：
   - 在 `ch05_scheme.md` 中把原先的“层数资料不足”更新为“5 层中学教学楼符合 GB 50099-2011 规定，需按要求核查疏散楼梯与无障碍电梯”；
   - 在 `ch03` 与 `ch10` 显式提示“48 班测算建面与原规划条件书 28000 m² 存在冲突，需报规划部门调整指标”；
   - 运行 `python .harness/verify.py` → 修复所有 `[ERROR]` 至 `0 Error`。
5. **Step 5 输出 PR 级 Diff 审校**：
   ```bash
   git diff --stat && git diff drafts/
   ```
   用户一眼看清只动了哪 3 处文字 + 哪几张自动重算的表，满意则 `git commit`，不满意一键 `git checkout -- .` 秒回滚。

---

## 8. 最后一公里：Word (`.docx`) 编译与客户改稿回读

政府报批最终交付的是 Word，而专家习惯在 Word 里直接开“修订模式（Track Changes）”改稿：

1. **正向编译（`harness build`）**：
   - 用 `Jinja2` 将 `drafts/*.md` 中的 `{{ facts.xxx }}`、`{{ computed.xxx }}` 和 `<!-- include: ... -->` 渲染为完整 Markdown；
   - 将 `[^std:...]` 统一格式化为国标引文样式，并自动生成 `build/pdf_check_list.md`（按标准号与 PDF 页码排序，方便总工 10 分钟核对原件）；
   - 通过 `Pandoc + reference.docx`（或 `python-docx`）输出符合政府报批字体/字号/页眉规范的 `build/report.docx`，并在每节标题写入隐式书签锚点（如 `sec_ch05_5_2`）。
2. **反向回读（`harness import-docx edited.docx`）**：
   - 用 `python-docx` 解析客户回传 Word 中的 **修订记录（`<w:ins>` / `<w:del>`）与批注（`<w:comment>`）**；
   - 按节锚点自动映射回 `drafts/*.md`：
     - 客户的文字润色直接合入并自动包裹 `<!-- lock:user-edited -->`；
     - 客户的批注自动转成 `<!-- @agent: ... -->`；
     - 客户直接改动的数字自动生成 `git diff`，交由主 Agent 走 **第 7 节 Runbook** 完成全局联动推演。

---

## 9. 最小落地排期（2 周跑通 MVP）

- **第 1 周（核心 3 件套）**：
  - 编写 `std` CLI（加载 `GB 50099-2011` JSONL 包 + SQLite FTS5 + `relations.jsonl` 扩展 + `.harness/tool_audit.jsonl` 日志）；
  - 跑通 `facts.yaml` + `calc.py` + `drafts/*.md` 模板渲染；
  - 编写 `.harness/verify.py` 实现 **V1–V4** 校验规则。
- **第 2 周（多源检索 + Word 闭环）**：
  - 接入 `kb` / `web` CLI 与 **V5–V6** 校验规则（Tier 1–4 权威度 + 用户锁保护）；
  - 实现 `harness build`（导出报批 `.docx` + `pdf_check_list.md`）与 `harness import-docx`（回读 Word 修订与批注）；
  - 用 2 个真实历史项目跑通端到端“初稿生成 → 客户改班数/层数 → 全局联动更新”闭环。

---

## 10. 研发开工接口契约、索引实现与验收标准（可直接编码）

本节补齐研发 Day-1 开工所需的精确接口 Schema、SQLite 建表与中文分词方案、以及 5 条可执行验收用例。

### 10.1 `std` CLI 精确 JSON 返回、退出码与 `tool_audit.jsonl` 格式

#### CLI 退出码约定
- `0`：正常返回 JSON
- `2`：参数格式错误（如缺少必填参数）
- `3`：未找到指定标准号或条号（`NOT_FOUND`）
- `4`：派生索引损坏或无法读取标准包（触发 `--rebuild-index`）

#### `std search` 返回 Schema
```json
{
  "query": "综合实验室 固定实验桌 开敞空间",
  "standard_filter": "GB 50099-2011",
  "total_hits": 2,
  "items": [
    {
      "standard_code": "GB 50099-2011",
      "clause_no": "5.3.25",
      "source_text_id": "GB500992011-STX-BODY-5-3-25",
      "source_kind": "BODY_CLAUSE",
      "business_path": "中小学 - 建筑设计规范 - GB 50099—2011→5 教学用房→5.3 专用教室→5.3.25",
      "modalities": ["RECOMMENDED"],
      "snippet": "5.3.25 综合实验室内宜沿侧墙及后墙设置固定实验桌...实验室中部宜设100m²开敞空间。",
      "score": 14.82
    }
  ]
}
```

#### `std get <STD_CODE> <CLAUSE_NO>` 返回 Schema（严格从 `sources.jsonl` 取原文）
```json
{
  "standard_code": "GB 50099-2011",
  "clause_no": "5.3.2",
  "node_id": "Clause:GB500992011:BODY-5-3-2",
  "business_path": "中小学 - 建筑设计规范 - GB 50099—2011→5 教学用房→5.3 专用教室→5.3.2",
  "body": {
    "source_text_id": "GB500992011-STX-BODY-5-3-2",
    "text": "5.3.2 ...（取自 sources.jsonl.normalized_text_candidate）",
    "pdf_pages": [23],
    "evidence_line_ids": ["P023L001", "P023L002"],
    "formal_citation_status": "CANDIDATE_REQUIRES_HUMAN_VERIFICATION"
  },
  "commentary": {
    "source_text_id": "GB500992011-STX-COMMENTARY-5-3-2",
    "text": "...（沿 relations.EXPLAINS 或同 clause_no 关联）",
    "pdf_pages": [78]
  },
  "rules": [
    {
      "rule_id": "RULE-BODY-112",
      "modality": "REQUIRED",
      "conditions": "",
      "exceptions": ""
    }
  ],
  "tables": [
    {
      "table_id": "T-BODY-5.3.2",
      "table_no": "5.3.2",
      "source_text_id": "GB500992011-STX-T-BODY-5.3.2",
      "text": "...（完整表格原文，严禁仅返回 attributes.jsonl）",
      "pdf_pages": [23]
    }
  ],
  "formulas": [],
  "related_clauses": [
    { "relation": "CONDITIONAL_ON", "clause_no": "5.1.1", "node_id": "Clause:GB500992011:BODY-5-1-1" }
  ]
}
```

#### `.harness/tool_audit.jsonl` 单行格式（供 `verify.py` V1 校验）
每次 `std get` / `kb search` / `web search` 成功执行后，CLI 自动以 append 模式写入一行：
```json
{"ts":"2026-12-11T17:10:02+08:00","tool":"std.get","standard_code":"GB 50099-2011","clause_no":"5.3.2","source_text_ids":["GB500992011-STX-BODY-5-3-2","GB500992011-STX-T-BODY-5.3.2"],"pdf_pages":[23],"status":"OK"}
```

---

### 10.2 `sources/web_evidence.yaml` 与 `sources/kb_evidence.yaml` 精确 Schema

#### `sources/web_evidence.yaml`（支撑 `[^web:<id>]` 与 V5 校验）
```yaml
items:
  - id: "2025-hz-edu-stat"
    source_tier: "TIER_2"                       # TIER_2 (.gov.cn 官方) | TIER_4 (一般公网)
    title: "2025年杭州市教育事业发展统计公报"
    publisher: "杭州市教育局"
    url: "https://edu.hangzhou.gov.cn/art/2025/..."
    publish_date: "2025-03-18"
    retrieved_at: "2026-12-11T16:40:00+08:00"
    excerpt: "2025年全市普通中学在校生同比增长6.2%..."
```

#### `sources/kb_evidence.yaml`（支撑 `[^kb:<id>]` 与 V5 防串值校验）
```yaml
items:
  - id: "cost-2025-hz"
    source_tier: "TIER_3"
    kind: "cost_benchmark"                      # skeleton | cost_benchmark | case
    usage_policy: "STYLE_AND_RANGE_ONLY"        # 严禁将历史项目专有总面积/总投资直接写入 facts.yaml
    title: "2025年杭州主城区中小学建安单方造价参考区间"
    value_range: "5200 ~ 5800 元/m²"
    source_ref: "internal_kb/edu_cost_2025.jsonl#L18"
```

---

### 10.3 JSONL → SQLite FTS5 建表 SQL、ID 关联与中文分词方案

#### 三套 ID 的精确 Join 映射（实测基于 `GB 50099-2011` 样本包）
- `sources.jsonl`：主键 `payload.source_text_id`；通过 `payload.source.node_id`（如 `Clause:GB500992011:BODY-2-0-1`）与 `relations.jsonl` 的 `source`/`target` 关联；通过 `(standard_code, clause_no)` 与 `mind_map.jsonl` 和 `rules.jsonl` 关联。
- `tables.jsonl` / `formulas.jsonl`：通过 `payload.source_text_ids[]` 回到 `sources.jsonl` 读取完整表格或条文原文。
- **缓存热重建策略**：SQLite 索引默认存于 `.index_cache/standards.sqlite`（已加入 `.gitignore`）。启动时比对每个标准包 `standard.json` 的 `metadata.package_sha256` 与表 `standards.package_sha256`，不一致时自动删除该标准旧记录并增量重建。

#### 中文分词方案（明确选型）
SQLite 原生 `unicode61` 对中文无分词能力，研发统一采用 **“入库 `jieba.cut_for_search()` 预分词 + 空格拼接写入 FTS5 + 专业词典”** 方案：
- 建索引时将 `business_path + " " + normalized_text_candidate` 经 `jieba.cut_for_search`（加载建筑/可研词典如 `完全中学`、`可比容积率`、`耐火等级`）用空格拼接写入 `clauses_fts.tokens`；
- 查询时对 `query` 做同样分词后执行 `MATCH` + `bm25(clauses_fts)` 排序；若 `query` 匹配条号正则 `^\d+(\.\d+)+$`，直接走 `sources.clause_no` 精确索引优先置顶。

#### SQLite 派生索引建表 SQL（完整 DDL）
```sql
CREATE TABLE IF NOT EXISTS standards (
  standard_code TEXT PRIMARY KEY,
  standard_name TEXT NOT NULL,
  package_sha256 TEXT NOT NULL,
  package_dir TEXT NOT NULL,
  review_status TEXT,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sources (
  source_text_id TEXT PRIMARY KEY,
  standard_code TEXT NOT NULL,
  node_id TEXT,
  clause_no TEXT,
  table_no TEXT,
  source_kind TEXT NOT NULL,          -- BODY_CLAUSE | COMMENTARY | TABLE | TERM | FRONT_MATTER
  source_part TEXT NOT NULL,          -- BODY | COMMENTARY | FRONT_MATTER
  normalized_text TEXT NOT NULL,
  pdf_pages_json TEXT NOT NULL,
  evidence_line_ids_json TEXT,
  formal_citation_status TEXT,
  writing_priority TEXT               -- PRIMARY | AUXILIARY
);
CREATE INDEX IF NOT EXISTS idx_sources_std_clause ON sources(standard_code, clause_no);
CREATE INDEX IF NOT EXISTS idx_sources_node ON sources(node_id);

CREATE TABLE IF NOT EXISTS mind_map (
  node_id TEXT PRIMARY KEY,
  standard_code TEXT NOT NULL,
  parent_id TEXT,
  clause_no TEXT,
  node_kind TEXT,
  business_path TEXT NOT NULL,
  source_text_ids_json TEXT
);
CREATE INDEX IF NOT EXISTS idx_mm_std_clause ON mind_map(standard_code, clause_no);

CREATE TABLE IF NOT EXISTS rules (
  rule_id TEXT PRIMARY KEY,
  standard_code TEXT NOT NULL,
  clause_no TEXT,
  modality TEXT,                      -- MANDATORY | PROHIBITED | REQUIRED | SHOULD_NOT | RECOMMENDED | PERMITTED
  semantic_group TEXT,
  conditions TEXT,
  exceptions TEXT,
  source_text_id TEXT
);
CREATE INDEX IF NOT EXISTS idx_rules_std_mod ON rules(standard_code, modality);

CREATE TABLE IF NOT EXISTS relations (
  edge_id TEXT PRIMARY KEY,
  standard_code TEXT NOT NULL,
  source_node TEXT NOT NULL,
  target_node TEXT NOT NULL,
  rel_type TEXT NOT NULL              -- EXPLAINS | USES_TABLE | USES_FORMULA | CONDITIONAL_ON | HAS_EXCEPTION | DERIVED_FROM
);
CREATE INDEX IF NOT EXISTS idx_rel_src ON relations(source_node, rel_type);
CREATE INDEX IF NOT EXISTS idx_rel_tgt ON relations(target_node, rel_type);

CREATE VIRTUAL TABLE IF NOT EXISTS clauses_fts USING fts5(
  source_text_id UNINDEXED,
  standard_code UNINDEXED,
  clause_no UNINDEXED,
  source_kind UNINDEXED,
  tokens,
  tokenize = 'unicode61'
);
```

---

### 10.4 研发自测验收标准（5 条可执行 Acceptance Tests）

研发完成 Phase 1–2 开发后，必须全部通过以下 5 条自动化测试才算交付验收通过：

1. **AT-1（标准精读与图谱扩展）**：
   - 执行 `std get "GB 50099-2011" 5.3.2` → 退出码为 `0`；返回 JSON 中 `body.text` 来自 `sources.jsonl`、`tables` 包含 `T-BODY-5.3.2` 整表原文；`.harness/tool_audit.jsonl` 新增 1 行含对应 `source_text_ids` 的日志。
2. **AT-2（裸引拦截 — V1）**：
   - 在测试草稿 `drafts/test.md` 中写入未调用过 `std get` 的 `[^std:GB50099-2011#4.3.8]` → 运行 `python .harness/verify.py drafts/test.md` 必须返回退出码 `1`，且输出包含 `[ERROR]` 与 `V1` 修复指令。
3. **AT-3（硬编码派生数拦截 — V2）**：
   - `calc.py` 计算出 `above_ground_area = 28000`；在草稿中手写 `地上建筑面积28000m²` 而不写 `{{ computed.above_ground_area }}` → `verify.py` 必须报 `[ERROR]` 与 `V2`。
4. **AT-4（缺失值传播与诚实性 — V3）**：
   - `facts.yaml` 中设 `teaching_building_floors.status = MISSING` → ① `python calc.py` 退出码必须为 `0`（优雅传播 `MISSING` 不崩溃）；② 草稿若对 `GB 50099-2011#5.1.16` 写“符合规范要求”且未出现“资料不足” → `verify.py` 必须报 `[ERROR]` 与 `V3`。
5. **AT-5（局部改数全局联动 + 用户锁保护 — V6）**：
   - 将 `facts.yaml` 的 `class_count` 从 `36` 改为 `48` 并运行 `python calc.py && harness build` → `build/tables/*.md` 与 `build/report.docx` 中所有关联人数、生均面积与投资额 100% 同步更新；
   - 故意修改 `<!-- lock:user-edited -->` 块内的非变量文字 → `verify.py` 必须报 `[ERROR]` 与 `V6`。
