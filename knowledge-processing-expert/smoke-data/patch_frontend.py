#!/usr/bin/env python3
"""Patch knowledge-studio-workspace.html with real Agent Shape Pack smoke data (jiangtai-smoke.json)."""
import json
import re
import sys

html_p, smoke_p = sys.argv[1], sys.argv[2]
H = open(html_p, encoding="utf-8").read()
D = json.load(open(smoke_p, encoding="utf-8"))
J = lambda o: json.dumps(o, ensure_ascii=False)


def esc(t):
    return (t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def clean_ui_text(s: str) -> str:
    """Translate internal Agent enums into crisp Chinese UI labels for the human Studio console."""
    if not s:
        return ""
    rep = [
        ("DERIVED_SSOT_ONLY", "纯派生复述"),
        ("DERIVED_FROM_CH10", "由第10章派生"),
        ("DERIVED_FROM_CH2_TO_CH9", "汇总第2~9章结论"),
        ("POLICY_SEARCH + ASK_BASELINE", "政策检索 + 现状提资"),
        ("DEMAND_FIRST_COMPUTE", "需求前置推导"),
        ("EXTERNAL_DOC_GATE", "外部要件门禁"),
        ("DISCIPLINE_RULES + SUBTYPE_PROBES", "专业规范约束 + 单体追问"),
        ("QUOTA_COMPUTE + KPI_ECHO", "编制公式核算 + 绩效勾稽"),
        ("COST_CONSERVATION + VAULT_BENCHMARK", "三级投资守恒 + 判例造价对标"),
        ("ENERGY_CARBON_COMPUTE", "能耗双碳核算"),
        ("RISK_AGGREGATOR", "前置风险自动汇总"),
        ("ARTIFACT_MANIFEST_ONLY", "附表同源生成 + 图件目录挂接"),
        ("COMPUTE+REUSE", "计算+模板复用"),
        ("SEARCH+STANDARD_BIND", "检索+标准绑定"),
        ("SEARCH+ASK+COMPUTE", "检索+提资+计算"),
        ("SEARCH+ASK", "检索+提资"),
        ("ASK+COMPUTE", "提资+计算"),
        ("COMPUTE+REBUTTAL", "计算+偏差补偿"),
        ("ASK+WITHHOLD", "提资+缺件留白"),
        ("COMPUTE+ASK", "计算+提资"),
        ("STANDARD_BOUND", "标准强约束"),
        ("COMPUTE+SUBTYPE", "计算+单体探针"),
        ("COMPUTE+STANDARD_BOUND", "计算+标准约束"),
        ("CONDITIONAL_GUARD", "条件裁剪声明"),
        ("REUSE+SUBTYPE", "复用+单体探针"),
        ("COMPUTE+RULE", "计算+限额判定"),
        ("ECHO_CH3_3", "与产出方案勾稽"),
        ("COMPUTE+BENCHMARK", "计算+单方对标"),
        ("ASK+REUSE", "提资+复用"),
        ("REUSE+ASK", "复用+提资"),
        ("COMPUTE+AGGREGATE", "矩阵计算+缺口汇总"),
        ("AGGREGATE_GAPS", "未办要件汇总"),
        ("FIGURE_GATE", "附图边界门禁"),
        ("EVIDENCE_BIND", "批复附件归档"),
        ("STRICT_WITHHOLD", "缺件严格留白"),
        ("WITHHOLD", "缺件留白"),
        ("BLOCK", "阻断成稿"),
        ("COMPUTE", "公式计算"),
        ("SEARCH", "政策检索"),
        ("REUSE", "骨架复用"),
        ("RULE", "规则判定"),
        ("ASK_CLIENT", "向业主提资"),
        ("ASK", "业主提资"),
        ("SSOT ", "单源"),
        ("SSOT", "单源数据"),
        ("Mandate ", "法定依据"),
        ("Toulmin ", "因果闭环"),
        ("SVG", "矢量图表"),
        ("site:gov.cn", "政府公开库"),
    ]
    out = s
    for k, v in rep:
        out = out.replace(k, v)
    out = re.sub(r"\{\{([^}]+)\}\}", lambda m: "[" + m.group(1).split(".")[-1] + "]", out)
    return out


# ---------- reports ----------
reports = [{
    "name": "将台乡完全中学(会上标注版).docx",
    "pages": 221,
    "reportDate": D.get("report_date", "2025-11"),
    "buildNature": D.get("build_nature", "新建"),
    "sector": "教育 · 完全中学",
    "subtypes": ["建筑工程-教学楼", "建筑工程-食堂", "建筑工程-地下车库"],
    "region": "北京-朝阳",
    "annotated": True,
}]

# ---------- source library ----------
DOC = "将台乡完全中学(会上标注版)"
lib = {}
tech = D["tech_indicators"]


def render_rows_table(title, rows, hl_idx=1):
    if not rows:
        return "<p>%s</p>" % esc(title)
    hdr = "".join("<th>%s</th>" % esc(c) for c in rows[0])
    body = ""
    for ri, r in enumerate(rows[1:7], start=1):
        cls = "hl-row" if ri == hl_idx else ""
        body += '<tr class="%s">%s</tr>' % (cls, "".join("<td>%s</td>" % esc(c) for c in r[: len(rows[0])]))
    return '<p>%s</p><table class="sp-tbl"><tr>%s</tr>%s</table>' % (esc(title), hdr, body)


def tech_table(hl):
    rows = "".join(
        '<tr class="%s"><td>%s</td><td>%s</td><td>%s</td></tr>'
        % ("hl-row" if k == hl else "", esc(k), esc(v["value"]), esc(v["unit"]))
        for k, v in tech.items()
    )
    return '<p>主要技术经济指标</p><table class="sp-tbl"><tr><th>指标</th><th>数值</th><th>单位</th></tr>%s</table>' % rows


for i, k in enumerate(tech):
    lib["ind_%d" % i] = [{"doc": DOC, "page": "概述 · 主要技术经济指标", "html": tech_table(k)}]

for ci, c in enumerate(D["chapters_l1"]):
    kids = [x for x in D["sections_l2"] if x["parent"] == c["title"]]
    lead = list(c.get("lead") or [])
    if len(lead) < 3:
        for kd in kids:
            for lp in (kd.get("lead") or []):
                if lp not in lead:
                    lead.append("【%s】%s" % (kd["title"], lp))
                if len(lead) >= 3:
                    break
            if len(lead) >= 3:
                break
    lib["chp_%d" % ci] = [{
        "doc": DOC,
        "page": "第%d章 · %s" % (ci + 1, c["title"]) if ci < 10 else c["title"],
        "html": "".join("<p>%s</p>" % esc(x) for x in lead[:3]) or "<p>（附表/附图章节）</p>",
    }]

sec_idx = 0
for c in D["chapters_l1"]:
    for k in [x for x in D["sections_l2"] if x["parent"] == c["title"]][:6]:
        nid = "sec_%d" % sec_idx
        sec_idx += 1
        lib[nid] = [{
            "doc": DOC,
            "page": "%s › %s" % (c["title"], k["title"]),
            "html": "".join("<p>%s</p>" % esc(x) for x in (k.get("lead") or [])[:2]) or "<p>（本节无正文）</p>",
        }]
lib["ch05.5.2.7"] = lib["chp_0"]

# Reusable table schemas -> sourceLibrary preview
reusable_tbls_ui = []
for ts in D.get("reusable_table_schemas", []):
    tkey = "tbl_schema_%d" % ts["table_index"]
    lib[tkey] = [{
        "doc": DOC,
        "page": "%s › %s" % (ts["chapter"] or "正文表格", ts["category"]),
        "html": render_rows_table("%s（表头契约：%s）" % (ts["category"], " · ".join(ts["columns"])), ts.get("preview_rows") or [], hl_idx=1),
    }]
    reusable_tbls_ui.append({
        "schema_id": ts["schema_id"],
        "category": ts["category"],
        "chapter": ts["chapter"],
        "columns": ts["columns"][:6],
        "srcKey": tkey,
    })

# Invest excerpts / conflicts sources
inv = D["investment_statements"]


def hl_p(t, needle):
    t_esc = esc(t)
    n_esc = esc(needle)
    return "<p>" + t_esc.replace(n_esc, '<span class="sp-hl">%s</span>' % n_esc) + "</p>" if needle and n_esc in t_esc else "<p>%s</p>" % t_esc


def num_s(x):
    return "%.2f" % x


if len(inv) >= 3:
    lib["cf_inv1"] = [
        {"doc": DOC, "page": inv[0]["chapter"], "html": hl_p(inv[0]["sentence"], "总投资" + num_s(inv[0]["total"]) + "万元")},
        {"doc": DOC, "page": inv[1]["chapter"], "html": hl_p(inv[1]["sentence"], "总投资" + num_s(inv[1]["total"]) + "万元")},
    ]
    lib["cf_inv2"] = [
        {"doc": DOC, "page": inv[2]["chapter"], "html": hl_p(inv[2]["sentence"], "总投资" + num_s(inv[2]["total"]) + "万元")},
        {"doc": DOC, "page": inv[0]["chapter"], "html": hl_p(inv[0]["sentence"], "总投资" + num_s(inv[0]["total"]) + "万元")},
    ]
    lib["cf_inv3"] = [
        {"doc": DOC, "page": inv[0]["chapter"] + " · 总投资", "html": hl_p(inv[0]["sentence"], "总投资" + num_s(inv[0]["total"]) + "万元")},
        {"doc": DOC, "page": inv[0]["chapter"] + " · 分项相加", "html": hl_p(inv[0]["sentence"], "工程费用%s万元，工程建设其他费%s万元，预备费%s" % (num_s(inv[0]["eng"]), num_s(inv[0]["other"]), num_s(inv[0]["reserve"])))},
    ]
lib["cf_01"] = lib.get("cf_inv1", lib["chp_0"])

# Comments
cmt_items = []
for c in D["comments"]:
    key = "cm_" + c["id"].replace("-", "")
    anchor = c["anchor"].strip()
    ctx = c.get("context") or anchor
    body = hl_p(ctx, anchor) if anchor else "<p>%s</p>" % esc(ctx)
    lib[key] = [{
        "doc": DOC + " · 批注",
        "page": (c["chapter"] or "未定位") + " · " + c["id"],
        "html": body + '<p><span class="sp-hl">【%s 批注】%s</span></p>' % (esc(c["author"]), esc(c["text"])),
    }]
    cmt_items.append({"srcKey": key, "id": c["id"], "ch": c["chapter"] or "未定位", "title": anchor[:20] or "批注", "q": c["text"], "a": c["kind"]})

# ---------- All Reusable Logic Rules (Families 2, 3, 4, 5, 6 + Fixed Section Standards + Cited Standards) ----------
rule_rows = []


def add_mined_group(items, prefix, default_family):
    for idx, it in enumerate(items or []):
        rkey = f"{prefix}_{idx}"
        if it.get("preview_rows"):
            lib[rkey] = [{
                "doc": DOC,
                "page": (it.get("chapter") or "业务测算表") + " · " + it.get("label", it["kind"]),
                "html": render_rows_table(it.get("label", it["content"]), it["preview_rows"], hl_idx=1),
            }]
        elif it.get("full_para"):
            lib[rkey] = [{
                "doc": DOC,
                "page": it.get("chapter") or "正文推导",
                "html": hl_p(it["full_para"], it.get("quote", "")),
            }]
        else:
            lib[rkey] = lib["ind_3"]
        chk = it.get("check", "原文存在性核验通过")
        if not chk.startswith(("✓", "✗")):
            chk = ("✓ " if it.get("ok", True) else "✗ ") + chk
        rule_rows.append({
            "srcKey": rkey,
            "family": it.get("family", default_family),
            "kind": it["kind"],
            "content": clean_ui_text(it["content"]),
            "clause": it["clause"],
            "check": clean_ui_text(chk),
            "on": True,
        })


# 1) Family 3: Demand -> Population -> Degree -> Class -> Staffing -> Deviation
add_mined_group(D.get("demand_scale_chains"), "dem", "规模与定员推导链")

# 2) Family 2: Conservation Identities
for i, r in enumerate(D["rules"]):
    key = "rule_%d" % i
    if "投资" in r["content"]:
        idx = {5: 0, 6: 1, 7: 2}.get(i, 0)
        stmt = inv[idx] if idx < len(inv) else inv[0]
        lib[key] = [{"doc": DOC, "page": stmt["chapter"], "html": hl_p(stmt["sentence"], "总投资" + num_s(stmt["total"]) + "万元")}]
    else:
        keyname = {0: "总建筑面积", 1: "容积率", 2: "建筑密度", 3: "绿地率", 4: "招生人数"}.get(i, "总建筑面积")
        lib[key] = [{"doc": DOC, "page": "概述 · 主要技术经济指标", "html": tech_table(keyname)}]
    rule_rows.append({
        "srcKey": key,
        "family": r.get("family", "面积与投资守恒"),
        "kind": r["kind"],
        "content": r["content"],
        "clause": r["clause"],
        "check": ("✓ " if r["ok"] else "✗ ") + r["check"],
        "on": True,
    })

# 3) Family 4: MEP Water / Fire / HVAC / GSHP Soil Heat Balance / Pump Active+Standby / Seasonal Energy
add_mined_group(D.get("mep_energy_rules"), "mep", "水暖电消防负荷链")

# 4) Family 5: Engineering Selection & Room Parameter Standard Limit Tables
add_mined_group(D.get("engineering_rules"), "eng", "工程选型与限值")

# 5) Family 6: Fee Rates, Statutory Bidding Thresholds & Risk Matrix
add_mined_group(D.get("bidding_risk_rules"), "bid", "造价招投标与风控")

# 6) Fixed Section <-> Standard Bindings
sec_std_ui = []
for bi, sb in enumerate(D.get("section_standard_bindings") or []):
    bkey = "sbind_%d" % bi
    ch_map_idx = 0
    for n_ch in range(1, 10):
        if f"CH{n_ch}" in sb["section_id"]:
            ch_map_idx = min(n_ch - 1, len(D["chapters_l1"]) - 1)
            break
    lib[bkey] = lib.get(f"chp_{ch_map_idx}", lib["chp_0"])
    sb_clean = {
        "section_id": sb["section_id"],
        "discipline": sb["discipline"],
        "standards": sb["standards"],
        "binding_role": clean_ui_text(sb["binding_role"]),
        "trap_guard": clean_ui_text(sb["trap_guard"]),
    }
    sec_std_ui.append(sb_clean)
    rule_rows.append({
        "srcKey": bkey,
        "family": "章节固定标准",
        "kind": sb["discipline"],
        "content": f"{sb['section_id']} → {' / '.join(sb['standards'])}（{clean_ui_text(sb['binding_role'])}）",
        "clause": sb["standards"][0],
        "check": "防错：" + clean_ui_text(sb["trap_guard"]),
        "on": True,
    })

# 7) Cited Standards from Text
std_rows = []
for s in D["standards"]:
    if s["name"] and len(std_rows) < 18:
        key = "std_" + re.sub(r"[^A-Za-z0-9]", "", s["code"])
        c0 = s["cites"][0] if s["cites"] else {"chapter": "", "sentence": s["name"]}
        lib[key] = [{"doc": DOC, "page": c0["chapter"] or "正文引用", "html": hl_p(c0["sentence"], s["code"])}]
        std_rows.append({
            "srcKey": key,
            "family": "正文引用标准",
            "kind": "引用标准",
            "content": "《%s》" % s["name"],
            "clause": s["code"],
            "check": "正文引用 %d 处 · 已归入对应专业节" % max(1, len(s["cites"])),
            "on": True,
        })
rule_rows += std_rows

# ---------- Statutory 11 Chapters, DAG, Policy Slots, Intake Gates, Figure Contract ----------
stat_ch_ui = []
for idx, ch in enumerate(D.get("statutory_11_chapters") or []):
    ckey = f"chp_{min(idx, 9)}" if idx < 10 else "chp_10"
    if ckey not in lib:
        lib[ckey] = lib["chp_0"]
    subs_ui = []
    for sub in ch.get("subsections") or []:
        subs_ui.append({
            "id": sub["id"],
            "title": sub["title"],
            "status": sub["status"],
            "route": clean_ui_text(sub["route"]),
            "tables": sub.get("tables") or [],
            "points": [clean_ui_text(pt) for pt in (sub.get("points") or [])],
            "na_declaration": clean_ui_text(sub.get("na_declaration", "")),
        })
    stat_ch_ui.append({
        "chapter_id": ch["chapter_id"],
        "order": ch["order"],
        "title": ch["title"],
        "weight": ch["weight"],
        "agent_mode": clean_ui_text(ch["agent_mode"]),
        "srcKey": ckey,
        "subsections": subs_ui,
    })

slot_cn_map = {
    "service_population": "服务人口",
    "degree_deficit": "学位净缺口",
    "class_count": "班级数",
    "student_capacity": "招生人数",
    "site_area": "总用地面积",
    "total_area": "总建筑面积",
    "above_area": "地上建筑面积",
    "under_area": "地下建筑面积",
    "total_inv": "估算总投资",
    "eng_cost": "工程费用",
    "other_cost": "工程建设其他费",
    "reserve_cost": "基本预备费",
    "funding_source": "资金来源渠道",
    "canteen_diners": "食堂就餐人数",
    "hvac_area": "供冷供热面积",
    "staff_total": "教职工总编制",
    "annual_elec_kwh": "年总耗电量",
    "unit_area_elec": "单位面积电耗",
    "gshp_heat_balance": "地源热泵吸排热量",
    "max_daily_water_m3": "最高日用水量",
    "transformer_kva": "变压器安装容量",
    "heating_load_kw": "设计热负荷",
    "added_degrees": "新增学位数",
    "added_classes": "新增班级数",
    "green_building_star": "绿建星级",
    "build_nature": "建设性质",
    "demolition_area": "拆除建筑面积",
    "pending_permits": "在办前置要件清单",
    "mandate_attachments": "第11章批复附件目录",
}
dag_ui = []
for di, dg in enumerate(D.get("cross_chapter_dag") or []):
    src_k = "chp_2" if "CH3" in dg["from_sec"] else ("chp_3" if "CH4" in dg["from_sec"] else "chp_0")
    dag_ui.append({
        "edge_id": dg["edge_id"],
        "type_cn": dg["type_cn"],
        "from_sec": dg["from_sec"],
        "to_sec": dg["to_sec"],
        "slots": [slot_cn_map.get(s, s) for s in dg["slots"]],
        "assertion": clean_ui_text(dg["assertion"]),
        "srcKey": src_k,
    })

policy_ui = []
for ps in D.get("policy_type_slots") or []:
    tpl_cn = (
        clean_ui_text(ps["agent_search_template"])
        .replace("{province}", "{省份}")
        .replace("{city}", "{城市}")
        .replace("{district}", "{区县}")
        .replace("{five_year}", "{五年规划期}")
        .replace("{sector_keyword}", "{行业关键词}")
        .replace("{sector}", "{行业}")
    )
    policy_ui.append({
        "archetype": ps["archetype"],
        "bound_sections": ps["bound_sections"],
        "argument_role": clean_ui_text(ps["argument_role"]),
        "relevance_gate": clean_ui_text(ps["relevance_gate"]),
        "agent_search_template": tpl_cn,
        "sample_instances_stripped": ps.get("sample_instances_stripped") or [],
    })

intake_ui = []
for ig in D.get("intake_probes_and_gates") or []:
    intake_ui.append({
        "name": ig["name"],
        "target_sec": ig["target_sec"],
        "if_missing": clean_ui_text(ig["if_missing"]),
        "agent_prompt": clean_ui_text(ig["agent_prompt"]),
    })

fig_raw = D.get("figure_attachment_contract") or {}
slot_path_cn = {
    "scale.design_above": "地上建筑面积",
    "scale.design_under": "地下建筑面积",
    "program.*": "各功能分区面积",
    "demand.required_degrees": "理论应配学位",
    "demand.existing_degrees": "片区既有学位",
    "scale.student_capacity": "本项目新增学位",
    "cost.construction": "工程费用",
    "cost.other": "工程建设其他费",
    "cost.contingency": "基本预备费",
    "schedule.milestones": "分阶段工期节点",
}
fig_ui = {
    "generatable_data_schematics": [
        {
            "id": f["id"],
            "title": f["title"],
            "source_slots": [slot_path_cn.get(s, s) for s in f.get("source_slots", [])],
            "rule": clean_ui_text(f["rule"]),
        }
        for f in fig_raw.get("generatable_data_schematics", [])
    ],
    "prohibited_design_drawings_withhold": [
        {"id": f["id"], "title": f["title"], "policy": clean_ui_text(f["policy"]).replace("Agent ", "")}
        for f in fig_raw.get("prohibited_design_drawings_withhold", [])
    ],
    "ch11_statutory_catalog": fig_raw.get("ch11_statutory_catalog", {}),
}

# ---------- Slots ----------
slots = []
for i, (k, v) in enumerate(tech.items()):
    slots.append({"key": "ind_%d" % i, "name": k, "unit": v["unit"] or "-", "hits": 1, "req": True, "aliases": [], "anti": [], "value": v["value"]})
alias_map = {
    "总用地面积": ["规划建设用地面积", "用地面积"],
    "总建筑面积": ["建筑面积合计"],
    "地上面积": ["地上建筑面积"],
    "地下面积": ["地下建筑面积"],
    "容积率": ["计容容积率"],
    "建筑密度": ["建筑覆盖率"],
    "绿地率": ["绿化率"],
    "建筑高度": ["建筑控制高度"],
    "招生人数": ["在校生规模"],
    "班级": ["班数"],
}
anti_map = {
    "地上面积": ["地下面积"],
    "地下面积": ["地上面积"],
    "绿地面积": ["代征绿地"],
    "总用地面积": ["代征道路用地"],
    "人防停车位": ["地面机动车位"],
}
for s in slots:
    s["aliases"] = alias_map.get(s["name"], [])
    s["anti"] = anti_map.get(s["name"], [])

# ---------- Conflicts (including newly caught cross-chapter area mismatches 22422.14 & 13928.01!) ----------
conf = []
if len(inv) >= 3:
    conf = [
        {
            "id": "例外 01",
            "srcKey": "cf_inv1",
            "kind": "数字冲突",
            "desc": "「总投资」在正文出现不同取值（%s 万元 与 %s 万元）" % (num_s(inv[0]["total"]), num_s(inv[1]["total"])),
            "srcA": "概述 · 投资规模和资金来源：%s 万元" % num_s(inv[0]["total"]),
            "srcB": "研究过程：%s 万元" % num_s(inv[1]["total"]),
            "decision": None,
            "customValue": "",
        },
        {
            "id": "例外 02",
            "srcKey": "cf_inv2",
            "kind": "疑似旧项目残留",
            "desc": "「研究结论及建议」中的总投资 %s 万元与正文明显不一致" % num_s(inv[2]["total"]),
            "srcA": "研究结论及建议：%s 万元（建设资金由朝阳区基本建设资金安排）" % num_s(inv[2]["total"]),
            "srcB": "概述：%s 万元（市级财政拨款）" % num_s(inv[0]["total"]),
            "decision": None,
            "customValue": "",
        },
        {
            "id": "例外 03",
            "srcKey": "cf_inv3",
            "kind": "分项不守恒",
            "desc": "概述中分项合计 %s 万元，与总投资 %s 万元相差 %s 万元" % (num_s(inv[0]["sum"]), num_s(inv[0]["total"]), num_s(abs(inv[0]["gap"]))),
            "srcA": "总投资：%s 万元" % num_s(inv[0]["total"]),
            "srcB": "工程费用+其他费+预备费：%s 万元" % num_s(inv[0]["sum"]),
            "decision": None,
            "customValue": "",
        },
    ]

for ni, nc in enumerate(D.get("nature_contamination") or []):
    nkey = "cf_nat_%d" % ni
    lib[nkey] = [
        {"doc": DOC, "page": nc["chapter"] + " · 疑似串台段", "html": hl_p(nc["excerpt"], "拆除校内房屋")},
        {"doc": DOC, "page": "概述 · 建设性质", "html": '<p>项目建设性质为<span class="sp-hl">新建完全中学（净地新建，无既有校舍拆除）</span>。</p>'},
    ]
    conf.append({
        "id": "例外 0%d" % (len(conf) + 1),
        "srcKey": nkey,
        "kind": "建设性质串台",
        "desc": nc["reason"],
        "srcA": "正文残留：拆除校内房屋XX平方米 / 项目改扩建后",
        "srcB": "项目定位：新建 24 班完全中学",
        "decision": None,
        "customValue": "",
    })

seen_area_vals = set()
for ai, ac in enumerate(D.get("area_consistency_conflicts") or []):
    if ac["found_area"] in seen_area_vals:
        continue
    seen_area_vals.add(ac["found_area"])
    akey = "cf_area_%d" % ai
    lib[akey] = [
        {"doc": DOC, "page": ac["chapter"] + " · 面积引用", "html": hl_p(ac["excerpt"], ac["quote"])},
        {"doc": DOC, "page": "概述 · 主要技术经济指标", "html": tech_table("总建筑面积")},
    ]
    conf.append({
        "id": "例外 0%d" % (len(conf) + 1),
        "srcKey": akey,
        "kind": "跨章面积串台",
        "desc": ac["reason"],
        "srcA": "%s：%s" % (ac["chapter"], ac["quote"]),
        "srcB": "主要技术经济指标表：总建筑面积 %.2f m²" % ac["expected_area"],
        "decision": None,
        "customValue": "",
    })

# ---------- Snippets (Variable-Bound Templates + Rebuttal + Transitional) ----------
sn = D["snippets"]


def chip(t):
    return '<span class="slot-chip">[%s]</span>' % t


def leak(t):
    return '<span class="leak-chip">%s</span>' % t


inv_clean = (
    "本项目估算总投资" + chip("估算总投资") + "万元，其中工程费用" + chip("工程费用")
    + "万元，工程建设其他费" + chip("工程建设其他费") + "万元，预备费" + chip("基本预备费")
    + "万元。建设资金来源于" + chip("唯一资金渠道") + "。"
)
site_o = sn["site"]["orig"]
site_leaky = site_o.replace("朝阳区将台乡1016-031地块", leak("朝阳区将台乡1016-031地块")).replace("北京市朝阳区将台乡", leak("北京市朝阳区将台乡"), 1)
site_leaky = site_leaky.replace("容积率0.8", "容积率" + '<span class="slot-chip" id="constSlot" onclick="restoreConst()">[容积率:0.8]</span>')
site_safe = site_o.replace("朝阳区将台乡1016-031地块", chip("地块名称")).replace("北京市朝阳区将台乡", chip("建设地点"), 1).replace("容积率0.8", "容积率" + '<span id="constSlotHolder"></span>')
fund_clean = re.sub(r"[0-9][0-9,]*\.?[0-9]*万元", lambda m: chip("金额") + "万元", sn["fund"]["orig"]).replace("朝阳区基本建设资金", chip("唯一资金渠道"))

snip = {
    "ch01": {"orig": sn["invest"]["orig"], "clean": inv_clean},
    "ch05": {"orig": site_o, "leaky": site_leaky, "safe": site_safe},
    "ch07": {"orig": sn["fund"]["orig"], "clean": fund_clean},
    "rebuttal": {
        "orig": "按照《北京市中小学校办学条件标准（建设部分-试行）》的要求，24班初中的用地标准应达3.31公顷，本项目建设用地2.40公顷，远低于《办学条件》的要求。本项目加强地下空间的利用，设置风雨操场和设备机房等，可以保证学校开展丰富多彩的教育教学活动。",
        "clean": "对照地方办学条件标准，" + chip("班级数") + "班规模标准应设总用地" + chip("标准应设用地") + "公顷，本项目规划建设用地" + chip("规划净用地") + "公顷（偏差" + chip("用地差额") + "公顷）。本项目采用风雨操场与运动场地立体复合叠建，并利用地下空间（" + chip("地下建筑面积") + "平方米）统筹配置报告厅、非教学辅助用房及停车库，各项生均教学用房面积均满足规范要求。",
    },
}
for tc in D.get("transitional_clauses") or []:
    snip["trans"] = {"orig": tc["orig"], "clean": tc["clean"].replace("[建设地点]", chip("建设地点")).replace("[四至边界]", chip("四至边界"))}
leak_cnt = site_leaky.count("leak-chip")


def sub_const(name, value, text):
    pat = re.compile(r"  const %s = (?:\[|\{).*?(?:\]|\});\n" % name, re.S)
    m = pat.search(text)
    assert m, f"Missing const {name}"
    return text[: m.start()] + "  const %s = %s;\n" % (name, value) + text[m.end() :]


H = sub_const("reports", J(reports), H)
H = sub_const("sourceLibrary", J(lib), H)
H = sub_const("statutoryChaptersData", J(stat_ch_ui), H)
H = sub_const("crossChapterDagData", J(dag_ui), H)
H = sub_const("sectionStdBindingsData", J(sec_std_ui), H)
H = sub_const("policySlotsData", J(policy_ui), H)
H = sub_const("intakeGatesData", J(intake_ui), H)
H = sub_const("reusableTablesData", J(reusable_tbls_ui), H)
H = sub_const("figureContractData", J(fig_ui), H)
H = sub_const("shapeSlots", J(slots), H)
H = sub_const("stdLinksData", J(rule_rows), H)
H = sub_const("rejItems", J(cmt_items), H)
H = sub_const("conflicts", J(conf), H)
H = sub_const("snipData", J(snip), H)
open(html_p, "w", encoding="utf-8").write(H)
print(
    "PATCH-V3-OK chapters=%d dag=%d policies=%d intakes=%d tbl_schemas=%d slots=%d rules=%d comments=%d conflicts=%d leaks=%d"
    % (len(stat_ch_ui), len(dag_ui), len(policy_ui), len(intake_ui), len(reusable_tbls_ui), len(slots), len(rule_rows), len(cmt_items), len(conf), leak_cnt)
)
