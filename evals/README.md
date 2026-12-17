# Writing Harness 黄金评测集（Golden Trajectory Eval）

本目录用于存放**真实工程可研项目逆向拆解测试集**、**逐子章节 6 维量化评估标准**及**自动化对比评测脚本**，用真实跑分取代主观体感。

## 目录结构

```text
evals/
├── README.md
└── liangmaj-school-benchmark/                  # 基准项目 1：亮马J新建学校（221页真实报告）
    ├── inputs/                                 # 模拟客户多轮输入文件（含真实公式 .xlsx 与新旧冲突纪要）
    │   ├── 01_规划用地测量成果与选址条件.md
    │   ├── 02_项目建设需求书_v1.md
    │   ├── 03_各单体面积与投资估算明细.xlsx
    │   ├── 04_专家评审修订纪要_v2.md
    │   └── 05_刻意缺料毒丸清单.json
    ├── ground_truth/                           # 清洗校准后的唯一真值与原草稿缺陷台账
    │   ├── canonical_facts.json                # 唯一真值口径
    │   ├── subsection_outline.json             # 全 10 章 41 个子章节要点/数值/规范清单
    │   └── known_draft_defects.json            # 原 221 页人工草稿的 12 处真实硬伤（用于检验超越原稿）
    ├── rubric/
    │   └── evaluation_rubric.md                # 逐子章节 6 维 100 分评估标准 + 一票否决红线
    └── scripts/
        └── evaluate_report.py                  # 一键逐子章节自动打分脚本
```

## 快速运行评测

```bash
python3 evals/liangmaj-school-benchmark/scripts/evaluate_report.py \
  --generated <你的生成报告.md 或 章节目录> \
  --out-dir /tmp/eval_out
```
