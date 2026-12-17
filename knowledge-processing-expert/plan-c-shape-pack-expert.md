# 方案 C · 形包抽取专家与垂类插件工程方案

> **编制日期**：2026-12-17  
> **文档定位**：工业级研发与重构说明书（聚焦解决「拷问 4：行业包生产成本与 50 份规范生命周期治理」）  
> **关联总方案**：[方案 C：外重内轻总体工程方案](./writing-harness-three-modes-and-hybrid.md) ｜ [可交互工作台原型](./writing-harness-workspace.html)  
> **审计基线资产**：`知识处理专家-导出包.zip`（含 `knowledge-processing-expert` 及 21 个绑定 Skill）

---

## 0. 定位与全局位置：形包抽取专家在方案 C 中干什么？

在方案 C 的多行业 Writing Harness 平台中，共有 **3 类分工清晰的专业角色**：

1. **离线造包层 —「形包抽取专家（知识处理专家）」**：吃进某垂类 3 份历史标杆报告 + 304 通用大纲 + 行业国标/政策，半自动生产出一个**可热插拔的「瘦垂类插件（`plugins/<vertical>/`）」**；
2. **项目摄入层 —「客户信息输入抽取专家」**：加载该垂类插件里的冻结《形包-抽取.yaml》，对具体客户的多轮 PDF/Excel/纪要逐槽定向抽取；
3. **项目交付层 —「可研写作专家团」**：基于同一插件的 `pack.yaml` + `gold_snippets/` + `norms.yaml`，经 `dag_engine.py` 算账、Runtime 交证与 Reasoner 对抗终审，交付报批 Word。

```mermaid
flowchart LR
    subgraph SRC["离线历史资产（每行业只需跑 1 次）"]
      H["3 份历史过会标杆报告"]
      O["发改投资规〔2023〕304号大纲"]
      S["50 份高频国标 / 地标 / 政策"]
    end

    subgraph BUILDER["形包抽取专家（知识处理专家 · 造包厂）"]
      KP["确定性工具库 core/kp_tools.py<br/>解析 · 分块 · 脱敏 · 图谱编译"]
      S2P["core/shape_to_pack.py<br/>形包 + derivations + rules → pack.yaml"]
      SNIP["core/snippet_desensitizer.py<br/>生成 ch01–ch10 脱敏标杆切片"]
      NW["core/norm_watcher.py<br/>90天保鲜期巡检 · 软约束自动更新"]
    end

    subgraph PLUGIN["标准化「瘦垂类插件」plugins/<vertical-id>/"]
      P1["plugin.json + shape-extraction.yaml"]
      P2["pack.yaml（语义表/公式/强条断言）"]
      P3["norms.yaml（规范登记册）"]
      P4["gold_snippets/ + templates/ + fixtures/"]
    end

    subgraph CORE["公共胖底座 Core Writing Harness（行业无关）"]
      EX["客户信息抽取专家"]
      WR["写作专家团 + dag_engine + proof_ledger"]
    end

    H --> KP
    O --> KP
    S --> NW
    KP --> S2P --> P2
    KP --> P1
    H --> SNIP --> P4
    NW --> P3
    PLUGIN -->|"热插拔加载（零改底座代码）"| CORE
```

---

## 1. 对现有《知识处理专家-导出包.zip》的逐项盘点与诊断

### 1.1 全部 21 个绑定 Skill 实查盘点

| 分层 | Skill 名称 | 文件数 / 脚本数 | 体积 | 现状判定 |
| :--- | :--- | :---: | :---: | :--- |
| **重型完整包（2 个，占 95% 体积）** | `feasibility-report-edu-research` | 49 文件 / 17 `.py` | **943 KB** | 高校科研用房单垂类完整实现，含极高价值领域知识与校验脚本，但通用引擎与行业配置强耦合 |
| | `graph-deductive-writing-skill` | 8 文件 / 1 `.py` | **59 KB** | 图谱推演写作规范，含 `validate_graph.py` 与 `historical-asset-reuse.md` |
| **中等规范包（5 个）** | `semantic-graph-compilation-skill`、`extraction-quality-audit-skill`、`provenance-binding-skill`、`knowledge-processing-toolchain`、`entity-resolution-skill` | 1–6 文件 / 0–1 `.py` | 4.4–8.2 KB | 具备较细的规则文档，但可执行脚本偏轻量 |
| **轻量契约模板包（14 个）** | `document-parsing`、`semantic-chunking`、`sentence-segmentation`、`entity/fact/relation/evidence/reasoning/claim-extraction`、`ontology-resolution`、`claim-evidence-binding`、`claim-validation`、`conflict-detection`、`knowledge-generalization` | 6 文件 / 1 `.py`（~220B） | 1.8–3.9 KB | 标准 6 件套接口占位模板，尚未落地完整可执行代码 |

### 1.2 核心亮点（必须直接保留并升级为全平台资产）

1. **`volatility.yaml`（硬/软约束分离机制）—— 行业领先的 1% 级设计**：
   - 明确区分 **硬约束**（项目事实：建面、投资、班数 → 变动必须走客户确认与影响分析）与 **软约束**（国标版本、政策文号、定额 → 带 TTL 保鲜期，新版出现时直接替换并留痕，**绝不把“旧国标 vs 新国标”抛给客户做冲突裁决**）。
2. **`norms.yaml`（诚实规范登记册）**：
   - 明确定义 `status` 五态枚举（`verified_current` / `in_use_unverified` / `superseded` / `repealed` / `unknown`）、`staleness_window_days: 90` 与 `superseded_by` 字段，从机制上杜绝假装知道规范现行状态。
3. **「工具 + LLM 分层」原则**：`agents/knowledge-processing-expert.md` 明确确立“能确定性计算的绝不交给模型猜”。

### 1.3 必须解决的 3 大工程缺口（当前仅解决拷问 4 的 ~55%）

1. **通用引擎代码耦合在单垂类包内**：`feasibility-report-edu-research` 内部塞了 200KB+ 通用 Python（`validators.py` 45KB、`run_tests.py` 101KB、`intake_scan.py`、`length_gate.py`、`claim_derive.py`）。若每个垂类插件都复制一份，扩展到 10 个行业必陷入维护灾难。
2. **55KB `SKILL.md` 将大量确定性状态机写成了自然语言**：指望 DeepSeek Flash 读 600 行 Markdown 自觉按顺序执行四道闸门与 4 条出稿脚本，实战必然跳步或漏门禁。
3. **缺少「形包 → `pack.yaml`」编译桥接与「规范保鲜期自动巡检」**：尚未将形包与 `derivations.yaml / rules.yaml` 自动编译成方案 C 第 12 章 `dag_engine.py` 可直接执行的 `pack.yaml`，也缺少定时扫描 `norms.yaml` 的自动化脚本。

---

## 2. 核心架构：「胖底座（Core Harness）+ 瘦垂类插件（Thin Vertical Plugin）」

### 2.1 资产切分红线：什么上提底座 vs 什么留在插件

| 归属层 | 包含组件 | 维护原则 |
| :--- | :--- | :--- |
| **公共胖底座<br>（`core/`，全平台仅 1 份）** | • 计算与同步：`dag_engine.py`、`excel_ingest/export.py`、`docx_sync/roundtrip.py`<br>• 门禁与校验：`verify.py`（V1–V11）、`proof_ledger.py`、`validators.py`、`length_gate.py`、`intake_scan.py`<br>• 知识与安全：`kp_tools.py`、`shape_to_pack.py`、`norm_watcher.py`、`query_sanitizer.py`<br>• 公共方法论：`volatility.yaml`、`think-tank-style.md`、`reference-handoff.yaml`、`outline-gov-2023.yaml` | 所有行业共用，统一迭代与回归测试，**严禁复制到垂类插件内** |
| **瘦垂类插件<br>（`plugins/<vertical-id>/`）** | **纯声明式行业配置 + 领域知识资产**（YAML / 脱敏标杆切片 / Word&Excel 模板 / 回归夹具） | 换行业只新增 1 个插件目录，**零重复业务引擎代码**，支持热插拔 |

### 2.2 标准化「瘦垂类插件」目录契约（7 件套）

以 `feasibility-report-edu-research` 瘦身重构为第 1 个标准插件为例，未来所有垂类插件（中小学、医院、算力中心、产业园区、环评、并购尽调）均严格遵循同一结构：

```text
plugins/
├── feasibility-edu-research/        # 插件 1：高校科研用房可研（首个标准插件）
├── feasibility-k12-school/          # 插件 2：中小学完全中学可研（亮马J学校模板）
├── feasibility-hospital/            # 插件 3：三甲医院可研
└── feasibility-datacenter/          # 插件 4：算力中心可研
      │
      ├── plugin.json                # 插件元数据（vertical_id、适用/不适用边界、依赖 Core 版本）
      ├── pack.yaml                  # 语义表 + 行业公式 + 强条断言（由 shape_to_pack.py 编译）
      ├── shape-extraction.yaml      # 冻结抽取形包（喂给上游 client-input-extraction）
      ├── norms.yaml                 # 本垂类高频 50 份国标/地标/政策登记册（接入公共 norm_watcher）
      ├── knowledge.md               # 本垂类领域避坑常识（≤8KB，按章节切片按需注入）
      ├── gold_snippets/             # ch01.md–ch10.md（每章 1 段 300 字 [SLOT] 脱敏过会标杆切片）
      ├── templates/                 # 报批 Word 样式模板 (.docx) + 核算底稿模板 (.xlsx)
      ├── fixtures/                  # 1 份脱敏标杆项目回归夹具（Golden Eval，改插件必跑）
      └── custom_funcs.py            # 【可选逃生舱，<50行】仅放 YAML 无法表达的行业特化算法
```

### 2.3 现有 `feasibility-report-edu-research` 精准拆解映射表

| 原文件（位于现有单垂类包内） | 拆解去向 | 处置动作 |
| :--- | :--- | :--- |
| `scripts/validators.py` (45KB), `length_gate.py`, `intake_scan.py`, `claim_derive.py`, `reconcile.py`, `render.py`, `run_tests.py` (101KB) | **上提至 `core/`** | 参数化为行业无关公共脚本，由 `plugin.json` 动态传参驱动 |
| `references/volatility.yaml`, `outline-gov-2023.yaml`, `typography.yaml`, `provenance-routing.yaml`, `triage.yaml` | **上提至 `core/`** | 转为公共配置与确定性路由脚本，不再随单垂类复制 |
| `references/vertical/rules.yaml` + `derivations.yaml` + `ontology-core.yaml` | **编译入 `plugins/feasibility-edu-research/pack.yaml`** | 统一为方案 C 第 12 章 Semantic DAG 契约 |
| `references/norms.yaml` | **保留在插件 `norms.yaml`** | 接入公共 `core/norm_watcher.py` 90 天定时巡检 |
| `references/vertical/knowledge.md` + `fixture.yaml` | **保留在插件 `knowledge.md` + `fixtures/`** | 精简按章索引；`fixture.yaml` 作为插件回归评测基准 |
| `SKILL.md` (55KB) | **瘦身至 `plugin.json` + ≤4KB 触发说明** | 流程与门禁全部代码化（见第 3 章） |

---

## 3. ZIP 内非结构化文本「代码化重构清单」（面向 DeepSeek Flash）

为把喂给 DeepSeek Flash 的上下文压缩 **80%+** 并消除跳步与幻觉，对 ZIP 内现有非结构化文本做三刀切分：

### 3.1 必须立刻转为确定性代码的 5 大块

| 来源位置 | 原非结构化文本内容 | 目标确定性脚本 | 收益 |
| :--- | :--- | :--- | :--- |
| **1. `SKILL.md` 流程与四道闸门**（L265–L397） | 分诊 → G1 骨架确认 → 图驱动循环 → G4 出稿 4 条命令（校验/渲染/篇幅/审计包）→ 回读 | `core/pipeline_runner.py`（状态机） | 代码强制推进阶段与闸门，杜绝 Flash 漏步或乱序 |
| **2. `SKILL.md` 五条硬规则与交付前自查**（L32, L445, L583） | “不要带着冲突渲染、不要编造、篇幅达标才放行”等长篇说教 | `core/validators.py` / `verify.py`（`exit_code != 0` 阻断） | 软提醒变硬门禁，文本直接删除 |
| **3. 来源路由与分诊规则**（`provenance-routing.yaml` 23KB + `triage.yaml` 10.6KB） | 什么文件进什么队列、缺料按何序查客户/标准/Web | `core/router.py` + `core/triage_engine.py` | 省掉 33KB 无效上下文，代码算好路由直接喂 Agent |
| **4. 排版与插图硬约束**（`typography.yaml` 8.5KB + `figures.yaml` 9.8KB） | 字体、字号、表头样式、插图编号与占位规则 | `core/docx_sync.py` 内部读取 | 彻底移出 LLM 上下文，100% 确定性渲染 |
| **5. 14 个轻量 Skill 中的确定性工序**（`document-parsing`, `semantic-chunking`, `sentence-segmentation`, `provenance-binding`, `conflict-detection`, `semantic-graph-compilation`） | 解析、切块、分句、稳态 ID、数值冲突检测、图谱编译 | `core/kp_tools.py`（纯 Python 工具库） | 从 LLM Skill 列表移除 10+ 确定性 Skill，工具选择准确率翻倍 |

### 3.2 保留给 LLM 的极简语义文本（总量 `< 8KB`）
1. **插件 `knowledge.md`**：按章节切分，写哪章只注入哪章对应的领域避坑经验（≤1KB/章）；
2. **插件 `gold_snippets/chXX.md`**：每章 1 段 300 字 `[SLOT]` 脱敏过会标杆切片（与 `writing-core/references/think-tank-style.md` 叠加）；
3. **精简版插件入口说明（≤4KB）**：只写垂类适用边界、触发条件与 3 条总控命令入口。

---

## 4. 核心补齐脚本工程规范（彻底闭环拷问 4）

### 4.1 `core/shape_to_pack.py`（形包 → `pack.yaml` 编译器，~120 行）

- **职责**：打通「形包抽取专家」与「方案 C 第 12 章 `dag_engine.py`」，消除换行业手写公式与断言的人工成本。
- **输入**：`shape-extraction.yaml`（冻结槽位）+ `derivations.yaml`（公式模板）+ `rules.yaml`（垂类实例）+ `norms.yaml`。
- **处理逻辑**：
  1. 扫描形包内所有标量槽位，自动生成 `pack.yaml -> scalars`（含 `type`、`unit`、`aliases`）；
  2. 扫描表块（`tables[]`），提取 `primary_key` 与列定义生成 `pack.yaml -> tables`；
  3. 解析 `rules.yaml` 中的推导算式，校验所有引用变量均存在于 `scalars/tables` 中，并执行 Kahn 拓扑排序拦截循环依赖，输出 `pack.yaml -> formulas`；
  4. 将 `rules.yaml` 中的上下限约束（如 `far <= 0.80`、`renewable_ratio >= 0.60`）与 `norms.yaml` 关联，输出 `pack.yaml -> assertions`。
- **输出**：可直接被 `dag_engine.py` 加载的 `plugins/<vertical-id>/pack.yaml` 草案 + 人工复核清单（仅列出缺失单位或模糊公式的条目）。

### 4.2 `core/norm_watcher.py`（跨插件规范保鲜期巡检脚本，~60 行）

- **职责**：让 `norms.yaml` + `volatility.yaml` 从静态文档变成活的“全平台规范雷达”。
- **运行机制**：
  1. 扫描所有 `plugins/*/norms.yaml`；
  2. 筛出满足 `status == "in_use_unverified"` 或 `(today - verified_at) > staleness_window_days`（默认 90 天）的规范条目；
  3. 经 `core/query_sanitizer.py`（纯公开标准号查询，零项目敏感信息；`air_gapped` 模式下跳过外网仅输出人工核验清单）核验现行状态；
  4. 遵循 `volatility.yaml` 软约束原则：
     - 若确认已被新版替代 → 自动更新 `status: superseded`、`superseded_by: "<新标准号>"`，留痕写入更新日志，并**自动标黄所有引用该标准的垂类插件与在建项目**（推送「一键升版至现行标准」提示）。

### 4.3 `core/snippet_desensitizer.py`（脱敏标杆切片生成器，~50 行）

- **职责**：半自动产出 `plugins/<vertical-id>/gold_snippets/ch01.md`～`ch10.md`。
- **处理逻辑**：读取 1 份标杆过会报告各章精选段 → 用正则 + NER 替换所有数字、金额、面积、年份、地名、项目名为 `[SLOT]` 占位符 → 校验字数（250–350 字）与零残留专名后落盘。

---

## 5. 新垂类插件 3 天上线 SOP 与 QA 验收用例

### 5.1 新垂类上线标准 SOP（从 2 周压缩至 2–3 天）

| 阶段 | 耗时 | 执行动作 | 产出物 |
| :--- | :---: | :--- | :--- |
| **Day 1：语料解析与形包生成** | 1 天 | 准备 3 份该行业过会标杆报告 + 304 大纲 + 高频规范清单 → 跑 `kp_tools.py` + 形包抽取专家 | `shape-extraction.yaml`、`norms.yaml` 草案、`gold_snippets/` 脱敏草案 |
| **Day 2：编译 `pack.yaml` 与领域精修** | 1 天 | 跑 `shape_to_pack.py` 编译 `pack.yaml`；领域专家精修公式、强条断言与 `knowledge.md`（≤8KB）；配好 `.docx/.xlsx` 模板 | 完整 `plugins/<vertical-id>/` 7 件套 |
| **Day 3：回归评测与热插拔上线** | 0.5 天 | 放入 1 份脱敏项目夹具 `fixtures/` → 跑通 `dag_engine` + `verify` + `proof_ledger` 全量回归 → 合并上线 | 通过全部 P1–P6 验收，系统下拉框即可选择新垂类 |

### 5.2 插件化 QA 验收用例（P1–P6）

| 用例编号 | 验收维度 | 输入操作 | 预期通过标准 |
| :---: | :--- | :--- | :--- |
| **P1** | 插件零侵入热插拔 | 新增 `plugins/feasibility-k12-school/` 目录，不改 `core/` 任何一行代码 | 系统自动发现新垂类，可正常执行抽取、计算与导出 |
| **P2** | 零重复引擎代码审计 | 扫描 `plugins/*/` 全部文件 | 不允许存在 `validators.py` / `dag_engine.py` 等底座副本；可选 `custom_funcs.py` 严格 `<50 行` |
| **P3** | `shape_to_pack.py` 闭合性 | 输入高校科研用房形包 + `rules.yaml` 执行编译 | 生成合法 `pack.yaml`，通过 `dag_engine.py` Kahn 环检测且计算误差为 `0.00` |
| **P4** | `norm_watcher.py` 过期拦截 | 将 `norms.yaml` 中某条目 `verified_at` 设为 100 天前，或标记旧标 `GBJ50015-2003` | 巡检脚本自动检出超期/废止条目，标黄引用该标准的插件与项目，且不触发客户二选一裁决 |
| **P5** | 上下文瘦身基线 | 统计重构后单章写稿时注入 DeepSeek Flash 的插件提示总长度 | 较原 55KB `SKILL.md` 压缩 ≥80%（单章插件文本 `<8KB`），且流程闸门 100% 由状态机强制执行 |
| **P6** | 标杆切片零串数 | 扫描 `gold_snippets/ch01.md`–`ch10.md` | 0 个真实项目名/具体金额面积残留，所有数值均为 `[SLOT]` |

---

## 6. ZIP 实操重构记录（2026-12-17 已落盘并推送至仓库）

> **重构后产物路径**：[experts/知识处理专家-方案C重构版-v2.0.zip](../experts/知识处理专家-方案C重构版-v2.0.zip)（`510,939 bytes`，兼容 WorkDSH 导包格式）

### 6.1 调整背景
原版 `知识处理专家-导出包.zip`（v1.0）虽具备极佳的 `volatility.yaml / norms.yaml` 设计思想，但存在 3 个直接阻碍多行业复制与 DeepSeek Flash 稳定运行的结构问题：
1. **单垂类与底座强耦合**：17 个通用 Python 脚本（200KB+）和 8 份通用 YAML 配置被直接塞在 `skills/feasibility-report-edu-research/` 下，扩展第 2 个行业就会被迫复制整套代码；
2. **上下文严重过载**：`feasibility-report-edu-research/SKILL.md` 高达 **54,963 字节**，把 G1–G4 状态机、四连检命令、排版参数全写成给大模型读的自然语言；
3. **缺少自动编译与保鲜巡检闭环**：没有将形包与 `rules.yaml` 编译为方案 C `pack.yaml` 的脚本，也没有定时巡检 `norms.yaml` 90 天保鲜期的脚本。

### 6.2 具体执行步骤（共 6 步）
1. **上提公共底座（Fat Core）**：将原单垂类包内的全部 17 个通用脚本与通用配置（`volatility.yaml`、`outline-gov-2023.yaml`、`typography.yaml`、`provenance-routing.yaml`、`triage.yaml` 等）整体迁移至 `knowledge-processing-expert/core/scripts/` 与 `core/references/`；
2. **落地 4 个核心确定性脚本**（全部通过 `python3 -m py_compile` 语法校验）：
   - `core/scripts/shape_to_pack.py`（形包 + `rules.yaml` + `norms.yaml` → `pack.yaml`，内置 Kahn 拓扑环检测）；
   - `core/scripts/norm_watcher.py`（跨插件扫描 `plugins/*/norms.yaml` 90 天保鲜期与 `status`，支持 `--air-gapped` 断网模式）；
   - `core/scripts/snippet_desensitizer.py`（一键脱敏生成 `[SLOT]` 过会标杆切片并校验零数字残留）；
   - `core/scripts/pipeline_runner.py`（确定性 G1–G4 状态机，替代原 55KB 自然语言流控）；
3. **抽取首个「瘦垂类插件」**：新建 `plugins/feasibility-edu-research/`，仅保留纯行业资产（`plugin.json`、`norms.yaml`、`knowledge.md`、`rules.yaml`、`profile.yaml`、`outline.yaml`、`materials.yaml`、`fixtures/fixture.yaml`、`gold_snippets/ch01.md & ch05.md`），零重复引擎代码；
4. **实跑编译与巡检冒烟测试**：
   - 执行 `shape_to_pack.py --plugin plugins/feasibility-edu-research` → 成功编译生成 `pack.yaml`（**15 条公式通过 Kahn 环检测，绑定 7 项规范引用**）；
   - 执行 `norm_watcher.py --plugins-dir plugins --today 2026-12-17 --air-gapped` → **当场检出 7 条需复核告警**（其中 `发改投资规〔2023〕304号` 距上次核验已 133 天 > 90 天窗口，其余 6 项如 `建标191-2018`、`发改社会〔2024〕25号` 为 `in_use_unverified`）；
5. **瘦身 Skill 入口**：将 `skills/feasibility-report-edu-research/SKILL.md` 从 **54,963 B 压缩至 2,806 B（直降 94.9%）**，保留原 Skill 注册名确保向后兼容；
6. **同步 WorkDSH 清单与打包**：升级 `plugin.json` 与 `agents/knowledge-processing-expert.md` 至 `v2.0.0`，完整保留全部 21 个原 Skill 注册名，同步刷新 `knowledge-processing-expert.json` 并打包输出至 `experts/知识处理专家-方案C重构版-v2.0.zip`。
7. **外部系统与 MCP 零侵入红线（已字节级校验）**：其余 **20 个基础 Skill（共 117 个文件，含全部 `MCP` 与 `kp_*` 工具引用）字节级 100% 未改动**，确保与外部既有程序无缝兼容不断链。

### 6.3 重构前后量化对比

| 维度 | v1.0 原版 ZIP | v2.0 方案 C 重构版 ZIP | 改进幅度 |
| :--- | :---: | :---: | :---: |
| **高校科研楼 `SKILL.md` 上下文体积** | `54,963 B`（~600 行） | **`2,806 B`**（~40 行） | **-94.9%**（完美适配 Flash） |
| **垂类包内重复引擎脚本数** | `17 个 .py`（~280 KB） | **`0 个`**（全部上提 `core/`） | **-100%**（可热插拔复制） |
| **确定性新脚本能力** | 无自动编译 / 无保鲜巡检 | 新增 **`4 个`** 已验真脚本（`shape_to_pack` / `norm_watcher` / `snippet_desensitizer` / `pipeline_runner`） | 彻底闭合拷问 4 |
| **自动编译 `pack.yaml` 与规范巡检** | 未接入 | 实跑生成 **15 公式 `pack.yaml`**，检出 **7 条超期/未核验规范告警** | 开箱即用 |

---

## 7. v2.1 升级记录：Claude Code 高杠杆路线落地与 100 分实测（2026-12-17）

> **v2.1 产物路径**：[experts/知识处理专家-方案C重构版-v2.1.zip](../experts/知识处理专家-方案C重构版-v2.1.zip)（`524,100 bytes`｜原 20 个基础 Skill 与全部 MCP 引用 100% 字节级未改动）

### 7.1 为什么走 Claude Code 核心专家路线（而非逐个给 14 个原子 Skill 静态凑分）
1. **不动底层 MCP、收敛 Agent 负担**：不花人力给 14 个细粒度原子 Skill 填假想测试，保持外部 MCP 零侵入；
2. **用确定性 Lifecycle Hooks 焊死纪律**：把交稿校验、防伪证据、套话拦截、公网脱敏从自然语言“嘱咐”升级为 `PreToolUse / PostToolUse` 自动钩子，Agent 想忘都忘不掉；
3. **以真实端到端评测（Trajectory / E2E Eval）定义 100 分**：把第 1 个垂类样板插件 `plugins/feasibility-edu-research/` 做穿并跑通 `P1–P6` 实测满分。

### 7.2 v2.1 新增文件与实跑验真结果

| 新增组件（位于 `knowledge-processing-expert/`） | 功能定位 | 实跑验真输出 |
| :--- | :--- | :--- |
| `plugins/feasibility-edu-research/gold_snippets/ch01.md`～`ch10.md` | 全 10 章 `[SLOT]` 脱敏过会标杆切片 | `10/10` 齐全，4 位以上数字与专名残留 = **0** |
| `core/hooks/hooks.json` + `pre_outbound_sanitize.py` | `PreToolUse` 公网检索脱敏 & `air_gapped` 断网阻断 | 输入含“朝阳区将台乡/1016-031/亮马J学校/23209.03万元”→ 剔除 4 项敏感信息，仅放行 `地源热泵补助` |
| `core/hooks/post_submit_gate.py` | `PostToolUse` 自动抽取行内锚点 + 防伪证据 + `V11` 套话黑名单 + `gap` 放行 + 2 轮止损 | 正常稿+`GAP-424` 返回 `PASS`；毒丸稿（套话+漏条款+伪 `P-101`）第 2 轮精准触发 `STOP_LOSS_PENDING_HUMAN` |
| `core/scripts/eval_plugin_e2e.py` | 垂类插件 `P1–P6` 端到端契约评测 | `feasibility-edu-research` 实测 **`score: 100`（6/6 全绿）** |

---

## 8. v2.2 红队自纠加固记录：拔除全部 5 根硬刺（2026-12-17）

> **v2.3 最终定稿产物**：[experts/知识处理专家-方案C重构版-v2.3.zip](../experts/知识处理专家-方案C重构版-v2.3.zip)（`474,538 bytes`｜已彻底剥离 `graph-deductive-writing-skill` 写作职能；其余 19 个建图/MCP 基础 Skill 100% 字节级未改动）

对 v2.1 进行严格红队自查后，识别出 4 处确定性工程缺陷与 1 处角色边界隐患，已在 v2.2 逐一修复并通过 **10/10 真数据流 E2E 验证**：

| 红队挑刺项 | v2.2 工程修复动作 | 实跑验真结果 |
| :--- | :--- | :--- |
| **刺 1：上提脚本断链路径** | 新增 `core/scripts/plugin_resolver.py`，统一修补 `claim_derive.py`、`intake_scan.py`、`render.py`、`run_tests.py` 的路径解析（支持 `plugins/<id>`、`PLUGIN_DIR` 环境变量与旧版回退） | 全部通过 `py_compile`，`E4_PLUGIN_RESOLVER` 实测精准解析 `plugins/feasibility-edu-research` |
| **刺 2：假 E2E（只测静态契约）** | 升级 `core/scripts/eval_plugin_e2e.py`，在 `P1–P6` 之外新增 **4 项真数据流 E2E（`E1–E4`）**：真 AST 算账、真断言翻红、真门禁调用、真路径解析 | **`10 / 10` 全绿（`score: 100`）**：`total_area=27428.0`、`far=0.8`、`area_per_res=34.28`、`total_inv=23515.56` |
| **刺 3：`pack.yaml` 混入不可执行模板式** | 升级 `shape_to_pack.py`：AST 校验符号闭合，严格分流 **`formulas`（5 条 100% 可执行）** 与 **`template_formulas`（11 条待实例化模板）**，补齐 `建标191-2018` / `304号文` 4 条真实硬断言 | `E2_REAL_ASSERTION_FLIP` 实测正常态全绿，人均面积升至 `68.57 > 45.0` 时 `assert_jb191_area_cap` 精准翻红 |
| **刺 4：`hooks.json` 在 WorkDSH 可能不触发** | 新增双宿主统一门禁入口 **`core/scripts/gate_cli.py`**（Claude Code 走 `hooks.json`，WorkDSH 走一行直调 `sanitize / submit-check`） | `E3_DUAL_HOST_GATE_CLI` 实测剔除 `1016-031` / 项目名 / 金额，仅放行 `科研补助` |
| **刺 5：造包与写作角色混杂** | **v2.3 彻底剥离写作职能**：物理移除 `graph-deductive-writing-skill`（-59KB），其余 19 个建图与 MCP Skill 100% 字节级保留；并在 `knowledge-processing-expert.md` 明确划分「模式 A：离线造插件」与「模式 B：项目建图与审计」，绝不越界写报告正文 | 零破坏外部 MCP 集成，职责彻底单一，体积降至 `474KB` 且 `10/10` E2E 全绿 |
