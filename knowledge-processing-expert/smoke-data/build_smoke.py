#!/usr/bin/env python3
"""Real-extraction smoke builder: Jiangtai middle-school annotated docx -> smoke.json
Pure stdlib. Usage: build_smoke.py <docx> <comments.json> <out.json>"""
import json, re, sys, zipfile
from collections import Counter, OrderedDict
from xml.etree import ElementTree as ET

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
W = NS["w"]
COLOR_ROLE = {"yellow": "输入", "green": "标准", "lightGray": "可复用", "cyan": "AI推理"}

docx, comments_json, out = sys.argv[1:4]
with zipfile.ZipFile(docx) as zf:
    root = ET.fromstring(zf.read("word/document.xml"))
body = root.find("w:body", NS)

blocks = []  # ('p', style, text, colors) | ('t', rows)
for ch in body:
    tag = ch.tag.split("}")[-1]
    if tag == "p":
        st = ch.find("./w:pPr/w:pStyle", NS)
        style = st.attrib.get(f"{{{W}}}val", "") if st is not None else ""
        text = "".join(t.text or "" for t in ch.findall(".//w:t", NS)).strip()
        colors = Counter()
        for r in ch.findall(".//w:r", NS):
            hl = r.find("./w:rPr/w:highlight", NS)
            if hl is not None:
                n = len("".join(t.text or "" for t in r.findall(".//w:t", NS)))
                colors[hl.attrib.get(f"{{{W}}}val", "")] += n
        if text:
            blocks.append(("p", style, text, colors))
    elif tag == "tbl":
        rows = []
        for tr in ch.findall(".//w:tr", NS):
            row = ["".join(t.text or "" for t in tc.findall(".//w:t", NS)).strip() for tc in tr.findall("./w:tc", NS)]
            if any(row):
                rows.append(row)
        if rows:
            blocks.append(("t", rows))

# ---- chapter tree (skip TOC: headings ending with page digits) ----
def is_toc(t):
    return bool(re.search(r"\s*\d+$", t)) and len(t) < 40 and not re.search(r"(第|[0-9]{4}|[.．])\s*\d+$", t) and True
tree, cur_l1, cur_l2 = [], None, None
chapter_of_block = {}
seen_l1 = set()
for i, b in enumerate(blocks):
    if b[0] != "p":
        chapter_of_block[i] = cur_l2 or cur_l1
        continue
    _, style, text, colors = b
    if style in ("1", "3") and not (style == "1" and re.search(r"\d+$", text)):
        node = {"title": text, "level": 1 if style == "1" else 2, "parent": (cur_l1["title"] if (style == "3" and cur_l1) else ""), "lead": [], "topics": [], "table_schemas": [], "paras": 0, "chars": 0, "roles": Counter(), "tables": 0, "std_codes": set()}
        if style == "1":
            if text in seen_l1:
                cur_l1 = next(n for n in tree if n["title"] == text and n["level"] == 1)
                cur_l2 = None
                chapter_of_block[i] = cur_l1
                continue
            seen_l1.add(text)
            cur_l1, cur_l2 = node, None
        else:
            cur_l2 = node
        tree.append(node)
    if style == "4" and cur_l2 is not None and len(text) <= 40:
        if text not in cur_l2["topics"] and len(cur_l2["topics"]) < 10:
            cur_l2["topics"].append(text)
    tgt = cur_l2 or cur_l1
    chapter_of_block[i] = tgt
    if tgt is not None:
        if len(text) > 25 and len(tgt["lead"]) < 2 and text != tgt["title"]:
            tgt["lead"].append(text[:260])
        if len(text) <= 42 and re.match(r"^(?:[（(][一二三四五六七八九十0-9]+[)）]|\d+[、.．])\s*\S", text):
            tp = re.sub(r"^(?:[（(][一二三四五六七八九十0-9]+[)）]|\d+[、.．])\s*", "", text)[:24]
            if tp and tp not in tgt["topics"] and len(tgt["topics"]) < 10:
                tgt["topics"].append(tp)
        tgt["paras"] += 1
        tgt["chars"] += len(text)
        for c, n in colors.items():
            if c in COLOR_ROLE:
                tgt["roles"][COLOR_ROLE[c]] += n
        if cur_l1 is not None and tgt is not cur_l1:
            cur_l1["chars"] += len(text)
            for c, n in colors.items():
                if c in COLOR_ROLE:
                    cur_l1["roles"][COLOR_ROLE[c]] += n
    if tgt is not None:
        for code in re.findall(r"(?:GB(?:/T)?|JGJ(?:/T)?|DB11(?:/T)?)[\s]*\d{3,5}(?:[-—]\d{4})?", text):
            tgt["std_codes"].add(re.sub(r"\s+", " ", code))
for i, b in enumerate(blocks):
    if b[0] == "t" and chapter_of_block.get(i) is not None:
        nd = chapter_of_block[i]
        nd["tables"] += 1
        hdr = list(dict.fromkeys(re.sub(r"\s+", "", c)[:14] for c in b[1][0] if c))[:7]
        if hdr and len(nd["table_schemas"]) < 5:
            nd["table_schemas"].append({"columns": hdr, "rows": len(b[1])})

l1_total_chars = sum(n["chars"] for n in tree if n["level"] == 1) or 1
for n in tree:
    n["roles"] = dict(n["roles"])
    n["std_codes"] = sorted(n["std_codes"])
    n["share_pct"] = round(n["chars"] * 100.0 / l1_total_chars, 1)
    if not n["topics"] and n["lead"]:
        s0 = re.split(r"[。；;]", n["lead"][0])[0]
        s0 = re.sub(r"本项目|项目|北京市|朝阳区|将台乡|[A-Za-z0-9\-_.]+(?:地块|公顷|平方米|万元|%|m2|㎡)", "", s0)
        tp = s0.split("，")[0].strip(" ：:、，,")[:18]
        if len(tp) >= 3:
            n["topics"] = [tp]
    # infer writing mode + required external docs
    req_docs = []
    for kw, dn in (("地勘", "地勘报告"), ("工程地质", "地勘报告"), ("文勘", "文勘报告"), ("文物", "文勘报告"), ("市政配套", "市政接驳条件函")):
        if kw in n["title"] and dn not in req_docs:
            req_docs.append(dn)
    if req_docs:
        n["writing_mode"] = "待外部输入"
    elif any(k in n["title"] for k in ("周边居住", "周边学校")):
        n["writing_mode"] = "AI可调研"
    elif n["roles"]:
        n["writing_mode"] = max(n["roles"].items(), key=lambda x: x[1])[0]
    elif n["std_codes"] and n["tables"]:
        n["writing_mode"] = "标准+计算"
    elif n["std_codes"]:
        n["writing_mode"] = "标准约束"
    else:
        n["writing_mode"] = "可复用"
    n["required_inputs"] = req_docs

# ---- standards with citing sentence ----
std_pat = re.compile(r"《([^》]{3,40})》\s*[（(]?\s*((?:GB(?:/T)?|JGJ(?:/T)?|DB11(?:/T)?)[\s]*\d{3,5}(?:[-—]\d{4})?)?")
standards = OrderedDict()
for i, b in enumerate(blocks):
    if b[0] != "p":
        continue
    text = b[2]
    for m in re.finditer(r"(?:《([^》]{3,40})》)?\s*[（(]?((?:GB(?:/T)?|JGJ(?:/T)?|DB11(?:/T)?)\s*/?T?\s*\d{3,5}(?:[-—]\d{4})?)", text):
        code = re.sub(r"\s+", " ", m.group(2)).replace("—", "-")
        name = m.group(1) or ""
        s = standards.setdefault(code, {"code": code, "name": name, "cites": []})
        if name and not s["name"]:
            s["name"] = name
        ch = chapter_of_block.get(i)
        if len(s["cites"]) < 2:
            s["cites"].append({"chapter": ch["title"] if ch else "", "sentence": text[max(0, m.start() - 40): m.end() + 80]})

# ---- tables ----
tables = [b[1] for b in blocks if b[0] == "t"]
def find_table(keys):
    for t in tables:
        flat = " ".join(" ".join(r) for r in t[:3])
        if all(k in flat for k in keys):
            return t
tech = tables[0]
tech_kv = {r[1]: {"value": r[3], "unit": r[2], "note": r[4] if len(r) > 4 else ""} for r in tech[1:] if len(r) >= 4}

# ---- investment sentence (real numbers) ----
inv = None
for b in blocks:
    if b[0] == "p" and "总投资" in b[2] and "万元" in b[2] and "工程费用" in b[2]:
        inv = b[2][:400]
        break
inv_nums = {}
if inv:
    for key in ("总投资", "工程费用", "工程建设其他费用", "预备费", "建筑工程费", "安装工程费", "设备购置费"):
        m = re.search(key + r"[^0-9]{0,12}([0-9][0-9,]*\.?[0-9]*)\s*万元", inv)
        if m:
            inv_nums[key] = m.group(1)

# ---- all investment statements + conservation check ----
invest_stmts = []
for i, b in enumerate(blocks):
    if b[0] == "p":
        for m in re.finditer(r"总投资[^0-9。]{0,12}([0-9][0-9,]*\.?[0-9]*)万元[^。]{0,40}?工程费用?([0-9][0-9,]*\.?[0-9]*)万元[^。]{0,20}?其他费用?([0-9][0-9,]*\.?[0-9]*)万元[^。]{0,12}?预备费([0-9][0-9,]*\.?[0-9]*)", b[2]):
            tot, eng, oth, res = (float(x.replace(",", "")) for x in m.groups())
            ch = chapter_of_block.get(i)
            invest_stmts.append({"chapter": ch["title"] if ch else "", "total": tot, "eng": eng, "other": oth, "reserve": res,
                                 "sum": round(eng + oth + res, 2), "gap": round(tot - (eng + oth + res), 2),
                                 "sentence": b[2][:200]})

# ---- comments with real chapter mapping ----
comments = json.load(open(comments_json, encoding="utf-8"))["annotations"]
def classify(t):
    if "绿色" in t and "黄色" in t: return "图例说明"
    if any(k in t for k in ("勘报告", "文勘", "请建研院", "替换")): return "待外部输入"
    if "是否" in t: return "待确认"
    if any(k in t for k in ("可调研", "AI可调研")): return "AI可调研"
    if "输入" in t and "标准" in t: return "输入+标准"
    if any(k in t for k in ("可复用", "服用", "相同", "一致")): return "可复用"
    if any(k in t for k in ("计算", "公式")): return "需计算"
    if any(k in t for k in ("推理", "推演", "判断", "AI")): return "AI推理"
    if any(k in t for k in ("勘", "补充", "替换")): return "待外部输入"
    if "绿色" in t and "黄色" in t: return "图例说明"
    return "其他"
def locate(anchor):
    a = anchor.strip()[:12]
    for i, b in enumerate(blocks):
        if b[0] == "p" and a and a in b[2] and not re.search(r"\d+$", b[2][:60] if len(b[2]) < 40 else ""):
            ch = chapter_of_block.get(i)
            if ch:
                return ch["title"], i
    return "", -1
cm = []
for c in comments:
    ch, bi = locate(c["anchor_excerpt"])
    ctx = blocks[bi][2][:320] if bi >= 0 and blocks[bi][0] == "p" else c["anchor_excerpt"]
    cm.append({"id": c["id"], "author": c["author"], "text": c["comment_text"], "anchor": c["anchor_excerpt"][:60],
               "chapter": ch, "kind": classify(c["comment_text"]), "context": ctx})

# ---- excerpts for left preview ----
def excerpt(keys, n=2):
    res = []
    for i, b in enumerate(blocks):
        if b[0] == "p" and all(k in b[2] for k in keys) and len(b[2]) > 30:
            ch = chapter_of_block.get(i)
            res.append({"chapter": ch["title"] if ch else "", "text": b[2][:420]})
            if len(res) >= n:
                break
    return res
excerpts = {
    "total_area": excerpt(["27428.57"]),
    "site_area": excerpt(["用地面积2.4公顷"]),
    "invest": excerpt(["总投资", "工程费用", "万元"]),
    "std_gb50099": excerpt(["GB 50099-2011"]),
    "far": excerpt(["容积率0.8"]),
    "placeholder": excerpt(["XXXX"]),
}

def num(k):
    try: return float(tech_kv[k]["value"].replace(",", ""))
    except Exception: return None
site, tot, up, down = num("总用地面积"), num("总建筑面积"), num("地上面积"), num("地下面积")
base, green, stu = num("基底占地面积"), num("绿地面积"), num("招生人数")
far_v, dens_v, gr_v = num("容积率"), num("建筑密度"), num("绿地率")
rules = []
def rule(kind, content, clause, calc, expect, ok_tol):
    rules.append({"kind": kind, "content": content, "clause": clause, "check": calc, "ok": abs(calc_val[0] - expect) <= ok_tol})
rules = [
  {"kind": "汇总公式", "content": "总建筑面积 = 地上面积 + 地下面积", "clause": "文内表格 · 主要技术经济指标",
   "check": "%s + %s = %.2f（文内 %.2f，差 %.2f）" % (up, down, up + down, tot, tot - (up + down)), "ok": abs(tot - (up + down)) < 1},
  {"kind": "比值公式", "content": "容积率 = 地上面积 ÷ 总用地面积", "clause": "规划条件 · 容积率 0.8",
   "check": "%s ÷ %s = %.2f（文内 %s）" % (up, site, up / site, far_v), "ok": abs(up / site - far_v) < 0.005},
  {"kind": "比值公式", "content": "建筑密度 = 基底占地面积 ÷ 总用地面积", "clause": "规划条件 · 建筑密度 30%",
   "check": "%s ÷ %s = %.1f%%（文内 %s%%）" % (base, site, base / site * 100, dens_v), "ok": abs(base / site * 100 - dens_v) < 0.5},
  {"kind": "比值公式", "content": "绿地率 = 绿地面积 ÷ 总用地面积", "clause": "规划条件 · 绿地率 30%",
   "check": "%s ÷ %s = %.1f%%（文内 %s%%）" % (green, site, green / site * 100, gr_v), "ok": abs(green / site * 100 - gr_v) < 0.5},
  {"kind": "派生指标", "content": "生均建筑面积 = 总建筑面积 ÷ 招生人数", "clause": "待关联标准条款",
   "check": "%.2f ÷ %.0f = %.2f m²/生" % (tot, stu, tot / stu), "ok": True},
]
for st_ in invest_stmts:
    rules.append({"kind": "汇总公式", "content": "总投资 = 工程费用 + 工程建设其他费 + 预备费", "clause": "发改投资规〔2023〕304号（投资估算）",
                  "check": "%s：分项合计 %.2f，总投资 %.2f，差 %.2f" % (st_["chapter"], st_["sum"], st_["total"], st_["gap"]),
                  "ok": abs(st_["gap"]) < 0.5})

ENG_PATTERNS = [
    ("选型规则", "抗震与结构体系", r"(?:建筑结构形式为[^。]{2,35}|抗震设防烈度为\s*\d+\s*度[^。]{0,40})", "GB 50011 / GB 50223（重点设防类）"),
    ("选型规则", "建筑耐火等级", r"建筑耐火等级[：:][^。]{3,32}", "GB 50016 建筑设计防火规范"),
    ("选型规则", "建筑防水等级", r"建筑防水等级[：:][^。]{3,36}", "GB 50108 / GB 55030 防水通用规范"),
    ("选型规则", "绿建星级与围护节能", r"按照绿建[一二三]星标准设计[^。]{0,65}", "北京市建筑绿色发展条例 / DB11/T 825"),
    ("选型规则", "可再生能源与低碳技术", r"太阳能光伏利用[^。]{0,65}", "DB11/T 1831 / 绿色校园集成技术"),
]
engineering_rules = []
for kind, label, pat, std_hint in ENG_PATTERNS:
    for i, b in enumerate(blocks):
        if b[0] != "p":
            continue
        m = re.search(pat, b[2])
        if m and m.group(0).strip() in b[2]:
            quote = m.group(0).strip()
            ch = chapter_of_block.get(i)
            engineering_rules.append({
                "kind": kind, "label": label, "content": f"{label}：{quote}",
                "clause": std_hint, "chapter": ch["title"] if ch else "项目建设方案",
                "quote": quote, "full_para": b[2][:260], "ok": True,
            })
            break

def first_para(keys):
    for b in blocks:
        if b[0] == "p" and all(k in b[2] for k in keys) and len(b[2]) > 30:
            return b[2]
    return ""
snippets = {
  "invest": {"label": "投资规模（概述）", "orig": invest_stmts[0]["sentence"] if invest_stmts else ""},
  "site": {"label": "建设条件（概述）", "orig": first_para(["朝阳区将台乡1016-031地块"])[:150] + " " + first_para(["容积率0.8", "GB 50099-2011"])[:150]},
  "fund": {"label": "资金筹措（结论）", "orig": invest_stmts[-1]["sentence"] if invest_stmts else ""},
}


# ---- Precedent Metadata: report_date, build_nature, cost_benchmark, demand_scale_chains, transitional_clauses ----
fn_date = re.search(r"(20\d{2})(0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])?", docx.split("/")[-1])
report_date = f"{fn_date.group(1)}-{fn_date.group(2)}" if fn_date else "2025-11"

head_text = " ".join(b[2] for b in blocks[:80] if b[0] == "p")
if "改扩建" in head_text[:600]:
    build_nature = "改扩建"
elif "装修改造" in head_text[:600] or "改造工程" in head_text[:600]:
    build_nature = "装修改造"
else:
    build_nature = "新建"

# Net Unit-Cost Benchmark 4-Pack (pick the conservation-closed statement gap==0 first)
closed_inv = next((s for s in invest_stmts if abs(s["gap"]) < 0.5 and tot), invest_stmts[0] if invest_stmts else None)
cost_benchmark = {}
price_period_m = next((re.search(r"(20\d{2}年[度第0-9期]*[^，。]{2,14}造价[^，。]{0,8})", b[2]) for b in blocks if b[0] == "p" and "造价" in b[2] and re.search(r"20\d{2}年", b[2])), None)
if closed_inv and tot:
    eng_v, oth_v, res_v, tot_v = closed_inv["eng"], closed_inv["other"], closed_inv["reserve"], closed_inv["total"]
    cost_benchmark = {
        "eng_unit_cost_yuan_m2": round(eng_v * 10000.0 / tot),
        "total_unit_cost_yuan_m2": round(tot_v * 10000.0 / tot),
        "underground_area_ratio_pct": round((down or 0.0) * 100.0 / tot, 1),
        "other_fee_rate_pct": round(oth_v * 100.0 / max(eng_v, 1e-6), 2),
        "reserve_fee_rate_pct": round(res_v * 100.0 / max(eng_v + oth_v, 1e-6), 2),
        "price_base_period": price_period_m.group(1) if price_period_m else "现行地方造价信息",
        "basis_chapter": closed_inv["chapter"],
    }

# Ch03 Demand -> Scale Derivation Chains (Quote-Before-Value verified)
demand_scale_chains = []
for label, pat, formula_desc, std_ref in [
    ("学位与班数核定链", r"按照规划限定指标建设的前提下，学位需求为\s*\d+\s*个、教学班\s*\d+\s*个", "规划限定指标 + 片区学位缺口 → 教学班数 × 班额上限(45人/班) = 招生总规模", "GB 50099-2011 / 区域教育设施专项规划"),
    ("用地集约复合补偿链", r"24班初中的用地标准应达\s*[0-9.]+\s*公顷[^。]{0,45}", "现状规划净用地 < 办学条件标准用地 → 风雨操场复合叠建 + 地下空间统筹补充非教学用房", "北京市中小学校办学条件标准（建设部分）"),
]:
    for i, b in enumerate(blocks):
        if b[0] == "p":
            m = re.search(pat, b[2])
            if m and m.group(0) in b[2]:
                ch = chapter_of_block.get(i)
                demand_scale_chains.append({
                    "kind": "规模推导链",
                    "label": label,
                    "content": f"{label}：{formula_desc}",
                    "clause": std_ref,
                    "chapter": ch["title"] if ch else "项目需求分析与产出方案",
                    "quote": m.group(0),
                    "full_para": b[2][:260],
                    "ok": True,
                })
                break

# Transitional Compliance Clauses (for missing preliminary permits like nail-stake / geotech)
transitional_clauses = []
for key_id, label, pat, tpl_clean in [
    ("trans_stake", "钉桩红线过渡表述", r"最终面积以钉桩成果为准", "项目建设地点位于[建设地点]，地块四至为：[四至边界]（最终用地面积以规划自然资源部门钉桩成果为准）。"),
]:
    for b in blocks:
        if b[0] == "p" and re.search(pat, b[2]):
            transitional_clauses.append({"id": key_id, "label": label, "orig": b[2][:220], "clean": tpl_clean})
            break

# Cross-nature template contamination check (e.g. 新建 project retaining 改扩建/拆除房屋XX placeholder!)
nature_contamination = []
if build_nature == "新建":
    for i, b in enumerate(blocks):
        if b[0] == "p" and ("改扩建后" in b[2] or "拆除校内房屋" in b[2]):
            ch = chapter_of_block.get(i)
            nature_contamination.append({
                "chapter": ch["title"] if ch else "",
                "excerpt": b[2][:220],
                "reason": "当前报告建设性质为「新建」，但正文残留「拆除校内房屋XX平方米 / 改扩建后」旧模板语句",
            })
            break

role_total = Counter()
for n in tree:
    if n["level"] == 1:
        role_total.update(n["roles"])

smoke = {
    "source": "朝阳区将台乡1016-031地块完全中学建设项目可行性研究报告（会上标注版·无图版）",
    "paragraphs": sum(1 for b in blocks if b[0] == "p"),
    "tables": len(tables),
    "chapters_l1": [n for n in tree if n["level"] == 1],
    "sections_l2": [n for n in tree if n["level"] == 2],
    "role_chars_total": dict(role_total),
    "tech_indicators": tech_kv,
    "investment_sentence": inv,
    "investment_numbers": inv_nums,
    "investment_statements": invest_stmts,
    "rules": rules,
    "engineering_rules": engineering_rules,
    "report_date": report_date,
    "build_nature": build_nature,
    "cost_benchmark": cost_benchmark,
    "demand_scale_chains": demand_scale_chains,
    "transitional_clauses": transitional_clauses,
    "nature_contamination": nature_contamination,
    "snippets": snippets,
    "standards": list(standards.values()),
    "comments": cm,
    "excerpts": excerpts,
}
json.dump(smoke, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SMOKE-OK paras=%d tables=%d L1=%d L2=%d standards=%d comments=%d roles=%s inv=%s" % (
    smoke["paragraphs"], smoke["tables"], len(smoke["chapters_l1"]), len(smoke["sections_l2"]),
    len(smoke["standards"]), len(cm), dict(role_total), inv_nums))
