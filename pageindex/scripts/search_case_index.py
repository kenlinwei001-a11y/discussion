#!/usr/bin/env python3
"""
search_case_index.py — 历史判例库（PageIndex Vault）三级漏斗检索与对标引擎（纯 Python 标准库）

提供 4 个与 MCP 1:1 对应的核心检索动作：
1. search_cases      — 按【建设性质 + 报告时间区间 + 行业/地区 + 单体/难点标签 + 面积量级】召回近似终稿 Top-K；
2. locate_sections   — 在命中判例（或跨行业全库）的单篇 PageIndex 树上精确定位目标小节（如“用地紧缺”、“食堂”、“绿建三星”）；
3. read_section      — 读取单篇小节内容：支持 skeleton_only（给 AI 借骨架，剥离 <case_val>）与 sidecar_view（给人同屏对照，保留 <case_val> 警示）；
4. benchmark_cost    — 聚合命中终稿的净口径工程费单方、二类费率、预备费率中位数，并对新项目拟报单方给出偏离预警。
"""
import argparse
import json
import math
import statistics
from pathlib import Path
from typing import Any, Dict, List, Optional


def load_vault(cases_root: Path) -> List[Dict[str, Any]]:
    vault = []
    if not cases_root.is_dir():
        return vault
    for mf_path in sorted(cases_root.glob("*/case_manifest.json")):
        cdir = mf_path.parent
        manifest = json.loads(mf_path.read_text(encoding="utf-8"))
        tree = json.loads((cdir / "case_tree.json").read_text(encoding="utf-8"))
        vault.append({"dir": cdir, "manifest": manifest, "tree": tree})
    return vault


def search_cases(
    vault: List[Dict[str, Any]],
    build_nature: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    sector: Optional[str] = None,
    region: Optional[str] = None,
    tags: Optional[List[str]] = None,
    target_area_m2: Optional[float] = None,
    top_k: int = 5,
) -> List[Dict[str, Any]]:
    results = []
    req_tags = set(tags or [])
    for item in vault:
        m = item["manifest"]
        if build_nature and build_nature != "ALL" and m.get("build_nature") != build_nature:
            continue
        rdate = m.get("report_date", "2025-01")
        if date_from and rdate < date_from:
            continue
        if date_to and rdate > date_to:
            continue

        s_sector = 1.0 if (not sector or sector in m.get("sector_path", "")) else (
            0.5 if sector.split("/")[0].strip() in m.get("sector_path", "") else 0.1
        )
        s_region = 1.0 if (not region or region in m.get("region_scope", "")) else (
            0.6 if region.split("-")[0] in m.get("region_scope", "") else 0.2
        )
        rec_tags = set(m.get("category_tags", []))
        s_tags = (len(req_tags & rec_tags) / len(req_tags)) if req_tags else 1.0

        rec_area = m.get("scale_metrics", {}).get("total_area_m2") or 0.0
        if target_area_m2 and target_area_m2 > 0 and rec_area > 0:
            s_scale = max(0.0, 1.0 - abs(math.log(target_area_m2 / rec_area)) / math.log(3.0))
        else:
            s_scale = 1.0

        score = round(40 * s_sector + 25 * s_region + 20 * s_tags + 15 * s_scale, 1)
        results.append({
            "case_id": m["case_id"],
            "title": m["title"],
            "similarity_score": score,
            "report_date": rdate,
            "build_nature": m["build_nature"],
            "sector_path": m["sector_path"],
            "region_scope": m["region_scope"],
            "total_area_m2": rec_area,
            "cost_benchmark": m.get("cost_benchmark", {}),
            "matched_tags": sorted(req_tags & rec_tags) if req_tags else m.get("category_tags", []),
            "all_tags": m.get("category_tags", []),
        })

    results.sort(key=lambda x: (-x["similarity_score"], x["report_date"]), reverse=True)
    results.sort(key=lambda x: -x["similarity_score"])
    return results[:top_k]


def locate_sections(
    vault: List[Dict[str, Any]],
    query: str,
    case_ids: Optional[List[str]] = None,
    top_k: int = 8,
) -> List[Dict[str, Any]]:
    terms = [t.strip() for t in query.replace("，", " ").replace(",", " ").split() if t.strip()]
    hits = []
    for item in vault:
        m = item["manifest"]
        if case_ids and m["case_id"] not in case_ids:
            continue
        # 建立 chunk 快速文本索引用于树节点+正文双层验证
        chunk_map = {}
        chk_file = item["dir"] / "case_chunks.jsonl"
        if chk_file.is_file():
            for line in chk_file.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    c = json.loads(line)
                    chunk_map[c["section_id"]] = c

        for nd in item["tree"].get("nodes", []):
            sid = nd["section_id"]
            title_blob = nd["title"] + " " + " ".join(nd.get("coverage_topics", []))
            tbl_blob = " ".join(" ".join(ts.get("columns", [])) for ts in nd.get("table_schemas", []))
            std_blob = " ".join(nd.get("cited_standards", []))
            raw_blob = chunk_map.get(sid, {}).get("raw_text", "")

            node_score = 0.0
            matched_terms = []
            for tm in terms:
                s = 0.0
                if tm in nd["title"]:
                    s += 12.0
                if tm in title_blob:
                    s += 7.0
                if tm in tbl_blob:
                    s += 6.0
                if tm in std_blob:
                    s += 5.0
                if tm in raw_blob:
                    s += 4.0
                if s > 0:
                    node_score += s
                    matched_terms.append(tm)

            if node_score > 0:
                # 倾向具体二级小节而非宽泛一级章
                if nd.get("level") == 2:
                    node_score += 2.5
                hits.append({
                    "case_id": m["case_id"],
                    "case_title": m["title"],
                    "report_date": m["report_date"],
                    "build_nature": m["build_nature"],
                    "section_id": sid,
                    "parent_title": nd.get("parent_title", ""),
                    "section_title": nd["title"],
                    "level": nd["level"],
                    "score": round(node_score, 1),
                    "matched_terms": matched_terms,
                    "writing_mode": nd.get("writing_mode"),
                    "char_budget": nd.get("char_budget"),
                    "coverage_topics": nd.get("coverage_topics", []),
                    "style_diction": nd.get("style_diction", {}),
                    "table_schemas": nd.get("table_schemas", []),
                    "cited_standards": nd.get("cited_standards", []),
                    "chunk_id": nd.get("chunk_id"),
                })

    hits.sort(key=lambda x: -x["score"])
    return hits[:top_k]


def read_section(vault: List[Dict[str, Any]], case_id: str, section_id: str, mode: str = "sidecar_view") -> Dict[str, Any]:
    for item in vault:
        if item["manifest"]["case_id"] != case_id:
            continue
        for line in (item["dir"] / "case_chunks.jsonl").read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            c = json.loads(line)
            if c["section_id"] == section_id:
                if mode == "skeleton_only":
                    return {
                        "case_id": case_id,
                        "section_id": section_id,
                        "parent_title": c.get("parent_title", ""),
                        "title": c["title"],
                        "mode": "skeleton_only",
                        "writing_mode": c["writing_mode"],
                        "agent_reference_contract": {
                            "1_key_content_points": c["coverage_topics"],
                            "2_length_guide": c.get("length_guide", {"actual_chars": c.get("chars", 0)}),
                            "3_style_and_diction": c.get("style_diction", {}),
                        },
                        "table_schemas": c["table_schemas"],
                        "cited_standards": c["cited_standards"],
                        "skeleton_text": c["skeleton_text"],
                    }
                return {
                    "case_id": case_id,
                    "section_id": section_id,
                    "parent_title": c.get("parent_title", ""),
                    "title": c["title"],
                    "mode": "sidecar_view",
                    "writing_mode": c["writing_mode"],
                    "agent_reference_contract": {
                        "1_key_content_points": c["coverage_topics"],
                        "2_length_guide": c.get("length_guide", {"actual_chars": c.get("chars", 0)}),
                        "3_style_and_diction": c.get("style_diction", {}),
                    },
                    "table_schemas": c["table_schemas"],
                    "masked_html": c["masked_html"],
                    "skeleton_text": c["skeleton_text"],
                }
    return {"error": "section_not_found", "case_id": case_id, "section_id": section_id}


def benchmark_cost(matched_cases: List[Dict[str, Any]], proposed_eng_unit_cost: Optional[float] = None) -> Dict[str, Any]:
    eng_units = [
        c["cost_benchmark"]["eng_unit_cost_yuan_m2"]
        for c in matched_cases
        if c.get("cost_benchmark", {}).get("eng_unit_cost_yuan_m2")
    ]
    if not eng_units:
        return {"sample_count": 0, "warning": None}
    med = round(statistics.median(eng_units))
    out: Dict[str, Any] = {
        "sample_count": len(eng_units),
        "median_eng_unit_cost_yuan_m2": med,
        "min_eng_unit_cost_yuan_m2": min(eng_units),
        "max_eng_unit_cost_yuan_m2": max(eng_units),
        "warning": None,
    }
    if proposed_eng_unit_cost:
        dev = round((proposed_eng_unit_cost - med) * 100.0 / med, 1)
        out["proposed_eng_unit_cost"] = proposed_eng_unit_cost
        out["deviation_pct"] = dev
        if abs(dev) > 25.0:
            out["warning"] = (
                f"拟报工程费单方 {proposed_eng_unit_cost:.0f} 元/m² 较同类过会终稿中位数 "
                f"({med} 元/m²) 偏离 {dev:+.1f}%，建议核查地下室占比或特殊工艺设备费口径。"
            )
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="历史判例库（PageIndex Vault）三级漏斗检索与造价对标 CLI")
    ap.add_argument("--cases-dir", required=True, help="判例库根目录（如 pageindex/cases）")
    ap.add_argument("--build-nature", default="ALL")
    ap.add_argument("--date-from", default=None)
    ap.add_argument("--date-to", default=None)
    ap.add_argument("--query", default=None, help="按主题/难点检索单篇小节，如 '用地标准 风雨操场' 或 '绿建三星'")
    ap.add_argument("--read-case", default=None)
    ap.add_argument("--read-sec", default=None)
    ap.add_argument("--mode", default="sidecar_view", choices=["sidecar_view", "skeleton_only"])
    ap.add_argument("--proposed-cost", type=float, default=None)
    args = ap.parse_args()

    vault = load_vault(Path(args.cases_dir))
    cases = search_cases(vault, build_nature=args.build_nature, date_from=args.date_from, date_to=args.date_to)
    out: Dict[str, Any] = {
        "matched_cases": cases,
        "cost_benchmark_guard": benchmark_cost(cases, args.proposed_cost),
    }
    if args.query:
        out["located_sections"] = locate_sections(vault, args.query, [c["case_id"] for c in cases])
    if args.read_case and args.read_sec:
        out["section_content"] = read_section(vault, args.read_case, args.read_sec, args.mode)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
