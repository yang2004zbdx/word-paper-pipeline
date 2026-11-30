# -*- coding: utf-8 -*-
"""读取一份 docx 模板（期刊/学校/课程要求），导出可直接喂给 build_report.py 的排版参数 JSON。

    python inspect_template.py 模板.docx --out template.json
    python inspect_template.py --show template.json

输出项：页面尺寸与页边距、Normal 正文字体字号行距缩进、Heading 1/2、图表注、表格字号。
读不准的项会保留 null，由 build_report.py 落回默认值。
"""
import argparse
import json
import sys

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt


def _rfonts(style):
    rpr = style.element.find(qn("w:rPr"))
    if rpr is None:
        return {}
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        return {}
    out = {}
    for k in ("ascii", "hAnsi", "eastAsia"):
        v = rf.get(qn("w:" + k))
        if v:
            out[k] = v
    return out


def probe(path):
    doc = Document(path)
    sec = doc.sections[0]
    t = {"page": {
        "width_cm": round(sec.page_width.cm, 2),
        "height_cm": round(sec.page_height.cm, 2),
        "margin_cm": round(sec.left_margin.cm, 2),
    }}

    def style_info(name):
        try:
            st = doc.styles[name]
        except KeyError:
            return None
        info = {}
        if st.font.size:
            info["size"] = round(st.font.size.pt, 1)
        info["bold"] = bool(st.font.bold)
        rf = _rfonts(st)
        info["zh"] = rf.get("eastAsia")
        info["en"] = rf.get("ascii")
        pf = st.paragraph_format
        if pf.line_spacing:
            info["line"] = round(pf.line_spacing, 2) if isinstance(pf.line_spacing, float) else None
        if pf.first_line_indent:
            info["indent_pt"] = round(pf.first_line_indent.pt, 1)
        return {k: v for k, v in info.items() if v is not None}

    normal = style_info("Normal")
    if normal:
        t["body"] = {
            "size": normal.get("size", 12),
            "zh": normal.get("zh") or "宋体",
            "en": normal.get("en") or "Times New Roman",
            "line": normal.get("line") or 1.5,
        }
        if normal.get("indent_pt"):
            t["body"]["indent_chars"] = round(normal["indent_pt"] / normal.get("size", 12), 1)

    h1 = style_info("Heading 1")
    if h1:
        t["h1"] = {"size": h1.get("size", 15), "zh": h1.get("zh") or "黑体"}
    h2 = style_info("Heading 2")
    if h2:
        t["h2"] = {"size": h2.get("size", 13), "zh": h2.get("zh") or "黑体"}
    title = style_info("Title")
    if title:
        t["title"] = {"size": title.get("size", 18), "zh": title.get("zh") or "黑体"}

    # 正文中实际使用最多的字号，作为兜底
    from collections import Counter
    cnt = Counter()
    for p in doc.paragraphs[:200]:
        for r in p.runs:
            if r.font.size and len(r.text.strip()) > 5:
                cnt[r.font.size.pt] += 1
    if cnt:
        t["_observed_body_size"] = cnt.most_common(3)

    t["_source"] = path
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docx", nargs="?")
    ap.add_argument("--out", default="template.json")
    ap.add_argument("--show", help="直接打印已有 template.json")
    args = ap.parse_args()

    if args.show:
        print(open(args.show, encoding="utf-8").read())
        return
    if not args.docx:
        sys.exit("需要模板 docx 路径，或 --show template.json")

    t = probe(args.docx)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(t, f, ensure_ascii=False, indent=2)
    print(json.dumps(t, ensure_ascii=False, indent=2))
    print("\n注意：_observed_body_size 仅供人工核对，不影响渲染；读不准的项用默认值。")


if __name__ == "__main__":
    main()
