#!/usr/bin/env python3
"""
build_case_index.py — 单篇历史过会终稿 PageIndex 判例建库引擎（纯 Python 标准库）

职责（对应「历史判例库 Precedent Vault」，1 份过会终稿 = 1 份独立可检索判例档案）：
1. 按 Word 样式（跳过 TOC 目录行）提取单篇完整章节层次树（case_tree.json），每个节点携带：
   section_id / parent_id / title / level / summary / coverage_topics / table_schemas /
   cited_standards / writing_mode / char_budget / chunk_id；
2. 生成单篇判例检索头（case_manifest.json）：
   case_id / report_date(YYYY-MM) / build_nature(新建|改扩建|装修改造|拆除重建) /
   sector_path / region_scope / scale_metrics / category_tags(单体+难点标签) / cost_benchmark(净口径四件套)；
3. 生成带防串台实值预标记的章节原文块（case_chunks.jsonl）：
   保留每节真实原稿供同屏对照，但将本案专有地名、地块编号与具体工程数值预标记为 <case_val>...</case_val>，
   同时生成物理挖空后的 skeleton_text 供写作 AI 安全借用论证骨架（「借骨不借肉」）。
"""
import argparse
import hashlib
import json
import re
import time
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Tuple
from xml.etree import ElementTree as ET

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
W = NS["w"]
COLOR_ROLE = {"yellow": "输入", "green": "标准", "lightGray": "可复用", "cyan": "AI推理"}

STD_RE = re.compile(
    r"(?:GB(?:/T)?|JGJ(?:/T)?|DB11(?:/T)?|CJ(?:/T)?|建标)\s*\d{2,5}(?:[-—]\d{4})?"
    r"|[京沪粤苏浙川国发改住建教财环水]{1,6}〔\d{4}〕\d{1,4}号"
)

# Statutory / standard constants that should NOT be masked as project-specific values
STATUTORY_CTX_RE = re.compile(r"(?:GB|JGJ|DB11|建标|〔\d{4}〕|\d{4}年)")
CASE_NUM_RE = re.compile(
    r"(?<![A-Za-z0-9\-])\d[\d,]*(?:\.\d+)?\s*(?:万元|亿元|元/m2|元/㎡|平方米|m2|㎡|公顷|万人|个|人|班|层|米|m|%)"
)


# Domain collocations & administrative/engineering formal verbs characteristic of vetted feasibility reports
DOMAIN_TERM_RE = re.compile(
    r"(?:贯彻落实|统筹配置|优化配置|均衡发展|集约高效|综合利用|复合利用|划拨方式|钉桩成果|服务半径|"
    r"用地性质|规划指标|容积率|建筑密度|绿地率|地下空间|风雨操场|发展用地|功能分区|交通流线|"
    r"学位缺口|生均用地|生均建筑面积|重点设防类|耐火等级|防水等级|无机活性保温|绿建三星|海绵城市|"
    r"雨水调蓄|日用水定额|时变化系数|火灾延续时间|一次灭火用水量|有效容积|一用一备|两用一备|"
    r"放射式|树干式|干式变压器|功率密度|地源热泵|空气源热泵|土壤热平衡|分项计量|达标排放|隔油池|"
    r"公开招标|委托招标|低于招标限额|工程建设其他费|基本预备费|限额设计|资金筹措|财政拨款|风险可控)"
)

SENT_PATTERN_TRIGGERS = [
    r"^根据《[^》]+》[^。]{6,95}。",
    r"^按照[^，。]{3,35}的要求，[^。]{8,95}。",
    r"^由上表[^。]{6,95}。",
    r"^本项目(?:采用|拟建|规划|设置|配置|按照|位于)[^。]{8,95}。",
    r"^本工程(?:采用|最大|设|配置)[^。]{8,95}。",
    r"^为(?:满足|落实|缓解|保障|提升)[^。]{8,95}。",
    r"^经(?:测算|分析|核定|比选)[^。]{8,95}。",
]


def _extract_key_content_points(sec_paras: List[str], tbl_schemas: List[Dict[str, Any]], proper_nouns: List[str]) -> List[str]:
    """按段落推进顺序提取本子节覆盖的全部关键内容要点（跳过过渡虚词前缀、去专有名词与个案数值）。"""
    pts: List[str] = []
    connector_prefix = re.compile(r"^(?:由上表可以看出|由表可知|按照建设方案|基于现有条件|综上|综上所述|因此|此外|同时|根据实际情况)[，、：\s]*")
    for p in sec_paras:
        t = re.sub(r"\s+", " ", p.strip())
        if not t:
            continue
        if re.match(r"^表\s*\d+[-—]?\d*\s+\S+", t) and len(t) <= 36:
            t_name = re.sub(r"^表\s*\d+[-—]?\d*\s+", "内嵌表：", t)
            if t_name not in pts:
                pts.append(t_name)
            continue
        m_br = re.match(r"^【([^】]{2,24})】", t)
        if m_br:
            cand = m_br.group(1).strip()
        elif len(t) <= 46 and re.match(r"^(?:[（(][一二三四五六七八九十0-9]+[)）]|\d+[、.．])\s*\S", t):
            cand = re.sub(r"^(?:[（(][一二三四五六七八九十0-9]+[)）]|\d+[、.．])\s*", "", t)
        else:
            s0 = re.split(r"[。；;]", t)[0]
            s0 = re.sub(r"^(?:[（(]?[一二三四五六七八九十0-9]+[)）、.．]\s*)", "", s0)
            s0 = connector_prefix.sub("", s0)
            s0 = re.sub(r"《([^》]{4,22})[^》]*》", r"《\1》", s0)
            for pn in proper_nouns:
                s0 = s0.replace(pn, "")
            s0 = CASE_NUM_RE.sub("", s0)
            s0 = re.sub(r"(?:容积率)\s*\d+(?:\.\d+)?", "容积率控制", s0)
            s0 = re.sub(r"本项目|项目|北京市|朝阳区|该校", "", s0)
            clauses = [c.strip(" ：:、，,（）()") for c in s0.split("，") if len(c.strip(" ：:、，,（）()")) >= 4]
            # 过滤纯引语前半句（如“根据《…》的要求”），拼上实质动作分句
            if len(clauses) >= 2 and re.match(r"^(?:根据|按照|依据|参照)《", clauses[0]):
                cand = f"{clauses[0]} → {clauses[1]}"
            elif clauses:
                cand = clauses[0] if len(clauses[0]) >= 7 else "，".join(clauses[:2])
            else:
                cand = ""
        cand = cand[:36].strip(" →，、")
        if len(cand) >= 4 and cand not in pts:
            pts.append(cand)
        if len(pts) >= 7:
            break
    for ts in tbl_schemas[:3]:
        cols = "·".join(re.sub(r"\d+班", "[N]班", c) for c in ts.get("columns", [])[:4])
        if cols:
            t_pt = f"表头结构（{cols}）"
            if t_pt not in pts and len(pts) < 9:
                pts.append(t_pt)
    return pts


def _extract_style_diction(title: str, parent_title: str, sec_paras: List[str], proper_nouns: List[str]) -> Dict[str, Any]:
    """提取本子节的文体语体分类、标志性公文/工程句式骨架与高频专业措辞搭配，供推演写作 Agent 模仿行文。"""
    ctx = f"{parent_title} {title}"
    joined = "\n".join(sec_paras)
    if any(k in ctx for k in ("背景", "必要性", "政策", "战略")):
        register = "政务宏观立论语体（上位规划引证 + 区域紧迫性递进）"
    elif any(k in ctx for k in ("需求", "人口", "规模", "标准", "合理性")):
        register = "定量测算推演语体（规划系数引据 + 算式推导 + 偏差补偿说明）"
    elif any(k in ctx for k in ("投资", "融资", "资金", "财务", "招标")):
        register = "造价取费与合规核定语体（计价依据枚举 + 分项守恒陈述）"
    elif any(k in ctx for k in ("风险", "安全", "应急", "稳定")):
        register = "风险分级与管控承诺语体（识别因子 + 等级判定 + 针对性缓释措施）"
    elif any(k in ctx for k in ("结论", "概述", "建议")):
        register = "总括派生收口语体（凝练定性判断 + 单源核心指标复述）"
    else:
        register = "工程技术方案说明语体（设计规范前置 + 选型参数定量陈述 + 达标结论）"

    # 提取 2~4 条真实标志性句式模板（挖空专有名词与数值）
    patterns: List[str] = []
    sentences = [s.strip() + "。" for p in sec_paras for s in p.split("。") if 14 <= len(s.strip()) <= 115]
    for s in sentences:
        matched = any(re.search(pat, s) for pat in SENT_PATTERN_TRIGGERS) or ("《" in s and "要求" in s)
        if not matched:
            continue
        sk = s
        for pn in proper_nouns:
            sk = sk.replace(pn, "[项目/区域]")
        sk = CASE_NUM_RE.sub("[数值]", sk)
        sk = re.sub(r"(容积率)\s*\d+(?:\.\d+)?", r"\1[数值]", sk)
        sk = re.sub(r"《[^》]{4,40}》", "《[相关规范/规划]》", sk)
        if sk not in patterns:
            patterns.append(sk)
        if len(patterns) >= 3:
            break
    if not patterns and sentences:
        sk = sentences[0]
        for pn in proper_nouns:
            sk = sk.replace(pn, "[项目/区域]")
        sk = CASE_NUM_RE.sub("[数值]", sk)
        patterns.append(sk)

    terms = list(dict.fromkeys(DOMAIN_TERM_RE.findall(joined)))[:10]
    return {
        "register": register,
        "sentence_patterns": patterns,
        "domain_collocations": terms,
        "anti_cliche_rule": "严禁使用『赋能、抓手、闭环、总而言之、显而易见』等互联网或网文套话；保持客观、定量、有据的工程咨询陈述句式。",
    }


def _heading_level(p: ET.Element) -> int:
    st = p.find("./w:pPr/w:pStyle", NS)
    style = st.attrib.get(f"{{{W}}}val", "") if st is not None else ""
    if style.upper().startswith("TOC"):
        return -1
    if style.isdigit() and 1 <= int(style) <= 6:
        return int(style)
    m = re.match(r"^[Hh]eading\s*(\d)$", style)
    if m:
        return int(m.group(1))
    return 0


def _mask_case_values(text: str, proper_nouns: List[str]) -> Tuple[str, str]:
    """返回 (带 <case_val> 警示标记的 HTML 安全文本, 挖空专有值后的 skeleton_text)。"""
    esc = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    skel = text
    for pn in sorted(set(proper_nouns), key=len, reverse=True):
        if pn and len(pn) >= 2:
            esc = esc.replace(pn, f"<case_val>{pn}</case_val>")
            skel = skel.replace(pn, "[项目专有名称]")

    def _wrap_num(m: re.Match) -> str:
        val = m.group(0)
        start = max(0, m.start() - 10)
        if STATUTORY_CTX_RE.search(esc[start:m.start()]):
            return val
        return f"<case_val>{val}</case_val>"

    esc = CASE_NUM_RE.sub(_wrap_num, esc)
    skel = CASE_NUM_RE.sub("[数值]", skel)
    return esc, skel


def _detect_proper_nouns(full_head: str) -> List[str]:
    stripped = re.sub(r"《[^》]+》", "", full_head)
    nouns: List[str] = []
    for m in re.findall(r"([\u4e00-\u9fa5]{2,8}(?:乡|镇|街道|园区|学校|中学|小学|医院))", stripped):
        if m not in ("完全中学", "初级中学", "高级中学", "中小学校", "义务教育") and "中小学校" not in m:
            nouns.append(m)
    for m in re.findall(r"[A-Za-z0-9]{2,8}-\d{2,5}\s*地块", full_head):
        nouns.append(m)
    for m in re.findall(r"(?:东至|西至|南至|北至)([\u4e00-\u9fa5]{2,10}(?:路|街|河|道))", full_head):
        nouns.append(m)
    return sorted(set(nouns), key=len, reverse=True)[:20]


def build_single_case(docx_path: Path, out_dir: Path, override_meta: Dict[str, Any] = None) -> Dict[str, Any]:
    t0 = time.perf_counter()
    override_meta = override_meta or {}
    with zipfile.ZipFile(docx_path, "r") as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    body = root.find("w:body", NS) or root

    body_ps = body.findall("w:p", NS)
    use_style = sum(1 for p in body_ps if _heading_level(p) in (1, 2, 3)) >= 5

    nodes: List[Dict[str, Any]] = []
    node_by_id: Dict[str, Dict[str, Any]] = {}
    paras_by_sec: Dict[str, List[str]] = {}
    tables_by_sec: Dict[str, List[List[List[str]]]] = {}
    tech_kv: Dict[str, Tuple[str, str]] = {}

    n1 = n2 = 0
    cur_id = "ch00"
    cur_parent = ""

    def ensure_sec(sid: str, title: str, level: int, parent_id: str) -> Dict[str, Any]:
        if sid not in node_by_id:
            nd = {
                "section_id": sid,
                "parent_id": parent_id,
                "title": title,
                "level": level,
                "summary": "",
                "coverage_topics": [],
                "cited_standards": [],
                "table_schemas": [],
                "role_mix": {},
                "writing_mode": "可复用",
                "chars": 0,
                "chunk_id": f"chk_{sid.replace('.', '_')}",
            }
            node_by_id[sid] = nd
            nodes.append(nd)
            paras_by_sec[sid] = []
            tables_by_sec[sid] = []
        return node_by_id[sid]

    all_head_texts: List[str] = []
    all_paras_flat: List[str] = []

    for elem in list(body):
        tag = elem.tag.split("}")[-1]
        if tag == "p":
            txt = "".join(t.text or "" for t in elem.findall(".//w:t", NS)).strip()
            if not txt:
                continue
            lvl = _heading_level(elem)
            if lvl == -1:
                continue  # 跳过 Word TOC 目录页
            if len(all_head_texts) < 80:
                all_head_texts.append(txt)
            all_paras_flat.append(txt)

            if use_style and lvl in (1, 3) and len(txt) <= 60:
                if lvl == 1:
                    n1 += 1
                    n2 = 0
                    cur_id = f"ch{n1:02d}"
                    cur_parent = ""
                    ensure_sec(cur_id, txt, 1, "")
                else:
                    n2 += 1
                    cur_parent = f"ch{max(n1, 1):02d}"
                    cur_id = f"{cur_parent}.{n2}"
                    ensure_sec(cur_id, txt, 2, cur_parent)
                    if cur_parent in node_by_id and len(node_by_id[cur_parent]["coverage_topics"]) < 12:
                        node_by_id[cur_parent]["coverage_topics"].append(txt)
                continue

            if use_style and lvl == 4 and len(txt) <= 42:
                nd = ensure_sec(cur_id, cur_id, 2 if cur_parent else 1, cur_parent)
                if txt not in nd["coverage_topics"] and len(nd["coverage_topics"]) < 10:
                    nd["coverage_topics"].append(txt)
                paras_by_sec[cur_id].append(txt)
                continue

            if not use_style:
                m_sec = re.match(r"^(第[一二三四五六七八九十0-9]+章|\d+\.\d+(?:\.\d+)?)\s+(\S.{0,48})$", txt)
                if m_sec:
                    cur_id = m_sec.group(1)
                    cur_parent = "" if "章" in cur_id else cur_id.rsplit(".", 1)[0]
                    ensure_sec(cur_id, m_sec.group(2).strip(), 1 if "章" in cur_id else 2, cur_parent)
                    continue

            nd = ensure_sec(cur_id, "前置说明" if cur_id == "ch00" else cur_id, 2 if cur_parent else 1, cur_parent)
            paras_by_sec[cur_id].append(txt)
            nd["chars"] += len(txt)
            if cur_parent and cur_parent in node_by_id:
                node_by_id[cur_parent]["chars"] += len(txt)

            for r in elem.findall(".//w:r", NS):
                hl = r.find("./w:rPr/w:highlight", NS)
                if hl is not None:
                    role = COLOR_ROLE.get(hl.attrib.get(f"{{{W}}}val", ""))
                    if role:
                        rc = len("".join(t.text or "" for t in r.findall(".//w:t", NS)))
                        nd["role_mix"][role] = nd["role_mix"].get(role, 0) + rc
                        if cur_parent and cur_parent in node_by_id:
                            pm = node_by_id[cur_parent]["role_mix"]
                            pm[role] = pm.get(role, 0) + rc

            for sc in STD_RE.findall(txt):
                sc_clean = re.sub(r"\s+", " ", sc).replace("—", "-")
                if sc_clean not in nd["cited_standards"] and len(nd["cited_standards"]) < 12:
                    nd["cited_standards"].append(sc_clean)

            if len(txt) <= 42 and re.match(r"^(?:[（(][一二三四五六七八九十0-9]+[)）]|\d+[、.．])\s*\S", txt):
                tp = re.sub(r"^(?:[（(][一二三四五六七八九十0-9]+[)）]|\d+[、.．])\s*", "", txt)[:24]
                if tp and tp not in nd["coverage_topics"] and len(nd["coverage_topics"]) < 10:
                    nd["coverage_topics"].append(tp)

        elif tag == "tbl":
            rows = []
            for tr in elem.findall(".//w:tr", NS):
                row = ["".join(t.text or "" for t in tc.findall(".//w:t", NS)).strip() for tc in tr.findall("./w:tc", NS)]
                if any(row):
                    rows.append(row)
            if not rows:
                continue
            nd = ensure_sec(cur_id, "前置说明" if cur_id == "ch00" else cur_id, 2 if cur_parent else 1, cur_parent)
            tables_by_sec[cur_id].append(rows)
            hdr = list(dict.fromkeys(re.sub(r"\s+", "", c)[:16] for c in rows[0] if c))[:8]
            if hdr and len(nd["table_schemas"]) < 6:
                nd["table_schemas"].append({"columns": hdr, "rows": len(rows)})
            # 捕获首张技术经济指标表键值
            if not tech_kv and any("建筑面积" in " ".join(r) or "用地面积" in " ".join(r) for r in rows[:6]):
                for r in rows[1:]:
                    ne = [c for c in r if c]
                    if len(ne) >= 2:
                        lbl = ne[1] if (re.match(r"^\d+(\.\d+)?$", ne[0]) and len(ne) >= 3) else ne[0]
                        rest = ne[2:] if (re.match(r"^\d+(\.\d+)?$", ne[0]) and len(ne) >= 3) else ne[1:]
                        val = next((c for c in rest if re.match(r"^[\d,.]+%?$", c)), "")
                        unit = rest[0] if (len(rest) >= 2 and rest[0] != val) else ""
                        if val:
                            tech_kv[lbl] = (val, unit)

    head_joined = "\n".join(all_head_texts)
    proper_nouns = _detect_proper_nouns(head_joined)

    # 完善每个树节点的 summary / coverage_topics / writing_mode / char_budget
    l1_total_chars = sum(n["chars"] for n in nodes if n["level"] == 1) or sum(n["chars"] for n in nodes) or 1
    chunks: List[Dict[str, Any]] = []

    def _render_tables_pair(tbl_list: List[List[List[str]]]) -> Tuple[str, str]:
        """返回 (带 <case_val> 标记的原表 HTML, 挖空个案数值后的骨架表 HTML)。"""
        if not tbl_list:
            return "", ""
        raw_parts: List[str] = []
        skel_parts: List[str] = []
        for ti, rows in enumerate(tbl_list[:6]):
            if not rows:
                continue
            ncol = max(len(rows[0]), 2)
            hdr_html = "".join(
                f"<th>{c.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')}</th>"
                for c in rows[0][:ncol]
            )
            r_body = []
            s_body = []
            # 最多展示前 16 行（长表附带总行数说明）
            for r in rows[1:17]:
                r_cells = []
                s_cells = []
                for ci, cell in enumerate(r[:ncol]):
                    c_str = cell.strip()
                    if not c_str:
                        r_cells.append("<td></td>")
                        s_cells.append("<td></td>")
                    elif ci > 0 and re.match(r"^-?\d[\d,]*(?:\.\d+)?%?$", c_str):
                        c_esc = c_str.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                        r_cells.append(f"<td><case_val>{c_esc}</case_val></td>")
                        s_cells.append('<td><span class="slot-token">[数值]</span></td>')
                    else:
                        m_c, sk_c = _mask_case_values(c_str, proper_nouns)
                        sk_c_esc = sk_c.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                        r_cells.append(f"<td>{m_c}</td>")
                        s_cells.append(f"<td>{sk_c_esc}</td>")
                r_body.append("<tr>" + "".join(r_cells) + "</tr>")
                s_body.append("<tr>" + "".join(s_cells) + "</tr>")
            tail = (
                f'<div style="font-size:11px;color:#6E767D;margin:4px 0 8px;">（原表共 {len(rows)} 行，已展示前 16 行）</div>'
                if len(rows) > 17
                else ""
            )
            raw_parts.append(f'<table class="sp-tbl"><thead><tr>{hdr_html}</tr></thead><tbody>{"".join(r_body)}</tbody></table>{tail}')
            skel_parts.append(f'<table class="sp-tbl"><thead><tr>{hdr_html}</tr></thead><tbody>{"".join(s_body)}</tbody></table>{tail}')
        return "".join(raw_parts), "".join(skel_parts)

    for nd in nodes:
        sid = nd["section_id"]
        parent_title = node_by_id[nd["parent_id"]]["title"] if (nd["parent_id"] and nd["parent_id"] in node_by_id) else ""
        nd["parent_title"] = parent_title
        sec_paras = list(paras_by_sec.get(sid, []))
        sec_tbls = list(tables_by_sec.get(sid, []))
        # 若为一级章且直属段为空，汇总其子节首段与首表供章节级总览
        if nd["level"] == 1 and not sec_paras:
            for child in nodes:
                if child["parent_id"] == sid:
                    c_ps = paras_by_sec.get(child["section_id"], [])
                    if c_ps:
                        sec_paras.append(f"【{child['title']}】" + c_ps[0])
                    if not sec_tbls and tables_by_sec.get(child["section_id"]):
                        sec_tbls.extend(tables_by_sec[child["section_id"]][:1])
                if len(sec_paras) >= 5:
                    break

        nd["tables_count"] = len(tables_by_sec.get(sid, []))
        nd["paras_count"] = len(paras_by_sec.get(sid, []))

        key_pts = _extract_key_content_points(sec_paras, nd["table_schemas"], proper_nouns)
        for kp in key_pts:
            if kp not in nd["coverage_topics"] and len(nd["coverage_topics"]) < 10:
                nd["coverage_topics"].append(kp)

        if nd["role_mix"]:
            nd["writing_mode"] = max(nd["role_mix"].items(), key=lambda x: x[1])[0]
        elif nd["cited_standards"] and nd["table_schemas"]:
            nd["writing_mode"] = "标准+计算"
        elif nd["cited_standards"]:
            nd["writing_mode"] = "标准约束"
        else:
            nd["writing_mode"] = "可复用"

        c_cnt = nd["chars"]
        p_cnt = max(nd["paras_count"], len(sec_paras))
        rec_low = max(80, int(round(c_cnt * 0.85, -1))) if c_cnt > 0 else 100
        rec_high = max(200, int(round(c_cnt * 1.15, -1))) if c_cnt > 0 else 260
        length_guide = {
            "actual_chars": c_cnt,
            "recommended_char_range": [rec_low, rec_high],
            "paras_count": p_cnt,
            "avg_para_chars": round(c_cnt / p_cnt) if p_cnt > 0 else 0,
            "tables_count": nd["tables_count"],
            "share_pct": round(c_cnt * 100.0 / l1_total_chars, 2),
        }
        nd["char_budget"] = {
            "chars": c_cnt,
            "share_pct": length_guide["share_pct"],
            "recommended_range": length_guide["recommended_char_range"],
            "paras_count": p_cnt,
        }
        style_diction = _extract_style_diction(nd["title"], parent_title, sec_paras, proper_nouns)
        nd["style_diction"] = style_diction

        lead_preview = sec_paras[0][:110] if sec_paras else ""
        for pn in proper_nouns:
            lead_preview = lead_preview.replace(pn, "[某地块/项目]")
        lead_preview = CASE_NUM_RE.sub("[数值]", lead_preview)
        nd["summary"] = lead_preview or f"含 {len(nd['coverage_topics'])} 项要点、{len(nd['table_schemas'])} 张附表"

        shown_paras = sec_paras[:28]
        raw_joined = "\n\n".join(shown_paras)
        p_html_list = []
        p_skel_list = []
        for p_txt in shown_paras:
            mh, sk = _mask_case_values(p_txt, proper_nouns)
            p_html_list.append(f"<p>{mh}</p>")
            p_skel_list.append(sk)
        tbl_raw_html, tbl_skel_html = _render_tables_pair(sec_tbls)
        masked_html = "".join(p_html_list) + tbl_raw_html
        skel_text = "\n\n".join(p_skel_list)
        if not masked_html:
            masked_html = "<p>（本节为目录或附图占位节，无正文段落）</p>"

        chunks.append({
            "chunk_id": nd["chunk_id"],
            "section_id": sid,
            "parent_id": nd["parent_id"],
            "parent_title": parent_title,
            "title": nd["title"],
            "level": nd["level"],
            "writing_mode": nd["writing_mode"],
            "paras_count": p_cnt,
            "tables_count": nd["tables_count"],
            "chars": c_cnt,
            "share_pct": length_guide["share_pct"],
            "length_guide": length_guide,
            "coverage_topics": nd["coverage_topics"],
            "style_diction": style_diction,
            "cited_standards": nd["cited_standards"],
            "table_schemas": nd["table_schemas"],
            "raw_text": raw_joined,
            "masked_html": masked_html,
            "skeleton_text": skel_text,
            "skeleton_tables_html": tbl_skel_html,
        })

    # 提取单篇判例头（时间、建设性质、规模、净口径造价四件套、难点与单体标签）
    fn_date = re.search(r"(20\d{2})(0[1-9]|1[0-2])", docx_path.name)
    report_date = override_meta.get("report_date") or (f"{fn_date.group(1)}-{fn_date.group(2)}" if fn_date else "2025-11")
    if "改扩建" in head_joined[:600]:
        build_nature = "改扩建"
    elif "装修改造" in head_joined[:600]:
        build_nature = "装修改造"
    else:
        build_nature = override_meta.get("build_nature", "新建")

    def _fnum(k: str) -> float:
        v = tech_kv.get(k, ("0", ""))[0].replace(",", "")
        try:
            return float(v)
        except ValueError:
            return 0.0

    tot_area = _fnum("总建筑面积")
    site_area = _fnum("总用地面积")
    under_area = _fnum("地下面积")

    # 优先选分项守恒闭合的投资句计算净口径单方基准
    full_txt = "\n".join(all_paras_flat)
    inv_candidates = []
    for m in re.finditer(
        r"总投资[^0-9。]{0,12}([0-9][0-9,]*\.?[0-9]*)万元[^。]{0,40}?工程费用?([0-9][0-9,]*\.?[0-9]*)万元[^。]{0,20}?其他费用?([0-9][0-9,]*\.?[0-9]*)万元[^。]{0,12}?预备费([0-9][0-9,]*\.?[0-9]*)",
        full_txt,
    ):
        t_v, e_v, o_v, r_v = (float(x.replace(",", "")) for x in m.groups())
        inv_candidates.append((abs(t_v - (e_v + o_v + r_v)), t_v, e_v, o_v, r_v))
    inv_candidates.sort(key=lambda x: x[0])

    cost_benchmark: Dict[str, Any] = {}
    tot_inv = 0.0
    if inv_candidates and tot_area > 0:
        _, tot_inv, eng_v, oth_v, res_v = inv_candidates[0]
        p_m = re.search(r"(20\d{2}年[度第0-9期]*[^，。]{2,14}造价[^，。]{0,8})", full_txt)
        cost_benchmark = {
            "eng_unit_cost_yuan_m2": round(eng_v * 10000.0 / tot_area),
            "total_unit_cost_yuan_m2": round(tot_inv * 10000.0 / tot_area),
            "underground_area_ratio_pct": round(under_area * 100.0 / tot_area, 1),
            "other_fee_rate_pct": round(oth_v * 100.0 / max(eng_v, 1e-6), 2),
            "reserve_fee_rate_pct": round(res_v * 100.0 / max(eng_v + oth_v, 1e-6), 2),
            "price_base_period": p_m.group(1) if p_m else "现行地方造价指导",
        }

    # 自动识别建筑单体与审批难点标签
    auto_tags: List[str] = []
    for kw, tag in [
        ("教学楼", "建筑工程-教学楼"), ("食堂", "建筑工程-食堂"), ("风雨操场", "建筑工程-风雨操场"),
        ("人防", "建筑工程-人防车库"), ("实验室", "建筑工程-实验室"), ("宿舍", "建筑工程-宿舍"),
        ("绿建三星", "#绿建三星"), ("地源热泵", "#地源热泵"), ("用地标准应达", "#用地紧缺集约论证"),
        ("海绵城市", "#海绵城市"),
    ]:
        if kw in full_txt and tag not in auto_tags:
            auto_tags.append(tag)

    slug = hashlib.md5(docx_path.name.encode("utf-8")).hexdigest()[:6]
    case_id = override_meta.get("case_id") or f"case-{report_date.replace('-', '')}-{slug}"
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest = {
        "schema_version": "pageindex-case-manifest-v1",
        "case_id": case_id,
        "title": override_meta.get("title") or docx_path.stem,
        "source_file": docx_path.name,
        "report_date": report_date,
        "build_nature": build_nature,
        "sector_path": override_meta.get("sector_path") or (
            "教育 / 基础教育 / 完全中学"
            if ("完全中学" in full_txt[:12000] or "完全中学" in (override_meta.get("title") or "") or "完全中学" in docx_path.name)
            else "政府投资工程"
        ),
        "region_scope": override_meta.get("region_scope") or ("北京-朝阳" if "朝阳区" in head_joined else "全国通用"),
        "scale_metrics": {
            "site_area_m2": site_area,
            "total_area_m2": tot_area,
            "underground_area_m2": under_area,
            "total_inv_wan": tot_inv,
            "raw_indicators": {k: {"value": v[0], "unit": v[1]} for k, v in tech_kv.items()},
        },
        "cost_benchmark": cost_benchmark,
        "category_tags": auto_tags,
        "detected_case_entities": proper_nouns,
        "stats": {
            "paragraphs": len(all_paras_flat),
            "tree_nodes": len(nodes),
            "chunks": len(chunks),
            "index_elapsed_ms": round((time.perf_counter() - t0) * 1000, 1),
        },
    }

    case_tree = {
        "schema_version": "pageindex-single-case-tree-v1",
        "case_id": case_id,
        "title": manifest["title"],
        "report_date": report_date,
        "build_nature": build_nature,
        "nodes": nodes,
    }

    (out_dir / "case_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "case_tree.json").write_text(json.dumps(case_tree, ensure_ascii=False, indent=2), encoding="utf-8")
    with (out_dir / "case_chunks.jsonl").open("w", encoding="utf-8") as f:
        for chk in chunks:
            f.write(json.dumps(chk, ensure_ascii=False) + "\n")

    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="将单篇历史过会终稿编译为 PageIndex 独立判例档案")
    ap.add_argument("--docx", required=True, help="历史过会终稿 .docx 路径")
    ap.add_argument("--out-dir", required=True, help="输出单篇判例目录（如 pageindex/cases/<case_id>）")
    ap.add_argument("--case-id", default=None)
    ap.add_argument("--title", default=None)
    ap.add_argument("--report-date", default=None, help="显式报告时间 YYYY-MM")
    ap.add_argument("--build-nature", default=None, help="新建 | 改扩建 | 装修改造 | 拆除重建")
    args = ap.parse_args()

    ov = {k: v for k, v in {
        "case_id": args.case_id, "title": args.title,
        "report_date": args.report_date, "build_nature": args.build_nature,
    }.items() if v}
    manifest = build_single_case(Path(args.docx), Path(args.out_dir), ov)
    st = manifest["stats"]
    print(
        f"CASE-INDEX-OK case_id={manifest['case_id']} date={manifest['report_date']} "
        f"nature={manifest['build_nature']} nodes={st['tree_nodes']} "
        f"unit_cost={manifest['cost_benchmark'].get('eng_unit_cost_yuan_m2')} "
        f"tags={len(manifest['category_tags'])} elapsed_ms={st['index_elapsed_ms']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
