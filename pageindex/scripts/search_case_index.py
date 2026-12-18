#!/usr/bin/env python3
"""
search_case_index.py — 历史判例库（PageIndex Vault）多级目录树导航与 ReAct 下钻/回退引擎（纯 Python 标准库）

提供与推演写作 Agent MCP 1:1 对应的 4 个纯树型检索原语（无向量、零词频盲猜依赖）：
1. search_cases          — 按【建设性质 + 报告时间区间 + 行业/地区 + 单体/难点标签 + 面积量级】筛出 1~3 本目标终稿判例；
2. browse_directory      — 浏览判例多级索引目录（传 "root" 返回 L1 章目录；传任意父节点如 "ch01" / "ch05.2" / "ch05.2.7" 逐级展开下属子目录卡片及内聚 key_items）；
3. read_section          — 读取选定节点（支持父节点整节聚合读取或深层叶节点读取）的三维写作参考契约（覆盖要点 + 字数配比与过简兜底标记 + 脱敏文体骨架）；
4. react_tree_retrieve   — 推演写作 Agent 的 ReAct「章 -> 子章节 -> 三级/四级下钻 + 纵向回退父目录 + 跨章扫描 key_items 重定位」状态机执行器（默认上限 4 跳）。
（同时保留 locate_sections 与 benchmark_cost 供跨全篇细项兜底及管理端造价校验）
"""
import argparse
import json
import math
import statistics
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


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
            "level_breakdown": m.get("stats", {}).get("level_breakdown", {}),
            "cost_benchmark": m.get("cost_benchmark", {}),
            "matched_tags": sorted(req_tags & rec_tags) if req_tags else m.get("category_tags", []),
            "all_tags": m.get("category_tags", []),
        })

    results.sort(key=lambda x: (-x["similarity_score"], x["report_date"]))
    return results[:top_k]


def _find_case(vault: List[Dict[str, Any]], case_id: str) -> Optional[Dict[str, Any]]:
    for item in vault:
        if item["manifest"]["case_id"] == case_id:
            return item
    return None


def _resolve_node(nodes: List[Dict[str, Any]], ref_id: str) -> Optional[Dict[str, Any]]:
    for nd in nodes:
        if nd["section_id"] == ref_id or nd.get("node_id") == ref_id:
            return nd
    return None


def browse_directory(
    vault: List[Dict[str, Any]],
    case_id: str,
    parent_id: str = "root",
    include_l2_overview: bool = False,
) -> Dict[str, Any]:
    """
    浏览多级目录树（零正文加载，极低 Token 开销）：
    - parent_id="root"：返回全书 L1 章目录（若 include_l2_overview=True，一并附带每章下属 L2 子章节标题列表供跨章回退快速定位）；
    - parent_id="ch01" / "ch05.2" / "ch05.2.7"（或对应 node_id）：返回该节点的直接子目录卡片及 parent_id 回退指针。
    """
    item = _find_case(vault, case_id)
    if not item:
        return {"error": "case_not_found", "case_id": case_id}
    nodes = item["tree"].get("nodes", [])
    by_sid = {n["section_id"]: n for n in nodes}

    if parent_id in ("root", "", None):
        children = [n for n in nodes if n["level"] == 1]
        current = {"section_id": "root", "parent_id": "", "level": 0, "title": item["manifest"]["title"]}
    else:
        cur_nd = _resolve_node(nodes, parent_id)
        if not cur_nd:
            return {"error": "node_not_found", "case_id": case_id, "parent_id": parent_id}
        children = [by_sid[cid] for cid in cur_nd.get("children_ids", []) if cid in by_sid]
        current = {
            "node_id": cur_nd.get("node_id"),
            "section_id": cur_nd["section_id"],
            "parent_id": cur_nd.get("parent_id") or "root",
            "level": cur_nd["level"],
            "title": cur_nd["title"],
            "chars": cur_nd.get("chars", 0),
            "tables_count": cur_nd.get("tables_count", 0),
            "key_items": cur_nd.get("key_items", []),
            "is_sparse": cur_nd.get("is_sparse", False),
        }

    cards = []
    for c in children:
        card: Dict[str, Any] = {
            "node_id": c.get("node_id"),
            "section_id": c["section_id"],
            "parent_id": c.get("parent_id") or "root",
            "level": c["level"],
            "title": c["title"],
            "chars": c.get("chars", 0),
            "tables_count": c.get("tables_count", 0),
            "has_children": bool(c.get("children_ids")),
            "children_count": len(c.get("children_ids", [])),
            "key_items": c.get("key_items", []),
            "child_titles": c.get("child_titles", []),
            "is_sparse": c.get("is_sparse", False),
            "summary": c.get("summary", ""),
        }
        if include_l2_overview and c["level"] == 1:
            l2_kids = [by_sid[cid] for cid in c.get("children_ids", []) if cid in by_sid]
            card["l2_outline"] = [
                {
                    "section_id": k["section_id"],
                    "title": k["title"],
                    "chars": k.get("chars", 0),
                    "key_items": k.get("key_items", [])[:8],
                    "child_titles": k.get("child_titles", [])[:8],
                }
                for k in l2_kids
            ]
        cards.append(card)

    return {"case_id": case_id, "current": current, "children": cards}


def read_section(
    vault: List[Dict[str, Any]],
    case_id: str,
    section_id: str,
    mode: str = "skeleton_only",
) -> Dict[str, Any]:
    item = _find_case(vault, case_id)
    if not item:
        return {"error": "case_not_found", "case_id": case_id}
    for line in (item["dir"] / "case_chunks.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        c = json.loads(line)
        if c["section_id"] == section_id or c.get("node_id") == section_id:
            is_sparse = bool(c.get("is_sparse"))
            fallback_hint = (
                "当前判例该节原文不足 100 字，建议自动切换次选判例或回退插件内置静态 gold_snippets 兜底。"
                if is_sparse
                else None
            )
            base = {
                "case_id": case_id,
                "node_id": c.get("node_id"),
                "section_id": c["section_id"],
                "parent_id": c.get("parent_id") or "root",
                "parent_title": c.get("parent_title", ""),
                "path_titles": c.get("path_titles", []),
                "level": c.get("level", 2),
                "title": c["title"],
                "has_children": c.get("has_children", False),
                "key_items": c.get("key_items", []),
                "mode": mode,
                "writing_mode": c["writing_mode"],
                "is_sparse_fallback_needed": is_sparse,
                "fallback_recommendation": fallback_hint,
                "agent_reference_contract": {
                    "1_key_content_points": c["coverage_topics"],
                    "2_length_guide": c.get("length_guide", {"actual_chars": c.get("chars", 0)}),
                    "3_style_and_diction": c.get("style_diction", {}),
                },
                "table_schemas": c["table_schemas"],
                "cited_standards": c["cited_standards"],
                "skeleton_text": c["skeleton_text"],
            }
            if mode != "skeleton_only":
                base["masked_html"] = c["masked_html"]
            return base
    return {"error": "section_not_found", "case_id": case_id, "section_id": section_id}


def react_tree_retrieve(
    vault: List[Dict[str, Any]],
    case_id: str,
    chapter_hint: str,
    target_topic: str,
    drill_threshold_chars: int = 3500,
    max_hops: int = 4,
) -> Dict[str, Any]:
    """
    推演写作 Agent 的 ReAct 目录树逐层下钻 + 回退参考执行器（上限 max_hops 跳）：
    Step 1: 浏览 L1 章目录，按 chapter_hint 定位目标章；
    Step 2: 浏览该章 L2 子章节目录，匹配 target_topic（含 title / key_items / child_titles）：
            - 若命中节点无下级（或字数 <= drill_threshold_chars 且已内聚 key_items），直接停靠整节读取；
            - 若命中节点体量巨大（> drill_threshold_chars）且存在 L3/L4 下级，继续逐级下钻；
            - 若下钻后下一级无匹配项，自动【纵向回退 Backtrack-Up】至当前父节点整节读取；
    Step 3: 若预期章 L2 均未命中（或命中节不含目标细项），自动【横向回退 Backtrack-Root】扫描全书 L1+L2 的 key_items 跨章重定位；
    Step 4: 读取最终目标节点，若检出 is_sparse (<100字)，附上静态基准回退信号。
    """
    trace: List[Dict[str, Any]] = []
    terms = [t.strip() for t in target_topic.replace("，", " ").replace("/", " ").split() if t.strip()]

    def score_card(card: Dict[str, Any], kw_list: List[str]) -> Tuple[float, str]:
        sc = 0.0
        reasons = []
        for kw in kw_list:
            if kw in card["title"]:
                sc += 10.0
                reasons.append(f"标题命中『{kw}』")
            elif any(kw in ki for ki in card.get("key_items", [])):
                sc += 8.0
                reasons.append(f"内聚子项 key_items 命中『{kw}』")
            elif any(kw in ct for ct in card.get("child_titles", [])):
                sc += 7.0
                reasons.append(f"下辖子节命中『{kw}』")
            elif kw in card.get("summary", ""):
                sc += 4.0
                reasons.append(f"摘要命中『{kw}』")
        return sc, "；".join(reasons)

    # Hop 1: 浏览 root 章目录并进入预期章
    hops = 1
    root_dir = browse_directory(vault, case_id, "root", include_l2_overview=False)
    if "error" in root_dir:
        return root_dir
    ch_candidates = sorted(
        ((score_card(c, [chapter_hint])[0], c) for c in root_dir["children"]),
        key=lambda x: -x[0],
    )
    target_ch = ch_candidates[0][1] if (ch_candidates and ch_candidates[0][0] > 0) else root_dir["children"][0]
    trace.append({
        "hop": hops,
        "action": "browse_directory(root)",
        "thought": f"定位一级章『{chapter_hint}』-> 选中 [{target_ch['section_id']}] {target_ch['title']} ({target_ch['chars']}字)",
    })

    # Hop 2+: 在目标章内逐层下钻
    cur_parent_id = target_ch["section_id"]
    selected_card: Optional[Dict[str, Any]] = None

    while hops < max_hops:
        hops += 1
        sub_dir = browse_directory(vault, case_id, cur_parent_id)
        kids = sub_dir.get("children", [])
        if not kids:
            # 纵向回退：当前节点已是叶子，回退停靠在 cur_parent_id
            trace.append({
                "hop": hops,
                "action": f"backtrack_up({cur_parent_id})",
                "thought": f"节点 [{cur_parent_id}] 无下一级子目录，纵向回退停靠该父节整节读取",
            })
            break

        scored = []
        for c in kids:
            sc, rsn = score_card(c, terms)
            scored.append((sc, rsn, c))
        scored.sort(key=lambda x: -x[0])

        best_sc, best_rsn, best_c = scored[0]
        if best_sc <= 0:
            if selected_card is not None:
                # 已经在 L2/L3 命中过父节，只是更深一层没细分出该词 -> 纵向回退到已命中的父节！
                trace.append({
                    "hop": hops,
                    "action": f"backtrack_up({selected_card['section_id']})",
                    "thought": f"下一级子目录未细分出『{target_topic}』，纵向回退至上一级 [{selected_card['section_id']}]《{selected_card['title']}》整节参考",
                })
            else:
                trace.append({
                    "hop": hops,
                    "action": f"browse_directory({cur_parent_id}) -> miss",
                    "thought": f"在 [{cur_parent_id}] 下属 {len(kids)} 个子节中未匹配到『{target_topic}』，准备回退全书总目录跨章重定位",
                })
            break

        selected_card = best_c
        # 判断停靠还是继续深钻下一级
        if best_c["has_children"] and best_c["chars"] > drill_threshold_chars and hops < max_hops:
            trace.append({
                "hop": hops,
                "action": f"drill_down({best_c['section_id']})",
                "thought": f"命中 [{best_c['section_id']}]《{best_c['title']}》（{best_rsn}），因整节达 {best_c['chars']} 字且含 {best_c['children_count']} 个下级子节，继续下钻下一级",
            })
            cur_parent_id = best_c["section_id"]
            continue
        else:
            trace.append({
                "hop": hops,
                "action": f"stop_at_node({best_c['section_id']})",
                "thought": f"精准停靠 [{best_c['section_id']}]《{best_c['title']}》（{best_rsn}；共 {best_c['chars']} 字，内聚子项={len(best_c.get('key_items', []))}），粒度适中无需再切碎",
            })
            break

    # 横向跨章回退：若在预期章内未命中，回退至 root 扫描全书 L1+L2 的标题与 key_items
    if selected_card is None and hops <= max_hops:
        hops += 1
        full_overview = browse_directory(vault, case_id, "root", include_l2_overview=True)
        cross_hits = []
        for ch_c in full_overview.get("children", []):
            for l2 in ch_c.get("l2_outline", []):
                fake_card = {
                    "section_id": l2["section_id"],
                    "title": l2["title"],
                    "chars": l2["chars"],
                    "key_items": l2.get("key_items", []),
                    "child_titles": l2.get("child_titles", []),
                    "summary": "",
                }
                sc, rsn = score_card(fake_card, terms)
                if sc > 0:
                    cross_hits.append((sc, rsn, ch_c["title"], fake_card))
        cross_hits.sort(key=lambda x: -x[0])
        if cross_hits:
            _, rsn, hit_ch_title, hit_l2 = cross_hits[0]
            selected_card = hit_l2
            trace.append({
                "hop": hops,
                "action": f"backtrack_root_and_reroute({hit_l2['section_id']})",
                "thought": f"回退全书二级目录树重扫描 -> 跨章在《{hit_ch_title}》下重定位命中 [{hit_l2['section_id']}]《{hit_l2['title']}》（{rsn}）",
            })

    if selected_card is None:
        return {
            "status": "fallback_to_static_plugin",
            "case_id": case_id,
            "hops_used": hops,
            "react_trace": trace,
            "fallback_action": "未在动态判例树中命中对应子节，已无缝切换至插件内置静态 ref_tree.json + gold_snippets 兜底",
        }

    ref_payload = read_section(vault, case_id, selected_card["section_id"], mode="skeleton_only")
    status = "hit_sparse_need_secondary_fallback" if ref_payload.get("is_sparse_fallback_needed") else "hit_dynamic_precedent"
    return {
        "status": status,
        "case_id": case_id,
        "hops_used": hops,
        "selected_section_id": selected_card["section_id"],
        "selected_title": selected_card["title"],
        "react_trace": trace,
        "reference": ref_payload,
    }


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
        chunk_map = {}
        chk_file = item["dir"] / "case_chunks.jsonl"
        if chk_file.is_file():
            for line in chk_file.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    c = json.loads(line)
                    chunk_map[c["section_id"]] = c

        for nd in item["tree"].get("nodes", []):
            sid = nd["section_id"]
            title_blob = (
                nd["title"]
                + " "
                + " ".join(nd.get("key_items", []))
                + " "
                + " ".join(nd.get("coverage_topics", []))
            )
            tbl_blob = " ".join(" ".join(ts.get("columns", [])) for ts in nd.get("table_schemas", []))
            std_blob = " ".join(nd.get("cited_standards", []))
            raw_blob = chunk_map.get(sid, {}).get("raw_text", "")

            node_score = 0.0
            matched_terms = []
            for tm in terms:
                s = 0.0
                if tm in nd["title"]:
                    s += 12.0
                if tm in " ".join(nd.get("key_items", [])):
                    s += 9.0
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
                if nd.get("level") in (2, 3, 4) and not nd.get("has_children"):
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
                    "key_items": nd.get("key_items", []),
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
    ap = argparse.ArgumentParser(description="历史判例库（PageIndex Vault）多级目录树浏览与 ReAct 导航检索 CLI")
    ap.add_argument("--cases-dir", required=True, help="判例库根目录（如 pageindex/cases）")
    ap.add_argument("--build-nature", default="ALL")
    ap.add_argument("--date-from", default=None)
    ap.add_argument("--date-to", default=None)
    ap.add_argument("--browse-case", default=None, help="浏览指定判例目录树")
    ap.add_argument("--parent-id", default="root", help="目录父节点 ID（如 root / ch01 / ch05.2 / ch05.2.7）")
    ap.add_argument("--react-case", default=None, help="在指定判例上执行 ReAct 逐级下钻+回退检索")
    ap.add_argument("--chapter-hint", default=None, help="目标一级章线索，如 '概述' 或 '项目建设方案'")
    ap.add_argument("--target-topic", default=None, help="目标写作子节/主题，如 '项目概况' 或 '冷热平衡计算'")
    ap.add_argument("--query", default=None, help="跨全篇兜底细项检索")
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
    if args.browse_case:
        out["directory_view"] = browse_directory(vault, args.browse_case, args.parent_id)
    if args.react_case and args.chapter_hint and args.target_topic:
        out["react_retrieval"] = react_tree_retrieve(vault, args.react_case, args.chapter_hint, args.target_topic)
    if args.query:
        out["located_sections"] = locate_sections(vault, args.query, [c["case_id"] for c in cases])
    if args.read_case and args.read_sec:
        out["section_content"] = read_section(vault, args.read_case, args.read_sec, args.mode)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
