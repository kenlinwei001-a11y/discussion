#!/usr/bin/env python3
"""Real-extraction smoke builder: delegates to docx_role_miner.mine_docx_logic (Agent Shape Pack v3).
Usage: build_smoke.py <docx> <comments.json> <out.json>"""
import json
import pathlib
import sys

# Load docx_role_miner from sibling expert archive or scratch build
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, "/Users/apple/.gemini/antigravity/brain/3d33691d-d600-4876-bb20-d96c53f06e4c/scratch/kp_v29/knowledge-processing-expert/core/scripts")
import docx_role_miner as drm  # noqa: E402


def main() -> int:
    docx_p, comments_p, out_p = sys.argv[1:4]
    res = drm.mine_docx_logic(docx_p, comments_p)
    res["source"] = "朝阳区将台乡1016-031地块完全中学建设项目可行性研究报告（会上标注版·无图版）"
    pathlib.Path(out_p).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("SMOKE-V3-OK", json.dumps(res["logic_families_summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
