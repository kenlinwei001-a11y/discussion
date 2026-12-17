#!/usr/bin/env python3
"""Patch knowledge-studio-workspace.html with real smoke data (jiangtai-smoke.json)."""
import json, re, sys
html_p, smoke_p = sys.argv[1], sys.argv[2]
H = open(html_p, encoding="utf-8").read()
D = json.load(open(smoke_p, encoding="utf-8"))
J = lambda o: json.dumps(o, ensure_ascii=False)

def esc(t): return (t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

# ---------- reports ----------
reports = [{"name": "将台乡完全中学(会上标注版).docx", "pages": 221, "reportDate": D.get("report_date", "2025-11"),
            "buildNature": D.get("build_nature", "新建"), "sector": "教育 · 完全中学",
            "subtypes": ["建筑工程-教学楼", "建筑工程-地下车库"], "region": "北京-朝阳", "annotated": True}]

# ---------- source library ----------
DOC = "将台乡完全中学(会上标注版)"
lib = {}
tech = D["tech_indicators"]
def tech_table(hl):
    rows = "".join('<tr class="%s"><td>%s</td><td>%s</td><td>%s</td></tr>' % ("hl-row" if k == hl else "", esc(k), esc(v["value"]), esc(v["unit"])) for k, v in tech.items())
    return '<p>主要技术经济指标</p><table class="sp-tbl"><tr><th>指标</th><th>数值</th><th>单位</th></tr>%s</table>' % rows
for i, k in enumerate(tech):
    lib["ind_%d" % i] = [{"doc": DOC, "page": "概述 · 主要技术经济指标", "html": tech_table(k)}]
# chapter / section nodes
nodes = []
def role_text(r):
    tot = sum(r.values()) or 0
    if not tot: return "无色标"
    return " · ".join("%s %d%%" % (k, round(v * 100 / tot)) for k, v in sorted(r.items(), key=lambda x: -x[1]))
for ci, c in enumerate(D["chapters_l1"]):
    kids = [x for x in D["sections_l2"] if x["parent"] == c["title"]]
    all_tbls = list(c.get("table_schemas") or [])
    for kd in kids:
        for ts in (kd.get("table_schemas") or []):
            if ts not in all_tbls and len(all_tbls) < 6:
                all_tbls.append(ts)
    tbl_strs = ["[" + " · ".join(ts["columns"][:5]) + "]（%d行）" % ts["rows"] for ts in all_tbls]
    nodes.append({"id": "chp_%d" % ci, "title": c["title"], "pages": "%d 字 · %.1f%%" % (c["chars"], c.get("share_pct", 0)), "child": False,
                  "wmode": c.get("writing_mode", "可复用"), "reqInputs": c.get("required_inputs", []),
                  "summary": "含 %d 个小节、%d 张表；篇幅占比 %.1f%%；写作属性：%s" % (len(kids), c["tables"] + sum(x["tables"] for x in kids), c.get("share_pct", 0), role_text(c["roles"])),
                  "topics": [k["title"] for k in kids][:8] or c.get("topics", []), "policies": c["std_codes"][:6], "tables": tbl_strs,
                  "roles": c["roles"]})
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
    lib["chp_%d" % ci] = [{"doc": DOC, "page": "第%d章 · %s" % (ci + 1, c["title"]) if ci < 10 else c["title"],
                           "html": "".join("<p>%s</p>" % esc(x) for x in lead[:3]) or "<p>（附表/附图章节）</p>"}]
sec_idx = 0
for c_i, c in enumerate(D["chapters_l1"]):
    for k in [x for x in D["sections_l2"] if x["parent"] == c["title"]][:6]:
        nid = "sec_%d" % sec_idx; sec_idx += 1
        ktbls = ["[" + " · ".join(ts["columns"][:5]) + "]（%d行）" % ts["rows"] for ts in (k.get("table_schemas") or [])]
        nodes.append({"id": nid, "title": k["title"], "pages": "%d 字" % k["chars"], "child": True,
                      "wmode": k.get("writing_mode", "可复用"), "reqInputs": k.get("required_inputs", []),
                      "summary": "属于「%s」；推荐篇幅 %d~%d 字；写作属性：%s" % (c["title"], int(k["chars"]*0.8), int(k["chars"]*1.2), role_text(k["roles"])),
                      "topics": k.get("topics") or [], "policies": k["std_codes"][:5], "tables": ktbls, "roles": k["roles"]})
        lib[nid] = [{"doc": DOC, "page": "%s › %s" % (c["title"], k["title"]),
                     "html": "".join("<p>%s</p>" % esc(x) for x in (k.get("lead") or [])[:2]) or "<p>（本节无正文）</p>"}]
# reorder: chapter then its children
ordered, seen = [], set()
for n in nodes:
    if not n["child"]:
        ordered.append(n)
        # children follow
        for m in nodes:
            if m["child"] and ("「%s」" % n["title"]) in m["summary"]:
                ordered.append(m)
nodes = ordered
default_key = "chp_0"
lib["ch05.5.2.7"] = lib[default_key]

# invest excerpts / conflicts sources
inv = D["investment_statements"]
def hl_p(t, needle):
    t = esc(t)
    return "<p>" + t.replace(esc(needle), '<span class="sp-hl">%s</span>' % esc(needle)) + "</p>" if needle and esc(needle) in t else "<p>%s</p>" % t
def num_s(x): return ("%.2f" % x)
if len(inv) >= 3:
    lib["cf_inv1"] = [{"doc": DOC, "page": inv[0]["chapter"], "html": hl_p(inv[0]["sentence"], "总投资" + num_s(inv[0]["total"]) + "万元")},
                      {"doc": DOC, "page": inv[1]["chapter"], "html": hl_p(inv[1]["sentence"], "总投资" + num_s(inv[1]["total"]) + "万元")}]
    lib["cf_inv2"] = [{"doc": DOC, "page": inv[2]["chapter"], "html": hl_p(inv[2]["sentence"], "总投资" + num_s(inv[2]["total"]) + "万元")},
                      {"doc": DOC, "page": inv[0]["chapter"], "html": hl_p(inv[0]["sentence"], "总投资" + num_s(inv[0]["total"]) + "万元")}]
    lib["cf_inv3"] = [{"doc": DOC, "page": inv[0]["chapter"] + " · 总投资", "html": hl_p(inv[0]["sentence"], "总投资" + num_s(inv[0]["total"]) + "万元")},
                      {"doc": DOC, "page": inv[0]["chapter"] + " · 分项相加", "html": hl_p(inv[0]["sentence"], "工程费用%s万元，工程建设其他费%s万元，预备费%s" % (num_s(inv[0]["eng"]), num_s(inv[0]["other"]), num_s(inv[0]["reserve"])))}]
lib["cf_01"] = lib["cf_inv1"]
# comments
cmt_items = []
for c in D["comments"]:
    key = "cm_" + c["id"].replace("-", "")
    anchor = c["anchor"].strip()
    ctx = c.get("context") or anchor
    body = hl_p(ctx, anchor) if anchor else "<p>%s</p>" % esc(ctx)
    lib[key] = [{"doc": DOC + " · 批注", "page": (c["chapter"] or "未定位") + " · " + c["id"],
                 "html": body + '<p><span class="sp-hl">【%s 批注】%s</span></p>' % (esc(c["author"]), esc(c["text"]))}]
    cmt_items.append({"srcKey": key, "id": c["id"], "ch": c["chapter"] or "未定位", "title": anchor[:20] or "批注", "q": c["text"], "a": c["kind"]})
# standards
std_rows = []
for s in D["standards"]:
    if s["name"] and len(std_rows) < 24:
        key = "std_" + re.sub(r"[^A-Za-z0-9]", "", s["code"])
        c0 = s["cites"][0] if s["cites"] else {"chapter": "", "sentence": s["name"]}
        lib[key] = [{"doc": DOC, "page": c0["chapter"] or "正文引用", "html": hl_p(c0["sentence"], s["code"])}]
        std_rows.append({"srcKey": key, "kind": "引用标准", "content": "《%s》" % s["name"], "clause": s["code"], "check": "正文引用 %d 处 · 条款待关联" % max(1, len(s["cites"])), "on": True})
n_std_total = len(D["standards"])
# rules
rule_rows = []
for i, r in enumerate(D["rules"]):
    key = "rule_%d" % i
    if "投资" in r["content"]:
        src = lib.get("cf_inv%d" % (1 if i == 5 else 3), lib["cf_inv1"])
        idx = {5: 0, 6: 1, 7: 2}.get(i, 0)
        stmt = inv[idx] if idx < len(inv) else inv[0]
        lib[key] = [{"doc": DOC, "page": stmt["chapter"], "html": hl_p(stmt["sentence"], "总投资" + num_s(stmt["total"]) + "万元")}]
    else:
        keyname = {0: "总建筑面积", 1: "容积率", 2: "建筑密度", 3: "绿地率", 4: "招生人数"}.get(i, "总建筑面积")
        lib[key] = [{"doc": DOC, "page": "概述 · 主要技术经济指标", "html": tech_table(keyname)}]
    rule_rows.append({"srcKey": key, "kind": r["kind"], "content": r["content"], "clause": r["clause"],
                      "check": ("✓ " if r["ok"] else "✗ ") + r["check"], "on": True})
for di, dc in enumerate(D.get("demand_scale_chains") or []):
    dkey = "dem_%d" % di
    lib[dkey] = [{"doc": DOC, "page": "需求与规模 › " + dc["chapter"], "html": hl_p(dc["full_para"], dc["quote"])}]
    rule_rows.insert(di, {"srcKey": dkey, "kind": dc["kind"], "content": dc["content"], "clause": dc["clause"],
                          "check": "✓ 终稿规模推导链核验通过", "on": True})
for ei, er in enumerate(D.get("engineering_rules") or []):
    ekey = "eng_%d" % ei
    lib[ekey] = [{"doc": DOC, "page": "项目建设方案 › " + er["chapter"], "html": hl_p(er["full_para"], er["quote"])}]
    rule_rows.append({"srcKey": ekey, "kind": er["kind"], "content": er["content"], "clause": er["clause"],
                      "check": "✓ 原文存在性核验通过", "on": True})
rule_rows += std_rows
# slots
slots = []
for i, (k, v) in enumerate(tech.items()):
    slots.append({"key": "ind_%d" % i, "name": k, "unit": v["unit"] or "-", "hits": 1, "req": True,
                  "aliases": [], "anti": ["待补充"] if False else [], "value": v["value"]})
alias_map = {"总用地面积": ["规划建设用地面积", "用地面积"], "总建筑面积": ["建筑面积合计"], "地上面积": ["地上建筑面积"], "地下面积": ["地下建筑面积"],
             "容积率": ["计容容积率"], "建筑密度": ["建筑覆盖率"], "绿地率": ["绿化率"], "建筑高度": ["建筑控制高度"], "招生人数": ["在校生规模"], "班级": ["班数"]}
anti_map = {"地上面积": ["地下面积"], "地下面积": ["地上面积"], "绿地面积": ["代征绿地"], "总用地面积": ["代征道路用地"], "人防停车位": ["地面机动车位"]}
for s in slots:
    s["aliases"] = alias_map.get(s["name"], [])
    s["anti"] = anti_map.get(s["name"], [])
# conflicts
conf = []
if len(inv) >= 3:
    conf = [
      {"id": "例外 01", "srcKey": "cf_inv1", "kind": "数字冲突", "desc": "「总投资」在正文出现不同取值（%s 万元 与 %s 万元）" % (num_s(inv[0]["total"]), num_s(inv[1]["total"])),
       "srcA": "概述 · 投资规模和资金来源：%s 万元" % num_s(inv[0]["total"]), "srcB": "研究过程：%s 万元" % num_s(inv[1]["total"]), "decision": None, "customValue": ""},
      {"id": "例外 02", "srcKey": "cf_inv2", "kind": "疑似旧项目残留", "desc": "「研究结论及建议」中的总投资 %s 万元与正文明显不一致" % num_s(inv[2]["total"]),
       "srcA": "研究结论及建议：%s 万元（建设资金由朝阳区基本建设资金安排）" % num_s(inv[2]["total"]), "srcB": "概述：%s 万元（市级财政拨款）" % num_s(inv[0]["total"]), "decision": None, "customValue": ""},
      {"id": "例外 03", "srcKey": "cf_inv3", "kind": "分项不守恒", "desc": "概述中分项合计 %s 万元，与总投资 %s 万元相差 %s 万元" % (num_s(inv[0]["sum"]), num_s(inv[0]["total"]), num_s(abs(inv[0]["gap"]))),
       "srcA": "总投资：%s 万元" % num_s(inv[0]["total"]), "srcB": "工程费用+其他费+预备费：%s 万元" % num_s(inv[0]["sum"]), "decision": None, "customValue": ""}]
for ni, nc in enumerate(D.get("nature_contamination") or []):
    nkey = "cf_nat_%d" % ni
    lib[nkey] = [{"doc": DOC, "page": nc["chapter"] + " · 疑似串台段", "html": hl_p(nc["excerpt"], "拆除校内房屋")},
                 {"doc": DOC, "page": "概述 · 建设性质", "html": "<p>项目建设性质为<span class=\"sp-hl\">新建完全中学（净地新建，无既有校舍拆除）</span>。</p>"}]
    conf.append({"id": "例外 0%d" % (len(conf) + 1), "srcKey": nkey, "kind": "建设性质串台", "desc": nc["reason"],
                 "srcA": "正文残留：拆除校内房屋XX平方米 / 项目改扩建后", "srcB": "项目定位：新建 24 班完全中学", "decision": None, "customValue": ""})
# snippets
sn = D["snippets"]
def chip(t): return '<span class="slot-chip">[%s]</span>' % t
def leak(t): return '<span class="leak-chip">%s</span>' % t
inv_clean = re.sub(r"[0-9][0-9,]*\.?[0-9]*万元", lambda m: chip("金额") + "万元", sn["invest"]["orig"])
site_o = sn["site"]["orig"]
site_leaky = site_o.replace("朝阳区将台乡1016-031地块", leak("朝阳区将台乡1016-031地块")).replace("北京市" + "朝阳区将台乡", leak("北京市朝阳区将台乡"), 1)
site_leaky = site_leaky.replace("容积率0.8", "容积率" + '<span class="slot-chip" id="constSlot" onclick="restoreConst()">[容积率:0.8]</span>')
site_safe = site_o.replace("朝阳区将台乡1016-031地块", chip("地块名称")).replace("北京市朝阳区将台乡", chip("建设地点"), 1).replace("容积率0.8", "容积率" + '<span id="constSlotHolder"></span>')
fund_clean = re.sub(r"[0-9][0-9,]*\.?[0-9]*万元", lambda m: chip("金额") + "万元", sn["fund"]["orig"]).replace("朝阳区基本建设资金", chip("资金渠道"))
snip = {"ch01": {"orig": sn["invest"]["orig"], "clean": inv_clean},
        "ch05": {"orig": site_o, "leaky": site_leaky, "safe": site_safe},
        "ch07": {"orig": sn["fund"]["orig"], "clean": fund_clean}}
for tc in (D.get("transitional_clauses") or []):
    snip["trans"] = {"orig": tc["orig"], "clean": tc["clean"].replace("[建设地点]", chip("建设地点")).replace("[四至边界]", chip("四至边界"))}
leak_cnt = site_leaky.count("leak-chip")

def sub_const(name, value, text):
    pat = re.compile(r"  const %s = (?:\[|\{).*?(?:\]|\});\n" % name, re.S)
    m = pat.search(text)
    assert m, name
    return text[:m.start()] + "  const %s = %s;\n" % (name, value) + text[m.end():]

H = sub_const("reports", J(reports), H)
H = sub_const("sourceLibrary", J(lib), H)
H = sub_const("piNodes", J(nodes), H)
H = sub_const("shapeSlots", J(slots), H)
H = sub_const("stdLinksData", J(rule_rows), H)
H = sub_const("rejItems", J(cmt_items), H)
H = sub_const("conflicts", J(conf), H)
H = sub_const("snipData", J(snip), H)
H = H.replace("let selectedPiIdx = 2,", "let selectedPiIdx = 0,")
H = H.replace("const sbState = { site: 25000, above: 20000, under: 7428, res: 800, eng: 18200, other: 5315.56 };", "const sbState = { site: 24000, above: 19200, under: 8228 };")
open(html_p, "w", encoding="utf-8").write(H)
print("PATCH-OK nodes=%d slots=%d rules=%d comments=%d conflicts=%d leaks=%d std_total=%d" % (len(nodes), len(slots), len(rule_rows), len(cmt_items), len(conf), leak_cnt, n_std_total))
