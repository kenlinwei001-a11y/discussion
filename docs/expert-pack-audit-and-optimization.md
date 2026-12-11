# 《政府投资类可研报告写作专家团》架构评估与瘦身改造方案

> **评估对象**：`政府投资类可研报告写作专家团.expert.zip`（格式：`workdsh-expert` v1，共 8 个文件）
> **评估基准**：强编排模式（方案 A）、极简原生模式（方案 B）及面向 **DeepSeek Flash + 单垂类 MVP → 多行业平台** 的外重内轻融合模式（方案 C）
> **核心结论**：**高度符合“强编排”模式标准（匹配度 ~90%），已具备教科书级的角色隔离、契约门禁与独立审核机制；但直接跑在 DeepSeek Flash 上存在“流程过重、软约束偏多、一处角色边界串台 Bug”等现实风险，建议保留核心底座，按方案 C 做定向瘦身与硬门禁下沉。**

---

## 1. 专家包结构全景拆解

### 1.1 文件清单（8 个文件）

| 文件 | 大小 | 作用 |
| :--- | :--- | :--- |
| `manifest.json` | 1.1 KB | 包格式声明（`workdsh-expert` v1）与 7 个文件的 SHA-256 完整性校验清单 |
| `expert.json` | 22.1 KB | 专家团完整结构化快照 |
| `README.md` | 1.0 KB | WorkDSH 导入、修改、发布说明 |
| `team.md` | 2.4 KB | 团队编排头：声明 4 位成员与 2 条显式 DAG 工作流（`wf-chapter`、`wf-audit-only`） |
| `agents/lead.md` | 7.7 KB | 主理人 Router（依赖 `graph-deductive-writing-skill`、`argument-brief`、`report-closeout` 等 5 个 Skill） |
| `agents/chapter-writer.md` | 4.7 KB | 通用章节写手（依赖 `writing-core` + `ch01`–`ch10` + `argument-revision` 共 12 个 Skill） |
| `agents/qa-selfcheck.md` | 1.9 KB | 团内质检员（依赖 `report-readiness-check`） |
| `agents/audit-reviewer.md` | 3.4 KB | 独立审核员（独立判定 R1–R7 + P1–P6，写 `evaluations`） |

### 1.2 核心工作流（`wf-chapter` 10 阶段 DAG）

```text
pipeline_gate (chapter-writer)
  → write (chapter-writer)
  → argument_revision (chapter-writer)
  → selfcheck (qa-selfcheck)
  → precheck (qa-selfcheck)
  → readiness_evidence (qa-selfcheck)
  → pipeline_audit_context (audit-reviewer)
  → audit (audit-reviewer)
  → repair (chapter-writer)
  → recheck (audit-reviewer)
```

### 1.3 ZIP 交付包专项评估（完整性、依赖耦合与 6 维度打分）

对 ZIP 压缩包本体进行逐文件解包、SHA-256 验签与引用扫描后，评估结果如下：

#### ① 打包完整性：通过（7 / 7）
- `manifest.json` 中声明的 7 个文件（`expert.json`、`team.md`、`README.md` 与 4 个 `agents/*.md`）经实测 **字节数与 SHA-256 哈希 100% 匹配**，打包结构干净规范。
- 需注意：`expert.json`（22 KB）是 `agents/*.md` 的结构化快照，因此 `agents/lead.md` 中的边界串台 Bug 也被同步固化在 `expert.json` 中，修复后须通过 WorkDSH 界面重新保存导出（不可手工篡改原 ZIP）。

#### ② 自包含性与外部依赖耦合（纯声明壳，强外部依赖）
整个 ZIP 总大小仅 ~44 KB，属于**纯声明式编排壳（Manifest-only Package）**，实际运行强依赖 **4 类外部环境**（均未内置在 ZIP 中）：
- **18 个外部 Skills**：`writing-core`、`ch01-overview`~`ch10-conclusion`、`argument-brief`、`argument-revision`、`report-readiness-check`、`report-closeout`、`graph-deductive-writing-skill`、`knowledge-asset-consumption`、`document-parsing-skill`（且硬编码引用 `$HOME/.agents/skills/writing-core/TEAM-ROUTER.md`）；
- **8 个外部 Python 脚本**：`$HOME/.agents/skills/writing-core/scripts/argument_check.py`、`pipeline_consumer.py`、`evo_eval_record.py`，以及项目目录 `gen/self_check.py`、`gen/audit_precheck.py`、`gen/audit_run.py`、`gen/guard_selfcheck.py`、`gen/refresh_index.py`；
- **2 套外部服务/运行时**：`shape_package` MCP（12+ 工具）与 `report-runtime`（读写 `报告上下文.db`）；
- **项目级约定文件**：`错误模式库.md`、`基准/标准原文/`、`基准/政策原文/`，以及一处**带具体日期的硬编码文件名 `运动员规则-20261204.md`**（跨项目/跨日期复用时易失效，建议改为泛型名或配置项）。

#### ③ 6 维度综合评估打分

| 评估维度 | 得分 | 评估依据 |
| :--- | :---: | :--- |
| **打包完整性与校验规范** | **9.5 / 10** | `manifest.json` 7/7 SHA-256 全部验签通过，`workdsh-expert` 结构清晰 |
| **编排与流程规范性** | **9.0 / 10** | 10 阶段 DAG 依赖明确，区分 `wf-chapter` 与 `wf-audit-only` 双工作流 |
| **角色权限与独立盲审** | **8.5 / 10** | 4 角色隔离极严（审核员禁读 `gen/` 与 `_repair/`）；扣分项为 `lead.md` 边界串台 Bug |
| **确定性门禁与溯源意识** | **8.5 / 10** | 机检、版本 diff、证据落库设计齐全；扣分项为软约束偏多且机检存在已知正则误报 |
| **DeepSeek Flash 开箱适配度** | **5.5 / 10** | 10 阶段 + 20+ 工具 + 超长规则文本，轻量模型开箱直接跑易漂移 |
| **环境自包含与可移植性** | **5.0 / 10** | 强耦合 18 个外部 Skill、8 个外部脚本及带日期硬编码文件，换机器部署门槛较高 |

---

## 2. 对标“强编排模式”的核心优势

1. **严格的 4 角色权限与身份隔离**
   - `lead.md`（主理人）：调度、论证计划、收尾，**不写正文、不判 PASS/FAIL**；
   - `chapter-writer.md`（通用写手）：按 `skills/index.yaml` 确定性路由唯一章节 Skill，一次只写指定节，**不自审自判、不改他人正文**；
   - `qa-selfcheck.md`（质检员）：只跑机检出 `findings` 与 `_readiness` 证据，**不出 verdict、不改正文**；
   - `audit-reviewer.md`（独立审核员）：单节窄口径、**禁读 `gen/` 评分脚本和 `_repair/`**，只判不改、独立写 `evaluations`。
2. **显式的 10 阶段确定性工作流（`team.md`）**
   - `wf-chapter` 完整定义了 `pipeline_gate → write → argument_revision → selfcheck → precheck → readiness_evidence → pipeline_audit_context → audit → repair → recheck`，每一步都有明确的 `worker` 和 `dependsOn` 依赖边。
3. **上游契约 + 机检体系 + 人工修改保护全齐**
   - 有上游消费契约 `_pipeline/<section>.json`（`report_content_contract`：`objective` / `required_questions` / `claim_refs` / `standard_refs` / `calculation_refs` / `acceptance`）与 `_argument/<section>.json`（无论证计划不派工）；
   - 有 `shape_package` MCP（`get_section_pack`、`submit_draft`、`get_conflicts`、`affected`、`can_deliver`、`propose_patch` 保护 `human-owned` 段）；
   - 有 `report-runtime` 版本追踪（`report_status` / `report_diff` / `report_checkpoint` / `report_build`）和《错误模式库》（19 条自修模式）+ 3 轮止损机制（同一信号连续 2 轮无改善即停手写缺口）。

---

## 3. 发现的 4 个核心风险与具体 Bug

### 问题 1（P0 Bug）：`agents/lead.md` 存在明显的“角色边界串台”
- **位置**：`agents/lead.md` 顶部声明主理人 **“不写正文、不判 PASS/FAIL、不替代 audit”**；但在下半部分 `<!-- workdsh:boundaries -->` 中却混入了 `chapter-writer` 的任务目标、可写权限与 ReAct 循环：
  - 写着 `**可写**：可研项目/<项目>/teams/write/*.md、_selfcheck/、_repair/`；
  - 写着 `submit_draft`、`每节最多 3 轮 ReAct 改正文`、`收到 FAIL 后改正文`。
- **影响**：主理人 Agent 读到自相矛盾的权限指令，极易越权下场写正文，破坏整个团队的职责隔离。

### 问题 2（P0 适配风险）：10 阶段 + 20+ 工具/脚本，对 DeepSeek Flash 过重
- 单章闭环需要流转 **10 个串行阶段**，涉及 `shape_package` MCP（12+ 工具）、`report-runtime`（6 工具）、6 个 Python 机检/流水线脚本及多份长篇规则文档（仅 `lead.md` + `chapter-writer.md` 就超过 12 KB，还不算外部 Skill 与错误模式库）。
- **影响**：该复杂度适合 Claude Opus/Sonnet 等超强推理模型；若主力模型为 **DeepSeek Flash**，极易在多跳流转中出现**指令遗忘、跳过前置门禁、参数填错或单章返工率高**的问题。

### 问题 3（P1 架构风险）：大量硬门禁停留在“Prompt 叮嘱”而非“运行时硬拦截”
- 诸如“未跑 `pipeline_consumer.py status` 不得开写”、“未过 `argument_check.py` 不得 `submit_draft`”、“`body_stale=1` 不得报完工”目前主要写在 Markdown 中靠模型自觉执行。
- **影响**：轻量模型在长上下文下必然会出现偶发跳过；应把确定性门禁下沉到工具服务端或 Hook 中强制执行。

### 问题 4（P1 质量风险）：机检正则误报偏高 + 新标准 JSONL 包尚未打通
- `agents/qa-selfcheck.md` 明文标注：`机检有已知误报（pid 尾数、子串碰撞、汉字/阿拉伯数字），逐条确认后写“已确认/误报理由”`。
- **影响**：高频误报既消耗 Token，也会诱发模型习惯性编造“误报理由”绕过检查；同时当前标准核对仍依赖 `基准/标准原文/` 静态文件，尚未接入新抽取的 `STANDARD_JSONL_RUNTIME_V1` 标准图谱包。

---

## 4. 可执行瘦身与升级方案（保留资产，严守单一真相源）

> **核心原则**：你们这套专家团的底子已经非常厚，**绝对不需要推倒重来**；同时在吸收极简模式思想时，**严禁引入平行的文件体系（如另建 `facts.yaml` 或另写平行 `verify.py`）导致状态双写**，而是全部落回原底座（`报告上下文.db` + `shape_package` + `report-runtime`），只需做 **3 个高杠杆优化** 就能完美适配 **DeepSeek Flash**：
> 1. **立刻修 Bug**：清理 `agents/lead.md` 中串台的 `chapter-writer` 边界与 ReAct 段落，去掉 `运动员规则-20261204.md` 日期硬编码。
> 2. **把 10 阶段压缩成 4 阶段（合并确定性脚本并下沉硬拦截）**：把现有 `self_check + audit_precheck + guard_selfcheck + argument_check` 合并成 1 条确定性门禁入口（由 Hook 或 `submit_draft` 服务端内部自动跑并硬拦截），减少 Flash 来回传话和丢状态的概率；只在最终 `audit` 阶段路由强推理模型（如 DeepSeek Reasoner）做独立盲审。
> 3. **统一接入 50 份标准体量的混合检索工具**：直接用 JSONL 派生的 **SQLite FTS5 (+ 轻量内存 `numpy` 向量) + 专业两级剪枝 + `GB 55xxx` 优先级 + `std_query` 工具**（详见第 6 节）替代静态扫描，零二次转述直返 Top-3 完整原文。

### 第 1 步：立刻修复 `agents/lead.md` 边界串台与硬编码（Day 1）
- 删除 `agents/lead.md` 中 `<!-- workdsh:boundaries -->` 下的 `chapter-writer` 任务完成定义、可写正文路径（`teams/write/*.md`）及 3 轮改稿 ReAct 段落；
- 仅保留主理人专属权限：派工调度、维护 `argument-brief`、触发 `report_checkpoint` / `report_build`、处理升级的 blocker 与收尾；
- 将 `运动员规则-20261204.md` 改为项目配置项，消除日期硬编码。

### 第 2 步：把 `wf-chapter` 从 10 阶段压缩为 4 阶段 + 硬门禁下沉（Week 1）

| 原 10 阶段 | 压缩后 4 阶段 | 改造做法 |
| :--- | :--- | :--- |
| `pipeline_gate` + `write` + `argument_revision` | **1. `write`（含内置门禁）** | 将 `pipeline_consumer status` 设为开写前自动脚本，将 `argument_check.py` 内嵌进 `submit_draft` 服务端硬拦截（不通过直接拒绝提交并返回三段式报错） |
| `selfcheck` + `precheck` + `readiness_evidence` | **2. `gate_check`（单条确定性入口）** | 合并现有 `self_check + audit_precheck + guard_selfcheck` 为 1 条统一门禁，由 Hook 或 `submit_draft` 自动执行，**不再让 Flash 分 3 步来回传话** |
| `pipeline_audit_context` + `audit` | **3. `audit`（强模型盲审）** | 仅此阶段路由强推理模型（如 DeepSeek Reasoner），由脚本自动喂入 `audit-context` |
| `repair` + `recheck` | **4. `repair_and_recheck`** | 仅当 `audit` 为 FAIL 时触发，Flash 定向修补后重跑统一门禁与 `audit` |

### 第 3 步：双模型分级路由（Week 1–2）
- **`lead` / `chapter-writer`（90% 流量）**：使用 **DeepSeek Flash**，配合单章 ≤32K 上下文装配与范例驱动，压低延迟与成本；
- **`audit-reviewer` 与第 3 轮自愈失败升级（10% 关键流量）**：路由至 **DeepSeek Reasoner** 或更强模型，守住最终合规底线。

### 第 4 步：单一真相源下沉计算与升级机检（Week 2）
- **确定性计算直接读写 `报告上下文.db`**：新增分专业 `calc` 计算模块，直接读取 `slots` 算完派生指标与附表并写回 `slots`（**不另建 `facts.yaml`**），从根源杜绝跨章数字打架；
- **升级现有统一门禁，消除正则误报**：在合并后的校验脚本内部引入**引文逐字摘录比对**与**数值来源（`slots`）追踪**，替代脆弱的汉字/阿拉伯数字子串碰撞检查，把误报率压到 5% 以下；
- **接入 50 份标准混合检索工具**：统一采用第 6 节的 `std_query` 混合索引工具，供 `chapter-writer` 与 `audit-reviewer` 共同调用。

---

## 5. 决策结论：是否适合作为方案 C（外重内轻）的改造 Base？

**结论：非常适合作为方案 C 的 Base——可直接省掉至少 60% 的重复造轮子工作。但核心纪律是“吸收极简原则，沿用原有载体，严守单一真相源”，绝不能在原底座上平行叠出第二套文件体系。**

### 5.1 可直接复用的 3 大现成资产（不要推倒重来）
1. **宏观骨架现成**：`lead`（调度与契约）+ `chapter-writer`（通用写手）+ `audit-reviewer`（独立盲审、禁读 `gen/` 与 `_repair/`），天然契合方案 C 的宏观治理层。
2. **首个行业包雏形现成**：现有的 `skills/index.yaml` + `writing-core` + `ch01`~`ch10` 路由机制，本质上就是方案 C 里 `packs/edu-school/` 的现成资产；《错误模式库》（19 条）可直接转为首批 `review_cases/` 回归集。
3. **单一真相源与保护底座现成**：`报告上下文.db`（`materials` / `slots` / `blanks` / `v_conflicts`）、`report-runtime`（commit / diff / checkpoint / build）与 `human-owned` 保护（`propose_patch`）语义完整，直接作为唯一状态底座。

### 5.2 变成方案 C 必须执行的 4 项单一真相源统一手术

| 维度 | 原 ZIP 现状 | 改造为方案 C 的统一形态（严禁双轨缝合） |
| :--- | :--- | :--- |
| **1. 编排与阶段** | `wf-chapter` 有 10 个串行阶段，`qa-selfcheck` 占 3 步 | **压成 4 阶段**：取消独立 `qa-selfcheck` Agent 轮次，把现有 4 个检查脚本合并为 1 条确定性门禁，下沉到 `submit_draft` 服务端或 Hook **硬拦截** |
| **2. 事实与计算** | `报告上下文.db` 的 `slots` 缺确定性计算模块 | **只保留 `报告上下文.db` 为唯一事实库**（不另建 `facts.yaml`）；新增分专业 `calc` 模块直接读写 `slots` 并生成附表 |
| **3. 标准库检索** | 依赖 `基准/标准原文/` 静态文件，未接入 JSONL 标准包 | **统一只做 1 套索引**（不双轨做 Markdown 树）：JSONL 派生 **SQLite FTS5 (+ 轻量内存 `numpy` 向量) + 专业两级剪枝 + `GB 55xxx` 优先级 + `std_query` 工具**（见第 6 节） |
| **4. 角色与模型** | `lead.md` 边界串台；单模型跑全流程；硬编码日期文件 | 修掉 `lead.md` 串台 Bug、去硬编码；收口行业资产至 `packs/edu-school/`；接入 `context_assembler`（≤28K + 强条预注入）与双模型路由（90% Flash + `audit` 走 Reasoner） |

**总结拍板**：直接基于本 ZIP 做减法改造成方案 C，是当前性价比最高的路径（预计 **2–3 周** 即可将现有资产升级为稳定跑在 DeepSeek Flash 上的单垂类 MVP，并为后续多行业平台演进预留干净的 `packs/` 扩展口）。

### 5.3 `qa-selfcheck` 独立角色的退役决策与量化评估标准

**核心决策**：质检能力极其必要，但**目标态必须砍掉独立的 `qa-selfcheck` LLM Agent 角色**，将其 90% 的确定性检查能力下沉到 `submit_draft` 服务端或 Hook 中自动强制执行。
- **立即退役**：若本轮改造同步升级机检算法（消除正则误报）并嵌进 `submit_draft` 硬拦截，直接砍掉该独立 Agent；
- **短期过渡（1–2 周）**：若暂不动老 `gen/self_check.py`（高误报仍在），先将其从 3 步压成 1 步临时过滤层，达标后立即下线。

**`qa-selfcheck` 保留/退役的 5 项量化评估标准**：

| 评估指标 | 计算方式 | 过渡期保留条件 | 触发退役（下沉为脚本）标准 |
| :--- | :--- | :--- | :--- |
| **1. 机检误报率（FPR）** | `经复核为误报的告警数 / 机检总告警数` | 误报率 **> 15%**（需临时人工/LLM 过滤） | 连续 2 个项目误报率 **≤ 5%** |
| **2. 门禁下沉完整率** | 已合并进 `submit_draft` / Hook 硬拦截的检查项占比 | 尚未完成脚本合并与服务端拦截 | **100%** 合并下沉，0 漏跑 |
| **3. 独立 Blocker 增量贡献** | 除确定性脚本外，`qa-selfcheck` 额外发现且 `audit` 未覆盖的真实 blocker 占比 | 增量贡献 ≥ 5% | 连续 2 个项目增量贡献 **< 5%**（证明已退化为二传手） |
| **4. 放水率（误放真实缺陷）** | 被 `qa-selfcheck` 标为“误报”但被 `audit-reviewer` 判定为真实缺陷的比例 | 须严格监控 | 一旦 **> 0%**，说明轻量模型正在借“误报理由”放水，须加速下线 |
| **5. 耗时与成本效率** | 单节质检耗时与 LLM Token 消耗 | — | 下沉为确定性脚本后：单节耗时 **< 3 秒**、LLM Token **= 0** |

---

## 6. 单项目 50 份标准体量下的检索与计算升级设计

真实政府投资建筑可研横跨建筑、结构、消防、给排水、暖通、电气、绿建、人防、环保、造价等十余个专业，**单项目涉及 40–60 份标准（约 2.5 万+ 条款）是常态**。在此体量下，面向 **DeepSeek Flash** 的标准查询与计算必须做以下 4 项架构定型：

### 6.1 两级剪枝（项目级 ~50 本 → 专业/小节级 3–6 本）
- **绝不能把整本标准导入 Writing Agent 上下文**，也不能在 50 本标准里无过滤盲搜（跨专业同名条款噪音会淹没 Flash）。
- **L1 项目级（~50 本）**：锁定整本报告的《编制依据标准清单》与版本；
- **L2 专业/小节级（3–6 本，最核心）**：在 `pack.yaml` 中按专业/小节绑定子集（如建筑规模 3 本、消防 4–6 本、给排水 3–5 本、暖通节能 3–5 本），将单次写作与检索空间重新压回 **3–6 本**。

### 6.2 确定性标准优先级与替代关系层（`standard_precedence.yaml`）
50 本标准并存必然出现 `GB 55xxx` 全文强制通用规范替代旧版 `GB 50xxx` 强条、以及地方标准严于国标的情况，**严禁让 DeepSeek Flash 自行判断优先级**：
- 索引层内置确定性排序规则：`全文强制通用规范 (GB 55xxx) > 地方强制标准 > 现行国标/行标 > 已废止/被替代条文`；
- 检索命中被替代条文时自动打标 `SUPERSEDED_BY` 并置顶现行有效条文。

### 6.3 检索与计算彻底分层（不盲加常驻 Search Agent）

| 需求类型 | 架构设计 | 核心理由 |
| :--- | :--- | :--- |
| **高频定量计算与查定额表** | **固化进分专业 `calc` 模块 + 结构化参数表**（面积定额、容积率、疏散宽度、车位、负荷估算、投资 IRR） | 绝不靠 Search Agent 搜出复杂附表让 Flash 现场跨表心算；0 检索、0 幻觉、0.1s 算完 |
| **85% 常规专业条款查询** | **JSONL 派生混合索引 + 确定性工具 `std_query(query, specialty, top_k=3)` 直连** | SQLite FTS5 + 专业/标准号硬过滤 + 向量/Rerank + `relations.jsonl` 自动扩展（正文+条文说明+整表），20ms 直返 Top-3 完整原文（~1.5K tokens），**避免经 LLM Search Agent 二次转述导致延迟翻倍及漏掉例外条件** |
| **15% 跨专业综合排查 / Web / 大 PDF** | **按需派发临时只读 `Explore` Subagent** | 适用于“地下室同时涉及人防+车库+消防+排烟+泵房隔声”等跨 6–8 本标准多跳排查，或刷大量网页/大 PDF；带回结构化冲突/边界表后即销毁 |

### 6.4 20ms 级混合索引实现方案（无需独立向量数据库）

在 50 本标准（~2.5 万条条款）的体量下，**不需要部署 Milvus/Qdrant 等重型向量数据库，也不应按“一条规则一个 Chunk”切分**：

1. **切片粒度：一条正文条款（`BODY_CLAUSE`）= 1 个检索单元**
   - 严禁按 `rules.jsonl` 切分（样本实测存在局部 OCR 串条，且单条款拆多条规则会导致 Top-3 重复刷屏并丢失附表/条文说明）。
   - 索引拼接：`business_path`（章节路径）+ `sources.jsonl` 正文全文 + 对应条文说明（前 200 字）+ 关联附表表头。
2. **20ms 级 4 步执行流水线（全本地零外部运维）**：
   - **Step 1 专业级硬过滤（< 1ms）**：按本小节 3–6 本 `standard_code` 与 `status != SUPERSEDED` 过滤，将 25,000 条缩至 1,500–2,500 条；
   - **Step 2 双路并行召回（~10–15ms）**：
     - 词法路：SQLite FTS5 + `jieba` 建筑词典预分词（~2ms，专打条号与精确术语）；
     - 轻量向量路：2.5 万条 × 1024 维 `float16` 仅 **50 MB 内存**（过滤后仅 **5 MB**），离线预编码为 `.npy` 文件，查询时本地小模型（如 `bge-small-zh-v1.5`）编码 query（~10ms）+ `numpy` 矩阵点积（0.5ms），兜住口语问法与国标术语的语义鸿沟；
   - **Step 3 RRF 融合 + 标准优先级加权（< 1ms）**：合并两路 Top-15，叠加 `GB 55xxx` / 地标优先级权重，截取 Top-3（精度要求极高时可选加本地 `bge-reranker`）；
   - **Step 4 SQLite 邻接表 O(1) 图谱扩展（~1ms）**：一次拉回正文全文、`EXPLAINS` 条文说明、`USES_TABLE` 整表原文、`USES_FORMULA` 公式及 PDF 页码。
3. **分步落地节奏**：
   - **MVP 第 1 周（纯索引版，< 3ms）**：先只做「一条款一 Chunk + SQLite FTS5 + 专业硬过滤 + 50 组建筑同义词表 + 邻接表扩展」，即可覆盖 85%+ 规范查询；
   - **MVP 第 2 周（混合版，~20ms）**：针对口语漏召回场景，挂上 50 MB `.npy` 内存向量 + 10 行 `numpy` 点积与 RRF 即可，零数据库运维成本。

### 6.5 L1 编译型热引用（Skill `references/`）+ L2 冷检索双层缓存

针对单项目 50 份标准的“80/20 法则”（每章 80% 常规写作只反复用到 15–30 条核心条款），可在混合索引之上叠加一层 **L1 热缓存**，进一步压低 DeepSeek Flash 的检索开销与漏查率：

- **L1 热层（Skill `references/hot_standards.md`，覆盖 80% 高频条款，0 检索）**：
  - 每个章节 Skill 只维护极短清单 `hot_clauses.yaml`（仅列 15–30 个高频条号，如 `GB50099-2011#4.3.2`）；
  - **严禁手工拷贝或只存改写后的规则描述**：必须由构建脚本直接从 JSONL 标准包自动编译生成 `references/hot_standards.md`，完整保留 `source_text_id`、`sources.jsonl` 原文、精简条文说明、附表、PDF 页码与 `package_sha256`，体积严控在 **≤ 4K tokens**（既不撑爆上下文，又能 100% 命中 Prompt Cache）；
  - 标准换版或切换省份地标时一键重编译，杜绝静态引用陈旧废止标准。
- **L2 冷层（`std_query` 20ms 混合索引，覆盖 20% 长尾与特例）**：
  - 当客户项目出现热层未覆盖的特殊业态（如人防车库、危化品室、紧邻铁路隔声、屋顶光伏）、地方专项标准或跨专业冲突时，由 Writing Agent 调用 `std_query` 检索全量 50 本标准兜底。

---

## 7. 极简视角再瘦身：4 项深度减法、3 个防掉质微补丁与质量推演

在完成第 4–6 节改造的基础上，进一步从极简视角审视，仍有 **4 处可砍掉 30%–40% 研发与运行成本的深度优化空间**；同时经逐项按 R1–R7 + P1–P6 质量标准推演，必须配套 **3 个极轻微补丁** 以防质量折损：

### 7.1 4 项深度减法与配套防掉质微补丁

1. **常驻 `lead` Agent 降级为 Python 调度器（`wave_runner.py`）**
   - **减法**：把选 Skill、按 Wave 1→2→3 派工、查 status、打 checkpoint、转发 FAIL 全沉为 50 行 Python 确定性脚本（0 幻觉、0 串台），常驻 LLM 角色从 4 个收敛成 **2 个（`chapter-writer` + `audit-reviewer`）**。
   - **兜底**：仅在“开工定跨章契约”与“跨章重大冲突取舍（P6）”节点按需调一次强模型或交总工拍板。
2. **砍掉写后二次映射 `_argument/<section>.revision.json`**
   - **减法**：用正文内联锚点（`[^std:标准#条号 "摘录"]` + `<!-- verdict: ... -->`）替代独立 JSON 映射，消除 Flash 维护行号映射的格式错误。
   - **微补丁 1（防堆料流水账）**：保留**写前 3–5 条极简 Claim 提纲**（几行清单即可，不写重 JSON），防止 Flash 有料就堆、段落不服务论点。
3. **瘦身 `ch01`–`ch10` 厚重 Skill 为范例驱动**
   - **减法**：用“1 份通过评审的脱敏标杆范例章 + 10 行法定必写清单”替代几千字抽象写作规则，篇幅压缩 ~70%。
   - **微补丁 2（守住第 4/7 章专业底线）**：每章额外保留 **5 条该章独有的负向禁令（Never-Do List）**，覆盖范例未出现的高危边界（如第 4 章选址不可抗力、第 7 章取费与资金筹措口径）。
4. **`audit-reviewer` 从“全节 13 维度通审”改为「高风险靶向盲审」**
   - **减法**：强推理模型（DeepSeek Reasoner）只审**强条合规结论（盲重推）、跨章重大冲突、核心规模与投资论证**，审核成本直降 ~70%，速度提升 3 倍。
   - **微补丁 3（兜住 R2 文体 / P5 细微越界）**：低风险常规节在过完确定性门禁后，用 **DeepSeek Flash 跑 1 次极轻的 R2/P5 快筛（仅查模板腔与推断越界）+ 20% 强模型抽检**。

### 7.2 不可再砍的 3 条质量底线
- `报告上下文.db` 单一真相源 + 分专业确定性 `calc` 模块（绝不让 Flash 心算）；
- 50 份标准的 `std_query` 混合索引 + 专业两级剪枝 + `GB 55xxx` 优先级；
- `submit_draft` 硬拦截门禁 + 独立强模型靶向盲审。

### 7.3 质量推演总账

| 质量维度 | 原 10 阶段全套 | 极简再瘦身 + 3 个微补丁 | 真实变化 |
| :--- | :--- | :--- | :--- |
| **数字一致 & 计算准确** | 正则校验（有误报） | `slots` + 分专业 `calc` + 来源追踪 | **明显上升** |
| **50 份标准引文 & 强条覆盖** | 静态文件 + Prompt 叮嘱 | 混合索引 + 强条预注入 + 摘录比对 | **明显上升** |
| **DeepSeek Flash 流程稳定性** | 10 阶段易漂移、高返工 | 4 阶段 + Python 调度 + 硬拦截 | **明显上升** |
| **论证紧凑度（防堆料）** | 重 JSON 强控 | 保留 **3–5 条写前 Claim 提纲** | **持平** |
| **文体 & 细微越界（R2/P5）** | 全节 13 维强审（极贵极慢） | 高风险强审 + 常规节 Flash 快筛 + 20% 抽检 | **基本持平（省 ~70% 成本）** |

**终态收敛形态**：**1 个 Python 调度器 + 2 个 LLM 角色（Flash 写 + Reasoner 靶向审）+ 1 套单一真相源 DB/计算 + 1 个 20ms 标准混合检索工具 + 1 道 `submit_draft` 硬门禁**。

---

## 8. MVP 插件与能力边界清单（按插件边界写代码，按单体速度上线）

当前单垂类 MVP 阶段（2–4 周）**不建设插件市场或动态加载框架**，只围绕现有 ZIP 底座补齐 **3 个真缺口模块**，同时明确不做什么，防止过度工程：

### 8.1 MVP 必须补齐的 3 个高杠杆模块
1. **标准混合检索与热引用编译模块**（详见第 6.4–6.5 节）：L1 自动编译 Skill `references/hot_standards.md`（覆盖 80% 高频条款）+ L2 `std_query` 20ms 混合索引（SQLite FTS5 + 50 MB 内存 `numpy` 向量，覆盖 20% 长尾与地标）。
2. **分专业确定性计算模块（`calc`）**（详见第 4 步、第 6.3 节）：覆盖面积定额、容积率、投资估算与财务 IRR，直接读写 `报告上下文.db` 的 `slots` 并生成标准附表，彻底杜绝 DeepSeek Flash 心算。
3. **Word 批注回读模块（`import_comments`）**：
   - 配合现有 `report_build`：导出报批 `.docx` 时在每节标题写入隐式书签锚点，并在封面约定**“请使用批注提出意见，勿直接开修订改字”**；
   - 客户/总工回传 Word 后，`import_comments` 仅解析批注（`<w:comment>`）并按节锚点自动转成 `shape_package` 待改任务（`add_rev_task`）或正文 `<!-- @agent -->` 批注，避开复杂的 Word 修订嵌套合并工程，快速闭环局部修改与全局联动。

### 8.2 MVP 阶段明确“不做”的插件（防拖慢上线）
- ❌ **通用插件市场 / 动态插件加载器**：仅 1 个垂类时属于过度设计；先用 `packs/edu-school/` 目录物理隔离行业资产，等第 2 个行业切入时 1 天即可抽成标准插件。
- ❌ **钉钉/飞书审批机器人集成**：MVP 阶段直接交付风险分级审校简报 + 提资单 + 报批 Word 即可。
- ❌ **CAD / GIS 图纸自动识图插件**：前期直接读取客户结构化指标表与规划条件书，性价比高 10 倍。

### 8.3 Phase 2 优先引入的 2 项长期护城河
- **专家改动率（北极星指标）**：对比 AI 初稿与总工定稿的每千字改动量，按章统计，用真实数据驱动范例与机检规则迭代；
- **蜕变测试（改输入看结论）**：对关键强条扰动 `slots`（如层数 4 → 6）验证合规结论是否随之变化，防止“格式引文全对但论证是套话”。
