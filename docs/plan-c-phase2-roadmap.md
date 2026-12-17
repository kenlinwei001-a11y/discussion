# 方案 C · Phase II（V2 演进与商业化护城河工程方案）

> **文档版本与日期**：`v1.0（Phase II 规划定稿）` ｜ **创建日期：2026-12-17**
>
> **前置基线（Phase I / MVP 封板版）**：[writing-harness-three-modes-and-hybrid.md](./writing-harness-three-modes-and-hybrid.md)（`v2.2 MVP 封板版`）
> **关联文档**：[形包抽取专家与垂类插件方案](./plan-c-shape-pack-expert.md) ｜ [亮马J学校评测基准集](../evals/liangmaj-school-benchmark/README.md)

---

## 0. Phase I 与 Phase II 的边界及演进逻辑

| 阶段 | 核心目标 | 交付重点 | 商业定位 |
| :--- | :--- | :--- | :--- |
| **Phase I（MVP 已封板）** | **能写对、算得准、不编数、可交付** | `project.db` 唯一真相源 + `dag_engine` + 双宿主门禁 `gate_cli` + 透明步骤条 + 安全脱敏盾牌 + 亮马J学校端到端垂直切片 | 解决“效率与准确性”——证明比人工快、比纯聊天准 |
| **Phase II（本文档）** | **千人千面沉淀 + 信任感拉满 + 高迁移壁垒** | **私有 Playbook（个人/院级防污染引擎）** + **PDF BBox 原件高亮** + **Review Tables 批量矩阵** + **Word Add-in** + **决策驾驶舱与情景沙盘** + **多垂类复制** | 解决“信任、习惯与机构锁定（Lock-in）”——让设计院越用越离不开 |

> **对 Phase I 研发的唯一零成本要求（预留钩子）**：
> Phase I 不开发以下任何功能，只需保持 `project.db` 的 `edit_history`（记录 `user_id / project_id / block_id / before_text / after_text`）与文档解析的 `page_no` 字段完整落盘，即可在进入 Phase II 时零迁移成本无缝激活。

---

## 1. 模块一：机构与专家私有 Playbook（核心防“项目型污染”引擎）

### 1.1 业务痛点与核心顾虑
- **客户强需求**：同一家咨询院里，张总工偏爱“先结论后依据、造价必做同类对标”，李总工偏爱“审慎保守口径、涉人防/规划必加免责说明”；同时院总工办还有全院统一的退审红线与术语表。
- **最大工程顾虑**：人工修改一段正文时，往往把**“项目专属事实（如 36 班改 48 班、地下 2 层改 1 层）”**与**“通用个人风格”**混在一起。若不加隔离直接学习，下次写新项目会发生致命的**老项目数据串台与特例污染**。

### 1.2 四层工程过滤漏斗（确定性区分“项目型” vs “通用风格”）

```mermaid
flowchart TB
    A["专家保存人工修改（human_edit: before → after）"] --> B["第 1 层：确定性 Diff 实体剥离（零 LLM 成本）"]
    B -- "变更集中在数字/面积/金额/地块/路名/slots 实体" --> C["判为 PROJECT_ONLY<br/>直接丢弃，仅留当前项目"]
    B -- "脱敏后仍剩纯表达/结构/套话删减/免责骨架" --> D["第 2 层：进入静默观察池（playbook_candidates）<br/>seen_projects = 1，不生效！"]
    D -- "同一专家在 ≥2 个不同项目重复同类修改<br/>或专家主动点『⭐ 存为我的规则』" --> E["第 3 层：弹出透明晋升确认卡（Promotion Inbox）"]
    E -- "专家点『忽略』" --> F["标记 ignored，永不再弹"]
    E -- "专家点『收入 Playbook』" --> G["第 4 层：[SLOT] 脱敏门禁扫描<br/>（禁止含具体项目名/数字/地名）"]
    G -- "通过" --> H["正式写入 playbook_rules（纯文本 YAML，随时可看/关/删/分享）"]
```

#### 各层确定性规则细则
1. **第 1 层：确定性 Diff 实体剥离（源头拦截 70% 项目型修改）**
   - 计算 `before_text` 与 `after_text` 的最小词级 Diff；
   - 若差异 Token 中 **> 60%** 属于：数字/百分比/金额/面积/年份、批文号、四至路名、或命中当前项目 `project.db` 的 `slots` / 敏感实体词表 → 直接判 `PROJECT_ONLY` 丢弃；
   - 仅当剥离具体实体后仍存在以下 4 类稳定信号之一，才允许提取为候选规则：
     - `style_blacklist`：删除固定 AI 套话（如“综上所述”“具有深远的社会意义”）；
     - `lexicon_pref`：非实体固定替词（如 `拟建 → 本项目`、`大约 → 约`）；
     - `argument_pattern`：新增/重排的纯论证结构（如“结论先行，后附与同类项目单方造价区间 `[RANGE]` 对标”）；
     - `compliance_guard`：新增的审慎/免责口径（如“最终指标以 `[DEPT]` 批复为准”）。
2. **第 2 层：跨项目复现门槛（专治“一次性临时妥协”）**
   - 单次修改**永远不自动生效**，只进入 `playbook_candidates`（`status = 'shadow'`）；
   - 只有同一位 `user_id` 在 **`distinct(project_id) >= 2`** 中重复做出同类修改（规则类型相同 + 语义聚类相似度 ≥ 0.85），才升级为 `ready_to_promote`；
   - **专家主动快通道**：编辑器在专家改完一段并保存后，角落闪现 3 秒极轻气泡 `⭐ 存为我的个人规则`，点击即可跳过观察期直接进入第 3 层确认。
3. **第 3 层：透明晋升确认（Promotion Inbox，绝不暗中篡改 Prompt）**
   - 系统严禁后台静默改写专家的写作 Prompt；
   - 达到门槛后在「我的 Playbook」抽屉亮起提醒卡：展示提炼后的 1 句话规则、来源的 2 个项目修改对比、默认作用域（如 `仅第 7 章`），由专家点击 `[✅ 收入]` / `[✏️ 微调]` / `[✕ 仅限本项目]`。
4. **第 4 层：`[SLOT]` 脱敏门禁**
   - 入库前由正则 + NER 强制扫描：凡含具体项目名、具体地块编号、无占位符的孤立金额/面积数字，一律拒绝入库，要求改写为 `[SLOT]` 占位表达。

### 1.3 四级作用域金字塔（防止个人风格踩坏法定红线）

```text
L0 法定/规范硬红线（最高优，不可覆盖）
   └── 304号文大纲、国标强条、dag_engine 确定性算账、零编造闸门
       ↓
L1 机构/院级 Playbook（总工办统一发布，全院生效）
   └── 全院历史退审红线（rejections.yaml）、院级统一术语表与格式规范
       ↓
L2 专家个人 Playbook（千人千面，仅约束表达风格、论证顺序与审慎口径）
   └── 个人禁用词、偏好句式、对标习惯、免责口径（严禁修改数值与法定结论）
       ↓
L3 当前项目临时指令（Project Override，项目归档即销毁，永不外溢）
   └── 本项目甲方的特殊口头要求
```

### 1.4 数据表契约与注入预算（`org_playbooks.db`）

```sql
-- 1. 静默观察候选池（跨项目聚合）
CREATE TABLE IF NOT EXISTS playbook_candidates (
  candidate_id    TEXT PRIMARY KEY,
  user_id         TEXT NOT NULL,
  rule_type       TEXT NOT NULL,     -- style_blacklist | lexicon_pref | argument_pattern | compliance_guard
  chapter_scope   TEXT NOT NULL,     -- "global" | "ch05" | "ch07"
  proposed_rule   TEXT NOT NULL,     -- 脱敏后的 1 句话原子规则
  seen_projects   TEXT NOT NULL,     -- JSON 数组: ["proj_001", "proj_002"]
  evidence_diffs  TEXT NOT NULL,     -- JSON 数组: 最近 3 次 Diff 摘要
  status          TEXT NOT NULL,     -- shadow | ready_to_promote | promoted | ignored
  updated_at      TEXT NOT NULL
);

-- 2. 正式生效的院级/个人 Playbook 规则表
CREATE TABLE IF NOT EXISTS playbook_rules (
  rule_id         TEXT PRIMARY KEY,
  scope_level     TEXT NOT NULL,     -- L1_org | L2_personal
  owner_id        TEXT NOT NULL,     -- org_id 或 user_id
  chapter_scope   TEXT NOT NULL,     -- "global" | "ch01".."ch10"
  rule_type       TEXT NOT NULL,
  rule_text       TEXT NOT NULL,     -- ≤ 80 字原子规则，已通过 [SLOT] 脱敏校验
  enabled         INTEGER DEFAULT 1,
  shared_to_team  INTEGER DEFAULT 0, -- 允许总工一键分享给徒弟/项目组
  created_at      TEXT NOT NULL
);
```

- **上下文注入硬预算**：装配 `section_pack` 时，仅筛选 `enabled=1` 且匹配 `chapter_scope IN ('global', current_chapter)` 的规则，**每章上限 10 条、总计 ≤ 500 Tokens**，作为 `style_overlay` 注入，绝不稀释 DeepSeek Flash 注意力。
- **REST API**：
  - `GET /api/playbooks/me`（拉取生效规则 + `ready_to_promote` 待确认候选）
  - `POST /api/playbooks/candidates/{id}/promote`（专家确认晋升，后端跑 `[SLOT]` 脱敏门禁）
  - `POST /api/playbooks/rules/manual`（显式点击 `⭐ 存为我的规则` 快速建规）
  - `PATCH /api/playbooks/rules/{id}`（启停、微调、分享给团队）

---

## 2. 模块二：PDF 原件 BBox 同屏高亮对照（信任感最后一公里）

> 借鉴 Harvey AI 的 `Citation → Side-by-Side PDF Highlight`，将 Phase I 的「4 类溯源依据」从纯文本摘录升级为**肉眼 3 秒可验的 PDF 原件级高亮对照**，彻底打消总工对“AI 看错数字/断章取义”的戒心。

### 2.1 后端解析与相对坐标归一化流水线

1. **双路解析（原生文本优先 + 扫描件 OCR 兜底）**：
   - **原生 PDF**（规划条件函、电子批复、红头文件）：用 `PyMuPDF (fitz)` 直接提取词级/行级坐标，耗时 `< 100ms/页`；
   - **扫描件 PDF / 图片**：当单页可提取字符数 `< 20` 时自动路由至本地 OCR（`PaddleOCR` / `MinerU`）提取行级坐标，并标记 `ocr_used = 1`。
2. **统一归一化坐标（`0.0 ~ 1.0` 相对比例，杜绝缩放漂移）**：
   - 无论原件是 A4、A3 图纸还是 150/300 DPI 扫描件，入库前统一除以页面宽高归一化为 `[x0, y0, x1, y1] ∈ [0, 1]`；
   - 支持**跨行、跨页、整表区域**高亮，用 `bboxes_json` 数组存储多个矩形框。

### 2.2 数据表契约（复用 `project.db`，零新增数据库）

```sql
-- 证据物理坐标定位表（由文件解析器写入，供 4 类溯源与 Review Tables 共用）
CREATE TABLE IF NOT EXISTS source_spans (
  span_id       TEXT PRIMARY KEY,
  project_id    TEXT NOT NULL,
  file_id       TEXT NOT NULL,
  page_no       INTEGER NOT NULL,        -- 1-based 页码
  bboxes_json   TEXT NOT NULL,           -- JSON: [{"page":4,"rect":[0.12,0.38,0.86,0.41]}]
  text_excerpt  TEXT NOT NULL,           -- 对应原文逐字摘录
  text_hash     TEXT NOT NULL,           -- sha256，用于原件重传时校验是否位移
  ocr_used      INTEGER DEFAULT 0,       -- 0=原生PDF文本层 / 1=OCR识别
  ocr_conf      REAL DEFAULT 1.0,        -- OCR 置信度（<0.85 前端显橙提示人工核眼）
  created_at    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_spans_file_page ON source_spans(file_id, page_no);
```

### 2.3 REST API 契约

- `GET /api/projects/{project_id}/spans/{span_id}`：返回 `{file_id, file_name, page_no, bboxes, text_excerpt, ocr_used, ocr_conf, total_pages}`；
- `GET /api/projects/{project_id}/files/{file_id}/pdf`：支持 HTTP `Range` 分片加载，供前端 PDF.js 毫秒级直跳目标页（无需等整本 100MB PDF 下载完）；
- `POST /api/projects/{project_id}/spans/{span_id}/correct-ocr`：当扫描件 OCR 把 `8` 认成 `3` 时，总工在原件旁一键手动纠偏文本，自动触发 `dag_engine` 差异预览并更新真相源。

### 2.4 前端同屏交互规范（零破坏 Phase I 现有布局）

- **触发入口**：复用 Phase I 正文内所有溯源角标（`📄 数字` / `🧮 公式` / `📏 约束` / `📝 其他`）；点击任意角标后，右侧「溯源依据」抽屉底部自动展开内嵌 **PDF.js + Canvas 叠加层**；
- **定位动效**：自动跳转至 `page_no` 页、垂直滚动使高亮框居中，并用半透明琥珀黄高亮框（`rgba(255, 204, 0, 0.35)` + `1.5px` 实线边框）标出精确原文；
- **50/50 全屏核对模式**：抽屉右上角提供「⤢ 分屏对照」按钮，一键切换为左侧可研正文、右侧原件 PDF 并排核对；
- **低置信度防呆**：若 `ocr_used = 1` 且 `ocr_conf < 0.85`，高亮框旁自动浮现 `⚠️ 扫描件模糊，请核对原件` 标签与「纠偏」按钮。

---

## 3. 模块三：资料库批量矩阵核查 — Review Tables（自然语言即建列）

> 借鉴 Harvey AI Vault 的 Review Tables，专治政府投资可研前期**“客户一次性甩来 20–50 份杂乱文件（多轮纪要、各委办局复函、规划条件、地勘、招标文件）”**的横向排查痛点，同时把 Phase I 溢出到 `unmapped_notes` 的非结构化资料彻底盘活。

### 3.1 架构与执行流水线（Prompt-as-Column + Map-Reduce）

```mermaid
flowchart LR
    A["总工勾选 N 份项目文件（行）<br/>+ 自然语言新建 K 个核查列头（列）"] --> B["Map 阶段：按 (file_id, col_id) 并发派发<br/>DeepSeek Flash 轻任务（命中缓存直接复用）"]
    B --> C["输出结构化单元格 JSON<br/>{value, status, span_id, page_no, bbox}"]
    C --> D["Reduce 阶段：按列跨文件语义比对<br/>自动标红数值/口径冲突（conflict_flag）"]
    D --> E["前端矩阵视图（点格直跳 PDF BBox）<br/>总工拍板 → 一键回流 project.db 槽位/章节备注"]
```

### 3.2 数据表契约（复用 `project.db`）

```sql
-- 1. 核查矩阵实例表
CREATE TABLE IF NOT EXISTS review_tables (
  table_id      TEXT PRIMARY KEY,
  project_id    TEXT NOT NULL,
  title         TEXT NOT NULL,           -- 如："前期委办局复函与控规核查表"
  file_ids_json TEXT NOT NULL,           -- JSON 数组: 选中的行文件列表
  created_by    TEXT NOT NULL,
  created_at    TEXT NOT NULL
);

-- 2. 自然语言列定义表（Prompt-as-Column）
CREATE TABLE IF NOT EXISTS review_columns (
  col_id        TEXT PRIMARY KEY,
  table_id      TEXT NOT NULL,
  col_name      TEXT NOT NULL,           -- 列头短名，如："人防配建要求"
  col_prompt    TEXT NOT NULL,           -- 自然语言抽取指令，如："提取人防配建比例、面积或易地建设审批意见"
  answer_type   TEXT DEFAULT 'text',     -- text | number_unit | yes_no | date
  bind_slot_key TEXT,                    -- 可选：预绑定到 pack.yaml 槽位，方便一键回流
  sort_order    INTEGER NOT NULL
);

-- 3. 单元格抽取结果表（按 file_hash 幂等缓存，避免重复烧 Token）
CREATE TABLE IF NOT EXISTS review_cells (
  cell_id       TEXT PRIMARY KEY,
  table_id      TEXT NOT NULL,
  file_id       TEXT NOT NULL,
  file_hash     TEXT NOT NULL,
  col_id        TEXT NOT NULL,
  status        TEXT NOT NULL,           -- found | not_mentioned | ambiguous | error
  value_text    TEXT DEFAULT '',         -- 精炼提取结果（≤ 60 字）
  raw_quote     TEXT DEFAULT '',         -- 原文逐字摘录
  span_id       TEXT,                    -- 关联 source_spans.span_id，点格直跳 PDF BBox
  confidence    REAL DEFAULT 1.0,
  conflict_flag INTEGER DEFAULT 0,       -- Reduce 阶段标红：与同列其他文件存在矛盾
  conflict_note TEXT DEFAULT '',         -- 冲突说明（如："与2025.09纪要的0.8冲突"）
  updated_at    TEXT NOT NULL,
  UNIQUE(table_id, file_id, col_id)
);
```

### 3.3 后台 Map-Reduce 引擎工程细则

1. **严格按单元格幂等缓存**：新增 1 列时，只计算 `(所有行 × 该新列)`；新上传 1 份文件时，只计算 `(该新文件 × 所有已有列)`，已算过的 `(file_id, col_id, file_hash)` 零重复调用。
2. **单单元格防编造契约（DeepSeek Flash）**：
   - 未提及必须诚实返回 `status = "not_mentioned"`（表格显示灰色 `—`），严禁脑补；
   - 必须同时返回逐字 `raw_quote` 与 `span_id`，否则后端拦截重跑或标 `ambiguous`。
3. **跨行冲突自动聚合（Reduce）**：
   - 每列跑完所有行后，用 1 次轻量汇总判断该列多个 `found` 值是否口径冲突（例如文件 A 写“市财政 100%”，文件 B 写“市区 5:5 分摊”），命中则批量置 `conflict_flag = 1` 并写入 `conflict_note`。
4. **内置 3 套工程可研高频预置列模板（开箱即用，也支持自由增删）**：
   - **模板 A《前期规划与用地红线核查》**：用地面积 / 容积率 / 控高 / 退线距离 / 绿地率 / 车位配建；
   - **模板 B《委办局专项复函核查》**：人防意见 / 交通评价 / 环保与水土保持 / 市政接驳条件 / 园林伐移；
   - **模板 C《多轮评审纪要变更追踪》**：建设规模变更 / 投资调增减 / 专家核心质疑 / 明确否决方案。

### 3.4 REST API 契约

- `POST /api/projects/{project_id}/review-tables`：创建矩阵（传 `title`, `file_ids[]`, `columns[]` 或 `template_id`）；
- `POST /api/projects/{project_id}/review-tables/{table_id}/columns`：动态新增 1 个自然语言列，立即触发该列异步 Map-Reduce；
- `GET /api/projects/{project_id}/review-tables/{table_id}/stream`：SSE 流式推送单元格填充进度（每填完 1 格前端实时亮起，无需干等整表）；
- `POST /api/projects/{project_id}/review-tables/{table_id}/writeback`：将总工勾选确认的单元格结论，一键回流为 `project.db` 的正式槽位（触发 `dag_engine` 影响半径预览）或挂接至指定章节的 `unmapped_notes`；
- `GET /api/projects/{project_id}/review-tables/{table_id}/export.xlsx`：一键导出带出处页码与冲突标红的 Excel 核查台账，供项目组上会使用。

### 3.5 前端交互规范

- **独立资料矩阵视图**：在左侧「项目文件库」顶部增加 1 个「📊 矩阵核查（Review Tables）」入口，点击后主工作区平滑切换为半透明磨砂玻璃多维表；
- **表头快捷操作**：点击右侧 `+ 新建核查列`，输入一句中文问题回车即自动并发填满整列；顶部提供 `🔴 仅看冲突行` 一键筛选；
- **联动溯源**：点击任意单元格，右侧抽屉直接打开模块二的 **PDF 原件 BBox 高亮视图**；核对无误后点单元格悬浮按钮 `↳ 写入项目参数` 或 `↳ 记入第 X 章依据`。

---

## 4. 模块四：Word 原生侧边栏（Word Add-in）与甲方免登录审阅页

### 4.1 轻量 Word Add-in（拥抱离不开 Word 的资深总工）
- **定位**：不替代 Web 主工作台，而是作为总工审校阶段的高频入口（Office.js 侧边栏，兼容 Microsoft Word / WPS）；
- **核心能力（100% 复用 Phase I 后端 API）**：
  1. 在 Word 内直接展示本节的 **4 类溯源依据** 与 **退审雷区预警（`rejections.yaml`）**；
  2. 点击「运行审校」→ 调 Phase I 的 `verify.py` + `audit-reviewer`，把建议直接以 **Word 原生修订（Track Changes）+ 批注** 写入当前光标位置，总工按习惯逐条「接受/拒绝」；
  3. 点击「同步回项目底座」→ 走 Phase I 的 `docx_roundtrip.py` 将最终定稿回流至 `project.db`。

### 4.2 甲方免登录审阅页（Share Review Link）
- 从 Phase I 延后至 Phase II 的轻量化协作能力：
  - 总工生成 1 个带过期时间与访问密码的只读链接发到甲方微信群；
  - 甲方/外部评审专家无需注册登录，即可按章节阅读、划词批注；
  - 所有外部批注自动归集进项目工作台的 `requirements` 待办清单，挂接对应 `block_id`。

---

## 5. 模块五：决策驾驶舱（Decision Cockpit）与情景沙盘（Scenario Sandbox）

> 承接 Phase I 封板纲领中“把 200 页 Word 降级为后台编译产物（Build Artifact）”的北极星演进。

1. **决策驾驶舱默认视图**：
   - 在顶部 Tab 最左侧新增「决策总览」视图，1 屏聚合展示：核心经济技术指标卡（用地/建面/容积率/总投资/生均指标）、断言红绿灯（建标 191 / 304 强条合规态）、未裁决冲突数、各专业进度与退审风险热力图。
2. **情景沙盘多分支（`scenarios`）**：
   - 激活 Phase I 预留的 `scenarios` 分支字段（`base / plan_b_48class / budget_cap_200m`）；
   - 一键对比多个建设规模/造价方案在 `dag_engine` 下的全指标差异与断言翻红情况，一键导出 **《多方案比选决策简报》** 给发改委/甲方上会拍板。
3. **多人并发软占用锁提示条**：
   - WebSocket 广播 `user_editing_block` 心跳，当某工程师正在编辑 `5.2.7` 时，其他在线成员在目录树与段落顶部看到半透明磨砂提示条 `👤 杨总工正在编辑本节`，前置避免 90% 的 `HTTP 409` 写冲突。

---

## 6. 模块六：垂类插件市场与多行业横向扩展

基于 [plan-c-shape-pack-expert.md](./plan-c-shape-pack-expert.md) 已落地的 **胖底座 + 瘦插件（`v2.3`）** 架构，Phase II 按“零改底座、只加插件包 + 基准集”的工业模式横向复制：

| 垂类插件 ID | 行业方向 | 专属资产清单 | 配套验收门禁 |
| :--- | :--- | :--- | :--- |
| `feasibility-k12-school` | 中小学/完全中学（Phase I 标杆） | `pack.yaml` + 建标/京标 + 退审库 + 10 章切片 | `evals/liangmaj-school-benchmark/` |
| `feasibility-edu-research` | 高校科研楼（已重构 v2.3） | `pack.yaml` + 建标 191-2018 + 退审库 + 10 章切片 | `evals/edu-research-benchmark/` |
| `feasibility-hospital` | 综合医院/医疗建筑 | 医疗工艺指标 + 建标 110 + 院感强条 | `evals/hospital-benchmark/` |
| `feasibility-industrial-park` | 产业园区/市政基础设施 | 产城指标 + 财务 IRR/NPV 模型 + 环评强条 | `evals/park-benchmark/` |

---

## 7. Phase II 推荐实施节奏与前端影响矩阵

| 批次 | 核心交付模块 | 预计周期 | 对 Phase I 已开发前端的影响 | 商业价值 |
| :--- | :--- | :---: | :--- | :--- |
| **Phase II-A（先打信任与粘性）** | **模块 1（私有 Playbook 防污染引擎）** + **模块 2（PDF BBox 高亮对照）** | 3–4 周 | 增量抽屉 + 右侧溯源组件升级（不改主编辑区） | 解决大客户“千人千面 + 肉眼秒验真伪”头号诉求 |
| **Phase II-B（再打批处理与生态）** | **模块 3（Review Tables 矩阵）** + **模块 4（Word Add-in + 免登录审阅页）** | 4–5 周 | 新增独立 Tab 与独立 Office 插件 | 覆盖老总工 Word 习惯 + 搞定杂乱文件堆 |
| **Phase II-C（平台化升维）** | **模块 5（决策驾驶舱 + 情景沙盘 + 软占用锁）** + **模块 6（多垂类复制）** | 4–6 周 | 顶部新增默认总览 Tab + Feature Flag 打开 V2 按钮 | 从“写作工具”升维为“工程投资决策平台” |

---

## 8. Phase II 专项 QA 验收用例（P2-T1 ~ P2-T10）

| 用例编号 | 所属模块 | 验收场景与输入 | 预期通过标准 |
| :---: | :---: | :--- | :--- |
| **P2-T1** | Playbook 防污染 | 张总工在项目 A 将 `总投资 23209 万元` 改为 `23515 万元`，将 `地下2层` 改为 `地下1层` | 100% 判为 `PROJECT_ONLY` 丢弃，`playbook_candidates` 新增记录数为 `0` |
| **P2-T2** | Playbook 复现门槛 | 张总工在项目 A 删掉“综上所述”并补造价对标句（第 1 次）；随后在项目 B 重复同样修改（第 2 次） | 第 1 次仅入 `shadow` 池、**不生效**；第 2 次自动升级 `ready_to_promote` 并弹出确认卡 |
| **P2-T3** | Playbook 优先级 | 个人规则故意写“允许略过无依据参数直接估算”，提交写稿校验 | `L0` 零编造硬门禁最高优生效，直接拦截并提示个人规则不得覆盖 `L0` 红线 |
| **P2-T4** | Playbook 脱敏门禁 | 专家手工提交个人规则含具体项目名 `亮马J学校` 或孤立数字 `23209万` | 入库门禁拒绝保存，提示替换为 `[SLOT]` 占位符 |
| **P2-T5** | PDF BBox 对照 | 在正文点击 `容积率 0.8`，触发右侧溯源查看 | 右侧 PDF 渲染器 1 秒内跳至规划条件函对应页，黄色高亮框精准覆盖原文坐标 |
| **P2-T6** | Review Tables | 选中 20 份项目文件，新建列 `资金来源与分摊比例` 与 `退线要求` | 并发 Map-Reduce 全部填表，自动标红跨文件冲突单元格，点击直跳对应 PDF BBox |
| **P2-T7** | Word Add-in | 在 Word 插件中对第 5 章点击审校并接受 2 条修订，点击同步回底座 | 原生 Track Changes 正常生成，回流后 `project.db` 版本递增且锁定段不受破坏 |
| **P2-T8** | 免登录审阅页 | 外部专家在无登录态浏览器通过限时链接添加 3 条划词批注 | 3 条批注实时回流至项目工作台 `requirements` 列表并定位到对应段落 |
| **P2-T9** | 情景沙盘 | 基于 `base`（36 班）克隆 `plan_b`（48 班）并重算 | 沙盘并排展示投资/建面/生均指标与断言差异，`base` 线数据 0 污染 |
| **P2-T10** | 软占用锁 | 2 名工程师同时打开项目，A 开始编辑 `5.2.7` | B 的界面 1 秒内显示 `A 正在编辑本节` 提示条，A 保存离开后提示条自动消失 |
