# 「历史判例库（Precedent Vault · 单篇 PageIndex 系统）」研发规格说明书（PRD）

> **文档版本**：`v1.0（双系统双数据库独立定稿版 · 研发直接开工级）` ｜ **编制日期**：`2026-12-17`  
> **系统代号**：内部引擎代号 `pageindex`，面向用户界面统一命名为 **「历史判例库」**（前端严禁暴露 `PageIndex`、`MCP`、`.jsonl` 等技术词汇）  
> **关联兄弟系统**：
> - 前店消费端：[可研写作台（方案 C）](../docs/writing-harness-three-modes-and-hybrid.md)
> - 后厂规则系统（独立库）：[行业规则工坊（形包库）](../knowledge-processing-expert/PRD-knowledge-studio-frontend.md)

---

## 1. 架构解耦原则：为什么要与「形包库」拆成 2 个系统、2 个数据库？

| 对比维度 | 本系统：**历史判例库（`vault_db`）** | 兄弟系统：**行业规则工坊（`foundry_db`）** |
| :--- | :--- | :--- |
| **设计原型对标** | 对标 **Harvey Vault**（单案判例检索与同屏借用） | 对标 **Harvey Playbooks**（类别规则、算式与红线） |
| **数据库记录粒度** | **1 份历史过会终稿 = 1 条独立判例记录**（院级规模 `100 ~ 5,000` 篇） | **1 个行业大类 = 1 套共性形包**（院级规模 `10 ~ 30` 套） |
| **核心哲学** | **保特例（存全貌）**：保留单篇特有的审批豁免论证（如用地不足补偿、临铁隔振）、表头结构与真实净单方造价 | **求交集（定规矩）**：多篇横向对齐剥离个案，定死通用必填指标、同义/排除词与 DAG 闭合算式 |
| **生产方式** | **批量上传 · 全自动零人工精修**（单篇 `< 1 秒` 确定性建树，可选快模型补一句话摘要） | **低频建包 · 总工人工精修确认**（从本判例库勾选 `2~3` 篇代表性终稿推送生成草案后精修） |
| **防串台机制** | **预标记 `<case_val>`**：保留原文供人类总工阅读，但所有专有地名/金额/面积在入库时即打上 `<case_val>` 标签；AI 调用时强制输出挖空后的 `skeleton_text` | **物理剥离**：入库前彻底抹除历史项目数值，仅存 `[SLOT]` 占位符与公式表达式 |

### 双系统唯一轻量协同点（避免用户重复上传文件）
1. **统一入口上传**：所有历史过会终稿统一上传至本系统（**历史判例库**），一次入库永久可搜；
2. **勾选推送制包**：用户在判例库列表中勾选 `2~3` 份同行业终稿，点击 **`推送至规则工坊生成模板`**，调用 `POST /api/v1/vault/export-to-foundry` 将文件引用传给「行业规则工坊」，无需二次上传 Word；
3. **共享全局标签字典**：共用同一套 `行业分类 / 建设性质 / 建筑单体 / 适用区域 / 难点特征` 标签字典表。

---

## 2. 独立数据库设计（`vault_db` · PostgreSQL 15+ DDL）

```sql
-- 1. 单篇历史过会终稿判例主表（1 份终稿 = 1 行）
CREATE TABLE vault_case_archives (
    case_id                 VARCHAR(40) PRIMARY KEY, -- 如 case-jiangtai-202511
    title                   VARCHAR(200) NOT NULL,
    source_file             VARCHAR(255) NOT NULL,
    file_storage_uri        TEXT NOT NULL,           -- 对象存储原始 docx/pdf URI
    report_date             CHAR(7) NOT NULL,        -- 显式时间筛选项 YYYY-MM（不做黑盒分章 TTL）
    build_nature            VARCHAR(24) NOT NULL CHECK (build_nature IN ('新建', '改扩建', '装修改造', '拆除重建')),
    sector_path             VARCHAR(160) NOT NULL,   -- 如 教育 / 基础教育 / 完全中学
    region_scope            VARCHAR(64) NOT NULL,    -- 如 北京-朝阳
    site_area_m2            NUMERIC(12, 2),
    total_area_m2           NUMERIC(12, 2),
    underground_area_m2     NUMERIC(12, 2),
    total_inv_wan           NUMERIC(14, 2),
    cost_benchmark          JSONB NOT NULL DEFAULT '{}'::jsonb,
    /* {
         "eng_unit_cost_yuan_m2": 7171,
         "total_unit_cost_yuan_m2": 8259,
         "underground_area_ratio_pct": 30.0,
         "other_fee_rate_pct": 9.68,
         "reserve_fee_rate_pct": 5.0,
         "price_base_period": "2024年度北京市造价指导标准"
       } */
    category_tags           JSONB NOT NULL DEFAULT '[]'::jsonb, -- ["建筑工程-食堂", "建筑工程-人防车库", "#绿建三星", "#用地紧缺集约论证"]
    detected_case_entities  JSONB NOT NULL DEFAULT '[]'::jsonb, -- 本案专有地名/地块号黑名单，用于防串台校验
    case_tree               JSONB NOT NULL,                     -- 单篇 PageIndex 树（100+ 层次节点，不含长正文）
    tree_nodes_count        INT NOT NULL DEFAULT 0,
    index_status            VARCHAR(20) NOT NULL DEFAULT 'READY' CHECK (index_status IN ('INDEXING', 'READY', 'FAILED')),
    uploaded_by             VARCHAR(64) NOT NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_vault_cases_filter ON vault_case_archives (build_nature, report_date DESC, sector_path, region_scope);
CREATE INDEX idx_vault_cases_tags_gin ON vault_case_archives USING GIN (category_tags);
CREATE INDEX idx_vault_cases_area ON vault_case_archives (total_area_m2);

-- 2. 单篇章节原文块与防串台双视图表（按 case_id + section_id 精确直达，无向量切片破碎问题）
CREATE TABLE vault_case_chunks (
    chunk_pk                BIGSERIAL PRIMARY KEY,
    case_id                 VARCHAR(40) NOT NULL REFERENCES vault_case_archives(case_id) ON DELETE CASCADE,
    chunk_id                VARCHAR(48) NOT NULL,    -- 如 chk_ch05_3
    section_id              VARCHAR(32) NOT NULL,    -- 如 ch05.3
    parent_id               VARCHAR(32) NOT NULL DEFAULT '',
    section_title           VARCHAR(160) NOT NULL,
    level                   SMALLINT NOT NULL,
    writing_mode            VARCHAR(32) NOT NULL,    -- 可复用 / 输入 / 标准 / AI推理 / 标准+计算
    char_count              INT NOT NULL DEFAULT 0,
    share_pct               NUMERIC(5, 2) NOT NULL DEFAULT 0,
    coverage_topics         JSONB NOT NULL DEFAULT '[]'::jsonb,
    cited_standards         JSONB NOT NULL DEFAULT '[]'::jsonb,
    table_schemas           JSONB NOT NULL DEFAULT '[]'::jsonb, -- [{"columns": ["序号","项目","单位","数量"], "rows": 14}]
    raw_text                TEXT NOT NULL,                      -- 仅供内部全文关键词倒排辅助匹配
    masked_html             TEXT NOT NULL,                      -- 给人看：专有地名/数值已包裹 <case_val>...</case_val>
    skeleton_text           TEXT NOT NULL,                      -- 给 AI 用：专有地名/数值已物理挖空为 [项目专有名称]/[数值]
    UNIQUE (case_id, section_id)
);

CREATE INDEX idx_vault_chunks_case_sec ON vault_case_chunks (case_id, section_id);
CREATE INDEX idx_vault_chunks_title_trgm ON vault_case_chunks (section_title);
```

---

## 3. 核心检索算法与对外服务契约（REST API + 4-Tool Agent 插件协议）

### 3.1 三级漏斗判例检索机制（对应 `scripts/search_case_index.py`）
1. **第一级（整篇案情过滤与相似度排序）**：
   - 硬过滤条件：`build_nature`（如强制只看 `新建`）+ `report_date BETWEEN date_from AND date_to`（用户显式指定的时间窗口）；
   - 软评分排序（0～100 分）：行业路径匹配（`40分`）+ 属地匹配（`25分`）+ 单体/难点标签重合率（`20分`）+ 建筑面积对数比相似度（`15分`）。
2. **第二级（跨行业建筑单体拼装）**：
   - 当新项目包含特定单体（如科研楼项目含 `建筑工程-食堂` 或 `建筑工程-人防车库`），允许跳过 `sector_path` 限制，仅按 `build_nature + report_date + category_tags @> '["建筑工程-食堂"]'` 跨行业召回含该单体的终稿。
3. **第三级（单篇目录索引树无向量直达小节）**：
   - 在候选终稿的 `case_tree` 上对 `title`（权重 `12`）、`coverage_topics`（权重 `7`）、`table_schemas.columns`（权重 `6`）、`cited_standards`（权重 `5`）与章节正文关键词（权重 `4`）加权打分，直接返回完整的**逻辑小节块**（绝不把一节文字切成支离破碎的 500 字固定窗口！）。

### 3.2 面向「可研写作台 Agent」的 4-Tool 只读工具契约（DSH 插件标准）
写作专家 Agent 通过以下 4 个只读工具按需访问判例库（底层实现见 [scripts/search_case_index.py](./scripts/search_case_index.py)）：

| 工具名 | 入参 | 返回内容与安全红线 |
| :--- | :--- | :--- |
| `precedent_search_cases` | `build_nature`, `date_from`, `date_to`, `sector`, `region`, `tags[]`, `target_area_m2`, `top_k` | 返回 Top-K 近似过会终稿摘要卡（含 `case_id`、相似度得分、标签、净单方基准），**不含正文** |
| `precedent_locate_sections` | `query`, `case_ids[]`（可选，为空则全库跨单体检索）, `top_k` | 在单篇树上定位最匹配的 `case_id + section_id` 列表，返回每节的篇幅预算、表头列结构与覆盖要点 |
| `precedent_read_section` | `case_id`, `section_id`, `mode` | • **AI 调用强制 `mode="skeleton_only"`**：仅返回 `skeleton_text`（已挖空旧数字/旧地名）+ `table_schemas` + `coverage_topics`；<br>• **前端侧边栏调用 `mode="sidecar_view"`**：返回 `masked_html`（`<case_val>` 灰底划线警示）供人类总工对照阅读 |
| `precedent_benchmark_cost` | `build_nature`, `date_from`, `sector`, `region`, `proposed_eng_unit_cost` | 计算同类过会终稿净工程费单方中位数、最小/最大值及偏离百分比；偏离 `> ±25%` 返回预警提示 |

### 3.3 面向前端的 REST API 清单
- `POST /api/v1/vault/cases/batch-upload`：支持多文件批量拖拽上传终稿 `.docx/.pdf`，后台逐篇运行 `build_case_index.py`（`<1s/篇`）自动提取时间/性质/净单方/标签并建树入库；
- `GET /api/v1/vault/cases`：按 `report_date_from`、`report_date_to`、`build_nature`、`region`、`tags[]`、`keyword` 分页筛选判例列表，同时返回当前筛选集合的**净工程费单方中位数与区间统计**；
- `PATCH /api/v1/vault/cases/{case_id}`：轻量修改单篇判例的 `report_date`、`build_nature` 或增删 `category_tags`；
- `POST /api/v1/vault/sections/search`：跨判例搜索特定章节/难点（如输入 `绿建三星 外墙保温` 或 `用地标准 风雨操场`），返回命中小节及同屏预览数据；
- `POST /api/v1/vault/export-to-foundry`：传入勾选的 `case_ids: [id1, id2, id3]`，直接推送至「行业规则工坊」创建或增量更新类别形包。

---

## 4. 「历史判例库」前端界面规格（对应 `precedent-vault-workspace.html`）

### 4.1 顶栏与三空间导航
- 左上角空间切换器固定三项：**`可研写作台` ↔ `历史判例库（当前）` ↔ `行业规则工坊`**；
- 顶栏中区双模式切换：**`① 判例总库与造价基准`** ｜ **`② 跨篇小节检索与对照`**；
- 顶栏右区：判例库实时统计灵动岛（如 `3 篇过会终稿 · 312 个可检索章节`）+ **`+ 批量上传终稿`** 主按钮。

### 4.2 三栏判例检索与「借骨不借肉」对照工作面
1. **左栏（筛选器与终稿判例列表，`310px`）**：
   - 显式筛选控件：`报告时间`（起止年份/时间段）+ `建设性质`（`全部 / 新建 / 改扩建 / 装修改造`）+ 标签快捷过滤胶囊（`#用地紧缺集约论证`、`#绿建三星`、`建筑工程-食堂`、`建筑工程-人防车库`）；
   - 判例卡片列表：展示标题、报告时间、建设性质、地区、建面/总投资、净工程费单方（如 `7,171 元/m²`）、支持勾选复选框；底部浮动条在勾选 `≥2` 篇时激活 **`推送至规则工坊提炼模板`** 按钮。
2. **中栏（小节语义/结构检索 + 单篇目录树 + 净单方横向对标，`1fr`）**：
   - 顶部搜索框：支持直接搜难点/单体/标准（内置高频快捷检索词：`用地紧缺补偿`、`绿建三星保温`、`食堂排油烟`、`地源热泵`、`学位规模推导`）；
   - 顶部横向造价对标条：实时计算当前筛选判例集的 **净工程费单方中位数**，并支持输入“新项目拟报工程费单方”即时计算偏离百分比与预警状态；
   - 下方展示**小节命中结果卡片**或**选中判例的完整单篇目录树**（显示每章字数占比、表头列结构、覆盖要点）。
3. **右栏（同屏原节对照 · 防串台双视图，`400px`）**：
   - 头部视图切换开关：**`原稿防误抄视图`**（所有 `<case_val>` 灰底删除线警示，提醒人类总工这些是旧项目专有值，严禁照抄） ↔ **`脱敏借用骨架视图`**（一键展示挖空后的 `[项目专有名称]` / `[数值]` 纯净论证骨架与表头结构）；
   - 底部操作按钮：**`复制脱敏论证骨架`** ｜ **`复制表头列结构`**。

---

## 5. QA 验收标准（Acceptance Criteria）

| 编号 | 验收项 | 判定标准 |
| :--- | :--- | :--- |
| **AC-P01** | 单篇 221 页终稿确定性建库耗时 | 运行 `build_case_index.py` 处理《将台乡完全中学》耗时 `< 1.5s`，准确产出 `105` 个非 TOC 章节节点、`7,171 元/m²` 净工程费单方与 `10` 个单体/难点标签。 |
| **AC-P02** | `<case_val>` 防串台标记完备性 | `case_chunks.jsonl` 中 `将台乡`、`1016-031地块`、`27428.57m2`、`22652.79万元` 等本案专有词与金额 `100%` 在 `masked_html` 中被 `<case_val>` 包裹，且在 `skeleton_text` 中被物理抹除；而 `GB 50099-2011`、`2024年` 等标准年号不被误挖空。 |
| **AC-P03** | 显式报告时间与建设性质过滤 | 指定 `--build-nature 改扩建` 或 `--date-from 2026-01` 时，`2025-11 新建` 的将台中学被严格过滤排除。 |
| **AC-P04** | 难点小节树级精确定位 | 检索 `绿建三星 保温` 或 `用地标准 3.31公顷` 时，Top-1 直接命中对应二级业务小节而非宽泛目录，并返回该节的表头列结构与引用标准。 |
| **AC-P05** | 净口径单方偏离度预警 | 输入拟报单方 `10,500 元/m²` 对标将台中学（`7,171 元/m²`），准确返回 `+46.4%` 偏离告警。 |
| **AC-P06** | 界面工业级文案零黑话 | `precedent-vault-workspace.html` 可见界面文本中 `PageIndex / MCP / E2E / .json / .jsonl / .py` 出现次数为 `0`。 |
