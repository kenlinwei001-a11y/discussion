# 「知识工坊（知识处理专家）」产品需求与研发规格说明书（PRD）

> **文档版本**：`v4.0（研发直接开工级完整版 · 含 UI 组件规格 / PostgreSQL DDL / REST+SSE API / 判例检索与对标算法 / QA 验收标准）`  
> **编制日期**：`2026-12-17`  
> **配套交付物**：
> - 交互原型（真机冒烟数据版）：[knowledge-studio-workspace.html](./knowledge-studio-workspace.html)（视觉 100% 同源于 [推演写作工作台](../docs/writing-harness-workspace.html)）
> - 确定性抽取与编排底座：[知识处理专家-方案C重构版-v2.7.zip](./知识处理专家-方案C重构版-v2.7.zip)（20 个 Skill + 29 个 `core/scripts/`，实测 `14/14` 回归满分）
> - 真机实抽基准数据集：[smoke-data/jiangtai-smoke.json](./smoke-data/jiangtai-smoke.json) · [smoke-data/SMOKE-REPORT.md](./smoke-data/SMOKE-REPORT.md)
- **双系统双数据库解耦说明**：**单篇历史终稿判例检索库（PageIndex 引擎 · `vault_db`）** 已彻底独立拆分至 [../pageindex/PRD-pageindex-precedent-vault.md](../pageindex/PRD-pageindex-precedent-vault.md)（1 份终稿 = 1 条判例档案）；本目录专职负责 **类别级共性形包库（`foundry_db`，1 个行业类别 = 1 套抽数/算账/红线规则包）**。

---

## 1. 产品定位、核心业务假设与工业级设计铁律

### 1.1 产品定位与单用户心智模型
- **产品角色**：「可研智写套件」的后厂知识沉淀与判例管理工作台（前店为「可研写作台」）。面向**甲级咨询院/设计院总工（单人专业操作台，非多人众包标注流水线）**。
- **核心目标**：将过往已通过审批的**历史标杆可研终稿**，经「确定性脚本 + 分层大模型」快速提炼为两类核心资产并自动入库，供写作端检索和受控调用：
  1. **结构化领域规则包**（核心指标与同义/排除词、第 3 章需求→规模推导链、第 5 章工程选型规则、投资/面积守恒算式、脱敏范例与要件过渡表述、批注写作属性）；
  2. **可检索的历史判例索引与造价基准**（目录调度树 `ref_tree v2`、显式 `报告时间` 与 `建设性质` 筛选索引、多维可配置标签、净口径造价基准四件套）。

### 1.2 四条前置业务边界假设（研发必读）
1. **入库语料 100% 为过会终稿**：用户上传的历史报告默认为已过会终稿（含带写作标注/评审批注的终稿 Word/PDF）。系统**不设**“送审初稿 vs 批复稿”版本阶段流转，但必须在入库抽取时自动拦截终稿内偶发的**跨章数字不守恒、一文多值、旧模板跨建设性质串台残留**。
2. **严格输入边界**：本系统**仅处理历史可研终稿**（内置国家发改委〔2023〕304 号大纲为静默底座，前端不展示大纲切换条）；**不负责**导入或解析国标/地标/政策 PDF（外部标准库已独立处理为 JSONL，本系统仅通过「关联标准库」范围做只读逆向条款匹配）。
3. **无「发布/上线」流程，全自动实时入库**：用户在界面上的任何修改（编辑/删除/新增规则、划词补录、冲突确认、元数据变更）经 `400ms` 防抖后直接调用 `PATCH` 落库，刷新顶栏 `已自动入库 · HH:MM:SS` 状态；不设“退回待审”，不设“发布新版本按钮”。
4. **不做黑盒「分章保鲜期（TTL）」，改用显式「报告时间」筛选**：不在后台暗自禁用老报告的某些章节；每份报告及每条知识库记录均携带显式 **`报告时间（YYYY-MM）`** 字段，供用户在知识工坊及写作端按时间窗口自主筛选。

### 1.3 工业级界面文案与视觉铁律
- **视觉体系**：曜石黑 `#141515`（主字/徽标/灵动岛/主操作）+ 板岩钢蓝 `#648695`（就绪/合规/已入库）+ 赤陶橙 `#D86843`（冲突/残留/超标/前置提资）；Apple 液态磨砂玻璃背景；全站**零彩色系统 Emoji**，统一采用 `1.5px` SF 线性 SVG 与 iOS Toggle。
- **标题与文案禁词表**：
  - 模块标题统一为 **2～6 字中性业务名词**（`参考报告`、`章节目录`、`核心指标`、`公式与标准约束`、`脱敏范例`、`批注要点`、`口径冲突`、`知识库元数据`、`样板校验`）；
  - 前端可见 DOM 文本**严禁出现**：① 内部技术词与路径（`PageIndex`、`形值`、`形包`、`瘦插件`、`E2E`、`MCP`、`.json`、`.yaml`、`.py`、`304号文内置大纲`）；② 口语营销词与教学废话（`眼见为实`、`验货`、`拍板`、`雷区`、`随手`、`繁琐`、`在右侧定位原件`、`发现遗漏？用鼠标划选...`）。

---

## 2. 页面布局与全组件交互规格（Frontend Component Spec）

### 2.1 全局壳层与黄金双栏栅格
- **顶栏（`.global-bar`，高 `56px`，全宽悬浮圆角 `18px`）**：
  - **左区**：应用切换器（`知识工坊 ▾` ↔ `可研写作台`） + 分隔符 `/` + 当前知识库记录下拉切换器（`<当前资产名称> ▾`，底部含 `+ 新建知识库记录`）；
  - **中区**：3-Tab 胶囊导航 —— **`① 资料与目录`** ｜ **`② 规则与范例`**（未清理脱敏残留时亮赤陶橙圆点）｜ **`③ 冲突与入库`**（存在未确认冲突时亮赤陶橙圆点）；
  - **右区**：曜石黑灵动岛状态胶囊（显示 `N 项待确认` 或 `已同步知识库`，点击直接跳转至首个待处理残留或冲突项）+ 自动同步时间戳胶囊（`已自动入库 · HH:MM:SS`）。
- **主工作区（`.workspace`，CSS Grid：`grid-template-columns: minmax(340px, 38%) 1fr; gap: 12px`）**：
  - **左栏（常驻「历史原件」阅读与划词补录器）**；
  - **右栏（当前激活 Tab 的业务画布）**。

---

### 2.2 左栏常驻组件：「历史原件」联动定位与划词人工补录
1. **头部栏**：
   - 左侧动态标题：`历史原件 · <当前定位章节或页码>`；
   - 右侧章节快速跳转下拉（`<select id="srcJumpSel">`）：列出全部一级章、`指标总表`、`投资口径对比`，支持用户主动通读原件排查机器漏抽内容。
2. **原稿切换标签栏（`.doc-tabs`）**：当该记录下导入多份参考终稿（或同一冲突含来源 A / 来源 B）时，渲染切换胶囊，点击无刷新切换对应原稿片段。
3. **正文渲染容器（`#sourcePaperBox`，`user-select: text`）**：
   - **右侧联动高亮**：在右栏点击任意目录节点、核心指标行、公式/选型规则行、批注卡片、冲突来源 A/B 卡，左栏必须在 `60ms` 内切换至对应原稿片段，并对命中句（`.sp-hl`）或命中表格行（`tr.hl-row`）执行 `scrollIntoView({ behavior: 'smooth', block: 'center' })` 与赤陶橙脉冲高亮。
   - **划词人工补录（解决漏抽的闭环交互）**：
     - 触发条件：在 `#sourcePaperBox` 内监听 `mouseup`，当 `window.getSelection().toString().trim().length >= 2` 时，在选区正上方 `(rect.top - 44px)` 弹出曜石黑悬浮气泡 `#extractBubble`；
     - 气泡固定 4 个动作按钮：
       1. **`+ 补录为指标`** → 向 `核心指标` 表首插入新行（`manual: true`，标记 `人工补录` 胶囊，`unit: "待填"`），自动切至 `② → 核心指标` 并开启该行编辑态；
       2. **`+ 补录为公式/约束`** → 向 `公式与标准约束` 表首插入新行（`kind: "人工补录"`, `content: <选中文本>`, `clause: "原件人工标记"`），自动切至 `② → 公式与标准约束`；
       3. **`+ 补录为批注要点`** → 向 `批注要点` 列表首部插入卡片（`id: "人工补录"`, `q: <选中文本>`, `a: "人工标注"`），自动切至 `② → 批注要点`；
       4. **`+ 补录为目录要点`** → 向当前选中章节节点的 `coverage_topics[]` 追加该短语，自动刷新章节详情；
     - **持久化原件标记**：补录成功后，原件对应文字包裹 `<mark class="manual-mark">`，并在左栏底部渲染 `已人工补录遗漏项（N 条）` 汇总胶囊条，同时调用 `POST /manual-extractions` 落库。

---

### 2.3 右栏 Tab ①：`资料与目录`

#### 组件 1.1：`参考报告` 卡片（支持折叠、时间/建设性质筛选、增量导入、标签配置）
- **卡片头部**：标题 `参考报告` + 计数胶囊 `<筛选命中数> / <总数> 份 · <总页数> 页` + 性能摘要胶囊 `分层抽取 · 跳过 <X>% 套话 · 约 <Y>s`；右侧按钮组：`标签配置` ｜ `导入报告` ｜ `收起/展开`。
- **显式筛选栏**：
  - `报告时间` 下拉（`全部报告时间` / `2025 年` / `2024 年` / `2023 年及以前`，后端查询参数支持任意 `YYYY-MM` 起止范围）；
  - `建设性质` 下拉（`全部建设性质` / `新建` / `改扩建` / `装修改造` / `拆除重建`）。
- **单报告卡片（`.report-chip`）**：
  - 展示文件名、删除按钮 `×`、元信息行（`<YYYY-MM> · <建设性质> · <页数> 页 · <地区>`）、已绑定标签胶囊组 + `+ 标签` 按钮（打开单报告打标弹窗 `#reportTagModal`，按自定义标签分类勾选或现场新增标签）。
- **导入报告弹窗（`#uploadModal`）**：
  - 支持 `.docx` / `.pdf` 拖拽或选择（单文件 `≤ 100MB`）；
  - 必填表单项：① `建设性质`（默认自动从正文首章识别，可改）；② `报告时间`（默认从文件名 `YYYYMMDD` 或封面提取 `YYYY-MM`，可改）；③ `行业分类`；④ `适用地区`；⑤ `建筑单体标签`；⑥ `增量融合模式` 开关（默认 `ON`：追加新报告时不覆盖用户已手工修改过的指标、公式与冲突确认结果，仅在顶部弹出增量合并提示条）。

#### 组件 1.2：`章节目录`（Master-Detail 双栏，对接 `ref_tree v2`）
- **左树（`236px`）**：按文档真实层级渲染一级章（加粗，右侧显示 `<字数> 字 · <篇幅占比>%`）与二级节（缩进 `22px`，显示 `<字数> 字`）。
- **右详情面板**：
  - 顶行：章节标题 + 字数胶囊 + **`写作路由：<可复用 / 输入 / 标准+计算 / AI推理 / AI可调研 / 待外部输入>`** +（若存在外部前置依赖）赤陶橙胶囊 **`前置提资：<地勘报告 / 文勘报告 / 市政接驳条件函>`**；
  - **写作属性构成条**：按原稿四色高亮字符数渲染分段比例条与图例（输入 `#D86843` / 标准 `#294654` / AI推理 `#648695` / 可复用 `#9AA3A8`）；无色标章节显示中性灰提示；
  - **章节摘要**：小节数、附表数、推荐目标字数区间（`[0.8 * avg_chars, 1.2 * avg_chars]`）；
  - **覆盖要点**：胶囊列表（每项带 `×` 删除）+ 行内输入框 `新增覆盖要点`（回车或点 `新增` 即落库）；
  - **底部双列**：左列 `引用标准编号`（胶囊展示该节命中的国标/地标文号）；右列 `表格结构骨架`（展示脱敏列头数组与行数，如 `• [序号 · 项目 · 单位 · 数量 · 备注]（14行）`）。

---

### 2.4 右栏 Tab ②：`规则与范例`（4 个子页签均强制支持「新增 + 行内编辑 + 删除」）

| 子页签 | 表格/卡片列定义 | 行内 CRUD 与特殊交互规格 |
| :--- | :--- | :--- |
| **2.1 `核心指标`** | `指标名称(含单位)` · `取值 / 覆盖度`（单报告显示文内提取值如 `27428.57 m²`，`≥2` 份报告显示 `k/N` 共有度条）· `同义词` · `排除词` · `启用(Toggle)` · `操作(编辑/删除)` | • 顶部 `新增指标` 在表首插入编辑态新行；<br>• 点 `编辑` 原地切换为 4 个输入框（名称、单位、顿号分隔同义词、斜杠分隔排除词）+ `保存 / 取消`；<br>• 点任意行时左栏原件定位至《主要技术经济指标表》对应高亮行，且左栏底部附带快捷同义词增删卡。 |
| **2.2 `公式与标准约束`** | `类型`（`规模推导链` / `汇总公式` / `比值公式` / `派生指标` / `选型规则` / `引用标准`）· `表达式 / 约束条件` · `依据标准条款` · `校验状态`（`✓` 实算闭合 / `✗` 差值告警 / `条款待关联`）· `启用` · `操作(编辑/删除)` | • 顶部按钮组：`关联标准库（N）`（打开 `#stdModal`，含 `仅限现行有效版本` 开关与标准集开关列表）｜ `新增约束` ｜ `匹配标准条款` ｜ `超标试算`；<br>• 控制阈值快捷输入条（如 `容积率上限 ≤ 0.8`），修改实时联动左栏底部试算卡；<br>• 必须完整收纳 **第 3 章需求→规模推导链**、**第 5 章工程选型规则** 与 **表内/正文算式**。 |
| **2.3 `脱敏范例`** | 顶部片段切换胶囊（含 `投资规模`、`建设条件`、`资金筹措`、**`要件过渡表述`** 等）+ 双栏对照（左：`原稿 [只读]`；右：`脱敏范例 [contenteditable="true"]`） | • 右栏范例区支持直接键盘编辑，失焦（`onblur`）自动保存入库；<br>• 顶部 `清理 N 处残留` 一键将检测到的旧项目地名/专有金额（`.leak-chip`）替换为 `[地块名称]` 等标准槽位；<br>• 在右栏划选任意文字弹出 `#selBubble`（`替换为通用占位符` ｜ `保留为法定常数`）；点击蓝色常数槽位（如 `[容积率:0.8]`）可一键还原为法定常数 `0.8`；<br>• 顶部 `删除本节` 移除当前范例片段。 |
| **2.4 `批注要点`** | 双列卡片网格：每张卡片含 `批注编号 · 锚点标题`、`所属章节`、`批注原文`、`写作属性标签`（`图例说明 / 可复用 / 待外部输入 / AI可调研 / 输入+标准 / 需计算 / AI推理 / 待确认`） | • 顶部 `新增要点` 插入编辑态新卡片；<br>• 每张卡片右上角提供 `编辑`（原地展开标题、章节、批注内容、写作属性 4 个输入框 + `保存/取消`）与 `删除`；<br>• 点击卡片左栏自动定位原稿被批注段落并高亮批注文本。 |

---

### 2.5 右栏 Tab ③：`冲突与入库`

#### 组件 3.1：`口径冲突`（个人四态确认台，无「退回待审」）
- 自动汇集四类入库前异常：`数字冲突`（同一指标跨章不同值）、`疑似旧项目残留`（如结论章遗留旧项目投资额与旧资金渠道）、`分项不守恒`（如 `工程费+其他费+预备费 ≠ 总投资`）、`建设性质串台`（如 `新建` 报告正文残留 `拆除校内房屋XX平方米 / 改扩建后`）。
- 每张冲突卡并排展示 `来源 A` 与 `来源 B`（点击任一来源左栏定位对应原句），下方固定 **4 个个人决策按钮**：
  1. **`采纳 A`**
  2. **`采纳 B`**
  3. **`自定义修正`**（点击展开行内输入框 + `保存`，允许总工直接写定标准口径）
  4. **`标记为个案并忽略`**（将该冲突标为单项目特殊情况，不带入通用模板规则）

#### 组件 3.2：`知识库元数据`（后台数据库记录主表单，修改即自动入库）
- 表单完整字段规格：
  1. `资产名称`（文本输入，联动顶栏名称）
  2. `记录编号`（只读等宽字，格式 `KB-<SECTOR>-<SUB>-<YYYY>-<SEQ>`）
  3. **`建设性质`**（必选枚举下拉：`新建` / `改扩建` / `装修改造` / `拆除重建`）
  4. **`报告时间`**（月份选择器 `YYYY-MM`，用于判例时间筛选）
  5. `行业分类`（多级路径下拉，与标签体系联动）
  6. `适用区域`（下拉，与标签体系联动）
  7. **`净口径造价基准`**（5 格数字面板 + 造价基期说明，自动从守恒闭合的投资估算句拆算并支持人工微调）：
     - `工程费单方 (元/m²)` = $\text{round}(\text{工程费用} \times 10000 / \text{总建筑面积})$
     - `综合单方 (元/m²)` = $\text{round}(\text{估算总投资} \times 10000 / \text{总建筑面积})$
     - `地下占比 (%)` = $\text{round}(\text{地下建筑面积} \times 100 / \text{总建筑面积}, 1)$
     - `二类费率 (%)` = $\text{round}(\text{工程建设其他费} \times 100 / \text{工程费用}, 2)$
     - `预备费率 (%)` = $\text{round}(\text{预备费} \times 100 / (\text{工程费用} + \text{工程建设其他费}), 2)$
     - `造价基期`（如 `2024年度北京市造价指导标准`）
  8. `分类标签`（支持从全局标签体系点击添加、自定义输入新增、点 `×` 移除，右上角提供 `标签配置` 入口管理标签分类与标签字典）
  9. `来源项目名称`（自动聚合当前记录下参考报告脱敏前项目名，仅作内部溯源）
  10. `关联标准库`（展示已勾选的外部标准集胶囊，右上角 `配置` 打开 `#stdModal`）
  11. `适用范围与描述`（多行文本）
  12. 底部审计折叠栏：显示 `维护人 · 最近同步时间 · 14 项完整性校验通过`，点击 `查看校验项` 展开校验明细。

#### 组件 3.3：`样板校验`
- 3 格指标卡（`指标命中率` · `总投资核算` · `标准约束校验`）+ 右上角 `运行校验` 按钮，用于快速验证当前规则包对样板数据的闭环表现。

---

## 3. 数据库表结构设计（PostgreSQL 15+ DDL）

```sql
-- 1. 全局可配置标签分类与标签字典表
CREATE TABLE kb_tag_taxonomy (
    category_id     VARCHAR(40) PRIMARY KEY,
    category_name   VARCHAR(64) NOT NULL UNIQUE,
    is_system       BOOLEAN NOT NULL DEFAULT FALSE, -- 行业分类/建筑单体/适用区域为内置分类，可增删标签
    sort_order      INT NOT NULL DEFAULT 100,
    tags            JSONB NOT NULL DEFAULT '[]'::jsonb, -- ["教育 · 完全中学", "建筑工程-食堂", "#用地紧缺"]
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. 知识库判例与领域模板主表（核心检索与筛选表）
CREATE TABLE kb_precedent_records (
    record_id               VARCHAR(36) PRIMARY KEY, -- 如 KB-EDU-K12-2026-001
    asset_name              VARCHAR(160) NOT NULL,
    build_nature            VARCHAR(24) NOT NULL CHECK (build_nature IN ('新建', '改扩建', '装修改造', '拆除重建')),
    report_date             CHAR(7) NOT NULL,        -- 格式 YYYY-MM，显式时间筛选项
    sector_path             VARCHAR(160) NOT NULL,   -- 如 教育 / 基础教育 / 完全中学
    region_scope            VARCHAR(64) NOT NULL,    -- 如 北京-朝阳 / 北京 / 全国通用
    scale_total_area_m2     NUMERIC(12, 2),          -- 用于按规模量级相似度检索
    scale_total_inv_wan     NUMERIC(14, 2),
    category_tags           JSONB NOT NULL DEFAULT '[]'::jsonb, -- 建筑单体 + 难点特征 + 审批口径标签
    cost_benchmark          JSONB NOT NULL DEFAULT '{}'::jsonb,
    /* cost_benchmark JSON 结构:
       {
         "eng_unit_cost_yuan_m2": 7171,
         "total_unit_cost_yuan_m2": 8259,
         "underground_area_ratio_pct": 30.0,
         "other_fee_rate_pct": 9.68,
         "reserve_fee_rate_pct": 5.00,
         "price_base_period": "2024年度北京市造价指导标准"
       }
    */
    linked_standard_sets    JSONB NOT NULL DEFAULT '[]'::jsonb, -- ["gb-common", "edu-k12", "bj-green"]
    active_standards_only   BOOLEAN NOT NULL DEFAULT TRUE,
    source_reports          JSONB NOT NULL DEFAULT '[]'::jsonb, -- [{doc_id, file_name, pages, report_date, build_nature, annotated}]
    description             TEXT NOT NULL DEFAULT '',
    unresolved_conflicts    INT NOT NULL DEFAULT 0,
    desensitize_leaks       INT NOT NULL DEFAULT 0,
    integrity_checks_passed BOOLEAN NOT NULL DEFAULT TRUE,
    sync_version            BIGINT NOT NULL DEFAULT 1,          -- 乐观并发控制版本号
    owner_id                VARCHAR(64) NOT NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 判例检索核心索引（支撑按报告时间、建设性质、行业属地、多维标签毫秒级过滤）
CREATE INDEX idx_kb_records_filter ON kb_precedent_records (build_nature, report_date DESC, sector_path, region_scope);
CREATE INDEX idx_kb_records_tags_gin ON kb_precedent_records USING GIN (category_tags);
CREATE INDEX idx_kb_records_stds_gin ON kb_precedent_records USING GIN (linked_standard_sets);

-- 3. 知识库抽取产物大字段表（与主表 1:1 拆分，保证列表检索轻快）
CREATE TABLE kb_record_assets (
    record_id               VARCHAR(36) PRIMARY KEY REFERENCES kb_precedent_records(record_id) ON DELETE CASCADE,
    ref_tree_v2             JSONB NOT NULL DEFAULT '{}'::jsonb, -- 目录调度树（含 char_budget / writing_mode / required_inputs / table_schemas）
    core_slots              JSONB NOT NULL DEFAULT '[]'::jsonb, -- 核心指标、同义词 aliases、排除词 anti_aliases
    formulas_and_rules      JSONB NOT NULL DEFAULT '[]'::jsonb, -- 规模推导链 + 汇总/比值公式 + 第5章工程选型规则 + 标准条款关联
    desensitized_snippets   JSONB NOT NULL DEFAULT '{}'::jsonb, -- 脱敏范例片段 + 前置要件过渡合规表述
    annotations             JSONB NOT NULL DEFAULT '[]'::jsonb, -- Word 批注与写作属性分类
    conflicts               JSONB NOT NULL DEFAULT '[]'::jsonb, -- 冲突项及四态确认结果（adopt_a / adopt_b / custom / ignore_case）
    manual_extractions      JSONB NOT NULL DEFAULT '[]'::jsonb, -- 左侧原件划词人工补录溯源日志
    source_preview_chunks   JSONB NOT NULL DEFAULT '{}'::jsonb, -- 左栏联动定位原文切片索引
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## 4. 前后端 REST + SSE 接口契约（API Specification）

### 4.1 导入终稿并启动「五刀提速」渐进抽取
- **`POST /api/v1/kb/records/{record_id}/reports`**（`multipart/form-data`）
- **Form 参数**：`file` (`.docx/.pdf`)、`build_nature` (`新建`等)、`report_date` (`2025-11`)、`sector_path`、`region_scope`、`subtypes` (JSON array)、`incremental_mode` (`true/false`)。
- **同步返回（SLA `< 1,200 ms`，直接返回第一刀确定性 XML 解析结果供前端立即可交互）**：
```json
{
  "job_id": "job_01JFD89K2M",
  "stage0_elapsed_ms": 420,
  "speedup_metrics": {
    "total_corpus_chars": 89747,
    "skipped_boilerplate_chars": 48104,
    "heavy_llm_token_reduction_pct": 53.6,
    "estimated_parallel_seconds": 68.1
  },
  "instant_payload": {
    "ref_tree_v2": { "schema_version": "pageindex-ref-tree-v2", "nodes": [] },
    "core_slots": [],
    "formulas_and_rules": [],
    "annotations": [],
    "conflicts": [],
    "cost_benchmark": {
      "eng_unit_cost_yuan_m2": 7171,
      "total_unit_cost_yuan_m2": 8259,
      "underground_area_ratio_pct": 30.0,
      "other_fee_rate_pct": 9.68,
      "reserve_fee_rate_pct": 5.00,
      "price_base_period": "2024年度北京市造价指导标准"
    }
  }
}
```

### 4.2 异步增强流式回填（SSE）
- **`GET /api/v1/kb/jobs/{job_id}/events`**（`text/event-stream`）
- **事件类型**：
  1. `event: flash.topics.batch` → `20` 并发快模型返回空白小节的 `coverage_topics` 与漏脱敏专有名词告警；
  2. `event: reasoner.clauses.batch` → `6` 并发强推理模型在 `linked_standard_sets` 限定标准库中完成逆向条款号匹配（把 `条款待关联` 更新为具体条文号如 `GB 50099-2011 第4.3.2条`）及第 3/5 章复杂选型规则补全；
  3. `event: job.completed` → 全量自动落库完成，返回最新 `sync_version`。

### 4.3 自动保存与行内 CRUD 同步接口
- **`PATCH /api/v1/kb/records/{record_id}`**
- **Header**：`If-Match: <sync_version>`（防止多标签页误覆盖，冲突返回 `409 Conflict`）。
- **Body**：支持局部字段补丁（`metadata`、`core_slots`、`formulas_and_rules`、`desensitized_snippets`、`annotations`、`conflicts`）。后端写库成功后返回 `{ "sync_version": 15, "updated_at": "2026-12-17T21:58:00+08:00" }`。

### 4.4 左栏原件划词人工补录接口
- **`POST /api/v1/kb/records/{record_id}/manual-extractions`**
- **Request Body**：
```json
{
  "doc_id": "doc_jiangtai_202511",
  "section_id": "ch05.3",
  "target_type": "field | logic | annotation | topic",
  "verbatim_quote": "风雨操场屋面采用大跨度钢网架结构",
  "char_range": [41205, 41221]
}
```
- **后端校验铁律**：执行 `Quote-Before-Value` 校验（`verbatim_quote` 必须逐字存在于对应原稿段落中，否则返回 `422 Unprocessable Entity`），通过后原子写入目标资产数组与 `manual_extractions` 日志。

### 4.5 供「可研写作台」调用的历史近似终稿判例检索与对标 API（核心消费接口）
- **`POST /api/v1/kb/precedents/search`**
- **Request Body**：
```json
{
  "build_nature": "新建",
  "report_date_from": "2024-01",
  "report_date_to": "2026-12",
  "sector_path": "教育 / 基础教育 / 完全中学",
  "region_scope": "北京-朝阳",
  "target_area_m2": 29000,
  "required_tags": ["建筑工程-食堂", "#用地紧缺"],
  "target_section_title": "项目需求分析与产出方案",
  "proposed_eng_unit_cost": 10800
}
```
- **三级漏斗检索与对标返回契约**：
  1. **硬过滤**：`build_nature = 请求建设性质` AND `report_date BETWEEN report_date_from AND report_date_to`；
  2. **相似度打分（0～100）**：
     $$\text{Score} = 40 \times S_{\text{sector}} + 25 \times S_{\text{region}} + 20 \times \frac{|T_{\text{req}} \cap T_{\text{rec}}|}{|T_{\text{req}}|} + 15 \times \max\left(0, 1 - \frac{|\ln(A_{\text{req}} / A_{\text{rec}})|}{\ln 3}\right)$$
  3. **跨行业单体拼装召回**：若整篇 Top-3 中不含某建筑单体（如 `建筑工程-食堂`），额外按 `category_tags @> '["建筑工程-食堂"]'` 召回局部单体所在小节的 `ref_tree_v2` 节点与脱敏范例；
  4. **净口径造价横向对标护栏**：计算召回终稿集合的 `eng_unit_cost_yuan_m2` 中位数 $M$；当 $|\text{proposed} - M| / M > 25\%$ 时，返回 `cost_warning`（仅作写作台侧边预警，**严禁将历史报告数值写入新项目正文**）。

---

## 5. 后台确定性抽取与防串台工程规范（对接 `v2.7.zip`）

### 5.1 脚本调用流水线（`core/scripts/`）
| 阶段 | 执行脚本 | 输入 → 输出 | 性能与质量硬指标 |
| :--- | :--- | :--- | :--- |
| **Step 1** | `fast_extract_orchestrator.py` | `1~5 份终稿 .docx` → `stage0_instant.json` + `ref_tree.json` + `aligned_slots.json` + `mined_formulas.json` + `llm_dispatch_plan.json` | 跳过 `≥ 50%` 通用套话；非锚点报告仅对差异小节排程；多报告总耗时缩短 `≥ 80%` |
| **Step 2** | `extract_docx_comments.py` | `终稿 .docx` → `comments.json`（含 Word 样式章节归属与 9 类写作属性 `kind`） | 过滤 `TOC` 目录干扰，批注召回率 `100%` |
| **Step 3** | `docx_role_miner.py` | `终稿 .docx` + `comments.json` → `role.json`（含四色属性占比、第3章规模推导链、第5章选型规则、要件过渡表述、净口径造价四件套、投资守恒与建设性质串台检测） | 所有规则与数值强制通过 `Quote-Before-Value` 与分项守恒校验 |
| **Step 4** | `eval_plugin_e2e.py` | 落库前静默执行 `P1–P6` + `E1–E8` 共 14 项完整性校验 | `14/14` 通过后 `integrity_checks_passed = true` |

### 5.2 写作端消费历史判例的「四色物理隔离协议」（防串台红线）
写作端从本库拉取某历史终稿后，必须按 `ref_tree_v2` 节点的 `writing_mode` 执行物理隔离：
1. **`可复用`（灰色区 / 脱敏范例 / 要件过渡表述）**：仅向写作模型注入已剥离专有名词与数值的 `[SLOT]` 模板文本；
2. **`标准`（绿色区 / 选型规则）**：仅提取标准编号与约束逻辑，强制通过 `linked_standard_sets` 查询现行有效条文，不直接照抄老报告中的旧版条文原文；
3. **`输入` & `AI推理`（黄色/蓝色区 / 第3章规模推导链）**：仅向写作模型提供 **`推导公式链 + 表头列结构（table_schemas） + 目标字数预算（char_budget）`**，**物理剥离历史报告中的原项目数值**，必须用新项目提资重算；
4. **`净口径造价基准`**：仅允许写作台审核器用于计算偏离度预警，严禁进入正文生成 Prompt。

---

## 6. 研发与 QA 验收标准清单（Acceptance Criteria）

| 编号 | 验收场景 | 通过判定标准（Pass Criteria） |
| :--- | :--- | :--- |
| **AC-01** | 上传《将台乡完全中学（221页）》单篇终稿 | Stage-0 首屏可交互返回 `< 1.5s`（本地脚本级）或服务端 `< 3s`；识别出 `12 章`、跳过全部 `TOC` 目录页页码干扰；`报告时间 = 2025-11`、`建设性质 = 新建` 自动回填正确。 |
| **AC-02** | 守恒与跨性质串台抓虫 | 自动检出并登记 4 条真实例外：① 总投资 `23209.03` vs `22652.79` 冲突；② 结论章 `16087.30` 旧项目残留；③ 概述分项和 `23469.61` 与总投资差 `260.58 万`；④ `新建` 报告正文残留 `拆除校内房屋XX平方米 / 改扩建后`。 |
| **AC-03** | 反同义词隔离与表格取值 | 表 1-1 `招生人数` 准确提取 `1080`（而非备注列 `不超过45人/班`）；`人防停车位 = 45` 绝不误归入 `机动车停车位`。 |
| **AC-04** | 左栏联动定位与划词补录 | 点击右栏任意指标、公式、选型规则、批注或冲突来源，左栏原件平滑滚动高亮目标句/表行；在左栏划选任意 `≥2` 字文本弹出 4 动作补录气泡，点击后原文持久化蓝色标记且右栏对应表首新增 `人工补录` 条目并自动入库。 |
| **AC-05** | 全量行内 CRUD 与自动入库 | `核心指标`、`公式与标准约束`、`脱敏范例`、`批注要点` 全部支持新增、行内编辑与删除；无任何“发布”或“退回待审”按钮；修改后顶栏同步时间戳刷新。 |
| **AC-06** | 报告时间、建设性质与自定义标签筛选 | 切换 `报告时间`（如 `2024 年`）或 `建设性质`（如 `改扩建`）实时过滤报告列表；在 `标签体系配置` 新增分类（如 `审批口径`）并添加标签后，报告打标弹窗与元数据页即时同步可选。 |
| **AC-07** | 工业级界面文案零违规扫描 | 对前端渲染文本执行正则扫描，`PageIndex / 形值 / 形包 / 瘦插件 / E2E / MCP / .json / .yaml / .py / 眼见为实 / 验货 / 拍板 / 雷区 / 退回待审` 命中数必须全部为 `0`。 |
