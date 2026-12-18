# 可研 Writing Harness 总体设计、双专家包评估与「方案 C：外重内轻」工程方案

> **文档版本与更新日期**：`v2.2（MVP 封板版）` ｜ **最近更新：2026-12-17**
>
> **阅读导航（先看全貌，再看细节）**：
> - **<span style="color:#D83B2D"><u>🔴 置顶：MVP 封板执行纲领与前端影响评估（2026-12-17 必读）</u></span>**：拍板唯一存储 `project.db`、MVP/V2 裁剪红线、Bitter Lesson 分层，以及**对已开发前端的零破坏兼容性与极小增量清单**。
> - **第 0 章（必读）**：用大白话讲清 **Writing Harness 是什么、整体 4 层结构长什么样**，以及对团队现有 **2 份专家 ZIP 包** 的客观评价（为什么不推倒重来、只需补哪几块）。
> - **第 1–9 章（架构与工程细节）**：三种架构模式对比、方案 C 目录结构、确定性计算与硬门禁设计。
> - **第 10–11 章（前端对齐与落地路线）**：类 Word 富媒体工作台、极简二态、12 个 `/` 命令、4 类全链路溯源与双专家融合路径。
> - **第 12 章（<span style="color:#D83B2D">🔴 2026-12-17 新增 · 工业级开发说明书</span>）**：**通用语义计算图内核（Semantic DAG）+ Excel / Word 双向投影 + 断言驱动定性失效预警 + 情景沙盘 + 非表格数据边界** 完整数据契约、模块接口、API 与验收测试。
> - **第 13 章（<span style="color:#D83B2D">🔴 2026-12-17 新增 · 红队攻坚方案</span>）**：聚焦解决 **外部 Word 修改回流闭环（拷问 2）**、**写前论证脊梁与 Flash 90 分三板斧（拷问 3）**、**多专业并发乐观锁与政府数据脱敏安全（拷问 6）**。
>
> **业务约束基线**：主力模型 **DeepSeek Flash（90%）+ Reasoner（10% 盲审）**｜当前 **单垂类 MVP（学校可研）**｜未来 **多行业工程咨询平台**。
>
> **关联交付物**：
> - 可交互工作台原型：[writing-harness-workspace.html](./writing-harness-workspace.html)
> - **方案 C · 形包抽取专家与垂类插件工程方案**：[plan-c-shape-pack-expert.md](./plan-c-shape-pack-expert.md)（2026-12-17 新增，含 `v2.3` 重构版 ZIP）
> - **方案 C · Phase II（V2 演进与商业化护城河工程方案）**：[plan-c-phase2-roadmap.md](./plan-c-phase2-roadmap.md)（2026-12-17 新增：私有 Playbook 防污染引擎、扫描件 OCR 纠偏、Review Tables、决策驾驶舱与情景沙盘）
> - 方案 A（强编排）：[writing-harness-architecture.md](./writing-harness-architecture.md) ｜ 方案 B（极简原生）：[writing-harness-minimalist-claude-code.md](./writing-harness-minimalist-claude-code.md)
> - 现有三份专家包：[形包抽取专家 v2.3 ZIP](../experts/知识处理专家-方案C重构版-v2.3.zip) ｜ [客户抽取专家 ZIP](../experts/政府类投资可研项目客户信息输入抽取专家.expert.zip) ｜ [写作专家团 ZIP](../experts/政府投资类可研报告写作专家团.expert.zip)

---

<div style="color:#D83B2D">

## <span style="color:#D83B2D"><u>🔴 置顶：MVP 封板执行纲领与已开发前端影响评估（2026-12-17 定稿）</u></span>

> [!CAUTION]
> **<span style="color:#D83B2D">【封板声明】</span>**：本文档自 `v2.2` 起正式封板，**停止继续扩写架构章节**。下文第 1–13 章为完整全貌蓝图；**MVP 第一阶段研发必须严格按本纲领做减法执行**，先拿「亮马J学校第 5 章」真跑通 1 条端到端垂直切片，再按实测数据放开 V2 特性。

### 1. 四条不可妥协的根因拍板
1. **终结三库分裂，唯一物理真相源 = `project.db`（SQLite WAL）**：后文出现的 `报告上下文.db`、`state.json`、`bindings.json`、`export_snapshot.json` 统一收口为 **`project.db` 这一张物理库**，JSON/YAML 仅作为它的导入/导出视图，杜绝双源同步 Bug。
2. **遵循 *The Bitter Lesson*（钢铁 20% vs 可抛弃胶水 80%）**：
   - **重注永不过时的 20%（`core/`）**：确定性算账与断言（`dag_engine`）、溯源与差异账本、规范保鲜巡检（`norm_watcher`）、**历史退审理由图谱（`plugins/<id>/rejections.yaml`）**；
   - **隔离随时可删的 80%（`adapters/model_runtime/`）**：所有为迁就 DeepSeek Flash 写的波次拆解、防呆路由与重试胶水全部隔离在 `adapters/`，严禁污染 `core/`；单次写稿系统提示硬预算 **≤ 6,000 Token**。
3. **MVP 必做 vs V2 延后裁剪清单**：
   - **MVP 立刻落地**：`project.db` 唯一底座 + 1 个垂类插件（含 `pack.yaml` / `norms.yaml` / `rejections.yaml`）+ 外部 Excel/Word 差异比对与导出 + 双宿主门禁 `gate_cli.py` + 亮马J学校第 5 章真实 DeepSeek API 端到端垂直切片（实测 First-Pass 过关率）；
   - **明确延后至 V2**：情景沙盘多分支 UI（`scenarios`）、免登录微信审阅页（`share-review-link`）、多人并发软占用锁提示条、私有化 VPC 部署开关。
4. **产品北极星演进**：短期守住现有类 Word 富媒体编辑器体验；中长期把 200 页 Word 视为后台编译产物（Build Artifact），把「决策驾驶舱 + 甲方变更后果确认单 + 退审理由图谱」打造成核心商业壁垒。

### 2. 对「已开发前端」的影响评估与 API 兼容性清单（核心必读）

> **核心承诺：本次后端收敛与架构封板对已开发前端「零推倒、零破坏性变更」——现有页面布局、极简二态、4 类溯源、逐段锁定、12 个 `/` 命令与已有 REST API 契约全部向后兼容。**

| 调整项 | 对已开发前端的影响等级 | 具体说明与前端动作 |
| :--- | :---: | :--- |
| **1. 物理存储统一为 `project.db`** | **🟢 零改动（0 天）** | 纯后端内部收口，所有 REST API 路径与返回 JSON 结构保持 100% 不变。 |
| **2. `adapters/model_runtime/` 隔离 + `gate_cli.py` 双宿主门禁** | **🟢 零改动（0 天）** | 纯后端与 Agent 运行时改造，前端无感知。 |
| **3. 垂类插件化与判例参考双轨挂载（`plugins/<vertical-id>/` + 动态判例库 MCP）** | **🟢 极小（<1 小时）** | 仅在「新建项目」表单提供 `vertical_id` 下拉与可选的 `selected_case_ids[]`（历史判例选择）：① **有选定/命中动态判例库时**，写作 Agent 优先通过 MCP 按最小子章节颗粒度检索动态判例（参考关键内容、字数区间与文体措辞）；② **未建好判例库、未选择判例或无匹配判例时**，自动无缝回退挂载插件内置的静态 `ref_tree.json` 与整章 300 字静态标杆切片 `gold_snippets/chXX.md`（前端零破坏性改动，详见 §13.7）。 |
| **4. V2 延后项（情景沙盘 / 免登录审阅页 / 软占用锁）** | **🟡 仅隐藏入口（<1 小时）** | 若前端已画了相关占位按钮，用 Feature Flag（`ENABLE_V2_FEATURES=false`）默认隐藏；后端 `/state/commit` 仍默认走 `active_scenario="base"`，并发冲突直接返回 `HTTP 409` 由前端弹窗提示刷新即可。 |
| **5. 新增「📤 生成甲方变更后果确认单」** | **🟡 增量增强（0.5 天，非阻塞）** | **不改现有页面骨架，无需新后端接口**：在现有「差异确认台」与「改数预览弹窗」里加 1 个按钮，直接消费现有 `/state/simulate` 返回的 `blast_radius` 渲染 1 页 Markdown/长图供发微信给甲方确认。 |
| **6. 新增 `rejections.yaml` 退审雷区预警 & 2 轮止损状态** | **🟡 增量增强（0.5 天，非阻塞）** | **零新增状态色**：① 退审预警直接复用右侧「审校清单」列表，仅加 1 个 `🎯 历史高发退审` 徽章；② `post_submit_gate` 触发 2 轮止损或断言翻红的段落，直接映射到现有极简二态的 **🟠 待处理**（橙色边栏 + 展示报错原因）。 |
| **7. 决策驾驶舱默认首页（长期演进）** | **⚪ V2 可选（MVP 不动现有首页）** | MVP 继续保持现有「类 Word 编辑器」为主工作面，不打乱已开发前端进度；待 V2 再在顶部 Tab 最左侧平滑增加 1 个「决策总览」视图。 |
| **8. 透明思考步骤条（Visible Steps）** | **🟢 极小增量（0.5 天，非阻塞）** | **零新页面、复用现有生成状态区**：订阅后端 SSE `GET /jobs/{job_id}/stream`，将后台真实执行阶段（读参 → 校验强条 → MCP 检索 → 写稿 → 验账）实时渲染为可展开步骤条，替代干等转圈（详见 §13.6.1）。 |
| **9. 企业级零留存/脱敏安全盾牌（Security Shield）** | **🟢 极小增量（0.5 天，非阻塞）** | **零主区改动**：顶部工具栏右侧加 1 枚状态盾牌徽章，调用 `GET /security/status` 与 `/security/audit-logs`，点击滑出只读抽屉查看脱敏拦截记录与导出审计表（详见 §13.6.2）。 |
| **10. 原生文本型 PDF 的 BBox 同屏高亮对照** | **🟢 增量增强（1.5–2 天，非阻塞）** | **零主区改动、复用右侧「溯源依据」抽屉**：后端用 `PyMuPDF` 零 GPU 提取/秒算 `[0,1]` 相对坐标入 `source_spans`，前端在抽屉底部内嵌 `PDF.js + Canvas` 黄色高亮框居中定位；扫描件 OCR 坐标与纠偏仍留 Phase II（详见 §13.6.3）。 |
| **11. 20% 核心决策节点 80/20 双轨路由 + 退审红蓝微循环** | **🟢 零改动（0 天）** | 纯后端 `adapters/model_runtime` 路由与编排（全篇仅 8–12 个 `tier: core_decision` 节点直切 Reasoner 并结合 `rejections.yaml` 预封堵 3 条发改委质疑），结果复用现有右侧「审校清单」展示（详见 §13.6.4）。 |

</div>

---

## 0. 先看懂全貌：Writing Harness 整体结构与现有双专家 ZIP 评论

### 0.1 什么是 Writing Harness？（为什么写 200 页可研不能只靠聊天框）

写一份政府投资可行性研究报告（动辄 200+ 页、涉及 50+ 份标准与政策、历时 1–2 个月、客户反复改需求和补文件）有 4 个靠“纯聊天 AI”绝对解决不了的死穴：
1. **数字前后打架**（第 1 章写 2.32 亿，第 10 章串成旧项目的 1.60 亿；第 3 章写 1080 人，第 5 章写成 1020 人）；
2. **缺资料爱瞎编**（没拿到地勘报告就编地基承载力，或者留下一堆 `XXXX 万元`）；
3. **改一处漏十处**（客户把 36 班改 48 班、或评审纪要调增投资，建筑、给排水、暖通、造价、结论全要跟着变）；
4. **人工润色被 AI 冲掉**（总工辛辛苦苦改完的段落，AI 重跑一次又覆盖了）。

**Writing Harness（写作工程底座）** 的本质，就是把 **“AI 写作”变成一套有唯一数据底座、有确定性算账、有强制防错护栏、有人机共编界面的工程系统**。它自上而下分为 **4 层**：

```mermaid
flowchart TB
    L1["① 前端人机共编工作台（类 Word A4 富媒体编辑器 + 右侧 AI 副驾 + 12 个 / 命令）<br/>• 项目文件树与新旧差异裁决台 · 极简二态（🟠待处理 / 🔵已成稿）· 人工 🔒 锁定 · 红绿修订建议"]
    L2["② 唯一真相源与确定性引擎（绝不让大模型心算与猜数）<br/>• 报告上下文.db（slots / blanks / file_intake_diffs / interface_contracts）<br/>• calc.py（0.1s 重算容积率/人防/投资）· verify.py（V1–V10 硬伤机检：脏词/XXXX/废止标/打架）"]
    L3["③ 双专家协作引擎（上游抽准 + 中下游写审隔离）<br/>• 上游：客户信息输入抽取专家（按形包逐槽抽取 + 冲突并列 + 公开标准/政策 Web 补全）<br/>• 中下游：可研写作专家团（DeepSeek Flash 分波次写稿 + Reasoner 独立盲审 + 可复用审校清单）"]
    L4["④ 三源外部依据库与行业资产包（单垂类 MVP → 多行业平台）<br/>• 系统预设知识库（50+ 现行标准与政策）+ 用户上传红头文件（最高优）+ Web 实时检索<br/>• packs/<行业>/（形包、强条清单、算式模板、Word 样式，换行业零改底座）"]

    L1 <--> L2
    L2 <--> L3
    L3 <--> L4
```

**一句话理解它的工作方式**：
客户上传文件 → **上游抽取专家**按槽位抽数并与历史文件做 Diff → **人拍板确认** → 写入 **唯一真相源 + `calc.py` 0.1s 重算** → **中下游写作专家团**有据一步成稿、缺料诚实留白、人工锁定段不覆盖 → **统一审校台**扫除硬伤与专家质疑 → 导出报批 Word。

---

### 0.2 对团队现有 2 份专家 ZIP 包的客观评论（为什么直接复用而非重做）

我们对团队已有的两份 WorkDSH 专家包进行了逐行解包审计，结论是：**两份包的领域工程底子都非常厚（80–90 分），已构成“上游抽取 + 中下游写审”的完整双核，绝不需要推倒重来，只需针对 DeepSeek Flash 与前端交互做精准补强。**

#### ① 评论：[政府类投资可研项目客户信息输入抽取专家.expert.zip](../experts/政府类投资可研项目客户信息输入抽取专家.expert.zip)（综合评价：88 分）
- **做得极好的地方**：
  1. **槽位驱动、铁面守界**：严格按冻结的 `形包-抽取.yaml` 逐槽抽进 `报告上下文.db`，不写正文、不判 PASS/FAIL、**不编数**、**多来源冲突只并列 `candidates[]` 交人拍板**；
  2. **历史参考报告物理隔离**：明确禁止历史案例进入抽取，从源头杜绝“把老项目 13,928m² 串进新报告”；
  3. **Web 检索红线极其专业（第十七节）**：明确 `客户资料 → 项目库 → 标准库 → 公开 Web → gap` 顺序，严禁用 Web 补客户事实、严禁泄露项目名、搜索摘要不算证据必须抓逐字原文 + hash；
  4. **自带代码级自查循环**：配了 `gen/extract_selfcheck.py`（X1–X7）与 2 轮无改善止损机制，并消费写作侧回流的 `W-` 缺口队列。
- **存在的 3 个短板（需微调）**：
  1. **v1 / v2 口径混写残留**：第十六节已升级为 `slot / fusion.json / gap / na`，但第三～七节仍残留旧版 `block_id / submit_block / not_found / pending`，DeepSeek Flash 容易字段漂移；
  2. **缺少按“新上传文件”聚合的差异视图**：目前按槽位输出冲突，需加一层按 `file_id` 聚合的 `file_intake_diffs`，才能直接喂给前端「单文件差异确认台」；
  3. **让大模型自己立式算派生值**：文档自曝曾踩过“漏除 100 差百倍”的坑，高频工程公式必须移交给确定性 `calc.py`。

#### ② 评论：[政府投资类可研报告写作专家团.expert.zip](../experts/政府投资类可研报告写作专家团.expert.zip)（综合评价：82 分）
- **做得极好的地方**：
  1. **严格的 4 角色权限隔离**：`lead`（调度/论证计划，不写不判）、`chapter-writer`（通用写手按 `skills/index.yaml` 路由 10 章，不自审）、`qa-selfcheck`（只跑机检不判生死）、`audit-reviewer`（禁读评分脚本与修复记录，独立盲审）；
  2. **人工修改保护意识强**：已有 `propose_patch` 保护 `human-owned` 段落的契约、3 轮止损与《错误模式库》。
- **存在的 4 个短板（必须结合方案 C 瘦身补强）**：
  1. **10 阶段流程对 DeepSeek Flash 过长**：`wf-chapter` 串了 10 步，Flash 来回传话易丢状态 → 方案 C 将确定性机检（`selfcheck + precheck + readiness`）合并进 `submit_draft` 一条命令，压缩为 4 阶段；
  2. **缺少独立抽取层与增量文件差异流**：原包假设上游 `_pipeline/` 已就绪，需与上面的抽取专家包正式接通；
  3. **`agents/lead.md` 存在串台 Bug**：主理人文档里混入了 `chapter-writer` 的边界段落，上线前须清理；
  4. **缺少面向真实草稿的硬伤拦截与跨专业接口单**：真实 221 页可研里常见的“学校报告混入医院/病房脏词”、“`XXXX` 占位符”、“废止旧国标”、“暖通与电气负荷打架”，需在 `verify.py` 补 V8–V10 与 `interface_contracts`。

> **总评一句话**：把这 **2 份 ZIP** 接入 **方案 C（外重内轻底座 + 极简二态工作台）**，就是 **“保留你们最值钱的领域契约与隔离思想，用确定性 Python 替 DeepSeek Flash 扛下算账、机检和调度，再用苹果级磨砂玻璃富媒体编辑器让人机协作顺滑到极致”**。

---

## 1. 三种架构模式全景对比

| 维度 | 方案 A：强编排模式 | 方案 B：极简原生模式 v2 | **方案 C：外重内轻融合模式（推荐）** |
| :--- | :--- | :--- | :--- |
| **核心假设** | 中小模型，靠固定多 Agent 流水线 + DAG 扶稳 | 顶级旗舰模型，靠单主循环 + `Bash/rg` 自主规划 | **DeepSeek Flash（90%）+ 强模型兜底（10%）+ 确定性外框 + 极简内核** |
| **跨章调度** | 显式多阶段固定流水线 | 自由推进 | **双契约冻结（`facts.yaml` + `section_contract.yaml`）+ 3 波次（Wave 1→2→3）调度** |
| **单章执行** | 4 个固定 Subagent 传 `brief.json` | 1 个开放主循环 + 临时 `Explore` | **确定性上下文装配器（≤32K）+ 单章 Flash 循环 + 强条预注入 + 临时 `Explore`** |
| **标准库访问** | SQLite FTS5 + 向量 + 5 个 MCP Tools | 标准编译成文件树 + `rg` / `cat` | **L1 高频强条预装（≤1.5KB/章）+ L2 2-Tool MCP 按需检索 JSONL**（见 §13.5） |
| **数值与联动** | 手写 4 层语义 DAG + 变更分类器 | `facts.yaml` + `calc.py` + `xref_index.json` | **`facts.yaml` + `calc.py` + `xref_index.json`**（0.1s 确定性重算，绝不让 Flash 心算） |
| **防幻觉与质检** | 事前 3 层漏斗 + 独立盲审 | Hook 强制 `verify`（V1–V7）+ 盲重推 + 蜕变测试 | **Hook 强制 `verify`（V1–V7）+ 自愈第 3 轮自动升级强模型 + 强条盲重推** |
| **人机交互** | Gate 1/2/3 审批流 + 钉钉/飞书 | `git diff` + `@agent` 批注 | **内核 Git + 外衣企业化**（Word 只收批注、风险分级审校简报、客户提资单） |
| **多行业扩展** | 第一天建完整插件体系（偏重） | 靠 `examples/` + `CLAUDE.md`（难规模化） | **目录物理隔离（`core/` vs `packs/<industry>/`）**：MVP 不写插件市场，第 2 个行业零重构接入 |

---

## 2. 方案 C 总体架构（外重内轻）

```text
┌──────────────────────────────────────────────────────────────────────────┐
│  【宏观外层：确定性骨架 + 企业级交付外衣】（补齐 Flash 长程规划短板）      │
│  • 1. 行业包声明：packs/<industry>/pack.yaml（章节依赖、强条、计算、模板）│
│  • 2. 双契约冻结：facts.yaml + calc.py（数值） + section_contract.yaml   │
│  • 3. 3 波次调度器（core/wave_runner.py）：Wave 1 → Wave 2 → Wave 3      │
│  • 4. 确定性上下文装配器（≤28K Budget）：强制预注入本章强条与 1 份范例    │
│  • 5. 企业交付外衣：风险分级审校简报 + 客户提资单 + Word 只收批注回读     │
└────────────────────────────────────┬─────────────────────────────────────┘
                                     ▼
┌──────────────────────────────────────────────────────────────────────────┐
│  【微观内核：纯极简执行 + 铁面校验】（释放 Flash 极速与低成本优势）       │
│  • 1. 标准文件树（standards/）+ rg/cat（无 SQLite/向量检索服务）         │
│  • 2. 单章轻量循环（DeepSeek Flash）+ 按需临时 Explore Subagent          │
│  • 3. 编译期倒排索引（build/xref_index.json）+ 0.1s 确定性重算           │
│  • 4. Hook 强制 verify（V1–V7，三段式报错自愈，第3轮自动升级强模型）      │
│  • 5. 10% 关键节点强模型路由（model_router.yaml）：强条盲重推与冲突裁决  │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 3. 平台目录物理隔离设计（单垂类 MVP → 多行业平台零重构）

MVP 阶段**不写任何插件市场代码**，但从第一天就按 `core/` 与 `packs/` 物理隔离：

```text
writing-harness-platform/
├── core/                               # 【通用底座 · 100% 跨行业复用，严禁硬编码行业逻辑】
│   ├── model_router.yaml               # 双模型路由策略（Flash 90% + Reasoner 10%）
│   ├── std_export.py                   # 标准 JSONL → Markdown 文件树编译器
│   ├── context_assembler.py            # 确定性上下文装配器（严控 ≤28K Token + 强条预注入）
│   ├── wave_runner.py                  # 3 波次调度器（按 pack.yaml 自动分波次并行）
│   ├── verify.py                       # 确定性校验器（V1–V7 + 三段式机器可读报错）
│   ├── xref.py                         # 编译期正则扫描生成 build/xref_index.json
│   ├── builder.py                      # Jinja2 渲染 + Pandoc Word + 提资单 + 审校简报
│   └── import_comments.py              # Word 批注导入 → <!-- @agent -->
│
├── packs/                              # 【行业资产包 · 新增行业只需新增目录】
│   ├── edu-school/                     # [MVP 第1个垂类] 中小学/高校可研
│   │   ├── pack.yaml                   # 行业契约：标准清单、Wave 依赖、章节→强条映射
│   │   ├── CLAUDE.md                   # 本行业写作约定
│   │   ├── calc_template.py            # 面积定额 / 可比容积率 / 投资估算计算模板
│   │   ├── mandatory_official.yaml     # 官方强条清单（人工维护，防自动抽取误标）
│   │   ├── examples/                   # 2–3 份通过评审的脱敏范例（ch01.md..ch10.md）
│   │   ├── review_cases/               # 本行业历史专家评审意见回归集
│   │   └── reference.docx              # 政府报批 Word 样式模板
│   ├── hospital/                       # [未来扩展] 医院可研包（复用 100% core/）
│   └── industrial-park/                # [未来扩展] 产业园可研包（复用 100% core/）
│
└── projects/                           # 【项目实例 · 每个项目独立 Git 仓库】
    └── 2026-hz-no1-school/
        ├── project.yaml                # 仅 3 行：声明绑定 pack: edu-school 与项目元数据
        ├── inputs/                     # 客户原始文件（只读）
        ├── facts.yaml                  # 本项目原始事实单源
        ├── section_contract.yaml       # 本项目跨章方案契约
        ├── calc.py                     # 从 pack 复制并按本项目微调的计算脚本
        ├── decisions.log               # 客户决策事件日志
        ├── sources/                    # web_evidence.yaml + kb_evidence.yaml
        ├── drafts/                     # ch01.md..ch10.md
        └── build/                      # computed.json + xref_index.json + tables/ + report.docx
```

---

## 4. 核心工程契约设计（研发可直接照此编码）

### 4.1 行业包契约：`packs/edu-school/pack.yaml`

`core/wave_runner.py` 与 `core/context_assembler.py` **完全由 `pack.yaml` 驱动**，不写死任何章节名或规范号：

```yaml
pack_id: "edu-school"
display_name: "中小学及高校教育建筑可行性研究报告"
outline_standard: "发改投资规〔2023〕304号"
default_standards:
  - code: "GB 50099-2011"
    mandatory_file: "mandatory_official.yaml"
  - code: "建标 156-2016"

waves:
  - wave: 1
    name: "基础方案层"
    chapters: ["ch02_background", "ch03_demand", "ch04_site", "ch05_scheme"]
    post_wave_hook: "sync_facts_and_recalc"   # 若 ch05 细化出新工程量，回写 facts.yaml 并重跑 calc.py
  - wave: 2
    name: "测算与评估层"
    depends_on_waves: [1]
    chapters: ["ch06_operation", "ch07_finance", "ch08_impact", "ch09_risk"]
  - wave: 3
    name: "总纲收口层"
    depends_on_waves: [1, 2]
    chapters: ["ch01_overview", "ch10_conclusion"]

chapter_specs:
  ch05_scheme:
    title: "第五章 建设方案"
    example_file: "examples/ch05_scheme.md"
    required_clauses:                         # 确定性预注入，绝不赌 Flash 自己记得搜
      - "GB50099-2011#4.3.2"
      - "GB50099-2011#5.1.16"
      - "GB50099-2011#5.3.2"
      - "GB50099-2011#5.3.25"
    required_tables: ["build/tables/tech_econ_summary.md"]
    context_token_budget: 28000
```

### 4.2 跨章接口契约：`section_contract.yaml`

解决“各章之间有论证、方案、复用和引用依赖”的核心文件——**类似软件工程的 `.h` 头文件，先定死各章核心方案接口，再按 Wave 并行写实现**：

```yaml
contract_version: "1.0"
frozen_at: "2026-12-11T17:30:00+08:00"

scale_anchor:
  summary: "36班完全中学，在校生 {{ computed.total_students }} 人，地上建面 {{ facts.above_ground_area }} m²"
  owner_chapter: "ch03_demand"

technical_decisions:
  structure_system: "钢筋混凝土框架结构，抗震设防烈度7度"
  building_floors: "待定（MISSING，暂按资料不足处理）"
  green_building: "二星级绿色建筑"
  hvac_scheme: "空气源热泵 + 分体多联机"
  owner_chapter: "ch05_scheme"

investment_and_schedule:
  construction_period_months: 24
  funding_source: "市级财政全额拨款"
  owner_chapter: "ch07_finance"

cross_chapter_refs:
  - from: "ch07_finance"
    to: "ch05_scheme"
    topic: "主要工程量与设备清单"
  - from: "ch09_risk"
    to: "ch05_scheme"
    topic: "教学楼层数未定导致的合规不确定性"
```

### 4.3 确定性上下文装配器（`core/context_assembler.py`）— 专治 DeepSeek Flash 短板

DeepSeek Flash 上下文过长时会注意力稀释、忘记规则，因此 `context_assembler.py` 为每章组装**固定顺序（命中提示缓存）且严格 ≤ 28K Tokens** 的输入包：

| 槽位顺序（前 3 项固定以命中 Prompt Cache） | 来源文件 | Token 上限 | 作用 |
| :--- | :--- | :--- | :--- |
| 1. 写作宪章 | `packs/<id>/CLAUDE.md` | ≤ 1,200 | 固定红线与输出格式 |
| 2. 项目事实与派生值 | `facts.yaml` + `build/computed.json` | ≤ 3,500 | 唯一真相源 |
| 3. 跨章方案契约 | `section_contract.yaml` | ≤ 1,500 | 锁定与其他章节的接口口径 |
| 4. **本章强条原文（强制预注入）** | `pack.yaml` 指定条款的 `standards/*.md` | ≤ 6,500 | **直接喂给 Flash，彻底消除漏查强条** |
| 5. **本节判例 Few-Shot 参考（动态 MCP 优先 → 静态内置兜底）** | 优先调动态判例库 MCP（最小子节三维契约）；未连接/未命中时自动回退插件内置 `ref_tree.json` + `gold_snippets/chXX.md` | ≤ 6,000 | **动态有判例用子节精准 Few-Shot（关键内容+字数+文体），无判例用静态预置切片保底** |
| 6. 本章已清洗外部证据 | `sources/web_evidence.yaml` + `kb_evidence.yaml` | ≤ 3,000 | 仅注入与本章相关的 Tier 2–4 摘录 |
| 7. 预留工作区 | 模型输出 + ≤3 轮 `verify` 报错自愈 | ~ 6,300 | 保证整章执行始终在 32K 黄金窗口内 |

### 4.4 双模型路由配置：`core/model_router.yaml`

90% 常规任务用 **DeepSeek Flash** 控成本提速度，10% 高风险推理节点自动路由到强推理模型（`deepseek-reasoner`），随时可配置切换：

```yaml
models:
  fast:
    provider: "deepseek"
    model: "deepseek-flash"
    temperature: 0.2
  strong:
    provider: "deepseek"
    model: "deepseek-reasoner"
    temperature: 0.1

routing:
  explore_pdf_and_web: "fast"
  chapter_drafting: "fast"
  verify_self_heal_round_1_2: "fast"
  verify_self_heal_round_3: "strong"        # Flash 连续 2 轮修不好，第 3 轮自动升级强模型
  blind_rederive_mandatory: "strong"        # 强条结论盲重推固定走强模型
  conflict_adjudication: "strong"           # 重大合规冲突与方案建议走强模型
  review_cases_llm_judge: "strong"          # 历史专家评审意见回归判分
  data_request_and_brief: "fast"
```

### 4.5 面向 DeepSeek Flash 的“三段式机器可读报错”（`core/verify.py`）

轻量模型面对模糊报错容易越改越乱，`verify.py`（复用方案 B 的 V1–V7 算法）的每条报错必须严格输出**位置 + 原因 + 精确动作**：

```text
[ERROR][V2] drafts/ch05_scheme.md:78
  原因: 检测到硬编码派生数字 "28000m²"
  动作: 请将该处替换为 "{{ facts.above_ground_area }} m²"，严禁手写具体数值

[ERROR][V1] drafts/ch05_scheme.md:42
  原因: 引文摘录与 standards/GB50099-2011/4.3.2.md 原文不匹配
  动作: 请先运行 `cat standards/GB50099-2011/4.3.2.md`，复制原文中连续 ≥8 字替换引号内摘录

[ERROR][V3] drafts/ch05_scheme.md:91
  原因: deps=facts.teaching_building_floors 当前为 MISSING，但 verdict 写为 "符合"
  动作: 请将 verdict 的 result 改为 "资料不足"，并删除正文中的肯定性合规结论
```

**自愈与升级状态机**：
- Round 1 & 2：`deepseek-flash` 按三段式报错定向 `Edit`；
- Round 3：若仍有 Error，自动切换 `deepseek-reasoner` 修复；
- Round 3 仍失败：写入 `build/escalation.md`（列出剩余错误与前 3 轮修改记录）并优雅放行交人工处理，绝不死循环。

### 4.6 局部修改 → 全局联动执行流（方案 C 完整闭环）

1. **入口统一**：客户新指令先入 `decisions.log`；客户 Word 意见统一通过 `import_comments.py`（只收批注、不收修订）转为 `<!-- @agent -->`；
2. **改事实 + 0.1s 重算**：更新 `facts.yaml` → 跑 `python calc.py` 刷新 `build/computed.json` 与 `build/tables/*.md`；
3. **查倒排表 + 最小修补**：扫描 `build/xref_index.json`：
   - 纯数字引用（`variable_refs`）：重新渲染即更新，**0 次 LLM 调用**；
   - 受影响的论证与 `verdict` 段落（通常 5–15 处）：仅把对应段落 + 新 `computed.json` 交给 `deepseek-flash` 做局部 `Edit`；
   - **单元格/段落级锁定 + 红绿建议态**：凡人工确认或修改过的事实单元格与正文段落自动上锁（`owner="human"` / `<!-- lock:user-edited -->`），AI 推演出的联动修改一律以**建议态（Suggestion Diff）**浮现，人点“接受”才生效，严禁静默覆盖。
4. **强条复检 + 简报交付**：涉及强条 `verdict` 变更时，自动触发 `deepseek-reasoner` 盲重推一次；最后跑 `builder.py` 输出风险分级审校简报 `build/review_brief.md` 与新版 `build/report.docx`。

---

## 5. 从单垂类 MVP 扩展到第 2 个行业的 6 步标准 SOP

当团队准备从 `edu-school` 扩展到第 2 个行业（如 `packs/hospital/`）时，`core/` 代码 **0 行修改**，业务与研发只需完成 6 个文件：

1. 将新行业的技术标准 JSONL 包跑一遍 `python core/std_export.py` 输出到标准树；
2. 人工核对并填写 `packs/hospital/mandatory_official.yaml`；
3. 编写 `packs/hospital/calc_template.py`（床均面积、门诊急诊配比、医疗专项投资估算等）；
4. 放入 2–3 份脱敏的优质医院可研到 `packs/hospital/examples/`；
5. 录入首批 20–30 条医院可研专家评审意见到 `packs/hospital/review_cases/`；
6. 配置 `packs/hospital/pack.yaml` 与政府报批样式 `reference.docx` → 即可上线。

---

## 6. 方案 C 专属验收标准（AT-C1 ~ AT-C6）

除继承方案 B 的 V1–V7 校验测试外，方案 C 交付必须通过以下 6 条平台与模型适配验收：

| 编号 | 测试内容 | 验收通过条件 |
| :--- | :--- | :--- |
| **AT-C1 上下文预算** | 运行 `context_assembler.py` 装配 `ch05_scheme` | 装配后总 Token ≤ 28,000，且前 3 项前缀字节级稳定（可命中 Prompt Cache），`pack.yaml` 声明的 4 条强条 100% 在上下文中 |
| **AT-C2 波次依赖门禁** | 运行 `wave_runner.py` 执行全篇生成 | Wave 2 必须在 Wave 1 全部通过 `verify` 且 `calc.py` 重算完成后才启动；Wave 3 必须在 Wave 1–2 完成后才启动 |
| **AT-C3 失败自动升级** | 故意构造一条 Flash 连续 2 轮无法修复的冲突报错 | 第 3 轮日志明确记录路由切换至 `strong`（`deepseek-reasoner`）；若第 3 轮仍失败，生成 `build/escalation.md` 并退出 |
| **AT-C4 强条盲重推** | 修改 `teaching_building_floors = 6`，草稿故意写“符合” | 盲重推（独立上下文 + `strong` 模型）输出“不符合”，并在 `build/review_brief.md` 第 1 位标红预警 |
| **AT-C5 全局联动零漏改** | 将 `class_count` 从 36 改为 48 | `calc.py` + `xref_index.json` 在 1 秒内标出全部受影响行；渲染成品中零残留旧值 `1800` 或 `15.56` |
| **AT-C6 零改底座切行业** | 新建最小化测试包 `packs/demo-park/` 绑定新项目 | 不修改 `core/` 任何一行代码，完整跑通 `std_export → wave_runner → verify → builder` 闭环 |


---

## 10. 方案 C 底座与前端交互能力双向对齐（缺口补齐与能力倒推）

为确保前端工作台（[writing-harness-workspace.html](./writing-harness-workspace.html)）的每一个交互都有真实的方案 C 底座契约支撑，本节做两件事：**① 核查并补齐方案 C 原有 3 处底座缺口**；**② 基于方案 C 底座倒推前端可落地的功能清单与单页三色触发机制**。

### 10.1 方案 C 原有缺口补齐（3 项新增底座契约）

| 序号 | 前端真实诉求 | 原方案 C 缺口 | 方案 C 补齐设计 |
| :--- | :--- | :--- | :--- |
| **补齐 1** | **项目文件树 + 新文件抽取与历史差异裁决台**（新资料不能静默覆盖报告） | 原方案仅定义“上传文件 → 写入 `slots`”，缺少新旧文件对比与人工拍板闸门 | 在 `报告上下文.db` 新增暂存表 **`file_intake_diffs`**（`file_id, folder_cat, slot_key, old_val, old_file, new_val, page, quote, diff_kind[FILL_BLANK/CONFLICT/UNCHANGED], decision[adopt/keep/ask_client]`）。新文件解析后只入暂存表，经人/甲方裁决后才正式写入 `slots` 并标记旧文件 `superseded` |
| **补齐 2** | **外部依据库不止“技术标准”，还包含“政策文件与地方导则”** | 原 `std_query` 仅面向 GB/JGJ 技术标准切片 | 扩展 L1/L2 索引为**三元外部依据库**（`ref_type: standard | policy | local`），统一纳入国家政策（如发改投资规〔2023〕304号、国务院令744号）、专项补助政策（如京发改〔2023〕1309号）与地方条例导则，沿用同一 `ref_id` 锚点协议 |
| **补齐 3** | **单页三色同屏（告别割裂的“骨架/核心/终稿”三视图切换）** | 原方案把 3 态定义在章节级，用户须来回切 Tab | 下沉为 **Block 级 `stage` 属性**（`skel` 陶土橙留白 / `core` 曜石黑核心初稿 / `full` 雾蓝灰完整定稿）+ `ref_ids[]` 数组，支持**同一张 A4 纸上三色共存、按段触发升级、按规范/政策标签高亮聚焦** |

### 10.2 三阶段（骨架留白 → 核心初稿 → 完整定稿）如何自然触发？

不要求用户记流程或切模式，所有阶段流转均由**真实业务动作直接触发**：

1. **创建项目 / 选定领域包 → 自动生成「陶土橙 · 骨架留白」**：系统按 `304号大纲 + packs/<领域>/` 预设各节必要槽位，有资料的段落直接生成「核心初稿」，缺资料的段落自动落为**陶土橙留白块**并同步写入《客户提资单》。
2. **补传文件并裁决差异 / 手工补录参数 → 自动触发「骨架留白 → 核心初稿」**：在左侧项目文件树导入新文件（如《正式地勘报告》或《专家评审纪要》）并点「确认裁决并填充」，系统 0.1s 重跑 `calc.py`，原陶土橙留白块自动转为有据可查的**曜石黑核心初稿**（或以红绿修订卡提示）。
3. **点击段内 `✨ 扩写本段` 或页顶 `✨ 一键扩写全部核心段` → 触发「核心初稿 → 完整定稿」**：调用 DeepSeek Flash 结合 L1/L2 规范政策与已锁定的 `slots` 补全详表、设备参数与合规论证，经 `submit_draft` 7 项硬门禁通过后转为**雾蓝灰完整定稿**；人工润色后自动标为 `🔒 人工已锁定`。

### 10.3 基于方案 C 底座倒推前端可落地功能清单

| 方案 C 底座能力 | 倒推出的前端原生功能（零跳转、易懂词） |
| :--- | :--- |
| **`file_intake_diffs` + `inputs/` 目录** | 左侧「项目文件」树（文件夹→文件→差异徽章）+ 点击文件弹出「抽取清单与历史差异确认台」 |
| **`报告上下文.db`（`slots` + `human-owned`）** | 「项目参数表」视图 + 正文顶部可折叠「⊞ 参数对照条」+ 点击蓝色参数芯片弹出「就地微编辑气泡」+ 单元格/段落 🔒 锁定 |
| **`calc.py` 确定性计算引擎** | 顶部常驻「核心指标体征条」+ 改一处 0.1s 全篇正文芯片、附表与投资估算表自动重算 |
| **Block 级 `stage` + `ref_ids[]`** | 类 Word A4 富媒体编辑器（格式工具栏/插图/插表/修订模式）+ **单页三色同屏筛选** + **「按依据聚焦」规范/政策透镜栏**（点不同标准高亮对应段落并展开原文） |
| **三元外部依据库（L1 + L2 `std_query`）** | 「规范与政策」库（按技术标准/政策文件/地方导则筛选）+ 正文内 `⌘K` 浮层查标并一键插入引文 |
| **三波次 + `submit_draft` 7 门禁 + Reasoner 盲审** | 「生成进度」看板 + 右侧「合规核查」抽屉（7 项硬门禁状态 + 独立复核结论）+ 客户提资单 & 报批 Word 一键导出 |

### 10.4 经评审收敛后的 3 项最终 Must-Have（零冗余补齐）

经与真实 221 页可研稿件交叉验证，剔除锦上添花功能（如多分支沙盘、外网微门户、PPT 自动派生，均后置至 V2），仅将以下 **3 项不可替代的 Must-Have** 补齐进方案 C 底座：

1. **统一审校台（内嵌硬伤拦截 + 可自定义复用的专家审校清单）**
   - **底层 V8–V10 确定性硬伤门禁（`verify.py`，0 模型成本）**：内嵌于 `submit_draft` 并在全篇合拢/人工改稿后支持一键复扫，专杀真实可研 5 大翻车点——① 行业违禁脏词（`industry_forbidden_terms.yaml`，拦截学校报告混入“医院/病房”）；② `XX/XXXX` 占位符清零；③ 废止标准自动升级映射（如 `GBJ50015-2003 → GB 55xxx`）；④ 图/表交叉引用断链修复；⑤ 跨章口径打架（如 `1020人 vs 1080人`）。
   - **可沉淀的专家审校清单（`packs/<领域>/review_rubric.yaml`）**：复用 Reasoner 10% 独立盲审通道；支持总工用自然语言随时追加审校问题，AI 定向查全篇并给出补强建议，点击 **`★ 存为团队常驻项`** 自动回写领域包，实现下个项目自动复用。
2. **「规范与政策」三源合一自动检索（告别硬编码政策规则）**
   - 不维护脆性的 `policy_triggers.yaml` 硬编码规则，改为**三源合一**：① 系统预设本地知识库（L1/L2）；② 用户自行上传的区级/专项政策文件（最高优先级）；③ **Search Agent Web 实时检索**（按项目画像 `地区 + 行业 + 规模/能源特征` 自动触发，命中最新强标与财政补助政策如 `京发改〔2023〕1309号` 30% 补助，附上官方来源由总工勾选确认后纳入本项目依据）。
3. **跨专业接口条件单（`报告上下文.db` 新增 `interface_contracts` 表）**
   - 记录上游专业共享参数变更（如暖通 5.2.7 地源热泵负荷 `414kW → 502kW`）对下游专业（电气 5.2.8 变压器容量 / 造价）的影响，自动在下游章节挂出待复核提醒条，签认即闭环。

### 10.5 极简二态收口与 `/` 快捷命令体系（最终定稿）

1. **砍掉「核心初稿」中间态，收敛为极简二态**：
   - 资料齐备的段落直接一步生成可报批完整正文与详表（**🔵 雾蓝灰 · 已成稿**，人工润色后加 🔒 锁定）；
   - 缺资料、新旧文件冲突或跨专业待签认的段落标为 **🟠 陶土橙 · 待处理**；
   - 总工只需“清零全部橙色块即可报批”，按需精简或展开统一由 `/精简`、`/展开` 局部触发。
2. **编辑器与副驾统一的 12 个 `/` 快捷命令（借鉴法律 AI）**：
   - **取证与查依据**：`/查依据`（三源检索插入引文）、`/核现行`（废止标准升级 `GB 55xxx`）、`/查出处`（精确溯源原件页码/公式）；
   - **控口径与算账**：`/插参数`（绑定单源参数芯片）、`/比差异`（新旧文件红线比对）、`/重算`（`calc.py` 0.1s 重算）；
   - **写作与保护**：`/留白`（诚实留白并同步提资单）、`/精简` & `/展开`（段级摘要/详表切换）、`/锁定`（`human-owned` 防覆盖）；
   - **审校与协同**：`/审校`（统一审校台：硬伤机检 + 可沉淀专家清单）、`/提资单`（客户补充提资与确认单）、`/接口单`（跨专业参数变更条件单）。

### 10.6 全链路「溯源依据」面板（4 类覆盖 + 逐级向上钻取）

右侧「溯源依据」面板不局限于“查规范原文”，而是覆盖可研报告中全部 **4 类可溯源对象**，并与方案 C 底层单源数据一一绑定：

| 溯源类型 | 对应后端单源 | 面板展示内容 | 向上钻取 / 原地操作 |
| :--- | :--- | :--- | :--- |
| **📄 数字溯源**<br>（客户文件输入） | `facts.json` + `file_intake_diffs` | 客户原件文件名、页码、逐字摘录、多轮文件变更记录（旧值→新值）与锁定状态 | 原地修改数值触发全篇联动重算、上锁/解锁 |
| **🧮 公式溯源**<br>（推导与计算值） | `calc.py` 元数据与依赖图 | 计算公式、实时代入数值、上游输入项列表、公式所依据的国家/地方标准、达标校验 | 点击任意上游输入项继续向上溯源至客户原件；点击标准徽章跳转至约束原文 |
| **📏 约束溯源**<br>（标准与政策硬杠） | 三源依据库（国标 JSONL / 上传政策 / Web） | 规范号/文号、效力级别、渠道来源、完整条文原文、本项目合规校核结论 | 一键插入引文；联动「§ 依据透镜」高亮受该约束影响的全篇段落 |
| **📝 其他溯源**<br>（跨专业签认 / 人工定稿） | 跨专业签认台账 + 逐段锁定日志 | 提出专业→接收专业签认状态（如暖通 `502kW` → 电气 `4000kVA`）、人工润色锁定段记录 | 一键执行专业签认或定位至锁定段落 |


---

## 11. 现有双专家 ZIP 资产盘点与方案 C 融合架构

项目仓库已同步纳入两份核心 WorkDSH 专家包，完整构成「上游抽取 + 中下游写审」的双专家底座：

| 专家包（仓库路径） | 定位 | 核心构成 | 声明依赖 Skill 数 |
| :--- | :--- | :--- | :--- |
| [政府类投资可研项目客户信息输入抽取专家.expert.zip](../experts/政府类投资可研项目客户信息输入抽取专家.expert.zip) | **上游资料入库与逐槽抽取专家**（`client-input-extraction`） | 单专家（`agents/expert.md`，第〇～十七节完整契约；与 `client-input-extraction.json` 核心正文完全一致） | 11 个（`document-parsing`、`fact/evidence/conflict-detection`、`gov-feasibility-304` 等） |
| [政府投资类可研报告写作专家团.expert.zip](../experts/政府投资类可研报告写作专家团.expert.zip) | **中下游写审专家团**（`wf-chapter` / `wf-audit-only`） | 4 角色隔离（`lead`、`chapter-writer`、`qa-selfcheck`、`audit-reviewer`） | 18 个（`writing-core`、`ch01`–`ch10`、`argument-brief/revision`、`report-readiness-check` 等） |

### 11.1 双专家在方案 C 中的端到端衔接

```text
客户多轮上传文件（PDF/Word/纪要）
       │
       ▼
【上游】client-input-extraction.expert.zip
  ├─ 按冻结《形包-抽取.yaml》逐槽定向抽取（绝不写正文、绝不裁决冲突、隔离历史参考报告）
  ├─ 按序闭合缺口：客户资料 → 项目库 → 标准库 → 公开 Web（仅限公开标准/政策/数据）→ gap
  ├─ 运行 gen/extract_selfcheck.py（X1–X7）自查自修，2 轮无改善止损转 blocked
  └─ 写入 报告上下文.db（slots / facts / fact_locations / blanks）+ 按 file_id 聚合 file_intake_diffs
       │
       ▼  （前端「项目文件树 → 差异确认台」由人/甲方拍板裁决）
【确定性底座】calc.py（0.1s 精准重算容积率 / 9%人防 / 5%预备费 / 总投资）
       │
       ▼
【中下游】政府投资类可研报告写作专家团.expert.zip（方案 C 瘦身版）
  ├─ 三波次并行写稿（DeepSeek Flash 90%），有据一步成稿，缺料诚实留白并向抽取侧发 W- 回流信号
  ├─ submit_draft 内嵌硬门禁 V1–V10（含脏词/XXXX/废止标/断链/跨章打架）
  └─ 独立盲审（DeepSeek Reasoner 10%）+ 可沉淀复用《专家审校清单》→ 导出报批 Word
```

### 11.2 融合落地前需做的 4 项轻量改造（面向 DeepSeek Flash）

1. **清理抽取专家 `agents/expert.md` 的 v1 / v2 混写残留**：将第三～七节残留的旧版 `block_id / submit_block / not_found / pending` 统一为第十六节（v2）的 `slot` 与 `{filled, partial, conflict, gap, na, blocked}` 六态枚举，防止 Flash 字段漂移。
2. **新增按 `file_id` 聚合的增量差异视图（`file_intake_diffs`）**：抽取专家落库后由确定性脚本按新上传文件聚合变更（`补齐留白 / 与旧文件冲突 / 一致`），直接驱动前端差异裁决台，裁决后将旧文件标记为 `superseded`。
3. **高频工程公式从抽取 Agent 移交 `calc.py`**：抽取专家只负责把原始输入槽位与逐字原文抽准，不再由模型自行立式心算（根除“漏除 100 差百倍”等算术风险）。
4. **文件上传新增「输入作用域（`target_scope`）」过滤**：用户在前端上传新文件时，可选择 **`🌐 全文（ALL）`** 或在章节/子章节目录树中多选 **`🎯 定向章节/子章节`**（如地勘报告仅定向作用于 `4.2.4` 与 `5.2.7.4`）；上游 `client-input-extraction` 仅扫描该作用域内绑定的槽位，既减少 Token 与耗时，又从源头杜绝专项文件误串其他章节口径。

---

<div style="color:#D83B2D">

## <span style="color:#D83B2D"><u>🔴 12. 通用语义计算图底座与 Excel / Word 双向投影开发说明书（2026-12-17 新增）</u></span>

> [!CAUTION]
> **<span style="color:#D83B2D">【2026-12-17 新增修订说明】</span>**：本章（`12.1–12.7`）为 `2026-12-17` 新增的工业级底座开发说明书，包含通用语义计算图内核（Semantic DAG）、Excel / Word 双向投影、断言驱动定性失效预警、情景沙盘及非表格数据复用边界。

> **编制日期**：<span style="color:#D83B2D">2026-12-17</span>  
> **文档定位**：工业级工程研发说明书（可直接用于前后端研发拆解、接口联调与 QA 验收）  
> **适用范围**：单垂类学校可研 MVP → 跨行业通用长文档与数据协同平台（医院、数据中心、产业园区、环评、财务尽调、招股书等）

### <span style="color:#D83B2D"><u>🔴 12.1 架构总览与 5 条不可妥协的设计原则</u></span>

传统可研协作试图在 Word 表格里维护数据，或把 Word 反复抽成局部 Excel 再人工贴回，导致**坐标脆弱（插一行公式全断）、跨行业不可复用、数字改了但定性结论已失效**三大顽疾。

本底座采用 **「1 个行业无关内核 + 3 种等价视图投影」** 架构：

```mermaid
flowchart LR
    subgraph IN["① 异构输入层（Ingestion Adapters）"]
      E["客户 Excel (.xlsx/.csv)<br/>双读公式+值 · 语义表头映射"]
      P["客户 PDF / 纪要<br/>上游抽取专家逐槽抽取"]
      W0["历史 Word 旧稿（仅冷启动1次）<br/>表格一次性抽入语义表"]
    end

    subgraph CORE["② 通用语义计算图内核（Semantic DAG · 行业无关）"]
      PK["pack.yaml<br/>语义表/语义公式/硬断言"]
      ST["state.json<br/>单源真值/情景Delta/快照"]
      BD["bindings.json<br/>表锚点/论断依赖/锁定段"]
      ENG["dag_engine.py<br/>拓扑计算 · 断言判定 · Blast Radius"]
      PK --> ENG
      ST --> ENG
      BD --> ENG
    end

    subgraph PROJ["③ 双向投影层（Live Projections）"]
      V1["投影1：电子表格视图<br/>Web多Sheet工作簿 ⇄ 原生公式.xlsx"]
      V2["投影2：文档视图<br/>Web富媒体编辑器 → 报批.docx"]
      V3["投影3：变更与情景视图<br/>影响半径预览 · 方案A/B对比"]
    end

    E -->|"Semantic Key Diff + target_scope"| ENG
    P -->|"file_intake_diffs"| ENG
    W0 -->|"一次性冷启动迁移"| ST
    ENG --> V1
    ENG --> V2
    ENG --> V3
    V1 -->|"单元格改数/导回xlsx"| ENG
    V2 -->|"划词改数/锁定段"| BD
```

#### 五条核心工程原则
1. **语义键替代物理坐标**：所有计算关系基于语义键（如 `total_inv = SUM(cost_items.amount) * (1 + reserve_rate)`），严禁绑定 `A1:C18` 物理单元格坐标；换行业只换 `pack.yaml`，内核零改动。
2. **语义主键 Diff 替代行号 Diff**：客户上传任意 `.xlsx` 时，先按表头语义对齐，再按业务主键（`primary_key`）比对变更，免疫插行、删行、列重排与表头别名变化。
3. **断言驱动的「定性结论失效预警（Qualitative Drift）」**：不仅自动刷新数字，当上游改数导致硬断言由 `True → False`（如新能源占比 `62% → 58%`，跌破 `≥60%` 补助门槛）或核心指标波动超阈值时，自动将绑定的定性结论段落标橙预警，杜绝“数字对上了、结论变假话”。
4. **原生情景沙盘（Scenario Branching）**：用轻量 Delta 覆盖层实现多套口径（如「基准方案」vs「压降投资方案 B」），0.05s 全图重算并自动输出方案对比表。
5. **先预览影响半径（Blast Radius），再落库**：任何改数或 Excel 合入前，先在内存中试算影响半径（波及几张表、几处数字、哪条断言翻红、哪几段锁定内容需出红绿建议），人点确认后才写入 `state.json` 并生成可回滚快照。

---

### <span style="color:#D83B2D"><u>🔴 12.2 核心数据契约（3 文件 Schema 规范）</u></span>

每个项目工作区（`projects/<project_id>/data/`）只需维护以下 **3 个标准文件**（JSON/YAML 纯文本，天然兼容 Git 审计与 SQLite 索引）：

#### 12.2.1 `pack.yaml`（行业计算包契约）

```yaml
meta:
  pack_id: "edu-school-feasibility-beijing"
  version: "1.0.0"
  precision: 2                         # 默认数值舍入位数（Decimal ROUND_HALF_UP）

scalars:                               # 标量输入定义（含类型、单位、校验范围与同义词）
  site_area:          { label: "总用地面积",     unit: "m²",   type: "number", min: 0, aliases: ["用地面积", "红线面积"] }
  class_count:        { label: "办学规模",       unit: "班",   type: "int",    min: 1, aliases: ["班级数", "建设规模"] }
  students_per_class: { label: "每班人数上限",   unit: "人/班", type: "int",    default: 45 }
  underground_area:   { label: "地下建筑面积",   unit: "m²",   type: "number", min: 0 }
  other_cost:         { label: "工程建设其他费", unit: "万元", type: "number", min: 0 }
  reserve_rate:       { label: "基本预备费率",   unit: "%",    type: "number", default: 0.05 }
  renewable_ratio:    { label: "可再生能源占比", unit: "%",    type: "number", min: 0, max: 1 }
  # 🔴 [2026-12-17 补充] 非表格强条件（enum / boolean），复用同一套 Semantic Diff 与规则断言引擎：
  green_star:         { label: "绿建等级",       type: "enum",    options: ["一星", "二星", "三星"], default: "三星" }
  heating_type:       { label: "供热方式",       type: "enum",    options: ["地源热泵+空气源", "市政热力", "独立燃气锅炉"] }
  has_ancient_trees:  { label: "场区存在古树",   type: "boolean", default: true }

tables:                                # 动态语义表定义（不限行数，按 primary_key 对齐）
  buildings:
    label: "单体建筑面积明细表"
    primary_key: "bldg_id"
    columns:
      bldg_id:    { label: "单体编号", type: "string", aliases: ["楼号", "编号", "单体名称"] }
      name:       { label: "建筑名称", type: "string", aliases: ["名称", "功能名称"] }
      above_area: { label: "地上建面", unit: "m²", type: "number", aliases: ["地上建筑面积", "计容面积"] }
      floors:     { label: "层数",     unit: "层", type: "int",    aliases: ["地上层数"] }
  cost_items:
    label: "建设投资工程费用明细表"
    primary_key: "item_code"
    columns:
      item_code:  { label: "费用编码", type: "string", aliases: ["序号", "编码"] }
      name:       { label: "工程项目或费用名称", type: "string", aliases: ["项目名称", "费用名称"] }
      amount:     { label: "投资金额", unit: "万元", type: "number", aliases: ["估算价值", "合价", "金额(万元)"] }

formulas:                              # 基于语义键的确定性公式（自动拓扑排序，禁止循环）
  above_ground_area:
    expr: "sum(col('buildings', 'above_area'))"
    unit: "m²"
    std_refs: ["GB50099"]
  total_area:
    expr: "above_ground_area + underground_area"
    unit: "m²"
    std_refs: ["GB50099"]
  far:
    expr: "round(above_ground_area / site_area, 2)"
    unit: ""
    std_refs: ["GB50099"]
  total_students:
    expr: "class_count * students_per_class"
    unit: "人"
    std_refs: ["GB50099"]
  air_defense_area:
    expr: "round(above_ground_area * 0.09, 0)"
    unit: "m²"
    std_refs: ["RF-106"]
  eng_cost:
    expr: "round(sum(col('cost_items', 'amount')), 2)"
    unit: "万元"
    std_refs: ["304-2023"]
  reserve_cost:
    expr: "round((eng_cost + other_cost) * reserve_rate, 2)"
    unit: "万元"
    std_refs: ["304-2023"]
  total_inv:
    expr: "round(eng_cost + other_cost + reserve_cost, 2)"
    unit: "万元"
    std_refs: ["304-2023", "BJ-1309"]

assertions:                            # 硬红线断言（由 True 翻转为 False 时触发定性结论失效）
  assert_far_limit:
    expr: "far <= 0.80"
    severity: "error"
    std_ref: "GB50099"
    message: "容积率 {far} 超出规划条件上限 0.80"
  assert_renewable_60:
    expr: "renewable_ratio >= 0.60"
    severity: "error"
    std_ref: "BJ-1309"
    message: "可再生能源供热占比低于 60% 门槛，将丧失 30% 市政府固定资产投资补助资格"
  assert_inv_drift:
    expr: "abs(delta_pct('total_inv')) <= 0.05"
    severity: "warn"
    std_ref: "304-2023"
    message: "总投资较上一确认基线变动超过 5%，需复核资金筹措与财务评价结论"
```

#### 12.2.2 `state.json`（唯一真值、溯源、情景与快照契约）

```json
{
  "schema_version": "2.0",
  "project_id": "bj-chaoyang-liangmaj-school",
  "pack_id": "edu-school-feasibility-beijing",
  "active_scenario": "base",
  "base": {
    "scalars": {
      "site_area": {
        "val": 24000,
        "locked": true,
        "provenance": {
          "type": "client_file",
          "file_id": "f_plan",
          "file_name": "2018规(朝)测字0024号_测量成果.pdf",
          "locator": "P1",
          "quote": "将台乡1016-031地块，A331基础教育用地，面积2.4公顷(24000m²)。",
          "target_scope": ["ALL"],
          "updated_by": "杨帆",
          "updated_at": "2026-12-17T09:10:00+08:00"
        },
        "history": []
      }
    },
    "tables": {
      "buildings": [
        { "bldg_id": "1#", "name": "实验楼", "above_area": 8982, "floors": 4, "_src": "方案设计总说明 P59" },
        { "bldg_id": "2#", "name": "教学楼", "above_area": 10042, "floors": 4, "_src": "方案设计总说明 P59" }
      ],
      "cost_items": [
        { "item_code": "1.1", "name": "建筑工程费", "amount": 13250.40, "_src": "投资估算表_v2.xlsx!估算表#R4", "_excel_formula": "=D4*E4" },
        { "item_code": "1.2", "name": "安装工程费", "amount": 7241.24, "_src": "投资估算表_v2.xlsx!估算表#R5", "_excel_formula": "=D5*E5" }
      ]
    }
  },
  "scenarios": {
    "plan_b_cost_down": {
      "label": "方案B：压降地下室投资方案",
      "description": "地下建面由 8228m² 压缩至 5200m²，取消非必需设备夹层",
      "overrides": {
        "scalars": { "underground_area": 5200 },
        "tables": { "cost_items": { "1.1": { "amount": 11400.00 } } }
      },
      "created_at": "2026-12-17T10:00:00+08:00"
    }
  },
  "snapshots": [
    {
      "snapshot_id": "snap_20261217_001",
      "parent_id": null,
      "actor": "杨帆",
      "reason": "采纳《专家评审修订纪要-202511.pdf》3项差异",
      "created_at": "2026-12-17T09:30:00+08:00",
      "state_hash": "sha256:9f84c2..."
    }
  ]
}
```

#### 12.2.3 `bindings.json`（文档锚点、论断依赖与锁定段契约）

```json
{
  "table_anchors": {
    "tbl_ch01_summary": { "chapter": "ch01", "source": "computed_summary", "columns": ["metric", "value", "unit"] },
    "tbl_ch05_buildings": { "chapter": "ch05", "source": "table:buildings" },
    "tbl_ch07_investment": { "chapter": "ch07", "source": "table:cost_items", "append_totals": ["eng_cost", "other_cost", "reserve_cost", "total_inv"] }
  },
  "inline_chips": {
    "ch01_11": ["site_area", "class_count", "total_students", "total_area", "total_inv"],
    "ch05_521": ["class_count", "total_students", "total_area", "far"]
  },
  "claim_bindings": {
    "ch04_414": {
      "assertions": ["assert_far_limit"],
      "watched_keys": ["far", "site_area"],
      "status": "clean"
    },
    "ch05_525": {
      "assertions": ["assert_renewable_60"],
      "watched_keys": ["renewable_ratio", "total_inv"],
      "status": "clean"
    }
  },
  "locked_blocks": {
    "ch05_522": { "locked": true, "locked_by": "杨帆", "locked_at": "2026-12-17T09:20:00+08:00" }
  }
}
```

> **段落状态枚举（`claim_bindings.*.status`）**：
> - `clean`：所有依赖指标与断言均有效；
> - `stale_numeric`：依赖数值已变但未锁定，前端/导出时自动刷新芯片即可；
> - `pending_suggestion`：位于 `locked_blocks` 的人工定稿段，数值变化不覆盖原文，生成红绿 `SuggestionPatch` 待人工接受；
> - `claim_invalidated`：所依赖的断言由 `True` 翻转为 `False`（或核心值超阈值漂移），**强制标橙阻断导出**，直到总工/AI 重写定性论证并解除告警。

---

### <span style="color:#D83B2D"><u>🔴 12.3 四大核心模块工程规范（接口与实现要点）</u></span>

#### 模块 1：`core/dag_engine.py`（确定性计算图 + 断言 + 影响半径引擎）

- **对外接口签名**：
  ```python
  def evaluate(pack: Pack, state: State, scenario_id: str | None = None) -> EvalResult:
      """合并 base + scenario overrides，按 Kahn 拓扑序执行全部公式与断言。"""

  def simulate_change(pack: Pack, state: State, bindings: Bindings, patch: StatePatch) -> BlastRadiusReport:
      """纯内存试算（不写盘）：对比变更前后 EvalResult，输出完整影响半径报告。"""

  def commit_change(state: State, bindings: Bindings, patch: StatePatch, actor: str, reason: str) -> CommitResult:
      """原子落盘 state.json，追加 snapshot，更新 bindings 中受影响段落状态与 SuggestionPatch。"""

  def compare_scenarios(pack: Pack, state: State, left_id: str, right_id: str) -> ScenarioDiffTable:
      """并行评估两个情景分支，返回所有指标与断言的并排差异表（可直接插入 Word）。"""
  ```
- **安全与精度硬规范**：
  1. **AST 安全求值**：使用 Python `ast.parse(..., mode='eval')`，仅允许白名单节点（`BinOp`, `UnaryOp`, `Compare`, `BoolOp`, `IfExp`, `Name`, `Constant`, `Call`）与白名单函数（`sum`, `min`, `max`, `round`, `abs`, `len`, `col`, `delta_pct`），彻底杜绝任意代码执行。
  2. **循环依赖拦截**：加载 `pack.yaml` 时执行 Kahn 拓扑排序；若检测到环（Cycle），启动阶段直接抛出 `CyclicFormulaError` 并指出成环节点路径。
  3. **零浮点漂移**：所有金额、面积、比率计算在内部统一使用 `decimal.Decimal` 与 `ROUND_HALF_UP`，避免 `0.1 + 0.2 = 0.30000000000000004` 导致审校误报。
- **`BlastRadiusReport` 标准输出结构**：
  ```json
  {
    "changed_scalars": [
      { "key": "total_inv", "old": 22652.79, "new": 23209.03, "delta": 556.24, "delta_pct": 0.0246 }
    ],
    "changed_tables": ["tbl_ch07_investment", "tbl_ch01_summary"],
    "flipped_assertions": [
      { "id": "assert_renewable_60", "old": true, "new": false, "severity": "error", "message": "..." }
    ],
    "invalidated_claims": ["ch05_525"],
    "locked_block_suggestions": [
      { "block_id": "ch05_522", "reason": "上游 total_area 变更，因本段已锁定，已生成红绿修订建议" }
    ],
    "eval_time_ms": 8.4
  }
  ```

#### 模块 2：`core/excel_ingest.py`（任意客户 Excel 摄入与语义主键 Diff）

- **标准处理流水线（5 步）**：
  1. **双读解析**：使用 `openpyxl.load_workbook(..., data_only=False)` 与 `data_only=True` 同时读取同一 `.xlsx` 文件，每个单元格保留 `{raw_value, formula, sheet, coord}`；自动展开合并单元格（向下/向右填充主格值）并剔除纯空行。
  2. **表头定位与小计行识别**：扫描前 10 行定位主表头行；识别含 `合计 / 小计 / 总计 / Total` 的行标记为 `_subtotal`（仅作校验对账，不作为叶子数据重复累加！）。
  3. **两级表头语义映射（Schema Mapping）**：
     - **Tier 1（0ms 确定性）**：匹配 `pack.yaml` 中的 `label` + `aliases` 词典 + 本项目已缓存的 `header_map_cache.json`；
     - **Tier 2（DeepSeek Flash 兜底）**：仅当存在未命中列时，只将**表头行 + 3 行样例数据**（绝不传整表！）发给 Flash 输出标准映射 JSON，前端展示给用户确认一次后永久缓存。
  4. **按 `primary_key` 做语义 Diff（集成 `target_scope` 过滤）**：
     - 若用户上传时指定了 `target_scope`（如仅勾选 `7.1 投资估算`），只对作用域关联的语义表/标量执行比对，跳过无关 Sheet；
     - 按主键匹配现有 `state.json`，输出 4 类确定性差异：`ADDED`（新增行）、`MODIFIED`（数值变更）、`REMOVED`（删除行）、`FORMULA_CHANGED`（客户修改了原计算逻辑）。
  5. **串联试算**：将用户拟采纳的 Diff 构造为 `StatePatch`，自动调用 `dag_engine.simulate_change()`，把**单元格 Diff + 影响半径预览**一次性返回前端差异确认台。

#### 模块 3：`core/excel_export.py`（导出带原生公式的双向 `.xlsx` 底稿）

- **为什么必须带原生公式 + 隐藏语义列**：外部造价师/评审专家习惯用 Excel 检查合计是否作假。
- **实现规范**：
  1. 按 `pack.yaml` 为每张语义表生成独立 Sheet，另附首页 `00_核心参数总表`；
  2. 汇总行写入真实 Excel 原生公式（如 `=SUM(C2:C15)`、`='02_投资估算明细'!C16`），使底稿在 WPS / Excel 中可自由查账；
  3. 在每个 Sheet 末尾写入 1 列隐藏元数据列（`_semantic_key`），当外部人员改完底稿导回系统时，`excel_ingest.py` 命中隐藏列实现 **100% 确定性零损耗回流**。

#### 模块 4：`core/docx_sync.py`（Word 精准回填与历史旧稿一次性迁移）

- **报批导出态（工作簿 → `.docx`）**：
  - 导出前执行前置门禁：若 `bindings.json` 中存在未处理的 `claim_invalidated` 段落或未决 `pending_suggestion`，弹出阻断清单（支持总工显式勾选“已知风险，强制导出草稿”）。
  - 使用 `python-docx` / `docxtpl` 渲染：正文中的 `{{ scalar.total_inv }}` 直接注入 `EvalResult` 数值；表格按 `table_anchors` 原位填充行数据并继承模板表头字体、边框与列宽。
- **历史 Word 旧稿冷启动迁移（`legacy_docx_import.py`，仅运行 1 次）**：
  - 仅在接手客户已有 Word 初稿时触发：抽取 Word 中所有表格转为临时 CSV → 复用 `excel_ingest.py` 的表头映射与主键对齐写入 `state.json` → 完成后立即切换为「工作簿单向驱动 Word」模式，不再反向从 Word 抽数。

---

### <span style="color:#D83B2D"><u>🔴 12.4 核心 REST API 契约（前后端对接清单）</u></span>

| 接口 | 方法 | 请求关键参数 | 返回核心载荷 | 性能目标 |
| :--- | :---: | :--- | :--- | :---: |
| `/api/projects/{id}/excel/preview-diff` | `POST` | `file` (`.xlsx`), `target_scope` (`["ALL"]` 或子节数组) | `header_mapping`, `semantic_diffs[]`, `blast_radius` | `< 1.5s`（含首次表头映射） |
| `/api/projects/{id}/state/simulate` | `POST` | `scenario_id`, `patch` (标量/表行改动) | `eval_result`, `blast_radius`（纯内存，不落盘） | `< 50ms` |
| `/api/projects/{id}/state/commit` | `POST` | `scenario_id`, `patch`, `actor`, `reason` | `snapshot_id`, `updated_bindings`, `suggestions[]` | `< 100ms` |
| `/api/projects/{id}/state/rollback` | `POST` | `snapshot_id` | 回滚后的 `state` + `eval_result` | `< 100ms` |
| `/api/projects/{id}/scenarios` | `POST` | `scenario_id`, `label`, `overrides` | 新建情景分支元数据与评估结果 | `< 50ms` |
| `/api/projects/{id}/scenarios/compare` | `GET` | `left=base&right=plan_b` | 并排差异表（指标 + 断言对比 + 差额） | `< 50ms` |
| `/api/projects/{id}/export/xlsx` | `GET` | `scenario_id` | 带原生公式与隐藏语义键的 `.xlsx` 文件流 | `< 500ms` |
| `/api/projects/{id}/export/docx` | `POST` | `scenario_id`, `allow_draft_warnings` | 报批级 `.docx` 文件流（或阻断清单 JSON） | `< 2.0s` |

---

### <span style="color:#D83B2D"><u>🔴 12.5 工业级边界条件与 QA 验收测试用例</u></span>

上线前必须全部通过以下 **8 项自动化验收测试（`pytest`）**：

| 用例编号 | 验收场景 | 输入操作 | 预期通过标准 |
| :---: | :--- | :--- | :--- |
| **T1** | 循环公式拦截 | 在 `pack.yaml` 中构造 `A = B + 1; B = A + 1` | 加载即抛 `CyclicFormulaError` 并给出成环路径，绝不死循环 |
| **T2** | Excel 插行与改列名免疫 | 在原估算表第 3 行插入 2 行新子项，并将“投资金额”改名为“合价(万元)”后上传 | 按主键准确识别出 2 条 `ADDED` 与原有行变更，下游 `total_inv` 公式不断链 |
| **T3** | 小计行防重复累加 | 上传含“建筑工程小计”“总计”行的 Excel | 小计行被标记为 `_subtotal` 仅用于对账，绝不计入 `SUM(cost_items.amount)` |
| **T4** | 断言翻红 → 定性结论失效 | 修改暖通设备表使 `renewable_ratio` 从 `1.00` 降至 `0.55` | `assert_renewable_60` 翻转为 `False`，`ch05_525` 状态自动变为 `claim_invalidated` 并标橙阻断报批导出 |
| **T5** | 人工锁定段保护 | `ch05_522` 已加锁，修改上游 `above_ground_area` 并提交 | `ch05_522` 原文**字节级未改动**，同时生成 1 条 `pending_suggestion` 红绿建议卡 |
| **T6** | 情景沙盘隔离性 | 创建 `plan_b` 修改 `underground_area=5200` 并对比 `base` | `base` 分支所有数值零污染；切换回 `base` 后 `state_hash` 与创建前完全一致 |
| **T7** | 精度零浮点漂移 | 连续输入 100 项两位小数金额并计算 5% 预备费 | `Decimal` 结果与手工算盘/原生 Excel `ROUND` 误差严格为 `0.00` |
| **T8** | 性能与快照回滚 | 导入 2,000 行明细 Excel，提交后执行 `rollback` | `simulate_change` `< 80ms`，`rollback` 后全图指标与段落状态 100% 还原 |

---

### <span style="color:#D83B2D"><u>🔴 12.6 两周 MVP 实施排期（按 ROI 排序）</u></span>

| 阶段 | 时间 | 核心交付物 | 里程碑验收口径 |
| :--- | :---: | :--- | :--- |
| **Sprint 1：计算图内核闭环** | 第 1 周（Day 1–5） | `pack.yaml`（学校可研包）+ `state.json` + `bindings.json` + `core/dag_engine.py` + `pytest` T1/T4/T5/T6/T7 | 改任意输入 50ms 内输出影响半径、断言翻红标橙、支持方案 A/B 切换与回滚 |
| **Sprint 2A：Excel 双向打通** | 第 2 周（Day 6–8） | `core/excel_ingest.py` + `core/excel_export.py` + `pytest` T2/T3/T8 | 任意客户 `.xlsx` 上传后产出语义 Diff；导出带原生公式底稿改完可无损导回 |
| **Sprint 2B：Word 回填与联调** | 第 2 周（Day 9–10） | `core/docx_sync.py` + 前端多 Sheet 工作簿与影响半径弹窗联调 | 一键导出报批 `.docx`，全篇 1–10 章表格与正文数字 0 误差闭合 |

---

### <span style="color:#D83B2D"><u>🔴 12.7 非表格数据的复用边界（2026-12-17 补充：不造第二套引擎，防过度设计）</u></span>

> [!CAUTION]
> <span style="color:#D83B2D">非表格数据按“是否会引发跨章连锁反应”分为 3 层，**全部复用现有底座，不新增平行系统**（本节及 §12.2.1 中的 `enum / boolean` 扩展为 2026-12-17 增量补充）：</span>

| 非表格层级 | 典型示例 | 复用机制（零重复建设） | 明确边界（不做什么） |
| :--- | :--- | :--- | :--- |
| <span style="color:#D83B2D">**1. 状态/枚举/开关事实**</span> | <span style="color:#D83B2D">`绿建三星`、`抗震8度`、`供热选型`、`场区古树`</span> | <span style="color:#D83B2D">直接作为 `enum / boolean` 存入 `state.json.scalars`，复用 `dag_engine.py` 跑 `IF...THEN` 规则断言（如 `heating_type != '独立燃气锅炉'`）并输出 `BlastRadiusReport`</span> | <span style="color:#D83B2D">不单独建规则引擎，与数值标量共用一套快照与情景沙盘</span> |
| <span style="color:#D83B2D">**2. 定性要求/评审意见**</span> | <span style="color:#D83B2D">纪要要求“补充屋面声学隔振”、退线/错峰施工承诺</span> | <span style="color:#D83B2D">统一抽象为系统保留表 `requirements`（`req_id` + 来源 + 落位章节 + 落实状态），走主键 Diff 与覆盖率断言，直接对接第 10 章「审校清单」</span> | <span style="color:#D83B2D">不做字符串硬拼接改写正文，由 LLM 按要求生成红绿建议态</span> |
| <span style="color:#D83B2D">**3. 纯叙事与修辞段落**</span> | <span style="color:#D83B2D">宏观政策背景、区域发展概况、总工润色措辞</span> | <span style="color:#D83B2D">复用第 10 章「段落级文本红绿 Diff + `locked_blocks` 防覆盖保护」</span> | <span style="color:#D83B2D">**严禁强行拆成三元组塞进 DAG 演算**，避免系统过度工程化</span> |

> [!CAUTION]
> **<span style="color:#D83B2D">🔴 【2026-12-17 补充红线：非结构化文本迭代演进规范（Bind-First, Overflow-Safe）】</span>**
> 1. <span style="color:#D83B2D">**严禁运行期动态新建图谱或自由发明新本体类型**：用户迭代输入的非结构化文本（纪要/补充说明/聊天记录）一律以不可变 **Graph Patch（增量补丁）** 合入同一张项目图，不得修改当前项目的冻结 `pack.yaml` Schema，确保计算图确定性与快照一键回滚。</span>
> 2. <span style="color:#D83B2D">**80/20 对齐与溢出兜底（`unmapped_notes`）**：优先绑定 `pack.yaml` 已有槽位/表/枚举（80%）；对确属超纲的突发背景事实（如“地块东南角发现文物勘探点”“周末操场拟向社区开放”），除定性要求写入 `requirements` 外，其余统一封装为受控溢出节点 `unmapped_notes`（含 `note_id`、原文出处、挂接章节 ID），既不丢信息，也不污染主干计算图。</span>
> 3. <span style="color:#D83B2D">**跨项目人工晋升（Promote）**：单个项目内溢出节点仅作挂接引用；当同类溢出节点在多个项目高频出现时，在项目复盘阶段由架构师人工审核后晋升至下一版 `pack.yaml` 主干本体（而非运行期由 LLM 自动改表）。</span>

---

## <span style="color:#D83B2D"><u>🔴 13. 红队核心攻坚方案：外部 Word 回流、90 分论证质量与并发安全（2026-12-17 新增）</u></span>

> [!CAUTION]
> **<span style="color:#D83B2D">【2026-12-17 新增修订说明】</span>**：本章聚焦解决 1% 顶尖专家红队审视中最先卡脖子的 **3 个工程落地问题**：**外部 Word 修改回流闭环（拷问 2）**、**DeepSeek Flash 90 分论证穿透力（拷问 3）**、**多专业并发协作与政府项目数据安全合规（拷问 6）**，均坚持“最简代码、最高杠杆、不引入重型中间件”原则。

### <span style="color:#D83B2D"><u>🔴 13.1 外部 Word（`.docx`）修改回流闭环（解决拷问 2）</u></span>

**痛点**：甲方领导与评审专家 99% 不会登录 Web 编辑器，而是要求导出 `.docx` 在本地 Word/WPS 中修改或留批注再发回。若依赖在 `.docx` 中埋入自定义 XML 锚点，极易被 WPS/Mac Word 保存时剥离。

#### 极简稳健方案：导出纯文本快照 + 双轨解析回流（`core/docx_roundtrip.py`，~120 行）

1. **导出时自动留存 `export_snapshot.json`**（零侵入 Word 文件本体）：
   ```json
   {
     "export_id": "exp_20261217_v3",
     "state_snapshot_id": "snap_20261217_001",
     "blocks": [
       { "block_id": "ch05_522", "heading": "5.2.2 规划布局", "text_hash": "sha1:a1b2...", "text": "在2.4公顷紧凑用地上..." }
     ],
     "tables": [
       { "table_id": "tbl_ch07_investment", "heading": "7.1 投资估算表", "rows": [["1.1", "建筑工程费", "13250.40"]] }
     ]
   }
   ```
2. **甲方改完发回 `.docx` 时的双轨解析流水线**：
   - **轨道 A（原生修订与批注直读）**：用 `python-docx` 直接读取 Word 原生 `<w:comment>`（批注）与 `<w:ins>` / `<w:del>`（修订痕迹）；
   - **轨道 B（兜底指纹比对，专治未开修订直接覆盖正文）**：按标题层级切段，与 `export_snapshot.json` 做 Python `difflib.SequenceMatcher` 相似度对齐，**哪怕甲方用 WPS 关掉修订直接改了正文和表格数字，仍能 100% 定位到具体 `block_id` 与单元格**。
3. **三类回流自动分流进现有底座**：
   - **正文文字改动** → 在对应 `block_id` 生成红绿修订建议卡，总工点「采纳」后默认顺手加 🔒 锁定；
   - **正文或表格数字改动** → 自动识别与 `state.json` 的数值差异，调用 `dag_engine.simulate_change()` 弹出**影响半径预览**（如提示“甲方手改了第 1 章总投资，第 7/10 章需同步联动”）；
   - **Word 批注（Comments）** → 自动转为 `requirements` 要求清单条目（挂接至对应 `block_id`），进入审校清单并支持一键交给 AI 生成修订草案。
4. **产品侧互补：免登录批注链接（Review-Only Share Link）**：
   - 导出 Word 旁提供「生成审阅链接」（带有效期 Token），甲方在微信里点开即为干净 A4 排版，**免注册、划词直接留批注或标错数**，提交后直写 `requirements`；愿意点链接的零摩擦回流，坚持发 `.docx` 附件的走快照比对回流，100% 兜底。
5. **新增 API**：
   - `POST /api/projects/{id}/docx/import-review`（上传甲方改回的 `.docx` + 指定对照 `export_id` → 返回 `text_edits[]`, `numeric_drifts[]`, `word_comments[]`, `blast_radius`）
   - `POST /api/projects/{id}/share-review-link`（生成免登录只读/批注审阅 URL）

---

### <span style="color:#D83B2D"><u>🔴 13.2 写前论证脊梁与 Flash 90 分三板斧（解决拷问 3）</u></span>

**痛点**：`DeepSeek Flash` 并行写 10 章能做到“数字一致、无硬伤（75 分）”，但容易出现“各章重复抄项目概况、前后逻辑不呼应、AI 套话重”的模板味，距离发改委评审一次过会的 90 分总工水准仍有差距。

#### 极低成本三板斧（单篇增量成本 < ¥0.1，几乎零架构复杂度）

1. **板斧 1：写前 1 次 Reasoner 输出「全篇论证脊梁（`argument_spine.json`）」**
   - 在 Wave 1 开写之前，仅调用 **1 次 `DeepSeek Reasoner`**（输入 `state.json` 摘要 + 强条断言 + 客户痛点，输出约 1,500 字 JSON）：
     ```json
     {
       "core_theses": [
         "主线1（空间破局）：2.4公顷紧凑用地通过地上4层+地下1层+屋面运动场复合开发，严格满足容积率≤0.80与18m控高",
         "主线2（绿色反哺造价）：2台地源热泵+3台空气源实现100%可再生能源供热，撬动京发改〔2023〕1309号30%市政府投资补助",
         "主线3（安全与工期兜底）：北京8度设防落实减隔震强条（国务院令744号），叠加古树5m保护与寒暑假窗口锁定28个月工期"
       ],
       "chapter_contracts": {
         "ch04": { "must_elaborate": ["紧凑用地尺寸与退距分析", "地勘条件"], "forbid_repeat": ["不再重复投资估算明细"] },
         "ch05": { "must_elaborate": ["三大单体与立体布局", "地源热泵与阻尼器落地"], "forbid_repeat": ["不再重复第4章用地红线由来，1句话引用即可"] },
         "ch07": { "must_elaborate": ["绿建三星/减震/地源热泵造价增量与30%补助测算"], "forbid_repeat": ["不再重复项目建设必要性背景"] }
       }
     }
     ```
   - 所有章节 Writer 启动时注入 `core_theses` + 本章 `chapter_contracts`，**事前定调比事后盲审返工便宜 10 倍**，根除车轱辘话重复。
2. **板斧 2：「动态判例库 MCP 最小子节 Few-Shot 优先 + 插件内置静态预配置兜底」三级瀑布路由（与现有 `writing-core` 无缝复用）**
   - **设计原则（保留全部静态预置资产，动态库就绪即自动跃升）**：在判例库尚未建成、用户未选择判例或冷门子节未命中时，**100% 保留并启用插件内置的 `ref_tree.json` 与 `gold_snippets/ch01.md ~ ch10.md`（整章 1 段 300 字死切片）作为零依赖冷启动保底**；一旦连接动态「历史判例库（PageIndex MCP）」且存在匹配判例，自动优先走最小子章节颗粒度的动态 Few-Shot：
     1. **优先级 1 —— 动态「历史判例库」PageIndex MCP（已选定判例或自动匹配相似度达标判例）**：子章节开写前，自动通过 MCP `precedent_locate_sections` 在选定判例的 PageIndex 索引目录树上定位最小颗粒度节点，再调 `precedent_read_section(mode="skeleton_only")` 拉取**子节三维参考契约（①覆盖的关键内容要点与表头结构 + ②实写字数与建议字数区间 + ③工程咨询语体、标志性句式与脱敏文体骨架）**注入槽位 5；若写复合子节需跨节参考，Agent 可按 PageIndex 目录树自主点读其他最小节点，并叠加 `reference_guard.py` 防旧项目实体串台；
     2. **优先级 2 —— 客户单次上传指定参考报告（触发 `reference.selected`）**：走现有 `reference-handoff.yaml`（`mode: structure+wording`）+ `reference_guard.py` 防串数；
     3. **优先级 3 —— 未建好判例库 / 未选择判例 / 无合适判例时的「插件内置静态兜底」（必留保底）**：自动回退加载对应垂类插件内置的静态脱敏参考树 **`plugins/<vertical-id>/ref_tree.json`**（按 `section_id` 0ms 取静态覆盖要点与政策提示）+ **`packs/<行业>/gold_snippets/ch01.md ~ ch10.md`**（每章 1 段 ~300 字 `[SLOT]` 脱敏过会死切片，上下文 ≤400 Token，零外部依赖即可冷启动开写）；
     4. **文体与禁词统一收敛**：无论命中动态判例还是回退静态切片，均叠加现有 `think-tank-style.md` 的单句提法规范，且 `verify.py` 的 `V11` 黑名单统一拦截互联网/网文套话，一处维护、全篇生效。
   - **标杆切片生产与注入步骤（具体怎么做）**：
     - **离线制作（每行业只需做 1 次，约 1 小时）**：从 1 份已过会标杆报告第 1–10 章各截 1 段论证最密的核心段 → 跑脱敏脚本将数字、项目名、地名替换为 `[SLOT]` → 存为 `packs/<行业>/gold_snippets/ch01.md`～`ch10.md`；
     - **运行期注入**：`chapter-writer` 启动时按 `chapter` 编号自动读取对应 `chXX.md`，拼入系统 Prompt 的 `## 风格示范（仅学因果转折与论证密度，严禁照抄内容）` 块，Flash 即可直接迁移老总工行文质感。
3. **板斧 3：三波次「3 句接力棒（`chapter_takeaways.json`）」+ `V11` AI 套话黑名单**
   - Wave 1 每章定稿后自动提炼 **3 句核心结论（≤150 字/章）** 传给 Wave 2/3（全篇上下文增量仅 ~600 Token），使第 7 章造价、第 9 章风险、第 10 章结论自然引用上游具体技术方案，形成“通篇一体感”；
   - 在 `verify.py` 新增 **`V11` 确定性正则黑名单**：自动拦截/提示替换“综上所述、值得注意的是、具有深远意义、赋能、抓手、显而易见”等典型 AI 套话。
4. **<u>🔴 板斧 4（红蓝对抗验证定稿）：Runtime 交稿即交证（转正 `proof_ledger.py`）+ 事后 Reasoner 极轻逻辑对抗终审</u>**
   - **架构分工（不互相替代，各司其职）**：① 写前 1 次 Reasoner 出“考卷”（`argument_spine.json`）；② 写中 `submit_draft` 强制走 Runtime 交证门禁（消灭 80%+ 漏项、断链、重复与套话）；③ 事后 Reasoner **不再查数字/格式/覆盖率**（Token 与耗时砍掉 80%），仅做 1 次极轻量的**高风险逻辑对抗终审**（专抓“表面交了证、实则论证空洞”的伪证据）。
   - **针对 DeepSeek Flash 的 3 条红蓝对抗防坑设计**（将现有 `writing-core/scripts/proof_ledger.py` 从只读 Demo 转正为 `submit_draft` 运行期门禁）：
     1. **严禁让 Flash 手写复杂 JSON 证据包（防认知过载与格式崩坏）**：Writer 只需在正文段末打极轻行内锚点（`〔P-id〕`、`〔O-条款号〕`、`〔T-主线ID〕`），由确定性脚本 `proof_ledger.py` 在 `submit_draft` 内自动抽取生成 `execution_proof` 并 10ms 核验；
     2. **防“挂羊头卖狗肉”的伪证据硬校验**：脚本除检查义务 ID 齐全外，同步校验该段正文中是否真实包含所引用 `P-id` 的数值或标准核心词；
     3. **诚实留白合法放行 + 2 轮止损（防逼迫编造）**：沿用现有 `acceptable_evidence = ["P-id", "standard", "calc", "gap"]`，缺料时 `gap` 为一等合法证据直接放行；同一节门禁打回超过 **2 轮** 自动止损转 `pending` 交人工处理，绝不死循环逼 Flash 瞎编。

---

### <span style="color:#D83B2D"><u>🔴 13.3 多专业并发控制与政府项目数据安全合规（解决拷问 6）</u></span>

**痛点**：真实可研由建筑、结构、暖通、电气、造价 5–8 名工程师并行编校；且体制内设计院与政府项目对**涉密选址、预算外泄、公网搜索带敏感词**一票否决。

#### 1. 多人 + 多 AI 并发补丁对账工程方案（`project.db` SQLite WAL + `core/scripts/reconciler.py`）

为同时解决**“人与人撞车、人与 AI 异步覆盖、AI 读到过期参数写出废稿、多 AI 级联振荡、锁权限误解”**五大问题，采用 **「统一原语（`Proposer → Patch → Reconciler`）+ 读写依赖集 MVCC + 防 AI-to-AI 级联红线」**，全部落在唯一数据库 `project.db` 内，**零新增中间件（不用 Kafka / Redis / CRDT）**。

##### (1) 原子改动 1：`project.db` 新增 4 张并发与对账表（SQLite WAL 迁移脚本）

```sql
PRAGMA journal_mode = WAL;
PRAGMA busy_timeout = 5000;

-- 1. 统一语义补丁表：人与 AI 平等，所有修改先落补丁再经对账器合入
CREATE TABLE IF NOT EXISTS patches (
  patch_id        TEXT PRIMARY KEY,
  actor_type      TEXT NOT NULL CHECK (actor_type IN ('human', 'ai')),
  actor_id        TEXT NOT NULL,          -- 如 'li_hvac' 或 'deepseek-flash'
  target_type     TEXT NOT NULL CHECK (target_type IN ('block', 'scalar', 'table_row')),
  target_id       TEXT NOT NULL,          -- 如 'ch05_527' 或 'eng_cost'
  base_state_ver  INTEGER NOT NULL,       -- 发起时的全局参数版本号
  base_block_ver  INTEGER,                -- 发起时的段落版本号（仅 target_type='block'）
  read_set_json   TEXT NOT NULL,          -- 本次依赖的上游参数键列表，如 '["site_area","hvac_power_kw"]'
  payload_json    TEXT NOT NULL,          -- 拟修改内容（正文或数值）
  status          TEXT NOT NULL CHECK (status IN ('pending', 'merged', 'conflict', 'stale', 'rejected')),
  decision_trace  TEXT,                   -- 采纳时固化的决策轨迹 JSON（操作人+指令摘要+依据版本+引用标准）
  created_at      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_patches_target ON patches(target_id, status);

-- 2. 段落版本与锁归属表（细化至谁锁定、谁可解锁）
CREATE TABLE IF NOT EXISTS block_versions (
  block_id        TEXT PRIMARY KEY,
  version         INTEGER NOT NULL DEFAULT 1,
  text            TEXT NOT NULL,
  locked_by       TEXT,                   -- NULL=未锁；非空则仅 locked_by 本人或 role='chief' 总工可解锁/覆写
  last_trace_json TEXT,                   -- 最近一次采纳的 AI/人工决策轨迹（直接供前端「溯源依据→其他」展示）
  updated_at      TEXT NOT NULL
);

-- 3. 标量最后变更版本表（用于 O(1) 校验 AI 补丁的 Read Set 是否过期）
CREATE TABLE IF NOT EXISTS scalar_versions (
  scalar_key      TEXT PRIMARY KEY,
  last_state_ver  INTEGER NOT NULL DEFAULT 1,
  updated_by      TEXT NOT NULL,
  updated_at      TEXT NOT NULL
);

-- 4. 节级 AI 互斥任务锁 + 下游人工待办告警（物理切断 AI-to-AI 级联振荡）
CREATE TABLE IF NOT EXISTS section_jobs (
  section_id        TEXT PRIMARY KEY,
  owner_user        TEXT NOT NULL,
  context_state_ver INTEGER NOT NULL,
  read_set_json     TEXT NOT NULL,
  started_at        INTEGER NOT NULL      -- Unix 时间戳；超过 60s 自动视为超时可抢占释放
);

CREATE TABLE IF NOT EXISTS inbox_alerts (
  alert_id        TEXT PRIMARY KEY,
  target_section  TEXT NOT NULL,
  target_role     TEXT NOT NULL,          -- 如 'electrical' / 'cost'
  changed_keys    TEXT NOT NULL,          -- 触发告警的上游变更键 JSON
  message         TEXT NOT NULL,
  resolved        INTEGER NOT NULL DEFAULT 0,
  created_at      TEXT NOT NULL
);
```

##### (2) 原子改动 2：确定性对账器 `core/scripts/reconciler.py`（4 个核心函数契约）

```python
# 全部写操作必须包裹在 `BEGIN IMMEDIATE` 单写事务内，单次耗时 < 10ms：

def acquire_ai_job(conn, section_id: str, owner_user: str, read_set: list[str], ttl_sec: int = 60) -> dict:
    """
    1. 检查 section_jobs 中是否存在同 section_id 且 (now - started_at) < ttl_sec 的活跃任务；
       若存在且 owner_user 不同 → 抛出 SectionJobBusyError(HTTP 423, owner_user)。
    2. 写入/刷新 section_jobs，绑定当前全局 state_version 与本节 read_set（由 bindings 自动查出）。
    3. 返回 {section_id, context_state_ver, read_set}。
    """

def propose_patch(conn, actor_type: str, actor_id: str, target_type: str, target_id: str,
                  base_state_ver: int, base_block_ver: int | None, read_set: list[str],
                  payload: dict, decision_trace: dict | None = None) -> str:
    """
    1. 铁律：凡 actor_type == 'ai'，强制 status='pending'（红绿建议态），绝不直接改 block_versions。
    2. 插入 patches 表并返回 patch_id；同时释放对应 section_jobs 锁。
    """

def reconcile_commit(conn, patch_id: str, approver_id: str, approver_role: str) -> dict:
    """
    在 BEGIN IMMEDIATE 事务中按严格顺序执行 4 步原子校验：
    Step 1 [锁归属校验]：若 block_versions.locked_by 非空且 approver_id != locked_by 且 approver_role != 'chief'
           → 拒绝并返回 HTTP 403 (LOCKED_BY_OTHER)。
    Step 2 [段落版本校验]：若 current_block_ver != patch.base_block_ver
           → 更新 patch.status='conflict'，返回 HTTP 409 (BLOCK_CONFLICT + 双方文本 Diff)。
    Step 3 [MVCC Read Set 新鲜度校验]：查 scalar_versions，若 patch.read_set 中任一 key 的
           last_state_ver > patch.base_state_ver
           → 更新 patch.status='stale'，返回 HTTP 409 (READ_SET_STALE + 变动参数列表，提示一键局部 Rebase)。
    Step 4 [原子合入与留痕]：
           - 段落：UPDATE block_versions SET text=..., version=version+1, last_trace_json=decision_trace；
           - 参数：全局 state_version + 1，更新 scalar_versions，并调用 propagate_alerts_only(changed_keys)；
           - 标记 patch.status='merged'，提交事务。
    """

def propagate_alerts_only(conn, changed_keys: list[str]) -> list[str]:
    """
    防多 Agent 乒乓振荡铁律：
    - 顺着 bindings 找出所有 read_set 命中 changed_keys 的下游章节；
    - 仅向 inbox_alerts 写入人工待办告警（推送给对应专业工程师）；
    - 代码层硬禁止自动启动任何下游 AI 写稿 Job（跨专业联动必须经过人类确认闸门）。
    """
```

##### (3) 原子改动 3：后端 REST API 增量契约（向后兼容已开发前端）

| 接口 / 变更点 | 请求新增字段 | 新增标准错误码与前端处理 |
| :--- | :--- | :--- |
| `POST /api/projects/{id}/ai/generate` | 透传 `section_id`, `user_id` | 若同节有人在跑 AI → 返回 **`423 SECTION_JOB_BUSY`** `{ "owner": "暖通-李工" }` |
| `POST /api/projects/{id}/blocks/{blk}/commit`<br>`POST /api/projects/{id}/state/commit` | 新增 `base_block_ver`, `base_state_ver`, `patch_id` | • **`403 LOCKED_BY_OTHER`** `{ "locked_by": "杨帆" }`（非锁定人/总工禁改）<br>• **`409 BLOCK_CONFLICT`** `{ "server_text", "your_text", "server_ver" }`（拉起红绿合并）<br>• **`409 READ_SET_STALE`** `{ "stale_keys": ["hvac_power_kw"], "hint": "上游暖通负荷已更新，建议局部刷新" }` |
| `GET /api/projects/{id}/blocks/{blk}/provenance` | 无（已有接口） | 返回 JSON 中新增 `last_trace` 字段（展示“谁通过 AI 依据哪版口径确认”） |

##### (4) 原子改动 4：已开发前端的 4 处极小适配（总计 `< 0.5 天`，零改页面骨架）
1. **带版本号提交**：段落保存与「采纳 AI 建议」请求体多传 `base_block_ver` 与 `base_state_ver`；
2. **复用已有红绿差异弹窗**：捕获 `409 BLOCK_CONFLICT` / `409 READ_SET_STALE` 时，直接复用现有差异对比卡提示“期间同事改过”或“上游参数已变，点此局部刷新”；
3. **节级忙碌态 & 锁权限提示**：捕获 `423` 时置灰本节 AI 按钮显示“张工生成中…”；捕获 `403` 时 Toast 提示“仅锁定人或项目总工可解锁”；
4. **溯源面板展示决策轨迹**：在右侧「溯源依据 → 📝 其他」卡片中追加渲染 `last_trace`（操作人 + 指令摘要 + 依据版本），实现私有聊、共享留痕。

> 注：实时在线头像条（软占用锁）仍归属 V2，MVP 阶段依靠上述 `409` + `423` 已可 **100% 保证多人 + 多 AI 并发零丢数、零覆盖、零振荡**。

##### (5) <u>🔴 总工级「全局推演批处理（Global Cascade Batch）」</u>（兼顾重大改版效率与防振荡底线）
- **触发权限与场景**：仅限 **`role='chief'`（项目总工）** 在发生全局重大变更（如 24 班→30 班、规划红线调整）时手动一键发起 `POST /api/projects/{id}/cascade-batch`（绝不由下层 AI 自动触发）。
- **确定性执行链路**：① 基于 `BlastRadiusReport` 锁定全篇受影响段落清单；② 按 **Wave 1 → Wave 2 → Wave 3 拓扑顺序**批量为受影响段落生成 AI 局部重写；③ 全部产出统一落盘为带同一 `batch_id` 的 **`patches(status='pending')` 红绿修订建议包**（绝不直接覆写原文，且严格保护 🔒 锁定段）。
- **1 屏集中拍板**：总工（或各专业）在「全局修订汇总台」统一审阅该 `batch_id` 下的全部联动建议，支持**逐条微调或一键批量采纳**，兼顾“全局一键推演联动”的效率与“零失控、零振荡、可追责”的工程底线。

#### 2. 政府项目数据安全与脱敏 Web 检索（`core/query_sanitizer.py`）
- **三级部署与外网控制开关（`SECURITY_MODE`）**：

| 部署模式 | 大模型推理 | 外部 Web 检索 | 适用客户场景 |
| :--- | :--- | :--- | :--- |
| **`cloud_sanitized`（默认）** | 公有云 DeepSeek API（可配置项目名匿名化） | 开启，但**强制经脱敏网关过滤** | 普通民用/市政/商业咨询项目 |
| **`private_vpc`（政企专有云）** | 私有化部署 DeepSeek（vLLM/SGLang） | 仅允许脱敏查询白名单域名（政府官网/标准网） | 大型国企设计院、地方城投 |
| **`air_gapped`（涉密纯内网）** | 本地私有化模型 | **100% 物理禁用**，仅查本地离线三源标准包 | 涉密/准涉密政府投资项目 |

- **Web 检索强制脱敏网关（`core/query_sanitizer.py`）**：
  - 从 `state.json` 自动抽取本项目敏感实体词表（项目全称、甲方单位名、地块编号如 `1016-031`、经纬度/四至路名、具体投资额）；
  - 任何发往公网搜索的 Query **必须先经过脱敏网关清洗**——若命中敏感实体，自动替换为抽象属类词（例如 `朝阳区将台乡1016-031亮马J学校 23209万 地源热泵补助` → 清洗为 `北京 中小学 新能源供热 市政府投资补助比例`）；
  - 所有出网检索语句强制落盘 `outbound_audit.log` 供设计院信息安全部审计。

---

### <span style="color:#D83B2D"><u>🔴 13.4 红队攻坚专项 QA 验收用例（T9–T18）</u></span>

| 用例编号 | 对应拷问 | 验收场景与输入 | 预期通过标准 |
| :---: | :---: | :--- | :--- |
| **T9** | 拷问 2 | 导出 `.docx` 后用 WPS 关闭修订直接修改第 5 章正文 2 处、改第 7 章表内金额 1 处并上传回流 | 100% 精准检出 2 处文本 Diff + 1 处数字漂移，并自动触发 `dag_engine` 影响半径预览 |
| **T10** | 拷问 2 | 在导出的 `.docx` 中添加 3 条 Word 批注后回传 | 3 条批注自动入库 `requirements` 清单并挂接至对应 `block_id`，审校清单同步亮灯 |
| **T11** | 拷问 3 | 全篇生成后检查 `argument_spine` 执行与 `V11` 套话扫描 | 各章零重复抄写项目概况，Wave 2/3 显式引用 Wave 1 具体方案，`V11` AI 套话命中率为 0 |
| **T12** | 拷问 6 | 模拟 2 名工程师基于同一 `base_version=5` 并发修改 `eng_cost` | 第 1 人成功（版本升至 6），第 2 人收到 `HTTP 409` 及双方差异，无静默覆盖 |
| **T13** | 拷问 6 | 向 Web 检索注入含项目名、地块号 `1016-031` 与投资额的 Query；随后切至 `air_gapped` 模式 | 脱敏网关 100% 剔除敏感实体并记审计日志；`air_gapped` 模式下全流程 0 次外网请求 |
| **T14** | 拷问 3 | 构造“漏写 1 条主线”“硬塞无关 `P-id` 伪证据”“缺地勘料交 `gap` 证据”3 组用例提交 `submit_draft` | 前 2 组当场被 `proof_ledger.py` 拒收（超过 2 轮止损转 `pending`）；`gap` 组一次合法放行不逼编造 |
| **T15** | 并发/AI | 暖通 AI 生成 5.2.7 期间，杨总工手动修改 5.2.7 并保存（版本 1→2），随后 AI 交稿 | AI 补丁落为 `pending`，采纳时检测到 `base_block_ver=1 != 2` 返 `409 BLOCK_CONFLICT`，绝不覆盖总工修改 |
| **T16** | 并发/MVCC | 电气 AI 基于 `hvac_power_kw=414` 生成 5.2.8 期间，暖通提交 `hvac_power_kw=502` | 电气 AI 补丁提交时 `reconciler` 检出 `read_set` 过期，返 `409 READ_SET_STALE` 并提示局部刷新 |
| **T17** | 并发/防振荡 | 暖通 AI 提交参数变更影响第 7 章造价，监控后端任务队列 | 仅向 `inbox_alerts` 写入造价工程师待办告警，**自动触发下游 AI 写稿 Job 数严格为 0** |
| **T18** | 并发/权限 | 助理账号尝试解锁/覆盖杨总工已锁定的 `ch05_522`；同时 2 人对 `5.2.5` 并发点 AI 生成 | 越权解锁返 `403 LOCKED_BY_OTHER`；第 2 个 AI 请求返 `423 SECTION_JOB_BUSY` 提示首位操作人 |
| **T19** | 标准检索 | 输入口语 Query `“地源热泵政府补贴比例”`（chapter=`ch05`）及废止标 `GBJ50015-2003` | 口语 Query 经同义词+混合重排 Top-1 命中 `京发改〔2023〕1309号` 原文+条文说明；废止标被过滤并返回现行替代提示 |
| **T20** | 防硬背标准 | 构造正文手写 `依据 GB 55037-2022 第4.1.2条` 但本节从未调用 MCP 检索该条款 | `post_submit_gate` 拦截并报 `UNVERIFIED_STD_CITE`，禁止模型凭记忆硬背标准号 |
| **T21** | 透明步骤条 | 触发第 5 章单节生成并抓包 `GET /jobs/{job_id}/stream` SSE 事件流 | 全程按真实后端执行顺序推送 `read_params → check_norms → std_search → draft_write → verify_gate`，无假进度，单步失败时实时显红并透出原因 |
| **T22** | 安全盾牌 | 触发含项目名与地块号的外网/模型请求后，调用 `GET /security/status` 与 `/security/audit-logs` | 盾牌徽章实时显示 `cloud_sanitized` 与累计脱敏拦截次数，抽屉可见脱敏前后摘要且支持一键导出审计 CSV；切 `air_gapped` 后徽章秒变「完全离线」 |
| **T23** | PDF BBox 高亮 | 点击正文中来自原生文本型 PDF（含折行/隐藏空格中文）的溯源角标 | 右侧抽屉 1 秒内跳至对应页并居中渲染琥珀黄高亮框，跨行多框精准覆盖；遇纯图片扫描件平滑降级展示纯文本摘录与 Phase II 提示 |
| **T24** | 20% 核心决策节点 | 触发打标 `tier: core_decision` 的 `5.2.7 供热方案比选` 与普通节 `5.2.1` 写稿 | `5.2.1` 走 Flash，`5.2.7` 自动路由 Reasoner 并产出 3 条已封堵的发改委高危质疑挂入审校清单，正文逐条正面回应 |
| **T25** | 抽取双铁律 | 构造“伪造 `raw_quote` 原文不存在”与“漏抽地下人防 3200m² 导致分项和 ≠ 总建面”2 组测试 | 伪造引用被 `Quote-Before-Value` 门禁当场打回；守恒差额 >0.5% 自动触发原表局部重抽补齐漏行（最多 2 轮止损转待审） |

---

### <span style="color:#D83B2D"><u>🔴 13.5 外部技术标准 JSONL 双层检索工程规范（直接开工级）</u></span>

针对 50+ 份国标/地标/政策 JSONL，采用 **「L1 极薄高频强条预装（10%，≤1.5KB/章）+ L2 2-Tool MCP 按需检索（90%）」**，无需 Elasticsearch 或独立向量库，单机 SQLite FTS5 + 轻量本地向量即可支撑毫秒级检索（`<30ms`）。

#### 1. 标准 JSONL 单行契约（入库前离线增强 1 次，永久复用）

每行严格对应 1 条完整标准条款（**整表不切碎、条文说明与正文绑定在同一条记录**）：

```json
{
  "clause_id": "BJ-1309::3.2",
  "std_code": "京发改〔2023〕1309号",
  "std_title": "全面推进新能源供热高质量发展实施意见",
  "clause_no": "3.2",
  "effective_status": "verified_current",
  "superseded_by": null,
  "mandatory": true,
  "applicable_chapters": ["ch05.5.2.5", "ch05.5.2.7", "ch07.7.2"],
  "aliases": ["补贴", "补助", "资金支持", "地源热泵", "空气源热泵", "燃气锅炉禁令"],
  "text": "禁止新建独立燃气锅炉；耦合常规能源供热方案中新能源和可再生能源装机占比不低于60%，达60%及以上给予新能源建设投资30%的市政府固定资产投资支持。",
  "commentary": "新能源系统需同步接入北京市新能源供热监管平台，方可纳入30%补助验收范围。",
  "tables": [],
  "updated_at": "2026-12-17"
}
```

#### 2. 离线建库脚本 `core/scripts/std_index_build.py`（SQLite FTS5 + 轻量向量）

```sql
-- 主条款表（存于 standards.db，只读挂载供 MCP 与写稿脚本共享）
CREATE TABLE IF NOT EXISTS std_clauses (
  clause_id           TEXT PRIMARY KEY,
  std_code            TEXT NOT NULL,
  std_title           TEXT NOT NULL,
  clause_no           TEXT NOT NULL,
  effective_status    TEXT NOT NULL,     -- verified_current | superseded | repealed
  superseded_by       TEXT,
  mandatory           INTEGER NOT NULL,  -- 1=强条 / 0=一般条文
  applicable_chapters TEXT NOT NULL,     -- JSON 数组，用于章节预过滤
  aliases_text        TEXT NOT NULL,     -- 空格拼接同义词，专治口语 vs 书面语错位
  text                TEXT NOT NULL,
  commentary          TEXT DEFAULT '',
  tables_json         TEXT DEFAULT '[]',
  embedding_blob      BLOB               -- 可选：BGE-small-zh float16 (512维 ≈ 1KB/条，1万条仅 10MB)
);
CREATE INDEX IF NOT EXISTS idx_std_code_no ON std_clauses(std_code, clause_no);

-- SQLite FTS5 全文倒排索引（入库前用 jieba 分词写入 tokenized 字段）
CREATE VIRTUAL TABLE IF NOT EXISTS std_fts USING fts5(
  clause_id UNINDEXED,
  std_code,
  aliases_text,
  text_tok,
  commentary_tok
);
```

- **离线增强步骤**（每份新标准入库跑 1 次）：① 解析 PDF/Markdown 为 JSONL；② 用规则词典 + 1 次 Flash 批处理补齐 `applicable_chapters` 与 `aliases`；③ 运行 `python3 core/scripts/std_index_build.py --jsonl standards/*.jsonl --out standards.db`。

#### 3. L1 预装层：确定性生成 `≤ 1.5KB / 章` 高频强条防忘清单

每次装配某章 `section_pack` 时，后端自动跑一条确定性 SQL，将命中的 Top-5 强条压缩为 1 段短表塞进上下文（防 Flash 忘搜踩红线）：

```sql
SELECT clause_id, std_code, clause_no, substr(text, 1, 90) AS brief
FROM std_clauses
WHERE mandatory = 1
  AND effective_status = 'verified_current'
  AND applicable_chapters LIKE '%"ch05%'
ORDER BY clause_id
LIMIT 5;
```

#### 4. L2 MCP 服务契约（仅暴露 2 个极简工具，绝不稀释 Flash 工具选择）

| MCP 工具名 | 精确参数签名 | 内部确定性执行流水线（耗时 `< 30ms`） |
| :--- | :--- | :--- |
| **`std_get_clause`** | `(std_code: str, clause_no: str)` | 走 `idx_std_code_no` 主键精确直达（`0ms`）；若命中的条款 `effective_status != 'verified_current'`，自动附带 `warning` 并顺带返回 `superseded_by` 新版条款。 |
| **`std_search`** | `(query: str, chapter: str \| None = None, mandatory_only: bool = False, top_k: int = 3)` | **Step 1（标准号直达）**：正则命中 `GB\s*\d+\|DB11\|建标\|京发改` → 直接过滤 `std_code`；<br>**Step 2（同义词展开 + 章节缩圈）**：查 `synonyms.yaml` 展开口语词（如 `补贴 → 补贴 OR 补助 OR 投资支持`），按 `chapter` 将候选集从 10,000 条缩至 `≤80` 条，默认排除 `superseded/repealed`；<br>**Step 3（混合 RRF 重排）**：FTS5 BM25 与 `embedding_blob` 余弦相似度做 RRF 融合（`mandatory=1` 权重 `×1.3`），返回 Top-3 完整 `{clause_id, std_code, clause_no, text, commentary, tables}`。 |

#### 5. 三段触发代码落位（80% 预拉 + 15% 主动查 + 5% 门禁反逼）

1. **写节前（80% 确定性预拉取）**：`section_pack_builder.py` 读取本节 `section_id` 与专业标签（如 `5.2.7` + `["地源热泵", "供热补助"]`），自动调用 `std_search(query, chapter=section_id, top_k=3)`，把 Top-3 完整原文直接塞进本节输入包，**同时把 `clause_id` 记入本节白名单 `retrieved_clause_ids`**；
2. **写节中（15% Agent 主动补充）**：遇到非常规参数或用户敲 `/查依据` 时，Agent 主动调用 MCP `std_search` / `std_get_clause`，MCP 服务自动把返回的 `clause_id` 追加进当前会话的 `retrieved_clause_ids`；
3. **交稿时（5% `post_submit_gate` 门禁反逼）**：`core/hooks/post_submit_gate.py` 用正则扫描正文出现的所有标准号（`GB/T? \d+|DB11|JGJ|建标|京发改|国务院令`），若某标准号既不在 L1 预装清单、也不在 `retrieved_clause_ids` 中，直接报错 **`UNVERIFIED_STD_CITE`** 打回，强制 Agent 先调用 MCP 查证原文再交稿。

---

### <span style="color:#D83B2D"><u>🔴 13.6 专家信任感增强包：透明思考步骤条（Visible Steps）与企业级零留存/脱敏安全盾牌（直接开工级）</u></span>

> **设计来源与目标**：借鉴 Harvey AI 在高风险专业场景建立“第一眼信任”的两项低成本高杠杆设计，**不新增复杂业务流、不破坏已开发前端骨架**，直接把方案 C 后台已经存在的确定性流水线与脱敏安全网关显性化给总工和设计院院长看。

#### 13.6.1 透明思考步骤条（Visible Steps）

**核心原则**：**严禁前端伪造假进度条**。步骤条展示的每一行，必须 100% 对应后端真实脚本/Hook 发出的状态事件，让总工在 10–25 秒等待期内亲眼看到 AI 正在按工程规范办事。

##### 1. 后端统一 SSE 事件流契约
- **接口**：`GET /api/projects/{project_id}/jobs/{job_id}/stream`（`Content-Type: text/event-stream`）
- **单条事件 JSON 结构**：

```json
{
  "event_id": "evt_003",
  "job_id": "job_ch05_527_9f2a",
  "step_no": 3,
  "step_total": 5,
  "stage": "std_search",
  "label": "按需检索外部规范条款",
  "status": "done",
  "detail": "命中 3 条现行条款：京发改〔2023〕1309号 §3.2、GB 55015-2021 §4.1.2、DB11/687-2024 §5.3",
  "elapsed_ms": 28,
  "timestamp": "2026-12-17T16:10:03+08:00"
}
```
- `status` 枚举：`running`（脉冲蓝点）｜ `done`（绿勾）｜ `warn`（橙叹号，如缺料按留白处理或触发止损）｜ `blocked`（红叉，如硬门禁拦截）。

##### 2. 四类高频任务的确定性步骤清单（直接由后端各阶段 Emitter 触发）

| 任务类型 | 真实后端步骤序列（Visible Steps） | 对应后端埋点位置 |
| :--- | :--- | :--- |
| **单节 AI 写稿** | ① 读取已锁定参数（N 项）→ ② 装配 304/建标强条（L1）→ ③ MCP 检索专业条款（L2）→ ④ 生成正文与证据账本 → ⑤ 机检硬门禁（V1–V11 + 防硬背标准） | `section_pack_builder.py` → `std_search` → `adapters/model_runtime` → `post_submit_gate.py` |
| **客户文件上传抽取** | ① 解析文本/表格页码 → ② 按目标章节匹配形包槽位 → ③ 比对历史真相源生成 Diff → ④ 计算影响半径（Blast Radius） | `excel_ingest.py` / 抽取专家 → `dag_engine.py` |
| **全域联动推演** | ① 冻结参数快照 → ② DAG 确定性重算派生指标 → ③ 扫描定性断言翻红项 → ④ 按拓扑波次生成局部修订补丁 | `dag_engine.py` → `reconciler.py` |
| **统一审校 `/审校`** | ① 确定性机检（脏词/XXXX/跨章打架/废止标）→ ② 历史高发退审雷区比对 → ③ Reasoner 独立盲审 | `verify.py` → `rejections.yaml` → `audit-reviewer` |

##### 3. 前端最小增量渲染规范（0.5 天落地）
- **默认折叠态**：在当前段落上方或右侧 AI 副驾顶部渲染 1 条半透明磨砂玻璃药丸进度条（展示当前 `stage` 文案 + 实时耗时，如 `③ 检索外部规范（命中 3 条）· 0.03s`）；
- **点击展开态**：纵向展开完整 5 步清单，显示每步命中条数与耗时；若某步 `warn`/`blocked`，自动展开并高亮原因；
- **完成后**：自动折叠为 `✓ 已按 5 步工程校核生成（耗时 14.2s）`，点击可回看本段生成时的完整步骤快照。

---

#### 13.6.2 企业级零留存 / 脱敏安全盾牌（Enterprise ZDR & Sanitization Shield）

**核心目标**：把方案 C 在 §13.3 已建好的 **三档隔离模式 + 出网脱敏网关 + 审计日志** 产品化为前端可见、院长可验的合规信任组件，直接打消政府投资项目“涉密/敏感数据外泄”的采购顾虑。

##### 1. 三档安全模式与前端盾牌徽章映射

| 后端 `SECURITY_MODE` | 顶部工具栏盾牌徽章 | 真实技术保障（不可绕过） |
| :--- | :--- | :--- |
| `cloud_sanitized`（默认） | 🛡️ **脱敏保护已开启 · ZDR**（浅绿磨砂） | 经 `pre_outbound_sanitize.py` 强制剥离项目全称、甲方单位、地块号、四至坐标、精确投资额后再调用模型/搜索；商业 API 签署零训练留存（Zero Data Retention）协议。 |
| `vpc_private`（私有云） | 🛡️ **院内专有云 · 零出网**（深蓝磨砂） | 模型与标准库全部部署在设计院内网/专有 VPC，物理禁用公网搜索，数据不出院墙。 |
| `air_gapped`（涉密离线） | 🔒 **完全离线模式**（深灰金锁） | 断网运行本地模型 + 本地 `standards.db`，外网请求熔断为 `0`。 |

##### 2. 审计账本表（统一落盘 `project.db`，零新增数据库）

```sql
CREATE TABLE IF NOT EXISTS outbound_audit_logs (
  log_id           TEXT PRIMARY KEY,
  project_id       TEXT NOT NULL,
  channel          TEXT NOT NULL,     -- llm_api | web_search
  security_mode    TEXT NOT NULL,     -- cloud_sanitized | vpc_private | air_gapped
  action           TEXT NOT NULL,     -- sanitized | passed | blocked_air_gapped
  redacted_count   INTEGER DEFAULT 0, -- 本次自动脱敏替换的敏感实体个数
  redacted_types   TEXT DEFAULT '[]', -- JSON: ["project_name","parcel_id","amount"]
  sanitized_digest TEXT NOT NULL,     -- 脱敏后发出的摘要（绝不反向泄露原敏感词给日志外发）
  created_at       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_proj_time ON outbound_audit_logs(project_id, created_at DESC);
```

##### 3. 前端只读 API 契约（2 个极简接口）
- `GET /api/projects/{project_id}/security/status`：
  ```json
  {
    "security_mode": "cloud_sanitized",
    "zdr_enabled": true,
    "protected_entities_count": 14,
    "total_outbound_calls": 63,
    "total_redacted_hits": 27,
    "blocked_calls": 0,
    "last_audit_at": "2026-12-17T16:10:05+08:00"
  }
  ```
- `GET /api/projects/{project_id}/security/audit-logs?limit=50&format=json|csv`：返回最近 50 条外发脱敏记录，支持 `format=csv` 一键导出给设计院信息安全部归档审查。

##### 4. 前端交互规范（0.5 天落地，零主区改动）
- **常驻入口**：顶部导航栏右侧放 1 枚轻量化盾牌药丸（如 `🛡️ 脱敏保护中 · 已拦截 27 处敏感词`），视觉克制不抢编辑器注意力；
- **点击滑出只读抽屉**：展示 ① 当前安全模式与 ZDR 零训练声明；② 本项目自动受保护敏感实体类别计数（项目名/地块号/甲方/坐标/投资额）；③ 最近外发脱敏审计流水；④ **「导出安全审计日志（CSV）」** 按钮。

---

#### 13.6.3 原生文本型 PDF 的 BBox 同屏高亮对照（零 GPU · 直接开工级）

> **范围边界**：Phase I 仅覆盖**非扫描版（原生文本型）PDF**（规划条件函、电子批复、红头文件、电子可研/纪要等），纯确定性 `PyMuPDF + PDF.js`，零算力成本、总工期 `1.5–2` 人天；**扫描件 PDF 的 OCR 坐标提取与原地纠偏**保留在 [Phase II 模块二](./plan-c-phase2-roadmap.md#2-模块二扫描件-pdf-的-ocr-坐标提取与原地纠偏原生-pdf-高亮已前置至-phase-i)。

##### 1. 后端坐标提取与防断行匹配（`core/scripts/pdf_bbox_locator.py`，单页 `< 30ms`）
- **入库预存 + 按需秒算双兜底**：
  1. 解析原生 PDF 时，先检测单页文本字符数：若 `len(page.get_text("text").strip()) >= 20`，判定为原生文本型 PDF；否则标记 `is_scanned = 1`（Phase I 降级为纯文本摘录，不阻塞流程）；
  2. 将摘录 `text_excerpt` 与 `PyMuPDF (fitz)` 的 `page.search_for()` 匹配，并将所有矩形框 `[x0, y0, x1, y1]` 除以页面宽高 `(page.rect.width, page.rect.height)` 归一化为 **`[0.0, 1.0]` 相对比例坐标**（杜绝不同屏幕缩放/DPI 漂移）；
  3. **中文折行 / 隐藏空格防漏算法**：匹配前对摘录与页文本做去空白归一化；若整句未直接命中，自动降级为匹配 **首 10 字 + 尾 10 字** 两个锚点矩形框并取行区间并集，跨行/跨单元格返回多个矩形组成 `bboxes_json` 数组。

##### 2. 数据表契约（复用 `project.db`，与 Phase II 扫描件 OCR 100% 兼容）

```sql
CREATE TABLE IF NOT EXISTS source_spans (
  span_id       TEXT PRIMARY KEY,
  project_id    TEXT NOT NULL,
  file_id       TEXT NOT NULL,
  page_no       INTEGER NOT NULL,        -- 1-based 页码
  bboxes_json   TEXT NOT NULL,           -- JSON: [{"page":4,"rect":[0.12,0.38,0.86,0.41]}]
  text_excerpt  TEXT NOT NULL,           -- 原文逐字摘录
  text_hash     TEXT NOT NULL,           -- sha256，原件重传时校验是否位移
  is_scanned    INTEGER DEFAULT 0,       -- 0=原生文本型PDF(Phase I高亮) / 1=扫描件(Phase II OCR)
  ocr_conf      REAL DEFAULT 1.0,        -- 预留给 Phase II OCR 置信度
  created_at    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_spans_file_page ON source_spans(file_id, page_no);
```

##### 3. REST API 契约（2 个极简接口）
- `GET /api/projects/{project_id}/spans/{span_id}`：返回 `{file_id, file_name, page_no, total_pages, bboxes, text_excerpt, is_scanned}`（若未预存 `bboxes`，现场调 `pdf_bbox_locator.py` `<30ms` 算完并回写缓存）；
- `GET /api/projects/{project_id}/files/{file_id}/pdf`：支持 HTTP `Range` 分片传输，供前端 `PDF.js` 直接跳页渲染目标单页，无需等待大 PDF 全量下载。

##### 4. 前端同屏交互规范（1 天落地，零主区改动）
- **复用右侧「溯源依据」抽屉**：点击正文任意 `📄 数字` / `🧮 公式` / `📏 约束` / `📝 其他` 角标，若来源为原生 PDF，抽屉下半区自动展开内嵌 `PDF.js` 单页 `<canvas>` 渲染器；
- **精准高亮与居中**：在 `<canvas>` 上叠加绝对定位透明层，按 `bboxes` 百分比坐标绘制半透明琥珀黄高亮框（`rgba(255, 204, 0, 0.35)` + `1.5px` 实线边框），自动 `scrollIntoView({block: 'center'})` 居中展示；
- **50/50 分屏对照**：抽屉右上角提供「⤢ 分屏对照」按钮，一键切换为左正文、右原件 PDF 并排核对；
- **扫描件平滑降级**：若 `is_scanned == 1`，隐藏高亮框，展示纯文本摘录并温和提示 `📄 扫描件原件，可点击打开整页查看（OCR 逐句高亮将于二期支持）`。

---

#### 13.6.4 决定过会的 20% 核心节点：80/20 双轨路由 + 退审红蓝微循环（零前端改动 · 0.5 天落地）

为避免“80% 铺底很稳、20% 决定过会的硬核论证平庸”，在 `adapters/model_runtime/router.py` 增加极简双轨策略：

1. **核心节点打标（`pack.yaml`）**：全篇仅将 **8–12 个决定发改委过会的子节**（如 `2.2 建设必要性与学位缺口`、`3.2 规模红线博弈`、`5.2.5/5.2.7 能源与机电方案比选`、`7.1 投资估算合理性`、`7.2 资金拼盘与补贴测算`）标注 `tier: core_decision`，其余 80% 铺底节仍走 DeepSeek Flash；
2. **直切 Reasoner 推理模型**：`router.py` 检测到 `tier == "core_decision"` 时直接路由至 **DeepSeek Reasoner**（复用既有 API，整本报告增量成本 `< ¥15`）；
3. **写前 1 轮红蓝微循环（Prosecutor-Defender）**：
   - **蓝军（挂载 `rejections.yaml`）**：基于本节事实与历史退审库，先生成 **3 条最刁钻的发改委/财政局退审拷问**；
   - **红军（Reasoner 写稿）**：强制在正文中用政策条款、量化对比与边界前置条件逐条封堵这 3 条拷问，并将 `defended_challenges[]` 随 `submit_draft` 写入审校清单（前端零改动，直接在右侧显示 `🎯 本节已提前封堵 3 个高危退审质疑`）；
4. **LCCA 专用算账器（如 20 年供热全生命周期比选 `lcca_calc.py`）与各行业过会论证骨架库**留待 Phase II 按真实项目滚动沉淀；
5. **判例参考树「动态 MCP 优先 + 静态内置 `ref_tree.json` 兜底」**：当未接入动态历史判例库或无匹配判例时，新建项目选定垂类模板自动挂载插件内置的静态 `plugins/<vertical-id>/ref_tree.json`（0ms 按 `section_id` 取静态 `coverage_topics` 与 `cited_policies`）；一旦接入并选定动态历史判例库，则优先通过 PageIndex MCP 动态检索最小子章节三维 Few-Shot（详见 §13.7）。

---

#### 13.6.5 数据抽取防幻觉双铁律与 8 要素事实契约（< 50 行代码 · 质变级提准）

适用于「客户信息输入抽取专家」与「知识处理专家」的统一结构化抽取校验层（`core/scripts/extract_guard.py`）：

1. **8 要素工程事实原子契约 + `anti_aliases` 伪同义词防线**：
   - 每条抽取出的数值事实必须完整携带 **8 要素**：`{raw_text, value, unit, factor, qualifier, time_or_version, provenance, certainty_status}`（避免现状/新建口径混淆、旧版覆盖新版、暂估数冒充批复铁数）；
   - 槽位词典同时配置 `aliases`（最长词优先匹配）与 **`anti_aliases` 互斥黑名单**（如 `above_countable_area` 互斥 `地下/不计容`，`site_area` 互斥 `代征`），命中互斥词严禁强行归并。
2. **铁律 A：`Quote-Before-Value` 原文存在性硬校验（防编造引用）**：
   - 抽取 JSON Schema 强制 `raw_quote` 排在 `value` 之前；落库前 Python 对原文做去空白归一化子串校验（`norm(raw_quote) in norm(source_page_text)`），**搜不到当场判 `UNVERIFIED_QUOTE` 打回重抽**。
3. **铁律 B：表内守恒定律触发局部重抽（Constraint-Guided Re-Extraction）**：
   - 表格抽取完成后立即跑确定性守恒校验（如 `sum(分项建面) == total_area`、`eng_cost + other_cost + reserve_cost == total_inv`，容差 `≤ 0.5%`）；
   - 一旦失衡，自动构造精准纠偏提示（*“分项之和比总计少 3,200 m²，请复查原表漏行”*）回传原表触发局部重抽（最多 **2 轮止损**，仍不平则标 `🟠 conflict` 交人工确认）。

---

### <span style="color:#D83B2D"><u>🔴 13.7 三大外部知识源（判例库 / 报告模版库 / 标准库）的「动态 MCP 优先 + 内置静态预配置兜底」双轨工程规范（2026-12-18 新增）</u></span>

> **背景与核心工程约束**：在产品交付演进期，外部独立的 **「历史判例库（`vault_db` · PageIndex MCP）」**、**「报告模版库（`foundry_db`）」** 与 **「标准规范库（`standards.db` · Standard MCP）」** 处于逐步建设与数据扩充状态。因此，方案 C **100% 保留所有本地垂类插件内置的静态预配置资产（`ref_tree.json`、`gold_snippets/ch01~ch10.md` 整章 300 字死切片、`pack.yaml`、`norms.yaml`）**，统一采用 **「动态库可用且命中时优先走动态 MCP 精准检索，未建好/未选择/未命中时毫秒级无缝回退本地静态预配置」** 的双轨架构。

#### 1. 三大知识源双轨回退矩阵（支持单子章节细粒度自动降级）

| 知识维度 | 优先级 1：动态库 / MCP 模式（已建库且选定/匹配成功） | 优先级 2：插件内置静态预配置兜底（库未建好 / 未选判例 / 该子节未命中） |
| :--- | :--- | :--- |
| **判例参考（Few-Shot）** | 调 **PageIndex 判例库 MCP**（纯无向量多级树 ReAct 导航：`browse_directory` 逐层浏览 `章 → 子章节 → 三级/四级` + 未命中回退上级目录/跨章扫描 `key_items` → `read_section(mode="skeleton_only")`）：按恰当写作颗粒度注入三维参考契约（**①覆盖关键内容与表头 + ②判例字数与建议区间 + ③文体措辞句式与脱敏骨架**） | **100% 保留现有静态预置**：当未建判例库、未选判例、跨级回退后仍无匹配子节，或命中的动态判例该节**不足 100 字（`is_sparse=true`）**时，0ms 自动挂载插件内置 `plugins/<id>/ref_tree.json` + `gold_snippets/ch01.md ~ ch10.md`（整章 ~300 字脱敏死切片） |
| **行业规则（模版）** | 从 **报告模版库（`foundry_db`）** 拉取最新维护的 11 章固定结构、建议子节、跨章传导 DAG、专业公式链与抽象政策槽 | 自动加载本地插件目录预置的静态 `plugins/<id>/pack.yaml` + `outline.yaml` + `rules.yaml` |
| **技术规范（标准）** | 调 **标准库 MCP**（`std_search` / `std_get_clause`）：按子节拉取现行强条原文，并**自动检测替换动态判例中引用的已废止旧标** | 自动注入本地插件预置的静态 L1 高频强条（`norms.yaml` / `standards/*.md`）；对未查到条文原文的标准仅允许引用标准书名、严禁编造具体条号 |

#### 2. PageIndex 多级目录树粒度治理与 ReAct「下钻 + 回退」协议（基于真实 221 页终稿实测固化）

1. **建库侧粒度治理（`L1/L2` 骨架保护 + `L2` 以下代价合并保留 `key_items`）**：
   - 解析 Word 原生 `w:outlineLvl`（`0..3 → L1..L4`）完整还原 4 级树，**第 1~10 章的 `L1`（一级章）与 `L2`（二级标准子章节，全书约 40 节）100% 保护不向上塌缩**（避免通用 QA 树合并把整章吞成一个大节点导致写作 Agent 丢失子章节独立字数配比）；
   - **`L2` 以下自适应收放**：若子树总字数 `< 2,200 字`（如 `1.1 项目概况` 下属 9 个十几字属性条目、`9.2 风险分析` 下属 4 类风险），自动将碎子节点收拢回 `L2` 父节点，并将原三级/四级标题完整保存在父节点的 **`key_items`** 数组中（既消灭碎块与同名冲突，又零丢失目录路由线索）；仅当子树 `≥ 2,200 字`（如第 5 章 6.2 万字《项目建设方案》、2.2 万字《初步能源系统》）时保留 `L3 / L4` 深层专业节点。
2. **检索侧 ReAct 状态机（零向量、零关键词盲猜，上限 `max_hops = 4` 跳）**：
   - **Hop 1~2（章 → 子章节停靠或深钻）**：调用 `browse_directory("root")` 定位目标 `L1` 章，再 `browse_directory(ch_id)` 浏览 `L2` 子章节卡片（含标题、字数、表数、`key_items`、`child_titles`）。若命中 `L2` 粒度适中（`≤ 3,500 字` 或无下级），直接停靠整节读取；若命中超大专业节（`> 3,500 字` 且有 `L3/L4`），继续逐级下钻；
   - **纵向回退（Backtrack-Up）**：若新项目大纲设了三级节（如 `7.2.1 财政资金年度安排`），而下钻判例 `7.2 资金筹措` 发现 `children = []`（或下一级无对应细分），自动回退至父节点 `7.2` 整节读取；
   - **横向跨章回退（Backtrack-Root）**：若预期章下所有 `L2` 均未覆盖目标主题（如在 `第4章 市政配套` 找“所在地能源供应条件”未果），自动回退至 `root` 扫描全书各章 `L2` 的 `key_items`，跨章重定位至实际承载节（如 `第8章 → 8.3 资源和能源利用效果分析`）；
   - **过简节点二次降级（`< 100 字` Sparse Guard）**：若命中的动态判例子节原文 `< 100 字`（如某判例 `7.2 资金筹措` 仅一句话 19 字），自动尝试次选判例，仍不足则无缝叠加本地内置静态 `gold_snippets/chXX.md` 兜底。

#### 3. `context_assembler.py` 槽位 5 子章节参考解析器标准实现（ReAct 树导航 + 静态兜底）

```python
def resolve_subsection_reference(project_ctx, chapter_id: str, chapter_title: str, sub_sec_id: str, sub_title: str) -> dict:
    """写每个章节/子章节时自动触发：PageIndex 多级树 ReAct 导航优先 -> 过简/未命中回退内置静态 ref_tree + gold_snippets。"""
    if project_ctx.vault_mcp_client and project_ctx.use_dynamic_precedent:
        candidate_cases = project_ctx.selected_case_ids or project_ctx.auto_paired_case_ids
        for cid in candidate_cases:
            nav = project_ctx.vault_mcp_client.react_tree_retrieve(
                case_id=cid,
                chapter_hint=chapter_title,
                target_topic=f"{sub_title} {' '.join(project_ctx.subtypes)}",
                max_hops=4,
            )
            if nav.get("status") == "hit_dynamic_precedent":
                sec_ref = nav["reference"]
                cited_stds = sanitize_standards_via_std_mcp(project_ctx.std_mcp_client, sec_ref.get("cited_standards", []))
                return {
                    "source_mode": "dynamic_precedent_mcp",
                    "case_id": cid,
                    "matched_section_id": nav["selected_section_id"],
                    "matched_section": sec_ref["title"],
                    "react_hops": nav["hops_used"],
                    "agent_reference_contract": sec_ref["agent_reference_contract"],
                    "table_schemas": sec_ref.get("table_schemas", []),
                    "cited_standards": cited_stds,
                    "fewshot_skeleton": sec_ref["skeleton_text"],
                }
            # 若 status == "hit_sparse_need_secondary_fallback" (<100字)，自动继续循环尝试下一本判例，均不满足则落入下方静态保底

    # 无判例库 / 未选择判例 / 跨级回退未命中 / 判例该节过简(<100字) -> 100% 回退插件内置静态 ref_tree.json + 整章 300 字死切片
    static_node = lookup_builtin_ref_tree(project_ctx.plugin_dir / "ref_tree.json", sub_sec_id)
    static_snippet = read_builtin_gold_snippet(project_ctx.plugin_dir / "gold_snippets" / f"{chapter_id}.md")
    return {
        "source_mode": "static_builtin_fallback",
        "matched_section": static_node.get("title", chapter_title),
        "agent_reference_contract": {
            "1_key_content_points": static_node.get("coverage_topics", []),
            "2_length_guide": static_node.get("char_budget", {"recommended_char_range": [400, 1200]}),
            "3_style_and_diction": {"register": "内置工程咨询标准语体（think-tank-style.md）"},
        },
        "table_schemas": static_node.get("table_schemas", []),
        "cited_standards": static_node.get("cited_policies", []),
        "fewshot_skeleton": static_snippet,
    }
```

</div>
