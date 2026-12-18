# 行业规则工坊（形包系统 · `foundry_db`）

> **核心消费者**：方案 C「可研写作 Agent」（前端为面向总工的 Agent 规则包编译、质检与微调控制台）。  
> **系统边界**：本目录仅承载 **「类别级共性规则包（Shape Pack v3.0）」**，已与单篇案例判例检索系统（[../pageindex/](../pageindex/) · `vault_db`）彻底物理分离为 **2 个独立系统、2 套独立数据库**。

## 目录清单

- **[PRD-knowledge-studio-frontend.md](./PRD-knowledge-studio-frontend.md)**（`v6.0`）：面向写作 Agent 的 12 大类可复用工程逻辑契约、`foundry_db` PostgreSQL DDL 与双库协同运行时协议。
- **[knowledge-studio-workspace.html](./knowledge-studio-workspace.html)**：行业规则工坊前端原型（内置 221 页《将台乡完全中学》41 张业务表与 1,853 段正文全量实测提取数据：11 章固定结构与 39 个建议子节、10 条跨章传导 DAG、9 组章节固定标准、7 类抽象政策槽位、6 组提资与防幻觉探针、59 条公式/水暖电热平衡/选型限值/招投标风险规则、33 类标准业务空表与第 11 章附图边界、6 处真实终稿跨章冲突）。
- **[知识处理专家-方案C重构版-v2.9.zip](./知识处理专家-方案C重构版-v2.9.zip)**：升级版纯形包专家底座（`docx_role_miner.py v3` + `shape_to_pack.py v3.0`，零 `PageIndex`/`ref_tree` 耦合，`eval_plugin_e2e.py` `13/13` 满分通过）。
- **[smoke-data/](./smoke-data/)**：真实样本确定性抽取脚本 `build_smoke.py`、结构化产物 `jiangtai-smoke.json` 与前端注入器 `patch_frontend.py`。
