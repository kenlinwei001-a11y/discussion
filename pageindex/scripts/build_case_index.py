#!/usr/bin/env python3
"""
build_case_index.py — 单篇历史过会终稿 PageIndex 多级目录树判例建库引擎（纯 Python 标准库）

对齐 VectifyAI/PageIndex 核心机制并针对可研推演写作 Agent 定制：
1. 读取 Word styles.xml 的真实 w:outlineLvl (0..3 -> L1..L4) 与 heading 名称，完整还原 4 级递归章节树
   （L1 章 -> L2 子章节 -> L3 三级节 -> L4 四级专业节），彻底修复“漏掉 L2 导致概述碎成 13 块”的问题；
2. 可研定制版 PageIndex 剪枝优化（L2-Protected Tree Thinning + key_items 保留）：
   - 第 1~10 法定正文章节的 L1(章) 与 L2(子章节) 100% 保护不向上塌缩，确保推演写作 Agent 按子章节动笔时总能拿到独立字数配比与文体骨架；
   - L2 以下若整棵子树总字数 < min_sub_chars（默认 2200 字，如 1.1 项目概况下的 9 个属性细项、9.2 风险分析下的 4 类风险），自动将碎子节点合并回父节点，并将被收拢的子标题完整保存在父节点的 `key_items` 中（零路由线索丢失）；
   - 超大工程专业节（如第 5 章 6.2 万字的建设方案、2.2 万字的初步能源系统）自动保留 L3 与 L4 深层子节点供 ReAct 逐级下钻；
   - 末尾纯附件占位章（附表/附图，整章 < 300 字）自动将图名/表名收拢至 `key_items`。
3. 自底向上（Bottom-Up）生成每个父/叶节点的导航摘要 `summary`、三维写作参考契约（覆盖关键内容 + 字数区间与过简预警 + 脱敏文体措辞骨架）以及递归嵌套 `structure` 树。
"""
import argparse
import hashlib
import json
import re
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from xml.etree import ElementTree as ET

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
W = NS["w"]
COLOR_ROLE = {"yellow": "输入", "green": "标准", "lightGray": "可复用", "cyan": "AI推理"}

STD_RE = re.compile(
    r"(?:GB(?:/T)?|JGJ(?:/T)?|DB11(?:/T)?|CJ(?:/T)?|建标)\s*\d{2,5}(?:[-—]\d{4})?"
    r"|[京沪粤苏浙川国发改住建教财环水]{1,6}〔\d{4}〕\d{1,4}号"
)

STATUTORY_CTX_RE = re.compile(r"(?:GB|JGJ|DB11|建标|〔\d{4}〕|\d{4}年)")
CASE_NUM_RE = re.compile(
    r"(?<![A-Za-z0-9\-])\d[\d,]*(?:\.\d+)?\s*(?:万元|亿元|元/m2|元/㎡|平方米|m2|㎡|公顷|万人|个|人|班|层|米|m|%)"
)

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

SPARSE_CHAR_THRESHOLD = 100


def _parse_style_levels(styles_xml: ET.Element) -> Tuple[Dict[str, int], set]:
    """从 word/styles.xml 解析真实标题大纲层级 (1..4) 与 TOC 目录样式集合。"""
    style_level: Dict[str, int] = {}
    toc_styles = set()
    for s in styles_xml.findall(".//w:style", NS):
        sid = s.attrib.get(f"{{{W}}}styleId", "")
        nm_el = s.find("./w:name", NS)
        nm = (nm_el.attrib.get(f"{{{W}}}val", "") if nm_el is not None else "").strip().lower()
        if nm.startswith("toc") or sid.upper().startswith("TOC"):
            toc_styles.add(sid)
            continue
        ol_el = s.find(".//w:outlineLvl", NS)
        if ol_el is not None:
            val = ol_el.attrib.get(f"{{{W}}}val", "")
            if val.isdigit() and 0 <= int(val) <= 5:
                style_level[sid] = int(val) + 1
                continue
        m = re.match(r"^heading\s*(\d)$", nm)
        if m:
            style_level[sid] = int(m.group(1))
        elif sid.isdigit() and 1 <= int(sid) <= 4:
            style_level[sid] = int(sid)
    return style_level, toc_styles


def _para_heading_level(p: ET.Element, style_level: Dict[str, int], toc_styles: set) -> int:
    st = p.find("./w:pPr/w:pStyle", NS)
    sid = st.attrib.get(f"{{{W}}}val", "") if st is not None else ""
    if sid in toc_styles or sid.upper().startswith("TOC"):
        return -1
    if sid in style_level:
        return min(style_level[sid], 4)
    p_ol = p.find("./w:pPr/w:outlineLvl", NS)
    if p_ol is not None:
        v = p_ol.attrib.get(f"{{{W}}}val", "")
        if v.isdigit() and 0 <= int(v) <= 5:
            return min(int(v) + 1, 4)
    return 0


def _extract_key_content_points(
    sec_paras: List[str],
    tbl_schemas: List[Dict[str, Any]],
    proper_nouns: List[str],
    key_items: Optional[List[str]] = None,
    child_titles: Optional[List[str]] = None,
) -> List[str]:
    """提取本节点覆盖的关键内容要点：优先融合内聚子项 key_items / 下级目录，再补段落推进实质要点与表头结构。"""
    pts: List[str] = []
    for sub_t in (key_items or []) + (child_titles or []):
        clean_t = sub_t.strip()
        if clean_t and clean_t not in pts and len(pts) < 9:
            pts.append(clean_t)

    connector_prefix = re.compile(
        r"^(?:由上表可以看出|由表可知|按照建设方案|基于现有条件|综上|综上所述|因此|此外|同时|根据实际情况)[，、：\s]*"
    )
    for p in sec_paras:
        if len(pts) >= 9:
            break
        t = re.sub(r"\s+", " ", p.strip())
        if not t:
            continue
        if re.match(r"^【([^】]{2,26})】$", t):
            continue
        if re.match(r"^表\s*\d+[-—]?\d*\s+\S+", t) and len(t) <= 36:
            t_name = re.sub(r"^表\s*\d+[-—]?\d*\s+", "内嵌表：", t)
            if t_name not in pts:
                pts.append(t_name)
            continue
        m_br = re.match(r"^【([^】]{2,24})】\s*(\S.*)$", t)
        if m_br and m_br.group(1).strip() not in pts:
            pts.append(m_br.group(1).strip())
            continue
        if len(t) <= 46 and re.match(r"^(?:[（(][一二三四五六七八九十0-9]+[)）]|\d+[、.．])\s*\S", t):
            cand = re.sub(r"^(?:[（(][一二三四五六七八九十0-9]+[)）]|\d+[、.．])\s*", "", t)
        else:
            s0 = re.split(r"[。；;]", t)[0]
            s0 = re.sub(r"^【[^】]+】\s*", "", s0)
            s0 = re.sub(r"^(?:[（(]?[一二三四五六七八九十0-9]+[)）、.．]\s*)", "", s0)
            s0 = connector_prefix.sub("", s0)
            s0 = re.sub(r"《([^》]{4,22})[^》]*》", r"《\1》", s0)
            for pn in proper_nouns:
                s0 = s0.replace(pn, "")
            s0 = CASE_NUM_RE.sub("", s0)
            s0 = re.sub(r"(?:容积率)\s*\d+(?:\.\d+)?", "容积率控制", s0)
            s0 = re.sub(r"本项目|项目|北京市|朝阳区|该校", "", s0)
            clauses = [c.strip(" ：:、，,（）()") for c in s0.split("，") if len(c.strip(" ：:、，,（）()")) >= 4]
            if len(clauses) >= 2 and re.match(r"^(?:根据|按照|依据|参照)《", clauses[0]):
                cand = f"{clauses[0]} → {clauses[1]}"
            elif clauses:
                cand = clauses[0] if len(clauses[0]) >= 7 else "，".join(clauses[:2])
            else:
                cand = ""
        cand = cand[:36].strip(" →，、")
        if len(cand) >= 4 and cand not in pts:
            pts.append(cand)

    for ts in tbl_schemas[:3]:
        cols = "·".join(re.sub(r"\d+班", "[N]班", c) for c in ts.get("columns", [])[:4])
        if cols:
            t_pt = f"表头结构（{cols}）"
            if t_pt not in pts and len(pts) < 10:
                pts.append(t_pt)
    return pts


def _extract_style_diction(title: str, lineage_str: str, sec_paras: List[str], proper_nouns: List[str]) -> Dict[str, Any]:
    ctx = f"{lineage_str} {title}"
    joined = "\n".join(sec_paras)
    if any(k in ctx for k in ("背景", "必要性", "政策", "战略")):
        register = "政务宏观立论语体（上位规划引证 + 区域紧迫性递进）"
    elif any(k in ctx for k in ("需求", "人口", "规模", "标准", "合理性")):
        register = "定量供需推演语体（现状基数 → 缺口测算 → 建设标准对照）"
    elif any(k in ctx for k in ("选址", "场址", "地质", "气象", "水文", "要素", "市政")):
        register = "踏勘要素核验语体（客观条件陈述 + 无制约合规判定）"
    elif any(k in ctx for k in ("建筑", "结构", "给排水", "暖通", "电气", "能源", "总平面", "室外", "消防", "冷热平衡")):
        register = "工程技术方案说明语体（设计规范前置 + 选型参数定量陈述 + 达标结论）"
    elif any(k in ctx for k in ("投资", "估算", "资金", "财务", "招标")):
        register = "造价与招采合规语体（取费依据列示 + 分项守恒构成 + 法规对齐）"
    elif any(k in ctx for k in ("风险", "环境", "节能", "节水", "社会")):
        register = "影响评估与风险对策语体（影响源识别 → 分期措施 → 可控性结论）"
    else:
        register = "总括派生收口语体（凝练定性判断 + 单源核心指标复述）"

    patterns: List[str] = []
    for p in sec_paras:
        clean_p = re.sub(r"^【[^】]+】\s*", "", p)
        for sent in re.split(r"(?<=。)", clean_p):
            s = sent.strip()
            if len(s) < 14 or len(s) > 115:
                continue
            if any(re.match(tr, s) for tr in SENT_PATTERN_TRIGGERS):
                sk = s
                for pn in sorted(set(proper_nouns), key=len, reverse=True):
                    if pn:
                        sk = sk.replace(pn, "[项目/区域]")
                sk = CASE_NUM_RE.sub("[数值]", sk)
                sk = re.sub(r"《[^》]*?(?:朝阳|将台|亮马)[^》]*?》", "《[属地专项规划/批复]》", sk)
                if sk not in patterns:
                    patterns.append(sk)
            if len(patterns) >= 3:
                break
        if len(patterns) >= 3:
            break

    if not patterns and sec_paras:
        s0 = re.split(r"(?<=。)", re.sub(r"^【[^】]+】\s*", "", sec_paras[0]).strip())[0][:105]
        for pn in sorted(set(proper_nouns), key=len, reverse=True):
            if pn:
                s0 = s0.replace(pn, "[项目/区域]")
        s0 = CASE_NUM_RE.sub("[数值]", s0)
        if s0:
            patterns.append(s0 if s0.endswith("。") else s0 + "。")

    collocations: List[str] = []
    for m in DOMAIN_TERM_RE.findall(joined):
        if m not in collocations:
            collocations.append(m)
        if len(collocations) >= 8:
            break

    return {
        "register": register,
        "sentence_patterns": patterns,
        "domain_collocations": collocations,
        "anti_cliche_rule": "严禁使用『赋能、抓手、闭环、总而言之、显而易见』等互联网或网文套话；保持客观、定量、有据的工程咨询陈述句式。",
    }


def _mask_case_values(text: str, proper_nouns: List[str]) -> Tuple[str, str]:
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


def _render_tables_pair(tbl_list: List[List[List[str]]], proper_nouns: List[str]) -> Tuple[str, str]:
    if not tbl_list:
        return "", ""
    raw_parts: List[str] = []
    skel_parts: List[str] = []
    for rows in tbl_list[:6]:
        if not rows:
            continue
        ncol = max(len(rows[0]), 2)
        hdr_html = "".join(
            f"<th>{c.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')}</th>"
            for c in rows[0][:ncol]
        )
        r_body = []
        s_body = []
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


def build_single_case(
    docx_path: Path,
    out_dir: Path,
    override_meta: Optional[Dict[str, Any]] = None,
    min_sub_chars: int = 2200,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    override_meta = override_meta or {}
    with zipfile.ZipFile(docx_path, "r") as zf:
        styles_xml = ET.fromstring(zf.read("word/styles.xml"))
        root = ET.fromstring(zf.read("word/document.xml"))
    style_level, toc_styles = _parse_style_levels(styles_xml)
    body = root.find("w:body", NS) or root

    # 第一遍：构建完整 4 级原始递归树 (Raw 4-Level Tree)
    raw_roots: List[Dict[str, Any]] = []
    stack: List[Tuple[int, Dict[str, Any]]] = []  # (level, node)
    all_head_texts: List[str] = []
    all_paras_flat: List[str] = []
    tech_kv: Dict[str, Tuple[str, str]] = {}

    def make_raw_node(title: str, level: int) -> Dict[str, Any]:
        return {
            "title": title,
            "level": level,
            "own_paras": [],
            "own_tables": [],
            "own_stds": [],
            "own_roles": {},
            "key_items": [],
            "nodes": [],
        }

    # 若章前存在封面/编制人员页，仅作元信息扫描，不污染第1~10章结构树（或置于前置节点）
    preamble_paras: List[str] = []

    for elem in list(body):
        tag = elem.tag.split("}")[-1]
        if tag == "p":
            txt = "".join(t.text or "" for t in elem.findall(".//w:t", NS)).strip()
            if not txt or txt == "目录":
                continue
            lvl = _para_heading_level(elem, style_level, toc_styles)
            if lvl == -1:
                continue  # 跳过 Word 目录行
            if len(all_head_texts) < 100:
                all_head_texts.append(txt)
            all_paras_flat.append(txt)

            # 无样式纯文本大纲兼容兜底
            if lvl == 0 and not style_level:
                m_sec = re.match(r"^(第[一二三四五六七八九十0-9]+章|\d+\.\d+(?:\.\d+)?(?:\.\d+)?)\s+(\S.{0,52})$", txt)
                if m_sec:
                    token_h = m_sec.group(1)
                    lvl = 1 if "章" in token_h else min(token_h.count(".") + 1, 4)
                    txt = m_sec.group(2).strip()

            if 1 <= lvl <= 4 and len(txt) <= 80:
                nd = make_raw_node(txt, lvl)
                while stack and stack[-1][0] >= lvl:
                    stack.pop()
                if not stack:
                    raw_roots.append(nd)
                else:
                    stack[-1][1]["nodes"].append(nd)
                stack.append((lvl, nd))
                continue

            if not stack:
                preamble_paras.append(txt)
                continue

            cur_nd = stack[-1][1]
            cur_nd["own_paras"].append(txt)
            for r in elem.findall(".//w:r", NS):
                hl = r.find("./w:rPr/w:highlight", NS)
                if hl is not None:
                    role = COLOR_ROLE.get(hl.attrib.get(f"{{{W}}}val", ""))
                    if role:
                        rc = len("".join(t.text or "" for t in r.findall(".//w:t", NS)))
                        cur_nd["own_roles"][role] = cur_nd["own_roles"].get(role, 0) + rc
            for sc in STD_RE.findall(txt):
                sc_clean = re.sub(r"\s+", " ", sc).replace("—", "-")
                if sc_clean not in cur_nd["own_stds"]:
                    cur_nd["own_stds"].append(sc_clean)

        elif tag == "tbl":
            rows = []
            for tr in elem.findall(".//w:tr", NS):
                row = [
                    " ".join(
                        "".join(t.text or "" for t in p.findall(".//w:t", NS)).strip()
                        for p in tc.findall("./w:p", NS)
                    ).strip()
                    for tc in tr.findall("./w:tc", NS)
                ]
                if any(row):
                    rows.append(row)
            if not rows:
                continue
            if stack:
                stack[-1][1]["own_tables"].append(rows)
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

    # 第二遍：可研定制版 PageIndex 自底向上剪枝收拢（保护 L1/L2，L2 以下 < min_sub_chars 自动合并并保留 key_items；纯附件空章收拢图名）
    def subtree_char_sum(nd: Dict[str, Any]) -> int:
        own_c = sum(len(p) for p in nd["own_paras"])
        return own_c + sum(subtree_char_sum(c) for c in nd["nodes"])

    def fold_subtree_into(target: Dict[str, Any], children: List[Dict[str, Any]]) -> None:
        for c in children:
            target["key_items"].append(c["title"])
            if c["own_paras"]:
                # 给首段冠以原三级/四级子标题锚点，既保持整节连贯又不丢结构边界
                first_p = c["own_paras"][0]
                if not first_p.startswith(f"【{c['title']}】"):
                    target["own_paras"].append(f"【{c['title']}】" + first_p)
                else:
                    target["own_paras"].append(first_p)
                target["own_paras"].extend(c["own_paras"][1:])
            target["own_tables"].extend(c["own_tables"])
            for s in c["own_stds"]:
                if s not in target["own_stds"]:
                    target["own_stds"].append(s)
            for rk, rv in c["own_roles"].items():
                target["own_roles"][rk] = target["own_roles"].get(rk, 0) + rv
            if c["key_items"]:
                for ki in c["key_items"]:
                    if ki not in target["key_items"]:
                        target["key_items"].append(ki)
            if c["nodes"]:
                fold_subtree_into(target, c["nodes"])

    def optimize_walk(nd: Dict[str, Any]) -> None:
        for c in list(nd["nodes"]):
            optimize_walk(c)
        if not nd["nodes"]:
            return
        sub_c = subtree_char_sum(nd)
        is_attachment_root = nd["level"] == 1 and any(k in nd["title"] for k in ("附表", "附图", "附件")) and sub_c < 300
        if (nd["level"] >= 2 and sub_c < min_sub_chars) or is_attachment_root:
            kids = list(nd["nodes"])
            nd["nodes"] = []
            fold_subtree_into(nd, kids)

    for r in raw_roots:
        optimize_walk(r)

    # 第三遍：分配语义层级 section_id（如 ch01 -> ch01.1 -> ch01.1.1 -> ch01.1.1.1）与官方兼容 node_id（0000..NNNN），并自底向上汇总
    flat_nodes: List[Dict[str, Any]] = []
    chunks: List[Dict[str, Any]] = []
    seq_counter = [0]
    total_doc_chars = max(sum(subtree_char_sum(r) for r in raw_roots), 1)

    def build_table_schemas(tbls: List[List[List[str]]]) -> List[Dict[str, Any]]:
        schemas = []
        for rows in tbls:
            hdr = list(dict.fromkeys(re.sub(r"\s+", "", c)[:18] for c in rows[0] if c))[:8]
            if hdr and len(schemas) < 8:
                schemas.append({"columns": hdr, "rows": len(rows)})
        return schemas

    def finalize_node(
        nd: Dict[str, Any],
        sec_id: str,
        parent_id: str,
        lineage_titles: List[str],
    ) -> Dict[str, Any]:
        nid = f"{seq_counter[0]:04d}"
        seq_counter[0] += 1
        lvl = nd["level"]
        title = nd["title"]
        parent_title = lineage_titles[-1] if lineage_titles else ""
        path_str = " / ".join(lineage_titles)

        # 先占位保证先序遍历顺序，再递归处理子节点做自底向上聚合
        record: Dict[str, Any] = {
            "node_id": nid,
            "section_id": sec_id,
            "parent_id": parent_id,
            "parent_title": parent_title,
            "path_titles": lineage_titles + [title],
            "title": title,
            "level": lvl,
            "has_children": bool(nd["nodes"]),
            "children_ids": [],
            "child_titles": [c["title"] for c in nd["nodes"]],
            "key_items": nd["key_items"],
        }
        flat_nodes.append(record)

        child_structs = []
        agg_paras: List[str] = list(nd["own_paras"])
        agg_tables: List[List[List[str]]] = list(nd["own_tables"])
        agg_stds: List[str] = list(nd["own_stds"])
        agg_roles: Dict[str, int] = dict(nd["own_roles"])

        for idx, c in enumerate(nd["nodes"], 1):
            c_sid = f"{sec_id}.{idx}"
            c_struct, c_agg = finalize_node(c, c_sid, sec_id, lineage_titles + [title])
            record["children_ids"].append(c_sid)
            child_structs.append(c_struct)
            # 父节点聚合子节代表段与统计，确保停在父节点阅读时也能看到全节脉络
            if c_agg["paras"]:
                lead_p = c_agg["paras"][0]
                prefix = "" if lead_p.startswith("【") else f"【{c['title']}】"
                agg_paras.append(prefix + lead_p)
                if len(c_agg["paras"]) > 1 and len(nd["nodes"]) <= 4:
                    agg_paras.append(c_agg["paras"][1])
            for s in c_agg["stds"]:
                if s not in agg_stds and len(agg_stds) < 14:
                    agg_stds.append(s)
            for rk, rv in c_agg["roles"].items():
                agg_roles[rk] = agg_roles.get(rk, 0) + rv

        own_chars = sum(len(p) for p in nd["own_paras"])
        sub_chars = own_chars + sum(cs["subtree_chars"] for cs in child_structs)
        own_tbl_cnt = len(nd["own_tables"])
        sub_tbl_cnt = own_tbl_cnt + sum(cs["subtree_tables_count"] for cs in child_structs)
        own_para_cnt = len(nd["own_paras"])
        sub_para_cnt = own_para_cnt + sum(cs["subtree_paras_count"] for cs in child_structs)

        display_tbls = nd["own_tables"] if nd["own_tables"] else []
        if not display_tbls and nd["nodes"]:
            # 父节点自身无直属表但子节点有表时，展示首张代表表作为结构示例
            for c in nd["nodes"]:
                if c["own_tables"]:
                    display_tbls = c["own_tables"][:1]
                    break

        tbl_schemas = build_table_schemas(nd["own_tables"])
        if not tbl_schemas and display_tbls:
            tbl_schemas = build_table_schemas(display_tbls)

        coverage_topics = _extract_key_content_points(
            agg_paras,
            tbl_schemas,
            proper_nouns,
            key_items=nd["key_items"],
            child_titles=record["child_titles"],
        )

        if agg_roles:
            wmode = max(agg_roles.items(), key=lambda x: x[1])[0]
        elif agg_stds and sub_tbl_cnt > 0:
            wmode = "标准+计算"
        elif agg_stds:
            wmode = "标准约束"
        else:
            wmode = "可复用"

        rec_low = max(80, int(round(sub_chars * 0.85, -1))) if sub_chars > 0 else 80
        rec_high = max(180, int(round(sub_chars * 1.15, -1))) if sub_chars > 0 else 200
        is_sparse = (lvl >= 2) and (sub_chars < SPARSE_CHAR_THRESHOLD)

        length_guide = {
            "actual_chars": sub_chars,
            "own_chars": own_chars,
            "recommended_char_range": [rec_low, rec_high],
            "paras_count": max(sub_para_cnt, len(agg_paras)),
            "avg_para_chars": round(sub_chars / max(sub_para_cnt, 1)) if sub_chars > 0 else 0,
            "tables_count": sub_tbl_cnt,
            "own_tables_count": own_tbl_cnt,
            "share_pct": round(sub_chars * 100.0 / total_doc_chars, 2),
            "is_sparse_fallback_needed": is_sparse,
        }

        style_diction = _extract_style_diction(title, path_str, agg_paras, proper_nouns)

        # Bottom-Up 导航摘要（供 Agent 浏览目录树时快速决策“整节读 / 继续下钻 / 回退”）
        if record["child_titles"]:
            c_preview = "、".join(record["child_titles"][:6]) + (
                f" 等{len(record['child_titles'])}个下级子节" if len(record["child_titles"]) > 6 else ""
            )
            summary = f"下辖子节：{c_preview}（合计 {sub_chars} 字，{sub_tbl_cnt} 张表）"
        elif nd["key_items"]:
            k_preview = "、".join(nd["key_items"][:7]) + (
                f" 等{len(nd['key_items'])}项" if len(nd["key_items"]) > 7 else ""
            )
            lead_s = re.split(r"[。；]", re.sub(r"^【[^】]+】", "", agg_paras[0] if agg_paras else ""))[0][:64]
            for pn in proper_nouns:
                lead_s = lead_s.replace(pn, "[项目/区域]")
            lead_s = CASE_NUM_RE.sub("[数值]", lead_s)
            summary = f"内聚子项：{k_preview}。" + (f"{lead_s}" if lead_s else f"共 {sub_chars} 字")
        else:
            lead_s = (agg_paras[0][:96] if agg_paras else "").strip()
            for pn in proper_nouns:
                lead_s = lead_s.replace(pn, "[项目/区域]")
            lead_s = CASE_NUM_RE.sub("[数值]", lead_s)
            summary = lead_s or f"共 {sub_chars} 字，{sub_tbl_cnt} 张表"

        chunk_id = f"chk_{sec_id.replace('.', '_')}"
        record.update({
            "summary": summary,
            "coverage_topics": coverage_topics,
            "cited_standards": agg_stds[:12],
            "table_schemas": tbl_schemas,
            "role_mix": agg_roles,
            "writing_mode": wmode,
            "chars": sub_chars,
            "own_chars": own_chars,
            "tables_count": sub_tbl_cnt,
            "own_tables_count": own_tbl_cnt,
            "paras_count": max(sub_para_cnt, len(agg_paras)),
            "is_sparse": is_sparse,
            "char_budget": {
                "chars": sub_chars,
                "share_pct": length_guide["share_pct"],
                "recommended_range": length_guide["recommended_char_range"],
                "paras_count": length_guide["paras_count"],
                "is_sparse": is_sparse,
            },
            "style_diction": style_diction,
            "chunk_id": chunk_id,
        })

        shown_paras = agg_paras[:30]
        raw_joined = "\n\n".join(shown_paras)
        p_html_list = []
        p_skel_list = []
        for p_txt in shown_paras:
            mh, sk = _mask_case_values(p_txt, proper_nouns)
            p_html_list.append(f"<p>{mh}</p>")
            p_skel_list.append(sk)
        tbl_raw_html, tbl_skel_html = _render_tables_pair(display_tbls, proper_nouns)
        masked_html = "".join(p_html_list) + tbl_raw_html
        skel_text = "\n\n".join(p_skel_list)
        if not masked_html:
            if nd["key_items"]:
                items_li = "".join(f"<li>{k}</li>" for k in nd["key_items"])
                masked_html = f"<p>（本节为目录清单节，内聚条目如下：）</p><ul>{items_li}</ul>"
            else:
                masked_html = "<p>（本节原文未展开具体段落，写作时将自动回退静态预置基准兜底）</p>"

        chunks.append({
            "chunk_id": chunk_id,
            "node_id": nid,
            "section_id": sec_id,
            "parent_id": parent_id,
            "parent_title": parent_title,
            "path_titles": record["path_titles"],
            "title": title,
            "level": lvl,
            "has_children": record["has_children"],
            "children_ids": record["children_ids"],
            "child_titles": record["child_titles"],
            "key_items": nd["key_items"],
            "writing_mode": wmode,
            "paras_count": record["paras_count"],
            "tables_count": sub_tbl_cnt,
            "own_tables_count": own_tbl_cnt,
            "chars": sub_chars,
            "own_chars": own_chars,
            "is_sparse": is_sparse,
            "share_pct": length_guide["share_pct"],
            "length_guide": length_guide,
            "coverage_topics": coverage_topics,
            "style_diction": style_diction,
            "cited_standards": record["cited_standards"],
            "table_schemas": tbl_schemas,
            "summary": summary,
            "raw_text": raw_joined,
            "masked_html": masked_html,
            "skeleton_text": skel_text,
            "skeleton_tables_html": tbl_skel_html,
        })

        nested_struct = {
            "node_id": nid,
            "section_id": sec_id,
            "title": title,
            "level": lvl,
            "summary": summary,
            "subtree_chars": sub_chars,
            "subtree_tables_count": sub_tbl_cnt,
            "subtree_paras_count": max(sub_para_cnt, len(agg_paras)),
            "is_sparse": is_sparse,
        }
        if nd["key_items"]:
            nested_struct["key_items"] = nd["key_items"]
        if child_structs:
            nested_struct["nodes"] = child_structs

        return nested_struct, {"paras": agg_paras, "stds": agg_stds, "roles": agg_roles}

    nested_structure = []
    for r_idx, r_node in enumerate(raw_roots, 1):
        ns, _ = finalize_node(r_node, f"ch{r_idx:02d}", "", [])
        nested_structure.append(ns)

    # 提取单篇判例头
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

    level_breakdown = {}
    for nd in flat_nodes:
        lv_k = f"L{nd['level']}"
        level_breakdown[lv_k] = level_breakdown.get(lv_k, 0) + 1
    unique_tables_total = sum(nd["own_tables_count"] for nd in flat_nodes)

    manifest = {
        "schema_version": "pageindex-case-manifest-v2",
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
            "tree_nodes": len(flat_nodes),
            "level_breakdown": level_breakdown,
            "tables_total": unique_tables_total,
            "chunks": len(chunks),
            "min_sub_chars_threshold": min_sub_chars,
            "index_elapsed_ms": round((time.perf_counter() - t0) * 1000, 1),
        },
    }

    case_tree = {
        "schema_version": "pageindex-single-case-tree-v2",
        "case_id": case_id,
        "title": manifest["title"],
        "report_date": report_date,
        "build_nature": build_nature,
        "level_breakdown": level_breakdown,
        "structure": nested_structure,
        "nodes": flat_nodes,
    }

    (out_dir / "case_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "case_tree.json").write_text(json.dumps(case_tree, ensure_ascii=False, indent=2), encoding="utf-8")
    with (out_dir / "case_chunks.jsonl").open("w", encoding="utf-8") as f:
        for chk in chunks:
            f.write(json.dumps(chk, ensure_ascii=False) + "\n")

    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="将单篇历史过会终稿编译为 PageIndex 多级目录树独立判例档案")
    ap.add_argument("--docx", required=True, help="历史过会终稿 .docx 路径")
    ap.add_argument("--out-dir", required=True, help="输出单篇判例目录（如 pageindex/cases/<case_id>）")
    ap.add_argument("--case-id", default=None)
    ap.add_argument("--title", default=None)
    ap.add_argument("--report-date", default=None, help="显式报告时间 YYYY-MM")
    ap.add_argument("--build-nature", default=None, help="新建 | 改扩建 | 装修改造 | 拆除重建")
    ap.add_argument("--min-sub-chars", type=int, default=2200, help="L2以下子树自动合并阈值（字数）")
    args = ap.parse_args()

    ov = {k: v for k, v in {
        "case_id": args.case_id, "title": args.title,
        "report_date": args.report_date, "build_nature": args.build_nature,
    }.items() if v}
    manifest = build_single_case(Path(args.docx), Path(args.out_dir), ov, min_sub_chars=args.min_sub_chars)
    st = manifest["stats"]
    print(
        f"CASE-INDEX-V2-OK case_id={manifest['case_id']} date={manifest['report_date']} "
        f"nature={manifest['build_nature']} nodes={st['tree_nodes']} levels={st['level_breakdown']} "
        f"tables={st['tables_total']} unit_cost={manifest['cost_benchmark'].get('eng_unit_cost_yuan_m2')} "
        f"elapsed_ms={st['index_elapsed_ms']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
