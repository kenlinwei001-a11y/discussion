# 「行业规则工坊（形包系统）」产品需求与研发规格说明书（PRD）

> **文档版本**：`v6.0（Agent 消费优先 · 12 大类可复用工程逻辑全量契约版）`  
> **编制日期**：`2026-12-18`  
> **第一性原理与双系统边界声明**：
> - **核心消费者是「可研写作 Agent」（而非人类阅读者）**：无论是本系统产出的**行业规则包（形包 · `foundry_db`）**，还是兄弟系统产出的**历史判例库（`vault_db`）**，最终消费者均为写作 Agent。前端界面的定位是**「面向总工的 Agent 知识包编译、验真与微调控制台」**；底层落库资产必须具备严格的节点 ID、拓扑依赖有向无环图（DAG）、动作路由指令（`ASK / SEARCH / COMPUTE / REUSE / WITHHOLD`）与 AST 可执行算式。
> - **本系统（`foundry_db` · 行业规则工坊）**：`1 个行业+建设性质类别 = 1 套机器可执行的类别规则包（pack.yaml v3.0）`，零个案数值、零具体城市过时政策名、零单篇判例目录检索耦合。
> - **兄弟系统（`vault_db` · 历史判例库）**：见 [../pageindex/PRD-pageindex-precedent-vault.md](../pageindex/PRD-pageindex-precedent-vault.md)，`1 份过会终稿 = 1 条单篇层次树判例档案`，供写作 Agent 在具体章节按需调用 4 个只读工具动态检索相似案例、跨报告借建筑单体、对标净单方造价包络线。
> - **配套交付物**：
>   - 行业规则工坊前端控制台：[knowledge-studio-workspace.html](./knowledge-studio-workspace.html)
>   - 纯形包知识处理专家包（`13/13` 回归满分，零单篇判例耦合）：[知识处理专家-方案C重构版-v2.9.zip](./知识处理专家-方案C重构版-v2.9.zip)

---

## 1. 面向写作 Agent 的 12 大类可复用资产契约（Shape Pack v3.0）

从 `2～3` 份历史过会终稿与发改投资规〔2023〕304 号法定基准中，系统确定性提炼并编译以下 **12 类 Agent 强依赖资产**：

| 序号 | 资产模块（`foundry_pack_assets` 字段） | 解决写作 Agent 的什么核心痛点 | 221页《将台乡完全中学》实测提取规模 |
| :--- | :--- | :--- | :--- |
| **1** | **11 章固定法定结构与建议子章节** (`statutory_11_chapters`) | 锁定 `CH1 概述 ~ CH11 附表附图附件` 11 个固定一级章（`CH1/CH10` 标记 `derived_only: true` 严禁自由编数）；挂载行业推荐二级/三级子节、条件裁剪谓词（如净地新建对 `CH5.4 征收安置`、非经营公益项目对 `CH7.2/7.4` 自动生成**显式不适用声明**，防静默漏项）及每节必填论证要点清单与篇幅权重 | `11` 个固定一级章 · `39` 个建议子节 · `3` 条法定条件豁免声明 |
| **2** | **跨章节关联与传播有向无环图** (`cross_chapter_dag`) | 显式定义 `6` 类跨章传导边：①法定前置（`CH3.1 需求 → CH3.2 规模`）；②单源复述（`CH3/4/7 → CH1 & CH10`）；③跨章计算输入（`CH3 规模 → CH5 水暖电负荷 / CH6 师资定员 / CH7 单方分母 / CH8 单位能耗分母`）；④要素供需互校（`CH5/8 负荷 ↔ CH4.3 市政可供量`）；⑤产出-绩效勾稽（`CH3.3 ↔ CH6.4`）；⑥缺件转风险与第11章附件归档（`CH4 缺口 → CH9 风险 + CH10.2 建议 + CH11.3 附件`） | `10` 条跨章传导边（实测直接揪出样本内第4/8/10章 **3 套不同总建面**与 **3 套总投资**串台事故） |
| **3** | **章节 ↔ 标准规范固定绑定表** (`section_standard_bindings`) | 同一垂类下各子章节与国标/行标的对应关系高度固定（如 `CH3→GB50099`、`CH5结构→GB55001+GB50223乙类抗震`、`CH5消防水→GB50974`、`CH5照明→GB50034 LPD限值`），附带标准检索词与**易错书名/设防类别退审防错守卫** | `9` 组专业节固定标准族（关联全文 `154` 处规范引用） |
| **4** | **跨城市通用的抽象政策类型槽位** (`policy_type_slots`) | 剥离具体城市与年份，泛化为 `7` 类抽象政策槽（国家宏观五年规划、省市区行业专项规划、国土空间总规与街区控规、地方千人配建指标、事业单位编制标准、地方绿建与可再生能源强制政策、法定招标限额与政府投资办法），内嵌 `{province}/{city}/{sector}` 检索模板与 F6 条款针对性准入门槛 | `7` 类抽象政策槽（自动剥离具体样本政策名） |
| **5** | **核心提资指标、同义词与伪同义互斥** (`core_slots`) | 供 Agent 从业主提资表中精准抽取标量节点，内置 `anti_aliases` 硬排除（如 `人防停车位 ≠ 地面机动车位`、`总用地 ≠ 代征道路用地`） | `13` 项核心指标槽位 |
| **6** | **表内与跨章算术守恒恒等式** (`conservation_rules`) | 面积加和守恒、规划四率（容积率/建筑密度/绿地率）比值恒等式、生均面积派生式、总投资三分项闭合恒等式 | `8` 条守恒验真算式 |
| **7** | **第 3 章需求→人口→学位→编制→空间偏差链** (`demand_scale_chains`) | 小区户数×双口径户均人口(`2.16/2.45`) → 服务人口×学龄系数(`4.2%`) → 学位缺口÷标准班额(`45人`) → `(教师2.9+职工0.6)×班数` 编制公式 → 办学标准应设 vs 实设偏差及**集约用地立体补偿反驳触发器** | `4` 条完整规模与定员推导链 |
| **8** | **第 5/6/8 章水暖电消防负荷与热平衡能量守恒链** (`mep_energy_rules`) | 日用水定额算式、消防一次灭火水量 `=流量(L/s)×延续时间(h)×3.6` 及水池容积下限(`≥612m³`)、冷热负荷面积指标式、地源热泵可再生供热占比(`≥60%`)、**泵类一用一备工作功率计入规则**、五档分负荷率季节积分能耗、**地源热泵全年土壤排热(`Q冷+W冷`)与取热(`Q热-W热`)热力学守恒式**、单位面积年电耗强度式 | `8` 条机电与热力学实算闭合公式 |
| **9** | **条件触发式工程选型与房间参数标准限值表** (`engineering_rules`) | 乙类抗震结构选型、耐火/防水一级设定、绿建三星+光伏+雨水调蓄、`2×630kVA` 干式变压器配电，以及房间活荷载(`kN/m²`)、新风噪声(`m³/h·人`)、照度与功率密度(`Lx / ≤W/m²`)双控查表契约 | `9` 条工程选型与空间限值契约 |
| **10** | **二类费/预备费率、法定招标限额与风险矩阵** (`bidding_risk_rules`) | 二类费率与基本预备费取费基数、按 16 号令法定限额判定公开招标/免招规则、`5×5` 风险概率-后果矩阵及限额设计防“三超”规则 | `3` 组商务与风控决策规则 |
| **11** | **前置提资门禁、单体追问探针与缺件路由** (`intake_probes_and_gates`) | 明确 `M1~M5` 前置资料与功能单体子类（食堂/实验室/地源热泵/人防/拆除）追问探针；严格区分 **`BLOCK`（缺面积/控规阻断成稿）** 与 **`WITHHOLD`（缺钉桩/地勘/市政函严禁 AI 编数，启用合规过渡语句并自动推入第9章风险与第10章建议）** | `6` 组提资门禁与防幻觉探针 |
| **12** | **零字面数字变量模板、通用空表与第11章附图边界** (`ssot_templates` + `reusable_table_schemas` + `figure_contract`) | `{{slot.path}}` 变量绑定模板；剥离个案数字后的通用业务空表表头；严格区分**允许由节点数据自动生成的示意图（面积/投资/缺口/进度图）**与**严禁 AI 伪造的设计院工程图纸（总平/平立剖/管综图，缺图强制走第11章待挂接槽位）** | `33` 类去重业务空表 + `7` 项图表边界 + `CH11` 三单目录 |

---

## 2. 前端控制台黄金双栏与 3-Tab 交互规格

- **视觉与文案铁律**：100% 对齐 `writing-harness-workspace.html`（Obsidian `#141515` + Slate Steel Blue `#648695` + Terracotta `#D86843`，液态毛玻璃，1.5px 线性 SVG 图标，零彩色 Emoji，零开发黑话/文件后缀，全自动实时落库无“发布/退回待审”）。
- **左栏（样本原件对照 + 划词补录）**：点击右栏任意章节、跨章关联、指标、公式、限值表、批注或冲突，左栏自动渲染对应真实原表/原段并滚动居中高亮；划选原文弹出 `+ 补录为指标 / + 补录为公式/约束 / + 补录为批注要点`。
- **右栏 3-Tab 架构**：
  1. **`① 章节与指标`**：可折叠 `提炼样本源` + 3 个子页签（`11章结构与要点` ｜ `跨章关联关系` ｜ `核心指标与提资`）；
  2. **`② 公式、政策与范例`**：4 个子页签（`公式与标准约束`［支持按 7 大逻辑族胶囊筛选］ ｜ `抽象政策类型` ｜ `变量范例与图表` ｜ `批注要点`）；
  3. **`③ 冲突与模板属性`**：`口径冲突`（含跨章总投资冲突、分项不守恒、新建/改扩建串台、**跨章总建面不一致**四态裁决） + `规则模板元数据` + `样板校验`。
  - **全量人工可编辑**：所有表格与卡片均提供顶部 `新增`、行内 `编辑` 与 `删除`。

---

## 3. 独立形包数据库设计（`foundry_db` · PostgreSQL 15+ DDL）

```sql
CREATE TABLE foundry_tag_taxonomy (
    category_id     VARCHAR(40) PRIMARY KEY,
    category_name   VARCHAR(64) NOT NULL UNIQUE,
    sort_order      INT NOT NULL DEFAULT 100,
    tags            JSONB NOT NULL DEFAULT '[]'::jsonb,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE foundry_shape_packs (
    pack_id                 VARCHAR(36) PRIMARY KEY, -- 如 SP-EDU-K12-NEW-001
    pack_name               VARCHAR(160) NOT NULL,
    schema_version          VARCHAR(24) NOT NULL DEFAULT '3.0.0',
    target_consumer         VARCHAR(32) NOT NULL DEFAULT 'plan-c-writing-agent',
    build_nature            VARCHAR(24) NOT NULL CHECK (build_nature IN ('新建', '改扩建', '装修改造', '拆除重建')),
    sector_path             VARCHAR(160) NOT NULL,
    region_scope            VARCHAR(64) NOT NULL,
    category_tags           JSONB NOT NULL DEFAULT '[]'::jsonb,
    linked_standard_sets    JSONB NOT NULL DEFAULT '[]'::jsonb,
    active_standards_only   BOOLEAN NOT NULL DEFAULT TRUE,
    sample_case_refs        JSONB NOT NULL DEFAULT '[]'::jsonb,
    description             TEXT NOT NULL DEFAULT '',
    unresolved_conflicts    INT NOT NULL DEFAULT 0,
    desensitize_leaks       INT NOT NULL DEFAULT 0,
    integrity_checks_passed BOOLEAN NOT NULL DEFAULT TRUE,
    sync_version            BIGINT NOT NULL DEFAULT 1,
    owner_id                VARCHAR(64) NOT NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE foundry_pack_assets (
    pack_id                     VARCHAR(36) PRIMARY KEY REFERENCES foundry_shape_packs(pack_id) ON DELETE CASCADE,
    statutory_11_chapters       JSONB NOT NULL DEFAULT '[]'::jsonb, -- CH1~CH11 固定章 + 建议子节 + 条件裁剪 + 每节要点 + 判例唤醒钩子
    cross_chapter_dag           JSONB NOT NULL DEFAULT '[]'::jsonb, -- 跨章引用/复述/计算/供需/绩效/缺件转风险传导图
    section_standard_bindings   JSONB NOT NULL DEFAULT '[]'::jsonb, -- 子章节 ↔ 国标/行标固定映射与防错守卫
    policy_type_slots           JSONB NOT NULL DEFAULT '[]'::jsonb, -- 跨城市/跨年度抽象政策类型与 Agent 检索模板
    core_slots                  JSONB NOT NULL DEFAULT '[]'::jsonb, -- 核心指标、单位、aliases、anti_aliases
    intake_probes_and_gates     JSONB NOT NULL DEFAULT '[]'::jsonb, -- M1~M5 前置提资门禁、单体子类探针与 BLOCK/WITHHOLD 策略
    formulas_and_rules          JSONB NOT NULL DEFAULT '[]'::jsonb, -- 守恒式 + 规模编制链 + 水暖电消防热平衡链 + 选型限值 + 招投标风控
    reusable_table_schemas      JSONB NOT NULL DEFAULT '[]'::jsonb, -- 去重后的通用业务空表表头契约
    figure_attachment_contract  JSONB NOT NULL DEFAULT '{}'::jsonb, -- 可生成数据示意图 vs 禁伪造设计图边界 + CH11 目录
    ssot_slot_templates         JSONB NOT NULL DEFAULT '{}'::jsonb, -- {{slot.path}} 变量绑定正文模板与过渡/反驳表述
    annotation_routes           JSONB NOT NULL DEFAULT '[]'::jsonb, -- 批注写作属性路由
    conflicts                   JSONB NOT NULL DEFAULT '[]'::jsonb, -- 样本冲突裁决记录
    compiled_pack_yaml          TEXT  NOT NULL DEFAULT '',          -- shape_to_pack.py 编译出的写作 Agent 运行时 pack.yaml v3.0
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## 4. 写作 Agent 运行时双库协同调用协议

1. **项目立项静态挂载（读 `foundry_db` 形包 1 次）**：
   - `GET /api/v1/foundry/packs/match?sector=...&build_nature=...&region=...` 加载完整 `Shape Pack v3.0`；
   - Agent 依据 `statutory_11_chapters` 冻结 `CH1~CH11` 目录（自动执行 `conditional_rules` 显式不适用声明），依据 `intake_probes_and_gates` 生成业主提资追问单，依据 `policy_type_slots` 按新项目所在省市区检索现行有效政策。
2. **逐节推演与跨章自动传播（跑 `pack.yaml` DAG）**：
   - 按 `cross_chapter_dag` 拓扑序：先算 `CH3.1→CH3.2`，触发负偏差时自动套用 `ch03_rebuttal_compact` 补偿论证；将 `total_area / student_capacity / class_count` 自动喂给 `CH5 水暖电消防`、`CH6 编制`、`CH7 造价`、`CH8 能耗`；最后由 SSOT 节点纯派生渲染 `CH1` 与 `CH10`。
3. **按需唤醒历史判例库（调 `vault_db` 4 个只读 Tool）**：
   - 当某子节定义了 `vault_hook`（如 `CH5` 特殊单体、`CH7.1` 净单方造价对标），Agent 动态调用 `precedent_locate_sections` / `precedent_read_section`（获取 `<case_val>` 掩码骨架防抄数）与 `precedent_benchmark_cost`。
