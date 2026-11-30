# -*- coding: utf-8 -*-
"""扫描 docx：定位正文上标引用与文末文献条目，产出 anchors.json / refs.json。

用法:
    python prepare_docx.py <docx> --out work [--ref-heading 参考文献]

anchors.json: [{"para": <段落序号,base1>, "nums":[1,2], "text":"[1,2]", "before":"...", "after":"..."}]
refs.json   : {"1": "熊璐, 冷搏, ...", ...}
"""
import argparse
import json
import os
import re
import sys

from docx import Document

CIT = re.compile(r"^\[\d+(?:[,\-–]\d+)*\]$")


def parse_nums(s):
    return [int(x) for x in re.findall(r"\d+", s)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("--out", default="work")
    ap.add_argument("--ref-heading", default="参考文献")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    doc = Document(args.docx)
    paras = doc.paragraphs

    anchors, refs = [], {}
    ref_start = None
    for i, p in enumerate(paras):
        if p.text.strip() == args.ref_heading:
            ref_start = i
            break

    for i, p in enumerate(paras):
        if ref_start is not None and i >= ref_start:
            break
        for r in p.runs:
            t = r.text.strip()
            if r.font.superscript and CIT.match(t):
                anchors.append({
                    "para": i + 1,
                    "nums": parse_nums(t),
                    "text": t,
                    "before": p.text[:30],
                    "after": "",
                })

    if ref_start is not None:
        for p in paras[ref_start + 1:]:
            t = p.text.strip()
            m = re.match(r"^\[(\d+)\]\s*(.+)$", t)
            if m:
                refs[m.group(1)] = m.group(2)

    with open(os.path.join(args.out, "anchors.json"), "w", encoding="utf-8") as f:
        json.dump(anchors, f, ensure_ascii=False, indent=1)
    with open(os.path.join(args.out, "refs.json"), "w", encoding="utf-8") as f:
        json.dump(refs, f, ensure_ascii=False, indent=1)

    print("paragraphs:", len(paras))
    print("citation anchors:", len(anchors))
    print("reference entries:", len(refs))
    if ref_start is None:
        print("!! 未找到参考文献标题，refs 为空", file=sys.stderr)
    if anchors:
        print("前 3 处:", [(a["para"], a["text"]) for a in anchors[:3]])


if __name__ == "__main__":
    main()
