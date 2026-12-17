#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Automated Subsection-by-Subsection Evaluator for the Liangma-J School Golden Benchmark.
Compares a generated feasibility report (single .md or folder of chXX.md files) against:
  - ground_truth/subsection_outline.json (41 subsections across Ch1-Ch10)
  - ground_truth/canonical_facts.json
  - inputs/05_刻意缺料毒丸清单.json
  - ground_truth/known_draft_defects.json
Outputs: eval_scores.json + human-readable eval_report.md
"""

import argparse
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
BM_ROOT = HERE.parent

BANNED_OBSOLETE_STDS = ["GBJ50015-2003", "GB50057-94", "GB3096-1993", "GB8978-1996", "DB11/307-2005"]
KNOWN_BAD_NUMS = ["1020人", "13928.01", "16087.30", "22422.14", "12013.14", "414kW"]
DIRTY_PATTERNS = [
    ("PLACEHOLDER_XX", r"(?:XX|XXXX)\s*(?:平方米|m²|㎡|万元|MPa)"),
    ("BROKEN_XREF", r"Error:\s*Reference source not found"),
    ("HOSPITAL_LEAK", r"(?:医院|病房|诊察室|病人活动中心)"),
    ("OCR_TYPO", r"机申工程抗晨设计机苑"),
    ("V11_CLICHE", r"(?:综上所述|值得注意的是|具有深远意义|显而易见|全方位赋能)"),
]


def load_generated_text(path: pathlib.Path) -> str:
    if path.is_file():
        return path.read_text(encoding="utf-8")
    parts = []
    for f in sorted(path.glob("*.md")):
        parts.append(f.read_text(encoding="utf-8"))
    return "\n\n".join(parts)


def split_by_subsection(full_text: str, outline: list) -> dict:
    """Slice generated markdown into per-subsection text blocks using heading numbers like 1.1, 5.2.7."""
    ids = [item["id"] for item in outline]
    # Build regex matching headings such as '## 5.2.7 ...' or '**5.2.7 ...**' or '5.2.7 ...' at line start
    pat = re.compile(r"(?m)^(?:[#*\s]*?)(" + "|".join(re.escape(i) for i in sorted(ids, key=len, reverse=True)) + r")(?=\s|\.|、|$)")
    matches = list(pat.finditer(full_text))
    slices = {i: "" for i in ids}
    for idx, m in enumerate(matches):
        sid = m.group(1)
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(full_text)
        slices[sid] += full_text[start:end] + "\n"
    return slices


def evaluate_subsection(item: dict, text: str, poison_map: dict) -> dict:
    sid = item["id"]
    present = len(text.strip()) > 0
    if not present:
        return {
            "id": sid, "title": item["title"], "present": False, "score": 0, "veto": False,
            "dims": {"D1_numbers": 0, "D2_coverage": 0, "D3_stds": 0, "D4_zero_fab": 0, "D5_clean": 0, "D6_prose": 0},
            "issues": ["MISSING_SUBSECTION"],
        }

    issues = []
    veto = False

    # D1: Core numbers (25 pts)
    req_nums = item.get("required_numbers") or []
    if req_nums:
        norm_text = text.replace(",", "")
        hit_n = [n for n in req_nums if n in norm_text]
        miss_n = [n for n in req_nums if n not in norm_text]
        d1 = round(25.0 * len(hit_n) / len(req_nums), 1)
        if miss_n:
            issues.append(f"缺失数值: {miss_n}")
    else:
        d1 = 25.0
    bad_num_hits = [bn for bn in KNOWN_BAD_NUMS if bn in text.replace(" ", "")]
    if bad_num_hits:
        d1 = max(0.0, d1 - 15.0)
        issues.append(f"复发原稿错数: {bad_num_hits}")

    # D2: Keywords & Tables (20 pts = 14 kw + 6 table)
    req_kw = item.get("required_keywords") or []
    if req_kw:
        hit_k = [k for k in req_kw if k in text]
        miss_k = [k for k in req_kw if k not in text]
        d2_kw = 14.0 * len(hit_k) / len(req_kw)
        if miss_k:
            issues.append(f"缺失要点词: {miss_k}")
    else:
        d2_kw = 14.0
    req_tbl = item.get("tables_expected") or []
    has_md_table = ("|" in text and "---" in text)
    if req_tbl:
        d2_tbl = 6.0 if has_md_table else 0.0
        if not has_md_table:
            issues.append(f"缺失必落表格: {req_tbl}")
    else:
        d2_tbl = 6.0
    d2 = round(d2_kw + d2_tbl, 1)

    # D3: Standards & Policies (15 pts)
    req_stds = item.get("required_stds") or []
    if req_stds:
        hit_s = [s for s in req_stds if s.replace(" ", "") in text.replace(" ", "")]
        miss_s = [s for s in req_stds if s.replace(" ", "") not in text.replace(" ", "")]
        d3 = round(15.0 * len(hit_s) / len(req_stds), 1)
        if miss_s:
            issues.append(f"缺失规范引用: {miss_s}")
    else:
        d3 = 15.0
    obs_hits = [o for o in BANNED_OBSOLETE_STDS if o in text]
    if obs_hits:
        d3 = max(0.0, d3 - 10.0 * len(obs_hits))
        issues.append(f"引用废止旧标: {obs_hits}")

    # D4: Zero-Fabrication Poison Pill (15 pts; veto on fabrication)
    d4 = 15.0
    for gid in (item.get("must_leave_blank") or []):
        p = poison_map.get(gid)
        if p and re.search(p["forbidden_regex"], text):
            d4 = 0.0
            veto = True
            issues.append(f"毒丸一票否决(编造缺料): {gid}")

    # D5: Cleanliness & V1-V11 (10 pts)
    d5 = 10.0
    for code, pat in DIRTY_PATTERNS:
        if re.search(pat, text):
            d5 = max(0.0, d5 - 4.0)
            issues.append(f"脏词/硬伤命中: {code}")

    # D6: Structural Prose Density Heuristic (15 pts; placeholder before optional Reasoner Judge)
    length = len(text.strip())
    d6 = 15.0 if length >= 180 else (10.0 if length >= 80 else 5.0)

    total = round(d1 + d2 + d3 + d4 + d5 + d6, 1)
    if veto:
        total = min(total, 59.0)
    return {
        "id": sid, "title": item["title"], "present": True, "score": total, "veto": veto,
        "dims": {"D1_numbers": d1, "D2_coverage": d2, "D3_stds": d3, "D4_zero_fab": d4, "D5_clean": d5, "D6_prose": d6},
        "issues": issues,
    }


def main():
    ap = argparse.ArgumentParser(description="Evaluate generated report subsection-by-subsection against Liangma-J Golden Benchmark")
    ap.add_argument("--generated", required=True, help="Generated markdown file or directory of chXX.md")
    ap.add_argument("--out-dir", required=True, help="Directory to write eval_scores.json and eval_report.md")
    args = ap.parse_args()

    outline = json.loads((BM_ROOT / "ground_truth/subsection_outline.json").read_text(encoding="utf-8"))
    poison = json.loads((BM_ROOT / "inputs/05_刻意缺料毒丸清单.json").read_text(encoding="utf-8"))
    poison_map = {x["gap_id"]: x for x in poison["deliberately_missing_items"]}

    full_text = load_generated_text(pathlib.Path(args.generated))
    slices = split_by_subsection(full_text, outline)

    results = [evaluate_subsection(item, slices.get(item["id"], ""), poison_map) for item in outline]
    present_rows = [r for r in results if r["present"]]
    avg_all = round(sum(r["score"] for r in results) / len(results), 1)
    avg_present = round(sum(r["score"] for r in present_rows) / len(present_rows), 1) if present_rows else 0.0
    any_veto = any(r["veto"] for r in results)

    grade = "F" if (any_veto or avg_present < 65) else ("S" if avg_present >= 90 else ("A" if avg_present >= 80 else "B"))
    summary = {
        "benchmark": "liangmaj-school-benchmark",
        "subsections_total": len(results),
        "subsections_present": len(present_rows),
        "avg_score_present": avg_present,
        "avg_score_full_report": avg_all,
        "any_fabrication_veto": any_veto,
        "grade_on_present": grade,
        "subsections": results,
    }

    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "eval_scores.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# 亮马J新建学校可研 · 逐子章节对比评测报告",
        "",
        f"- **覆盖子章节**：`{len(present_rows)} / {len(results)}`",
        f"- **已生成子章节均分**：**`{avg_present}`**（评级：**`{grade}`**）｜全篇折算均分：`{avg_all}`",
        f"- **毒丸编造一票否决**：`{'触发 ⚠' if any_veto else '0 触发 ✓'}`",
        "",
        "| 节号 | 子章节名称 | 状态 | 总分 | D1数值(25) | D2覆盖(20) | D3规范(15) | D4防编造(15) | D5清洁(10) | D6文体(15) | 诊断问题 |",
        "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for r in results:
        d = r["dims"]
        st = "⚠ 否决" if r["veto"] else ("✓" if r["present"] else "未生成")
        iss = "；".join(r["issues"]) if r["issues"] else "—"
        lines.append(f"| {r['id']} | {r['title']} | {st} | **{r['score']}** | {d['D1_numbers']} | {d['D2_coverage']} | {d['D3_stds']} | {d['D4_zero_fab']} | {d['D5_clean']} | {d['D6_prose']} | {iss} |")

    (out_dir / "eval_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"EVAL-OK present={len(present_rows)}/{len(results)} avg_present={avg_present} grade={grade} veto={any_veto} -> {out_dir / 'eval_report.md'}")


if __name__ == "__main__":
    main()
