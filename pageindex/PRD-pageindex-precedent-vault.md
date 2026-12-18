# 「历史判例库（Precedent Vault · 推演写作子节参考系统）」研发规格说明书（PRD）

> **文档版本**：`v2.0（面向推演写作 Agent · 子章节「关键内容 + 字数配比 + 文体措辞」三维参考契约版）`  
> **编制日期**：`2026-12-18`  
> **核心定位声明**：
> - **主要消费者是「推演写作 Agent」（而非人工检索复制工具）**：推演写作 Agent 在撰写**每一个子章节**时，都会调用本系统读取匹配判例对应子章节的**三维参考契约**：
>   1. **覆盖的关键内容（`1_key_content_points` + `table_schemas`）**：该子节按段落推进顺序覆盖了哪些实质要点、引用了哪几部规范、内嵌了什么列结构的业务表格；
>   2. **字数与详略配比（`2_length_guide`）**：过会终稿在该子节实写了多少字、建议目标字数区间（`±15%`）、分几段、平均每段多少字、配几张表（防止大模型不分主次每节平均写 800 字）；
>   3. **文体措辞与句式骨架（`3_style_and_diction` + `skeleton_text`）**：该子节属于哪种工程咨询语体（宏观立论 / 定量推演 / 技术方案 / 取费核定 / 风险承诺 / 派生收口）、标志性公文与工程句式骨架、高频专业动词/术语搭配，以及物理剥离 `<case_val>` 旧项目数值后的完整文体母版（彻底消除大模型互联网套话与 AI 塑料感）。
> - **人类前端（[precedent-vault-workspace.html](./precedent-vault-workspace.html)）的定位**：供院总工批量入库过会终稿、启停判例参与写作参考、审阅或微调各子节的三维参考契约（内容要点 / 建议字数区间 / 文体措辞句式）、抽检专有值隔离掩码，以及勾选 `2~3` 篇标杆终稿一键推送至兄弟系统 **[报告模版](../knowledge-processing-expert/PRD-knowledge-studio-frontend.md)**。

---

## 1. 双系统解耦与协同边界

| 对比维度 | 本系统：**历史判例库（`vault_db`）** | 兄弟系统：**报告模版（形包库 · `foundry_db`）** |
| :--- | :--- | :--- |
| **数据库记录粒度** | **1 份历史过会终稿 = 1 条完整单篇判例档案**（含 100+ 子节三维参考契约与 40+ 原表骨架） | **1 个行业+建设性质类别 = 1 套共性规则模版**（11 章法定骨架、跨章 DAG、通用算式与抽象政策槽） |
| **给推演写作 Agent 解决什么问题** | **逐子节锚定「写哪些点、写多少字、用什么工程院文体措辞写」**，并提供特例卡点破局脉络、跨行业单体借用与同城净单方造价包络基准 | **锁死「全书算术守恒、跨章单源传播、条件章节显式豁免声明、前置提资缺件门禁」** |
| **生产与维护方式** | 批量拖拽终稿，`<1 秒/篇` 全自动提取 100+ 子节三维参考契约；总工可按需启停或行内微调 | 从本库勾选 `2~3` 篇同类终稿推送提炼共性规则包并维护 |

---

## 2. 推演写作 Agent 调用判例库的「主母本 + 逐子节三维对齐」协议

1. **立项锁定「1 篇主母本 + N 篇单体插件本」（拒绝碎片化乱拼）**：
   - 新项目立项时，Agent 调用 `precedent_search_cases` 按 `建设性质 + 地区 + 行业 + 报告时间 + 面积量级` 锁定 **1 篇匹配度最高的「主参考母本」（`primary_case_id`）**，保证全书 11 章的详略比例与行文文风前后高度统一；
   - 若新项目包含主母本没有的特殊建筑单体（如科研楼附建 `建筑工程-食堂`），额外锁定 1 篇含该单体的 `patch_case_id`。
2. **写每个子章节时自动注入「三维参考契约」**：
   - Agent 写到任意子节（如 `4.4 项目用地规模合理性分析` 或 `5.3 给排水设计`）时，调用 `precedent_read_section(case_id, section_id, mode="skeleton_only")`，获取如下机器契约直接注入该节的写作系统提示词：
     ```json
     {
       "section_id": "ch04.4",
       "title": "项目用地规模合理性分析",
       "agent_reference_contract": {
         "1_key_content_points": [
           "规划用地性质为中小学合校用地",
           "内嵌表：用地统计表",
           "用地规模虽低于《中小学校办学条件标准（建设部分-试行）》的要求",
           "表头结构（序号·用地·[N]班·本项目）"
         ],
         "2_length_guide": {
           "actual_chars": 555,
           "recommended_char_range": [470, 640],
           "paras_count": 6,
           "avg_para_chars": 92,
           "tables_count": 1,
           "share_pct": 0.61
         },
         "3_style_and_diction": {
           "register": "定量测算推演语体（规划系数引据 + 算式推导 + 偏差补偿说明）",
           "sentence_patterns": [
             "本项目规划用地性质为中小学合校用地，容积率[数值]，建筑高度[数值]，绿地率[数值]。",
             "按照《[相关规范/规划]》的要求，中小学校用地应包括建筑用地、体育用地、绿化用地、道路及广场、停车场用地。"
           ],
           "domain_collocations": ["用地性质", "容积率", "绿地率", "发展用地", "地下空间", "风雨操场", "规划指标"],
           "anti_cliche_rule": "严禁使用『赋能、抓手、闭环、总而言之』等网文套话；保持客观、定量、有据的工程咨询陈述句式。"
         }
       }
     }
     ```
   - **安全铁律**：`skeleton_only` 模式下旧项目的专有地名与个案数值已全部物理替换为 `[项目/区域]` 与 `[数值]`，推演写作 Agent **只借内容覆盖面、字数节奏和文体句式，所有具体数字 100% 取自新项目「报告模版」算式引擎的单源计算结果**。

---

## 3. 独立数据库设计（`vault_db` · PostgreSQL 15+ DDL）

```sql
CREATE TABLE vault_case_archives (
    case_id                 VARCHAR(40) PRIMARY KEY,
    title                   VARCHAR(200) NOT NULL,
    source_file             VARCHAR(255) NOT NULL,
    file_storage_uri        TEXT NOT NULL,
    report_date             CHAR(7) NOT NULL,        -- YYYY-MM 显式时间筛选项
    build_nature            VARCHAR(24) NOT NULL CHECK (build_nature IN ('新建', '改扩建', '装修改造', '拆除重建')),
    sector_path             VARCHAR(160) NOT NULL,
    region_scope            VARCHAR(64) NOT NULL,
    site_area_m2            NUMERIC(12, 2),
    total_area_m2           NUMERIC(12, 2),
    underground_area_m2     NUMERIC(12, 2),
    total_inv_wan           NUMERIC(14, 2),
    raw_indicators          JSONB NOT NULL DEFAULT '{}'::jsonb, -- 13项主要技术经济指标键值
    cost_benchmark          JSONB NOT NULL DEFAULT '{}'::jsonb, -- 净工程单方、总单方、地下占比、二类费率、预备费率、造价基期
    category_tags           JSONB NOT NULL DEFAULT '[]'::jsonb,
    detected_case_entities  JSONB NOT NULL DEFAULT '[]'::jsonb,
    case_tree               JSONB NOT NULL,
    tree_nodes_count        INT NOT NULL DEFAULT 0,
    enabled_for_agent       BOOLEAN NOT NULL DEFAULT TRUE,      -- 总工控制是否允许写作 Agent 参考本判例
    index_status            VARCHAR(20) NOT NULL DEFAULT 'READY',
    uploaded_by             VARCHAR(64) NOT NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE vault_case_chunks (
    chunk_pk                BIGSERIAL PRIMARY KEY,
    case_id                 VARCHAR(40) NOT NULL REFERENCES vault_case_archives(case_id) ON DELETE CASCADE,
    chunk_id                VARCHAR(48) NOT NULL,
    section_id              VARCHAR(32) NOT NULL,
    parent_id               VARCHAR(32) NOT NULL DEFAULT '',
    parent_title            VARCHAR(160) NOT NULL DEFAULT '',
    section_title           VARCHAR(160) NOT NULL,
    level                   SMALLINT NOT NULL,
    writing_mode            VARCHAR(32) NOT NULL,
    length_guide            JSONB NOT NULL DEFAULT '{}'::jsonb, -- 实写字数、建议区间[min,max]、段落数、均段长、表数、全篇占比
    coverage_topics         JSONB NOT NULL DEFAULT '[]'::jsonb, -- 按段落推进顺序提取的关键内容要点清单
    style_diction           JSONB NOT NULL DEFAULT '{}'::jsonb, -- 语体分类、标志性句式骨架、高频专业措辞搭配、反套话禁令
    cited_standards         JSONB NOT NULL DEFAULT '[]'::jsonb,
    table_schemas           JSONB NOT NULL DEFAULT '[]'::jsonb,
    raw_text                TEXT NOT NULL,
    masked_html             TEXT NOT NULL,                      -- 供总工抽检专有值隔离效果（<case_val> 灰底划线）
    skeleton_text           TEXT NOT NULL,                      -- 供写作 Agent 读取的完整脱敏文体母版
    skeleton_tables_html    TEXT NOT NULL DEFAULT '',
    UNIQUE (case_id, section_id)
);
```

---

## 4. 治理台前端规格（`precedent-vault-workspace.html`）

1. **左栏（`判例档案` ↔ `完整目录（105节）`）**：
   - 支持按 `建设性质`、`报告时间`、单体/难点标签筛选判例；
   - 每张判例卡配备 **Agent 参考启用开关（iOS Toggle）**、13 项技术指标折叠面板、净单方造价四件套，以及勾选推送至「报告模版」入口；
   - 切至 `完整目录（105节）` 可按章展开整本 221 页真实报告的全部 105 个章节与 41 张原表分布。
2. **中栏（子章节三维写作参考索引）**：
   - 顶部展示当前启用判例池的全篇总字数基准与净工程单方区间；
   - 每张子章节卡片直接呈现 **`实写字数 + 建议写作字数区间`**、**`段落数与附表数`**、**`行文语体标签`** 与 **`覆盖关键内容预览`**。
3. **右栏（子节三维参考契约与脱敏母版）**：
   - **`三维写作参考`（默认首屏）**：分三张卡片清晰呈现并支持总工行内加高编辑（含右上角 `⤢` 放大编辑窗口）：
     - `① 覆盖的关键内容`
     - `② 字数与段落配比`
     - `③ 文体措辞与句式骨架`
   - **`脱敏文体母版`**：展示写作 Agent 实际读取的挖空正文与空表结构；
   - **`原稿隔离核查`**：供总工抽检旧项目地名与数值（含 41 张原表单元格内数值）的灰底划线隔离效果。
