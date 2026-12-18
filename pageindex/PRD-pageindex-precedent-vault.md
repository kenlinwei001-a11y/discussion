# 「历史判例库（Precedent Vault · 推演写作子节参考系统）」研发规格说明书（PRD）

> **文档版本**：`v3.0（四级多级目录树 + 二级骨架保护与碎项内聚 + ReAct 逐层下钻/回退检索版）`  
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

## 2. 四级目录树粒度治理与推演写作 Agent 的 ReAct 下钻/回退协议

### 2.1 建库侧：四级真实树提取 + `L1/L2` 保护 + `L2` 以下自动内聚 `key_items`
- **完整还原 4 级目录层级（`L1 章 → L2 子章节 → L3 三级节 → L4 四级专业节`）**：直接读取 Word `styles.xml` 的 `w:outlineLvl`（`0..3`），杜绝因 `styleId` 自定义编号导致跳过二级目录；
- **保护 `L1` 与 `L2` 骨架不向上塌缩**：第 1~10 法定正文章节的全部一级章与二级子章节（如 221 页《将台乡完全中学》的 **12 章、40 个二级子章节**）100% 保留为独立可检索节点，确保写作 Agent 按子章节动笔时总能拿到独立的篇幅预算与文体骨架；
- **`L2` 以下自适应收放（防切碎 + 深层专业可下钻）**：
  - 当 `L2` 下属子树 `< 2,200 字`（如 `1.1 项目概况` 下属 9 个属性条目、`9.2 风险分析` 下属 4 类风险）时，自动将碎子节点合并回 `L2` 父节点，并将原三级/四级标题存入父节点的 `key_items` 数组（零目录线索丢失，消灭同名孤儿节点）；
  - 当 `L2` 下属子树 `≥ 2,200 字`（如第 5 章 6.2 万字《项目建设方案》、2.2 万字《初步能源系统设计方案》）时，自动保留 `L3`（34 节）与 `L4`（9 节）深层节点供精准下钻。

### 2.2 检索侧：ReAct 目录树导航状态机（无向量、上限 4 跳）
1. **立项锁定「1 篇主母本 + N 篇单体插件本」**：调用 `search_cases` 锁定全书详略与文风统一的 `primary_case_id`；
2. **逐层目录浏览与自适应停靠（`browse_directory` → `read_section`）**：
   - 先浏览 `L1` 章目录进入目标章，再浏览该章 `L2` 子章节卡片（含标题、字数、表数、`key_items`、`child_titles`）；
   - 常规 `L2` 子节（已内聚 `key_items` 或 `≤ 3,500 字`）直接整节读取；超大专业节（`> 3,500 字`）继续下钻 `L3 → L4`；
3. **双路回退与过简兜底**：
   - **纵向回退（Backtrack-Up）**：目标存在三级细项但判例 `L2` 下无子节点（`children=[]`）时，自动回退读取 `L2` 父节；
   - **横向跨章回退（Backtrack-Root）**：当前章未命中时，回退至总目录扫描各章 `L2` 的 `key_items` 完成跨章重定位（如从第 4 章市政配套重定位至第 8 章 `8.3 资源和能源利用效果分析`）；
   - **过简节点兜底（`< 100 字`）**：命中节点实写字数 `< 100 字`（`is_sparse = true`，如某判例 `7.2 资金筹措` 仅 19 字）时，自动切换次选判例或回退方案 C 插件内置静态 `gold_snippets` 兜底。
4. **三维参考契约载荷示例**：
   - 调用 `read_section(case_id, section_id, mode="skeleton_only")` 返回：
     ```json
     {
       "section_id": "ch01.1",
       "title": "项目概况",
       "key_items": ["项目名称", "建设单位", "项目建设目标和任务", "建设地点", "建设内容和规模", "建设工期", "投资规模和资金来源", "建设模式", "主要技术经济指标"],
       "is_sparse_fallback_needed": false,
       "agent_reference_contract": {
         "1_key_content_points": [
           "项目名称", "建设单位", "项目建设目标和任务", "建设地点",
           "建设内容和规模", "建设工期", "投资规模和资金来源", "建设模式", "主要技术经济指标"
         ],
         "2_length_guide": {
           "actual_chars": 838,
           "recommended_char_range": [710, 960],
           "paras_count": 11,
           "avg_para_chars": 76,
           "tables_count": 1,
           "share_pct": 1.07
         },
         "3_style_and_diction": {
           "register": "总括派生收口语体（凝练定性判断 + 单源核心指标复述）",
           "sentence_patterns": ["【建设地点】[项目/区域]位于[项目/区域]南部，[项目/区域]。"],
           "domain_collocations": ["用地性质", "容积率", "建筑密度", "绿地率", "划拨方式"],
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

1. **左栏（`判例档案` ↔ `多级目录（40子节）`）**：
   - 支持按 `建设性质`、`报告时间`、单体/难点标签筛选判例；
   - 每张判例卡配备 **Agent 参考启用开关（iOS Toggle）**、13 项技术指标折叠面板、净单方造价四件套，以及勾选推送至「报告模版」入口；
   - 切至 `多级目录（40子节）` 默认呈现清爽的 **12 章 → 40 个二级子章节**折叠树；超大工程节（如《项目建设方案》《初步能源系统设计方案》）配备独立 `▸ / ▾` 折叠箭头，可按需展开三级/四级深层子节，也支持顶栏一键切换「展开深层目录 / 收拢至二级子节」。
2. **中栏（子章节三维写作参考索引）**：
   - 支持 `二级子节主视图`（默认免碎片干扰）与 `显示全部层级` 一键切换；
   - 每张子章节卡片清晰呈现完整层级面包屑、**`内聚 N 项`** / **`下辖 N 子节`** 标签、过简回退提示、**`实写字数 + 建议写作字数区间`**、**`段落数与附表数`**、**`行文语体标签`** 与 **`覆盖关键内容预览`**。
3. **右栏（子节三维参考契约 + 上下级目录跳转条）**：
   - 顶部配备 **层级导航条**：支持 **`↑ 返回上级目录`**（纵向回退）、**`继续下钻子目录`** 快捷胶囊、**`本节已自动内聚细项`** 一览，以及 `< 100 字` 过简节点自动回退静态基准提醒；
   - **`三维写作参考`（默认首屏）**：分三张卡片呈现并支持总工行内加高编辑（含右上角 `⤢` 放大编辑窗口）：`① 覆盖的关键内容`、`② 字数与段落配比`、`③ 文体措辞与句式骨架`；
   - **`脱敏文体母版`** 与 **`原稿隔离核查`** 双视图无缝切换。
