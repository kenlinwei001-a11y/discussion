#!/usr/bin/env python3
"""Inject the multi-level (4-level, L2-protected + key_items folded) real Jiangtai precedent archive into precedent-vault-workspace.html."""
import json
import pathlib
import re
import sys

html_p = pathlib.Path(sys.argv[1])
case_dir = pathlib.Path(sys.argv[2])

manifest = json.loads((case_dir / "case_manifest.json").read_text(encoding="utf-8"))
tree = json.loads((case_dir / "case_tree.json").read_text(encoding="utf-8"))
chunks = [
    json.loads(line)
    for line in (case_dir / "case_chunks.jsonl").read_text(encoding="utf-8").splitlines()
    if line.strip()
]

node_map = {n["section_id"]: n for n in tree["nodes"]}
cb = manifest.get("cost_benchmark") or {}
sm = manifest.get("scale_metrics") or {}
st = manifest.get("stats") or {}

unique_tbls = sum(c.get("own_tables_count", 0) for c in chunks)
l2_count = sum(1 for n in tree["nodes"] if n.get("level") == 2)

vault_cases = [
    {
        "case_id": manifest["case_id"],
        "title": manifest["title"],
        "report_date": manifest["report_date"],
        "build_nature": manifest["build_nature"],
        "sector": manifest["sector_path"],
        "region": manifest["region_scope"],
        "area_m2": sm.get("total_area_m2", 27428.57),
        "eng_unit_cost": cb.get("eng_unit_cost_yuan_m2", 7171),
        "total_unit_cost": cb.get("total_unit_cost_yuan_m2", 8259),
        "under_ratio": cb.get("underground_area_ratio_pct", 30.0),
        "other_rate": cb.get("other_fee_rate_pct", 9.68),
        "res_rate": cb.get("reserve_fee_rate_pct", 5.0),
        "price_period": cb.get("price_base_period", "2024年度北京市造价指导标准"),
        "raw_indicators": sm.get("raw_indicators") or {},
        "tags": manifest.get("category_tags") or [],
        "nodes_count": len(chunks),
        "l2_count": l2_count,
        "level_breakdown": st.get("level_breakdown") or {},
        "tables_total": unique_tbls,
        "is_real_full": True,
        "enabled_for_agent": True,
        "checked": True,
    },
    {
        "case_id": "case-haidian-202506",
        "title": "海淀北部新区36班完全中学新建工程可研（过会终稿）",
        "report_date": "2025-06",
        "build_nature": "新建",
        "sector": "教育 / 基础教育 / 完全中学",
        "region": "北京-海淀",
        "area_m2": 34200.0,
        "eng_unit_cost": 7480,
        "total_unit_cost": 8590,
        "under_ratio": 29.2,
        "other_rate": 9.45,
        "res_rate": 5.0,
        "price_period": "2025年第2期北京工程造价信息",
        "tags": ["建筑工程-教学楼", "建筑工程-食堂", "建筑工程-人防车库", "#绿建三星"],
        "enabled_for_agent": True,
        "checked": True,
    },
    {
        "case_id": "case-lab-202409",
        "title": "交叉学科前沿科研楼建设项目可研（过会终稿）",
        "report_date": "2024-09",
        "build_nature": "新建",
        "sector": "教育 / 高等教育 / 科研楼",
        "region": "北京-海淀",
        "area_m2": 29800.0,
        "eng_unit_cost": 7920,
        "total_unit_cost": 9150,
        "under_ratio": 32.5,
        "other_rate": 10.1,
        "res_rate": 5.0,
        "price_period": "2024年第3期北京工程造价信息",
        "tags": ["建筑工程-实验室", "建筑工程-人防车库", "#地源热泵"],
        "enabled_for_agent": True,
        "checked": False,
    },
]

tree_nodes_ui = []
for nd in tree["nodes"]:
    tree_nodes_ui.append({
        "case_id": manifest["case_id"],
        "section_id": nd["section_id"],
        "parent_id": nd["parent_id"],
        "title": nd["title"],
        "level": nd["level"],
        "chars": nd.get("chars", 0),
        "tables_count": nd.get("tables_count", 0),
        "own_tables_count": nd.get("own_tables_count", 0),
        "has_children": nd.get("has_children", False),
        "children_ids": nd.get("children_ids") or [],
        "folded_items": nd.get("key_items") or [],
        "is_sparse": nd.get("is_sparse", False),
    })

all_sections_ui = []
for chk in chunks:
    nd = node_map.get(chk["section_id"], {})
    tbl_strs = [
        "[" + " · ".join(ts["columns"][:6]) + f"]（{ts['rows']}行）"
        for ts in (chk.get("table_schemas") or [])
    ]
    all_sections_ui.append({
        "case_id": manifest["case_id"],
        "case_title": "将台乡1016-031地块完全中学（2025-11 · 新建）",
        "section_id": chk["section_id"],
        "parent_id": chk.get("parent_id", ""),
        "parent_title": chk.get("parent_title", ""),
        "path_titles": chk.get("path_titles") or [chk["title"]],
        "level": chk.get("level", 2),
        "has_children": chk.get("has_children", False),
        "children_ids": chk.get("children_ids") or [],
        "child_titles": chk.get("child_titles") or [],
        "folded_items": chk.get("key_items") or [],
        "is_sparse": chk.get("is_sparse", False),
        "title": chk["title"],
        "wmode": chk.get("writing_mode", "可复用"),
        "chars": chk.get("chars", 0),
        "share_pct": chk.get("share_pct", 0),
        "tables_count": chk.get("tables_count", 0),
        "own_tables_count": chk.get("own_tables_count", 0),
        "length_guide": chk.get("length_guide") or {},
        "style_diction": chk.get("style_diction") or {},
        "summary": nd.get("summary", ""),
        "topics": chk.get("coverage_topics") or [],
        "standards": chk.get("cited_standards") or [],
        "tables": tbl_strs,
        "keywords": " ".join((chk.get("coverage_topics") or []) + (chk.get("key_items") or []) + tbl_strs),
        "masked_html": chk.get("masked_html", ""),
        "skeleton_text": chk.get("skeleton_text", ""),
        "skeleton_tables_html": chk.get("skeleton_tables_html", ""),
    })

all_sections_ui.extend([
    {
        "case_id": "case-haidian-202506",
        "case_title": "海淀北部新区36班完全中学（2025-06 · 新建）",
        "section_id": "peer.ch05.6",
        "parent_id": "ch05",
        "parent_title": "项目建设方案",
        "path_titles": ["项目建设方案", "学生食堂厨房排油烟与隔油池专项（跨案例单体参考）"],
        "level": 2,
        "has_children": False,
        "children_ids": [],
        "child_titles": [],
        "folded_items": [],
        "is_sparse": False,
        "title": "学生食堂厨房排油烟与隔油池专项（跨案例单体参考）",
        "wmode": "标准约束",
        "chars": 860,
        "share_pct": 0.95,
        "tables_count": 1,
        "own_tables_count": 1,
        "length_guide": {
            "actual_chars": 860,
            "recommended_char_range": [730, 990],
            "paras_count": 4,
            "avg_para_chars": 215,
            "tables_count": 1,
            "share_pct": 0.95,
        },
        "style_diction": {
            "register": "工程技术方案说明语体（设计规范前置 + 选型参数定量陈述 + 达标结论）",
            "sentence_patterns": [
                "[项目/区域]设独立师生食堂（建筑面积[数值]，满足[数值]分批就餐）。",
                "厨房操作间排油烟设静电复合式高效油烟净化机组（净化效率≥[数值]），经专用竖井引至屋顶高空排放，满足《[相关规范/规划]》限值。",
            ],
            "domain_collocations": ["分批就餐", "高效油烟净化", "专用竖井", "高空排放", "隔油池", "达标排放"],
            "anti_cliche_rule": "严禁使用『赋能、抓手、闭环、总而言之』等互联网或网文套话；保持客观、定量、有据的工程咨询陈述句式。",
        },
        "summary": "设独立师生食堂，厨房操作间排油烟设静电复合式高效油烟净化机组经专用竖井屋顶高空排放，含油废水经自动刮油隔油一体化设备预处理。",
        "topics": ["师生食堂就餐规模与分区定位", "厨房静电复合油烟净化（效率≥95%）与屋顶竖井高空排放", "含油废水自动刮油隔油提升一体化预处理", "表头结构（厨房功能区·换气次数·净化效率·排放井位置）"],
        "standards": ["GB 50099-2011", "DB11/ 1488-2018"],
        "tables": ["[厨房功能区 · 换气次数 · 油烟净化效率 · 排放井位置]（5行）"],
        "keywords": "食堂 排油烟 隔油 厨房 单体",
        "masked_html": "<p><case_val>海淀北部中学</case_val>地下一层设独立师生食堂（建筑面积<case_val>3200平方米</case_val>，满足<case_val>1800人</case_val>分批就餐）。厨房操作间排油烟设静电复合式高效油烟净化机组（净化效率≥95%），经专用竖井引至教学楼屋顶高空排放，满足《DB11/ 1488-2018》限值。</p><p>含油废水经成品自动刮油隔油提升一体化设备预处理后，方可排入室外污水管网。</p>",
        "skeleton_text": "[项目专有名称]设独立师生食堂（建筑面积[数值]，满足[数值]分批就餐）。厨房操作间排油烟设静电复合式高效油烟净化机组（净化效率≥95%），经专用竖井引至屋顶高空排放，满足《DB11/ 1488-2018》限值。\n\n含油废水经成品自动刮油隔油提升一体化设备预处理后，方可排入室外污水管网。",
        "skeleton_tables_html": "",
    },
    {
        "case_id": "case-lab-202409",
        "case_title": "交叉学科前沿科研楼（2024-09 · 新建）",
        "section_id": "peer.ch05.3",
        "parent_id": "ch05",
        "parent_title": "项目建设方案",
        "path_titles": ["项目建设方案", "理化生湿实验室变风量排风与实验废液分类预处理（跨领域单体参考）"],
        "level": 2,
        "has_children": False,
        "children_ids": [],
        "child_titles": [],
        "folded_items": [],
        "is_sparse": False,
        "title": "理化生湿实验室变风量排风与实验废液分类预处理（跨领域单体参考）",
        "wmode": "标准+计算",
        "chars": 940,
        "share_pct": 1.12,
        "tables_count": 1,
        "own_tables_count": 1,
        "length_guide": {
            "actual_chars": 940,
            "recommended_char_range": [800, 1080],
            "paras_count": 5,
            "avg_para_chars": 188,
            "tables_count": 1,
            "share_pct": 1.12,
        },
        "style_diction": {
            "register": "工程技术方案说明语体（设计规范前置 + 选型参数定量陈述 + 达标结论）",
            "sentence_patterns": [
                "[项目/区域]实验区配置通风柜[数值]，排风按实验工况采用变风量控制（无人值守[数值]、正常实验[数值]）。",
                "无机酸碱实验废水经地下酸碱中和池调节 pH 至 6~9 后达标纳管；高浓度有机废液由危废暂存间分类收集委托资质单位清运。",
            ],
            "domain_collocations": ["通风柜", "变风量控制", "换气次数", "酸碱中和", "达标纳管", "危废暂存间"],
            "anti_cliche_rule": "严禁使用『赋能、抓手、闭环、总而言之』等互联网或网文套话；保持客观、定量、有据的工程咨询陈述句式。",
        },
        "summary": "理化生实验室通风柜采用变风量控制（6~12次/h），酸碱实验废水经中和沉淀预处理达标后排入市政污水管网。",
        "topics": ["实验室通风柜配置与分工况变风量换气次数控制", "无机酸碱实验废水地下中和池pH调节达标纳管", "高浓度有机废液危废暂存与资质单位委托清运", "表头结构（实验房间类型·换气次数·最小新风补风·废液收集方式）"],
        "standards": ["JGJ 91-2019", "GB 55037-2022"],
        "tables": ["[实验房间类型 · 换气次数(次/h) · 最小新风补风 · 废液收集方式]（4行）"],
        "keywords": "实验室 通风柜 换气次数 实验废液 中和",
        "masked_html": "<p><case_val>交叉学科科研楼</case_val>实验区配置通风柜<case_val>48台</case_val>，排风按实验工况采用变风量控制（无人值守<case_val>4次/h</case_val>、正常实验<case_val>8~12次/h</case_val>）。无机酸碱实验废水经地下酸碱中和池调节 pH 至 6~9 后达标纳管；高浓度有机废液由危废暂存间分类收集委托资质单位清运。</p>",
        "skeleton_text": "[项目专有名称]实验区配置通风柜[数值]，排风按实验工况采用变风量控制。无机酸碱实验废水经酸碱中和池调节 pH 至 6~9 后达标纳管；高浓度有机废液由危废暂存间分类收集委托资质单位清运。",
        "skeleton_tables_html": "",
    },
])

H = html_p.read_text(encoding="utf-8")


def sub_const(name: str, val_obj, text: str) -> str:
    pat = re.compile(r"  const %s = \[.*?\];\n" % name, re.S)
    m = pat.search(text)
    assert m, f"Missing const {name}"
    return text[: m.start()] + f"  const {name} = {json.dumps(val_obj, ensure_ascii=False)};\n" + text[m.end() :]


H = sub_const("vaultCases", vault_cases, H)
H = sub_const("jiangtaiTreeNodes", tree_nodes_ui, H)
H = sub_const("allSections", all_sections_ui, H)
html_p.write_text(H, encoding="utf-8")
print(
    f"VAULT-MULTILEVEL-PATCH-OK cases={len(vault_cases)} tree_nodes={len(tree_nodes_ui)} l2_nodes={l2_count} sections={len(all_sections_ui)} unique_tables={unique_tbls} html_kb={html_p.stat().st_size // 1024}KB"
)
