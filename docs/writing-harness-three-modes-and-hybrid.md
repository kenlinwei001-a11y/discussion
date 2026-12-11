# 可研 Writing Harness 三种架构模式对比与「方案 C：外重内轻」落地方案

> **业务约束基线**：
> - **主力模型**：DeepSeek Flash（高速、低成本、轻量推理模型）
> - **当前目标**：单垂类 MVP（以中小学/高校可研为首个落地场景）
> - **长期演进**：多行业工程咨询写作平台（医院、产业园、市政道路等）
>
> **关联文档**：
> - 方案 A（强编排模式）：[writing-harness-architecture.md](./writing-harness-architecture.md)
> - 方案 B（极简原生模式 v2）：[writing-harness-minimalist-claude-code.md](./writing-harness-minimalist-claude-code.md)
> - 标准库 JSONL 与 MCP 设计：[feasibility-standard-mcp-design.md](./feasibility-standard-mcp-design.md)

---

## 1. 三种架构模式全景对比

| 维度 | 方案 A：强编排模式 | 方案 B：极简原生模式 | **方案 C：外重内轻融合模式（推荐）** |
| :--- | :--- | :--- | :--- |
| **核心假设** | 模型能力有限，靠固定多 Agent 流水线 + DAG 扶稳 | 顶级旗舰模型，靠开放式单主循环 + `Bash/rg` 自主规划 | **轻量高速模型（DeepSeek Flash）+ 强确定性外框 + 极简执行内核** |
| **跨章调度** | 显式多阶段固定流水线 | 自由推进或简单并行 | **双契约冻结（`facts.yaml` + `section_contract.yaml`）+ 3 波次（Wave 1→2→3）调度** |
| **单章执行** | 4 个固定 Subagent 传 `brief.json` | 1 个强主循环 + 临时 `Explore` | **单章轻量循环 + 临时 `Explore`**（不传重型 `brief.json`，但由确定性脚本预注入本章强条清单） |
| **标准库访问** | SQLite FTS5 + 向量 + 5 个 MCP Tools | 标准编译成文件树 + `rg` / `cat` | **标准文件树 + `rg/cat`**（零检索服务，零工具选择负担） |
| **数值与联动** | 手写 4 层语义 DAG + 变更分类器 | `facts.yaml` + `calc.py` + `xref_index.json` | **`facts.yaml` + `calc.py` + `xref_index.json`**（0.1s 确定性重算，绝不让 Flash 心算） |
| **防幻觉与质检** | 事前 3 层漏斗 + 独立盲审 | Hook 强制 `verify`（V1–V7）+ 盲重推 + 蜕变测试 | **Hook 强制 `verify`（V1–V7）+ 关键节点模型分级兜底**（强条盲重推用强推理模型） |
| **人机交互** | Gate 1/2/3 审批流 + 钉钉/飞书 | `git diff` + `@agent` 批注 | **内核 Git + 外衣企业化**（Word 只收批注、风险分级审校简报、客户提资单） |
| **多行业扩展** | 第一天建完整插件体系（偏重） | 靠 `examples/` + `CLAUDE.md`（难规模化） | **目录物理隔离（`packs/<industry>/`）**：MVP 不写插件市场代码，第 2 个行业零重构直接复用底座 |
| **适配 DeepSeek Flash？** | 可跑，但研发周期太长、MVP 过重 | **高风险**：开放式长循环易跑偏、漏查强条、偷懒 | **最佳适配**：用确定性外框补齐规划短板，用极简内核释放 Flash 极速/低成本优势 |

---

## 2. 为什么 DeepSeek Flash 必须避开“纯方案 B”与“纯方案 A”？

### 2.1 为什么不能直接裸跑纯方案 B？
纯方案 B（写作版 Claude Code）隐含了一个强前提：**模型自己具备极强的长程自主规划能力**（知道什么时候该查哪本标准、什么时候该写脚本、怎么从 20 个 `rg` 结果里精准收敛）。
直接拿 DeepSeek Flash 跑完全开放的 Bash 循环，实战中大概率出现 3 个问题：
1. **漏查规范**：以为自己懂了，跳过 `rg` 直接凭记忆写条款；
2. **工具漂移**：在多步长上下文里忘记更新 `facts.yaml` 或漏改跨章呼应；
3. **复杂合规推理深度不够**：面对“条文 + 条文说明 + 例外条件”的多跳推理时容易给出表面化结论（套话）。

### 2.2 为什么也不能一上来做纯方案 A？
纯方案 A 要建 SQLite+向量检索服务、手写 4 层 DAG、写 4 套 Subagent 编排和完整插件市场——研发周期长达 2–3 个月，**违背“单垂类 MVP 快速验证”的目标**，且维护成本高。

### 2.3 方案 C 的破局思路：**“确定性外框 + 极简内核 + 10% 强模型兜底”**
- **把 Flash 最擅长的事做到极致**：写作速度快、成本极低 → 非常适合 **3 波次并发写正文** 和 **Hook 报错后的多轮 `Write → Verify → Fix` 快速自愈**（改 3 轮的成本和耗时都极低）。
- **把 Flash 不擅长的事全部剥离给确定性代码**：
  - 数学/财务/定额计算 → 100% 交给 `calc.py`；
  - 强条漏查 → 100% 交给 `coverage.yaml` + `verify V6` 硬拦；
  - 引文编造 → 100% 交给 `verify V1` 逐字摘录比对硬拦；
  - 跨章数字与结论打架 → 100% 交给 `{{变量}}` + `xref_index.json` + `verify V2/V5` 硬拦。
- **仅在 10% 高风险推理节点路由强模型**：
  - **90% 任务（DeepSeek Flash）**：文档初抽、单章初稿生成、按 `verify` 报错自愈、提资单/审校简报生成、局部文字修补；
  - **10% 关键节点（DeepSeek Reasoner / 旗舰模型）**：① 强条合规结论的**盲重推**；② 客户方案与规范强条发生**重大冲突时的方案裁决建议**；③ 里程碑级的**评审意见回归检查**。

---

## 3. 方案 C（「外重内轻」）总体架构

```text
┌──────────────────────────────────────────────────────────────────────────┐
│  【宏观外层：确定性骨架 + 企业级交付外衣】（弥补轻量模型规划短板）        │
│  • 1. 双契约冻结：facts.yaml + calc.py（数值） + section_contract.yaml   │
│  • 2. 3 波次调度：Wave 1(方案) → Wave 2(测算/评估) → Wave 3(概述/结论)   │
│  • 3. 行业资产物理隔离：packs/edu-school/（MVP 零额外开发，未来秒变插件）│
│  • 4. 面向总工/客户：风险分级审校简报 + 提资单 + Word 只收批注协议        │
└────────────────────────────────────┬─────────────────────────────────────┘
                                     ▼
┌──────────────────────────────────────────────────────────────────────────┐
│  【微观内核：纯极简执行 + 铁面校验】（释放 DeepSeek Flash 极速与低成本）  │
│  • 1. 标准文件树（standards/）+ rg/cat（无 SQLite/向量检索服务）         │
│  • 2. 单章轻量循环（DeepSeek Flash）+ 按需临时 Explore Subagent          │
│  • 3. 编译期倒排索引（build/xref_index.json）+ 0.1s 确定性重算           │
│  • 4. Hook 强制 verify（V1–V7，≤3轮自愈，失败生成 escalation.md）        │
│  • 5. 10% 关键节点强模型兜底：强条盲重推 + 蜕变测试 + 评审意见回归集      │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 4. 从“单垂类 MVP”平滑演进到“多行业平台”的目录设计

**核心技巧**：MVP 阶段**不写一行插件市场代码**，但从第一天就强制把 **“通用底座”** 和 **“行业资产包”** 按目录物理隔离：

```text
writing-harness-platform/
├── core/                              # 【通用底座 · 100% 跨行业复用，绝不写死任何行业逻辑】
│   ├── std_export.py                  # 标准 JSONL → Markdown 文件树编译器
│   ├── verify.py                      # 确定性校验器（V1–V7）+ Hook 入口
│   ├── xref.py                        # 30 行正则扫描生成 build/xref_index.json
│   ├── wave_runner.py                 # 3 波次（Wave 1→2→3）worktree 并行调度器
│   ├── builder.py                     # Jinja2 渲染 + Pandoc 导出 Word + 提资单 + 审校简报
│   └── import_comments.py             # Word 批注导入 → <!-- @agent -->
│
├── packs/                             # 【行业资产包 · MVP 先只做 1 个，未来加行业只增目录】
│   ├── edu-school/                    # 第 1 个垂类（MVP）：中小学/高校可研
│   │   ├── pack.yaml                  # 行业元信息、默认标准清单、Wave 章节映射
│   │   ├── CLAUDE.md                  # 本行业写作约定
│   │   ├── calc_template.py           # 面积定额/可比容积率/投资估算计算模板
│   │   ├── mandatory_official.yaml    # 官方强条清单（人工维护，防自动抽取误标）
│   │   ├── examples/                  # 2–3 份通过评审的脱敏范例（按章拆分）
│   │   ├── review_cases/              # 本行业历史专家评审意见回归集
│   │   └── reference.docx             # 报批 Word 样式模板
│   │
│   ├── hospital/                      # [未来扩展] 医院建筑可研包（复用 100% core/）
│   └── industrial-park/               # [未来扩展] 产业园区可研包（复用 100% core/）
│
└── projects/                          # 【具体客户项目实例（每个项目一个 Git 仓库）】
    └── 2026-hz-no1-school/            # 绑定 pack: edu-school，独立存放 inputs/facts/drafts/build
```

**演进红利**：
- **第 1 个月（单垂类 MVP）**：全队只聚焦打磨 `core/` + `packs/edu-school/`，把中小学/高校可研的“专家改动率”压下来；
- **第 2 个行业切入时**：业务专家只需准备 `packs/hospital/` 里的范例、强条清单、计算公式和 Word 模板，`core/` 一行不改即可上线新行业；
- **平台化成熟期**：只需在 `packs/` 外面套一层注册表与权限管理，就自然变成了多行业插件平台。

---

## 5. 针对 DeepSeek Flash 的 4 条专属工程优化

1. **单章上下文严控在 32K 以内**：Wave 调度器启动每个章节任务时，只注入 `CLAUDE.md` + `facts.yaml` + `section_contract.yaml` + 本章对应的 1 份 `examples/chXX.md` + 本章涉及的强条清单，避免长上下文稀释 Flash 注意力。
2. **用“范例 + 报错自愈”代替长 Prompt 说教**：Flash 对“具体范例 + 精准行号报错”的遵从度远高于几千字的抽象规则。`verify` 报错必须直接给出可执行改法（例如：`第78行无来源数字 28000m² → 请改为 {{ facts.above_ground_area }}`）。
3. **预置标准强条清单注入（防 Flash 漏搜）**：单章启动前，由 `wave_runner.py` 确定性地把 `coverage.yaml` 中归属本章的 `mandatory_official` 条款文件路径直接列在任务开头，强制 Flash 必读，不赌模型自己想起来去搜。
4. **双模型路由配置化**：在 `core/model_router.yaml` 中按任务类型配置模型（`writing / explore / patch → deepseek-flash`；`blind_rederive / conflict_adjudication → deepseek-reasoner`），随时可随模型升级一键切换，零代码改动。

---

## 6. 方案 C 分阶段落地计划

| 阶段 | 周期 | 交付目标 | 验收标准 |
| :--- | :--- | :--- | :--- |
| **Phase 1：单垂类 MVP 闭环** | 第 1–2 周 | `core/`（`std_export` + `verify` V1–V5 + `xref` + `builder`）+ `packs/edu-school/`（基于 `GB 50099-2011`） | 用 DeepSeek Flash 跑通 1 个完整学校项目：初稿生成 → 0 Error 通过 verify → 导出报批 `.docx` + 提资单 |
| **Phase 2：联动与质量闭环** | 第 3–4 周 | `wave_runner`（3 波次并行）+ V6/V7 + `import_comments`（Word 批注回读）+ 强模型盲重推 + 首批 30 条 `review_cases` | 跑通“改班数/层数 → 0.1s 重算 → 局部修补 → 风险分级简报”；开始按章统计**专家改动率** |
| **Phase 3：多行业平台复制** | 第 2 个月起 | 新增第 2 个行业包（如 `packs/hospital/` 或 `packs/industrial-park/`）+ 蜕变测试 + 红队回归 | `core/` 零业务耦合改造，2 周内上线第 2 个行业可研能力 |
