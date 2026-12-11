# 新模式：写作版 Claude Code 极简原生架构设计（Minimalist Harness）

> **定位说明**：本文档是一份**独立的极简原生架构方案**，与原有的强编排方案 [writing-harness-architecture.md](./writing-harness-architecture.md) 形成对照。
> **核心理念**：借鉴 Claude Code 核心工程团队的 **Bitter Lesson + Unix 哲学 + Verifier-First** 思想——砍掉固定多 Agent 流水线、中间 JSON 状态机与手写 DAG 引擎，以 **1/5 的开发量** 换取随大模型进化而指数级增强的 **10x 扩展性**。

---

## 1. 为什么要做“极简减法”？（5 个反直觉设计决策）

| 维度 | 传统强编排模式（原方案） | 写作版 Claude Code 极简模式（新方案） | 为什么更简单有效 |
| :--- | :--- | :--- | :--- |
| **1. 局部修改全局推演** | 手写 4 层 JSON DAG 依赖图 + `Change Classifier` | **可编译文档**（`facts.yaml` + `calc.py` + `{{变量}}`）+ 全文 `grep` 局部 `Edit` | 正文不手写任何派生数字和表格；改一个参数跑 `calc.py` 0.1 秒全局重算，受影响文字直接 `grep` 定位，零 DAG 维护成本 |
| **2. Agent 组织方式** | 4 个固定串联 Subagent（Intake → Search → Write → Audit）+ 6 份中间 JSON | **1 个强主循环 + 1 个临时只读 `Explore` Subagent** | 写作是非线性的；砍掉中间 JSON 交接包避免上下文损耗，仅在读 200 页 PDF / 刷 20 个网页时临时派 `Explore` 隔离脏数据 |
| **3. 工具与接口层** | 几十个细碎业务 MCP Tools | **6 个原子原语**（`Read / Edit / Grep / Glob / Bash / WebSearch`）+ 极简 `std` CLI | 工具越少模型选型越准；让模型在 `Bash` 中用 `grep + python + std` 自由查标准、算财务、核表格，灵活度提升 10 倍 |
| **4. 合规与防幻觉** | 事前 3 层触发漏斗 + 4 类信号填表 | **事前少管，事后严查：1 条铁面无私的 `harness verify` 命令** | 复杂的事前规则会随模型变强而过时；只有确定性 Verifier 会随模型变强而指数增值，驱动 `Write → Verify → Fix` 自愈 |
| **5. 人机协同交互** | OA 式 Gate 1 / 2 / 3 审批弹窗 | **文档内 `@agent` 批注 + Git Diff 审校（类 PR 体验）** | 工程师直接在草稿改字或写批注，Agent 改完吐出清晰 Diff 视图，一键 Accept / Reject，零学习成本 |

---

## 2. 极简原生“3 件套”总体架构

![写作版 Claude Code 极简原生架构图](./writing-harness-minimalist-claude-code.svg)

砍掉所有繁复编排后，整个系统收敛为极其干净的 **3 个核心组件**：

```text
┌──────────────────────────────────────────────────────────────────────┐
│  1. 可编译文档工作区 (Compilable Document Workspace · Git 追踪)       │
│  ├── CLAUDE.md                 ← 1 页纸核心写作原则、红线与命令指引   │
│  ├── inputs/                   ← 客户原始 PDF/Word/Excel（只读）      │
│  ├── facts.yaml + calc.py      ← 唯一事实与计算源码（0 秒全局重算）   │
│  ├── drafts/*.md               ← 带 {{变量}} 与 [标准条号] 锚点的正文 │
│  └── build/                    ← 编译产出：完整渲染版 MD / 报批 .docx │
└──────────────────────────────────────────────────────────────────────┘
                                   ▲
                                   │ Read / Edit / Grep / Bash
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│  2. 极简 Agent 循环 (Thin Loop + 按需 Explore 隔离)                   │
│  ├── 主 Agent：直接拥有读/写/改/算/查完整权限                         │
│  ├── 临时 Explore Subagent：专啃大 PDF / 内部知识库 / Web 网页        │
│  └── 极简 CLI 工具集：                                                │
│      • std search / std get     (查询技术标准 JSONL 包 + 图谱扩展)    │
│      • kb search                (查询企业内部历史案例/造价/骨架)      │
│      • web search               (查询最新政策/统计年鉴/市场信息)      │
└──────────────────────────────────────────────────────────────────────┘
                                   ▲
                                   │ Write → Verify → Fix (自愈循环)
                                   ▼
┌──────────────────────────────────────────────────────────────────────┐
│  3. 铁面无私的校验器 (Verifier-First · `harness verify`)              │
│  └── 确定性代码检查（零 LLM 成本，报错精准到文件与行号）：             │
│      • 引文核验：国标条号须落 sources.jsonl，政策/统计须带 URL+日期   │
│      • 硬编码拦截：禁止正文手写应由 facts.yaml/calc.py 生成的数值     │
│      • 证据权威分级：Tier 1–4 冲突拦截，严禁历史案例数字串入本项目    │
│      • 缺口诚实性：MISSING 事实严禁脑补或误判“不符合”，须标“资料不足” │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 3. 核心机制详解

### 3.1 可编译文档：如何用最简单的方式解决“局部修改全局推演”？

1. **数值与表格全部代码化**：
   - `facts.yaml` 存客户确认的原始参数（班数、用地、层数、单方造价等，每条附出处页码；未知项显式标为 `MISSING`）。
   - `calc.py` 存所有面积定额、容积率、投资估算与财务 IRR/NPV 公式，运行后生成 `build/computed.json` 与标准 Markdown 表格。
   - `drafts/*.md` 中严禁手写派生数字，统一使用模板变量（如 `{{ computed.total_area }}`、`{{ computed.total_investment }}`）。
2. **用户改一处，全篇联动流程**：
   - **用户直接批注或改稿**：例如在 `drafts/ch05.md` 中写下 `<!-- @agent 规划局刚通知改成48班，限高24m，联动更新全篇 -->` 或直接改了一个数字。
   - **Step 1（确定性重算）**：主 Agent 更新 `facts.yaml`，跑 `python calc.py` → 全篇 10 章所有数字和汇总表瞬间同步，零误差。
   - **Step 2（全文 Grep + 标准复查）**：主 Agent 用 `grep` 搜全篇相关关键词/变量，同时调 `std search` 核查限高 24m / 48 班触发的新国标条款，只对受影响的几处段落做最小化 `Edit`（保护用户手工润色过的段落）。
   - **Step 3（Verify + Diff 交付）**：跑 `harness verify` 全绿后，向用户呈现清晰的 `git diff`，一键接受或 `git revert` 回滚。

### 3.2 多源检索与 4 级证据权威度（由 `Explore Subagent` + `verify` 共同守住）

面对 **技术标准库 + 企业内部知识库 + Web 公网信息**，所有外部检索统一由临时 `Explore Subagent` 清洗，并强制标注 `source_tier`：

| 等级 | 来源类型 | 典型内容 | 硬性边界 |
| :--- | :--- | :--- | :--- |
| **Tier 1（最高）** | 客户原始文件 + 技术标准 JSONL 库 | 规划条件书、批复、现行国标/行标/地标 | **唯一事实与合规基准**，不可被低级别来源覆盖 |
| **Tier 2（官方）** | 官方公网源（`.gov.cn` / 统计局 / 发改委） | 最新政策文号、人口/教育统计年鉴、区域规划 | 必须带 `url` + `publish_date`，优先近 2~3 年现行文件 |
| **Tier 3（内库）** | 企业内部知识库 / 历史可研语料包 | 历史同类案例、参考单价区间、脱敏骨架 | **只复用“形”与方法论，严禁把历史项目数值当本项目事实** |
| **Tier 4（参考）** | 一般公网信息（研报 / 媒体 / 市场报价） | 行业趋势、市场供需、建材价格 | 仅作背景佐证；与 Tier 1/2 冲突时自动丢弃或提示人工裁决 |

### 3.3 `harness verify`：把 80% 工程精力砸在确定性校验器上

```bash
$ harness verify drafts/ch05.md
[ERROR] drafts/ch05.md:42  引用 GB 50099-2011 第5.1.16条 未在标准库 sources.jsonl 核验（请用 std get 查证）
[ERROR] drafts/ch05.md:78  检测到硬编码面积 28000m²，请改为 {{ computed.above_ground_area }}
[ERROR] drafts/ch05.md:91  facts.yaml 中 floor_count=MISSING，禁止判定"符合"，必须标明"资料不足"
[WARN]  drafts/ch05.md:105 引用政策未标注发布日期与官方 URL（Tier 2 要求）
```

只要报错信息精准到行号与修复指令，主 Agent 在 `Write → Verify → Fix` 闭环中即可自主修复至 `0 Error`。

---

## 4. 两套模式的选型对照与演进路线

| 适用场景 | 推荐模式 | 理由 |
| :--- | :--- | :--- |
| **从 0 到 1 快速落地 / 使用顶级大模型**（Claude / Gemini / GPT 旗舰） | **本文档：极简原生 3 件套模式** | 开发量只有强编排的 1/5，无中间状态损耗，最顺应模型能力进化 |
| **中小模型 / 强流程合规审计 / 多角色分段审批** | [原方案：强编排架构](./writing-harness-architecture.md) | 通过显式 Subagent 流水线、Gate 审批流和独立盲审兜底模型能力短板 |

**最佳工程演进路径**：
1. **Week 1–2（极简 3 件套 MVP）**：搭出 `facts.yaml + calc.py + drafts/*.md` 可编译工作区 + 极简 `std` CLI（基于 `GB 50099-2011` JSONL 包）+ `harness verify` 校验脚本；
2. **Week 3–4（多源检索 + Word 编译）**：加上 `Explore Subagent` 接入内部知识库与 Web 搜索（带 Tier 1–4 校验）+ `build` 脚本一键导出报批 `.docx`；
3. **后续扩展（插件化沉淀）**：当项目类型扩展到医院、园区、市政道路时，再把各行业的 `CLAUDE.md` 规则、`calc.py` 模板、`verify` 专属规则与标准路由抽离为可插拔行业包。
