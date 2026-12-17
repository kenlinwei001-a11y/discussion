# 「行业规则工坊（形包系统）」产品需求与研发规格说明书（PRD）

> **文档版本**：`v5.0（已彻底剥离单篇判例检索系统 · 纯类别级形包工坊研发开工版）`  
> **编制日期**：`2026-12-17`  
> **双系统解耦边界声明**：
> - **本系统（`foundry_db` · 行业规则工坊）**：专职 **「1 个行业类别 = 1 套共性规则模板（形包）」**——从 `2～3` 份样本终稿横向求交集，提炼通用核心指标、同义/排除词、规模推导链、汇总/比值算式、工程选型规则、关联标准库与 `[SLOT]` 脱敏范例。**不包含任何单篇章节目录树管理、单篇报告时间检索或单篇净造价对标**。
> - **独立兄弟系统（`vault_db` · 历史判例库）**：已完全拆分至独立目录 [../pageindex/PRD-pageindex-precedent-vault.md](../pageindex/PRD-pageindex-precedent-vault.md)，专职 **「1 份过会终稿 = 1 条单篇层次树判例档案」** 的批量入库、报告时间筛选、跨行业借单体检索与净单方造价横向对标。
> - **配套交付物**：
>   - 纯形包前端原型：[knowledge-studio-workspace.html](./knowledge-studio-workspace.html)
>   - 纯形包专家包（已 100% 移除目录树与判例检索代码，`13/13` 回归满分）：[知识处理专家-方案C重构版-v2.8.zip](./知识处理专家-方案C重构版-v2.8.zip)

---

## 1. 产品定位与四条硬设计铁律

1. **一类一包、求交集定规矩**：每个行业及建设性质大类（如 `完全中学-新建`、`高校科研用房-新建`）维护 **1 套** 共性规则包，供「可研写作台」立项时静态挂载，负责客户提资抽取、DAG 自动算账与强条红线校验。
2. **上游样本直接复用判例库**：用户可在 [历史判例库](../pageindex/precedent-vault-workspace.html) 勾选 `2～3` 篇标杆终稿一键推送至本工坊求交集（也支持本地临时导入样本），无需重复上传管理全院历史报告。
3. **无「发布」与「退回待审」，全自动实时落库**：单人总工操作台，所有行内新增/编辑/删除、划词补录、冲突确认与模板属性修改经 `400ms` 防抖后直接 `PATCH` 写入 `foundry_db`，顶栏实时刷新 `已自动入库 · HH:MM:SS`。
4. **工业级界面文案铁律**：标题限定 2～6 字中性业务名词；可见界面严禁出现技术黑话/路径（`.json`、`.yaml`、`.py`、`形值`、`形包`、`瘦插件`、`E2E`、`MCP`）及口语化说明文字。

---

## 2. 黄金双栏与纯规则 3-Tab 组件交互规格

### 2.1 顶栏与黄金双栏栅格
- **顶栏（`56px`）**：
  - 左区：三空间切换菜单（`可研写作台` ↔ `历史判例库` ↔ `知识工坊 [当前]`）+ 当前规则模板切换下拉（`<模板名称> ▾`，含 `+ 新建行业规则模板`）；
  - 中区：纯规则 3-Tab 导航 —— **`① 样本与指标`** ｜ **`② 公式、范例与批注`** ｜ **`③ 冲突与模板属性`**；
  - 右区：待处理状态灵动岛（`N 项待确认` / `已同步知识库`）+ `已自动入库` 时间戳胶囊。
- **双栏主体（`grid-template-columns: minmax(340px, 38%) 1fr`）**：
  - **左栏（常驻「样本原件对照 · 划词补录」）**：点击右栏任意指标、公式、选型规则、批注或冲突来源时自动滚动脉冲高亮对应原句/表行；在原件内划选 `≥2` 字弹出 **3 动作纯形包补录气泡**（`+ 补录为指标` ｜ `+ 补录为公式/约束` ｜ `+ 补录为批注要点`），选中文本持久化蓝色 `<mark>` 标记并自动落库。
  - **右栏（3-Tab 规则精修画布）**。

### 2.2 右栏 3-Tab 全组件规格（全部列表均支持新增 + 行内编辑 + 删除）

| 工作面 | 包含卡片与字段定义 | 核心交互规格 |
| :--- | :--- | :--- |
| **Tab ①：`样本与指标`** | 1. **`提炼样本源`**（可收起折叠）：展示参与本次求交集的 `1～3` 份样本终稿卡片，提供 `从判例库选取`、`标签配置`、`本地导入`（支持增量融合模式）；<br>2. **`核心指标与同义词`**：`指标名称(单位)` · `样本取值 / 多篇共有度` · `同义词` · `排除词` · `启用(Toggle)` · `操作(编辑/删除)` | 打开工坊首屏直达核心指标表（已彻底移除单篇目录树浏览与单篇时间检索栏）；点击任意指标行，左栏同步定位《主要技术经济指标表》并展示快捷同义词增删卡。 |
| **Tab ②：`公式、范例与批注`** | 3 个子页签：<br>• **`公式与标准约束`**：收纳 `规模推导链`（第3章需求→规模）、`汇总公式`、`比值公式`、`选型规则`（第5章抗震/耐火/防水/绿建）与 `引用标准`；支持 `关联标准库（N）` 范围选择（默认开启 `仅限现行有效版本`）、`匹配标准条款` 与 `超标试算`；<br>• **`脱敏范例`**：双栏原稿/脱敏对照（含通用片段与 **`要件过渡表述`**），右栏 `contenteditable="true"` 失焦自动保存，支持一键清理残留、划词转占位符与点击还原法定常数；<br>• **`批注要点`**：提炼样本 Word 批注及 9 类写作属性路由标签（`可复用 / 待外部输入 / AI可调研 / 需计算 / AI推理` 等）。 | 三个子页签均完整支持顶部 `新增`、行内原地 `编辑` 与 `删除`，每次变更自动刷新入库时间戳。 |
| **Tab ③：`冲突与模板属性`** | 1. **`口径冲突`**：拦截样本内/跨样本的数字冲突、旧项目残留、分项不守恒与建设性质串台；提供个人四态按钮（`采纳 A` / `采纳 B` / `自定义修正` / `标记为个案并忽略`）；<br>2. **`规则模板元数据`**（纯类别级字段）：`模板名称`、`模板编号(只读)`、`适用建设性质(新建/改扩建/装修改造/拆除重建)`、`行业分类`、`适用区域`、`提炼样本终稿`、`分类标签`、`关联标准库`、`适用范围与描述`、`13 项规则完整性校验明细`；<br>3. **`样板校验`**：一键运行指标命中率、总投资闭合与标准约束校验。 | 已物理移除单篇判例专属的 `报告时间` 与 `净口径造价基准`（归入 `历史判例库`）。 |

---

## 3. 独立形包数据库设计（`foundry_db` · PostgreSQL 15+ DDL）

```sql
-- 1. 全局共享标签分类与字典表（与 vault_db 同步或通过共享字典服务读取）
CREATE TABLE foundry_tag_taxonomy (
    category_id     VARCHAR(40) PRIMARY KEY,
    category_name   VARCHAR(64) NOT NULL UNIQUE,
    sort_order      INT NOT NULL DEFAULT 100,
    tags            JSONB NOT NULL DEFAULT '[]'::jsonb,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. 类别级行业规则包（形包）主表（1 个行业+建设性质类别 = 1 套规则包）
CREATE TABLE foundry_shape_packs (
    pack_id                 VARCHAR(36) PRIMARY KEY, -- 如 SP-EDU-K12-NEW-001
    pack_name               VARCHAR(160) NOT NULL,
    build_nature            VARCHAR(24) NOT NULL CHECK (build_nature IN ('新建', '改扩建', '装修改造', '拆除重建')),
    sector_path             VARCHAR(160) NOT NULL,   -- 如 教育 / 基础教育 / 完全中学
    region_scope            VARCHAR(64) NOT NULL,    -- 如 北京 / 全国通用
    category_tags           JSONB NOT NULL DEFAULT '[]'::jsonb,
    linked_standard_sets    JSONB NOT NULL DEFAULT '[]'::jsonb,
    active_standards_only   BOOLEAN NOT NULL DEFAULT TRUE,
    sample_case_refs        JSONB NOT NULL DEFAULT '[]'::jsonb, -- 引用自历史判例库的样本 case_id 列表
    description             TEXT NOT NULL DEFAULT '',
    unresolved_conflicts    INT NOT NULL DEFAULT 0,
    desensitize_leaks       INT NOT NULL DEFAULT 0,
    integrity_checks_passed BOOLEAN NOT NULL DEFAULT TRUE,
    sync_version            BIGINT NOT NULL DEFAULT 1,
    owner_id                VARCHAR(64) NOT NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_foundry_packs_match ON foundry_shape_packs (build_nature, sector_path, region_scope);
CREATE INDEX idx_foundry_packs_tags_gin ON foundry_shape_packs USING GIN (category_tags);

-- 3. 形包核心规则资产表（零单篇目录树 ref_tree、零个案数字）
CREATE TABLE foundry_pack_assets (
    pack_id                 VARCHAR(36) PRIMARY KEY REFERENCES foundry_shape_packs(pack_id) ON DELETE CASCADE,
    core_slots              JSONB NOT NULL DEFAULT '[]'::jsonb, -- 必填指标、单位、同义词 aliases、排除词 anti_aliases
    formulas_and_rules      JSONB NOT NULL DEFAULT '[]'::jsonb, -- 第3章规模推导链 + 汇总/比值算式 + 第5章工程选型规则 + 标准条款绑定
    desensitized_snippets   JSONB NOT NULL DEFAULT '{}'::jsonb, -- 通用 [SLOT] 脱敏范例 + 前置要件过渡合规表述
    annotation_routes       JSONB NOT NULL DEFAULT '[]'::jsonb, -- 批注提炼的写作属性路由规则
    conflicts               JSONB NOT NULL DEFAULT '[]'::jsonb, -- 样本口径冲突及四态确认结果
    manual_extractions      JSONB NOT NULL DEFAULT '[]'::jsonb, -- 划词人工补录溯源记录
    sample_preview_chunks   JSONB NOT NULL DEFAULT '{}'::jsonb, -- 仅供本工坊左栏对照样本原句使用
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## 4. 独立 REST + SSE 接口契约（`foundry` 服务）

1. **`POST /api/v1/foundry/packs/from-vault`**：接收从「历史判例库」勾选推送的 `case_ids: [id1, id2, id3]`（或 `POST /api/v1/foundry/packs/{pack_id}/samples` 本地上传样本），启动 `fast_extract_orchestrator.py`（跳过 `≥50%` 套话 + 多样本锚点 Diff 增量），`<1.2s` 返回 Stage-0 核心指标、算式与冲突草案；
2. **`GET /api/v1/foundry/jobs/{job_id}/events`（SSE）**：异步流式回填限定标准库内的逆向条款匹配结果与漏脱敏扫描结果；
3. **`PATCH /api/v1/foundry/packs/{pack_id}`**：带 `If-Match: <sync_version>` 乐观锁的自动保存接口，同步重编底层 `shape-extraction.yaml` 与 `pack.yaml`；
4. **`POST /api/v1/foundry/packs/{pack_id}/manual-extractions`**：左栏划词补录接口（强制执行 `Quote-Before-Value` 原文逐字存在性校验，只接受 `field | logic | annotation` 三类目标）；
5. **`GET /api/v1/foundry/packs/match`**：供「可研写作台」在新建项目立项时按 `build_nature + sector_path + region_scope` 静态匹配并加载 **1 套** 对应形包。

---

## 5. 专家底座脚本清单（`v2.8.zip` · 已彻底剥离目录树逻辑）

| 脚本 | 职责 | 回归门禁 |
| :--- | :--- | :--- |
| `fast_extract_orchestrator.py` | 五刀提速编排（XML 确定性预抽取 + 套话跳过 + 段落决策窗口切片 + 多样本锚点 Diff 增量） | 单样本省去 `53.6%` 重型推理输入，多样本缩短 `80%+` 耗时 |
| `cross_doc_aligner.py` | 多份样本指标横向求交集、最长同义词匹配、`ANTI_ALIASES` 伪同义互斥、形值物理分离 | 零 `ref_tree` 耦合，`E5` 通过 |
| `table_formula_miner.py` | 直读 `.docx` 或对齐 JSON，反推加和、比值与百分比（`pct_ratio`）确定性 AST 公式 | `E6` 挖出总建面/容积率/建筑密度/绿地率/总投资 |
| `extract_docx_comments.py` | 按 Word 样式归属章节（跳过 TOC），提取批注并做 9 类写作属性分类 | `E7` 通过 |
| `docx_role_miner.py` | 提取四色写作属性、第3章规模推导链、第5章工程选型规则、要件过渡表述、投资守恒与建设性质串台检测 | `Quote-Before-Value` 硬校验 |
| `eval_plugin_e2e.py` | 纯形包 `P1–P6` + `E1–E7` 共 **13 项** 端到端完整性门禁 | **`13/13`（`score: 100`）** |
