# -*- coding: utf-8 -*-
"""把 content.json 渲染为符合中文课程报告排版习惯的 docx。

    python build_report.py --spec content.json --figs figs --out 报告.docx \
        [--template template.json]

排版参数优先级：--template 指定的 JSON > assets/template-default.json 默认模板。
template.json 可由 scripts/inspect_template.py 从用户上传的期刊/学校模板中读出。
正文里的 [@key] 按首次出现顺序编号为 [1][2]，文末自动生成 GB/T 7714-2015 顺序编码制条目。
"""
import argparse
import json
import os
import re

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

CITE = re.compile(r"\[@([^\]]+)\]")
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TEMPLATE = os.path.join(HERE, "..", "assets", "template-default.json")

FALLBACK = {
    "page": {"width_cm": 21.0, "height_cm": 29.7, "margin_cm": 2.5},
    "title": {"size": 18, "bold": True, "zh": "黑体", "en": "Times New Roman", "after": 12, "line": 1.4},
    "abstract": {"size": 10.5, "label": "摘要：", "line": 1.5, "indent_pt": 21},
    "keywords": {"size": 10.5, "label": "关键词：", "line": 1.5, "indent_pt": 21},
    "body": {"size": 12, "zh": "宋体", "en": "Times New Roman", "line": 1.5, "indent_chars": 2},
    "h1": {"size": 15, "zh": "黑体", "before": 14, "after": 8, "line": 1.4},
    "h2": {"size": 13, "zh": "黑体", "before": 8, "after": 4, "line": 1.4},
    "caption": {"size": 10.5, "zh": "宋体", "line": 1.2},
    "refs": {"title_size": 15, "size": 10.5, "line": 1.3, "hanging_pt": 21, "heading": "参考文献"},
    "table": {"size": 10.5, "header_bold": True, "top_bottom_pt": 1.5, "mid_pt": 0.75},
}


def load_template(path=None):
    T = json.loads(json.dumps(FALLBACK))
    src = path or DEFAULT_TEMPLATE
    if src and os.path.isfile(src):
        try:
            with open(src, encoding="utf-8") as f:
                user = json.load(f)
            for k, v in user.items():
                if k.startswith("_"):
                    continue
                if isinstance(v, dict):
                    T.setdefault(k, {}).update({kk: vv for kk, vv in v.items() if vv is not None})
                elif v is not None:
                    T[k] = v
        except Exception as e:
            print("!! 模板读取失败，使用默认模板:", e)
    return T


# ---------- 字体与段落 ----------
def set_run(run, size=12, bold=False, zh="宋体", en="Times New Roman"):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = en
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for k in ("ascii", "hAnsi", "cs"):
        rf.set(qn("w:" + k), en)
    rf.set(qn("w:eastAsia"), zh)


def para(doc, text="", size=12, bold=False, zh="宋体", en="Times New Roman",
         align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_chars=2, before=0, after=0,
         line=1.5, keep_with_next=False):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if indent_chars:
        pf.first_line_indent = Pt(size * indent_chars)
    if keep_with_next:
        pf.keep_with_next = True
    if text:
        set_run(p.add_run(text), size=size, bold=bold, zh=zh, en=en)
    return p


def add_page_number(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run._element.addnext(fld)


def _border(cell, edge, sz):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.append(borders)
    el = borders.find(qn("w:" + edge))
    if el is None:
        el = OxmlElement("w:" + edge)
        borders.append(el)
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), str(sz))
    el.set(qn("w:color"), "000000")


# ---------- 引用编号 ----------
class Citer:
    def __init__(self, refs):
        self.refs = refs
        self.order = []

    def sub(self, m):
        keys = [k.strip().lstrip("@") for k in m.group(1).split(",")]
        nums = []
        for k in keys:
            if k not in self.refs:
                raise KeyError("refs 中缺少 key: " + k)
            if k not in self.order:
                self.order.append(k)
            nums.append(self.order.index(k) + 1)
        return "[" + ",".join(str(n) for n in sorted(set(nums))) + "]"


def fmt_ref(entry):
    authors = entry.get("authors") or []
    lang = entry.get("lang", "zh")
    if authors:
        if len(authors) > 3:
            a = ", ".join(authors[:3]) + (", 等" if lang == "zh" else ", et al")
        else:
            a = ", ".join(authors)
        s = a + ". "
    else:
        s = ""
    s += entry.get("title", "").rstrip(".")
    s += "[%s]. " % entry.get("type", "J")
    if entry.get("container"):
        s += entry["container"]
    tail = []
    if entry.get("year"):
        tail.append(entry["year"])
    if entry.get("volume"):
        tail.append(entry["volume"] + ("(%s)" % entry["issue"] if entry.get("issue") else ""))
    if tail:
        s += ", " + ", ".join(tail)
    if entry.get("pages"):
        s += ": " + entry["pages"]
    return s + "."


# ---------- 主流程 ----------
def build(spec, figs_dir, out, T):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(T["page"]["width_cm"]), Cm(T["page"]["height_cm"])
    m = Cm(T["page"]["margin_cm"])
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = m
    add_page_number(sec)

    st = doc.styles["Normal"]
    st.font.name = T["body"]["en"]
    st.font.size = Pt(T["body"]["size"])
    st.element.rPr.rFonts.set(qn("w:eastAsia"), T["body"]["zh"])

    citer = Citer(spec.get("refs", {}))
    B, H1, H2, CAP, R, TB = T["body"], T["h1"], T["h2"], T["caption"], T["refs"], T["table"]

    tt = T["title"]
    para(doc, spec.get("title", ""), size=tt["size"], bold=tt.get("bold", True), zh=tt.get("zh", "黑体"),
         en=tt.get("en", "Times New Roman"), align=WD_ALIGN_PARAGRAPH.CENTER,
         indent_chars=0, after=tt.get("after", 12), line=tt.get("line", 1.4))

    if spec.get("abstract"):
        ab = T["abstract"]
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = ab.get("line", 1.5)
        p.paragraph_format.first_line_indent = Pt(ab.get("indent_pt", 21))
        set_run(p.add_run(ab.get("label", "摘要：")), size=ab["size"], bold=True, zh="黑体")
        set_run(p.add_run(CITE.sub(citer.sub, spec["abstract"])), size=ab["size"])
    if spec.get("keywords"):
        kw = T["keywords"]
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = kw.get("line", 1.5)
        p.paragraph_format.first_line_indent = Pt(kw.get("indent_pt", 21))
        set_run(p.add_run(kw.get("label", "关键词：")), size=kw["size"], bold=True, zh="黑体")
        set_run(p.add_run(spec["keywords"]), size=kw["size"])

    n_fig = n_tab = 0
    for b in spec.get("blocks", []):
        t = b.get("t")
        if t == "h1":
            para(doc, b["text"], size=H1["size"], bold=True, zh=H1.get("zh", "黑体"), indent_chars=0,
                 before=H1.get("before", 14), after=H1.get("after", 8),
                 line=H1.get("line", 1.4), keep_with_next=True)
        elif t == "h2":
            para(doc, b["text"], size=H2["size"], bold=True, zh=H2.get("zh", "黑体"), indent_chars=0,
                 before=H2.get("before", 8), after=H2.get("after", 4),
                 line=H2.get("line", 1.4), keep_with_next=True)
        elif t == "p":
            para(doc, CITE.sub(citer.sub, b["text"]), size=B["size"], zh=B["zh"], en=B["en"],
                 indent_chars=B.get("indent_chars", 2), line=B.get("line", 1.5))
        elif t == "quote":
            p = para(doc, CITE.sub(citer.sub, b["text"]), size=CAP["size"], indent_chars=2)
            p.paragraph_format.left_indent = Pt(CAP["size"] * 2)
            p.paragraph_format.right_indent = Pt(CAP["size"] * 2)
        elif t == "fig":
            n_fig += 1
            path = b["file"] if os.path.isabs(b["file"]) else os.path.join(figs_dir, b["file"])
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(path, width=Cm(b.get("width_cm", 14)))
            cap = "图%d　%s" % (n_fig, CITE.sub(citer.sub, b.get("caption", "")))
            para(doc, cap, size=CAP["size"], zh=CAP.get("zh", "宋体"), align=WD_ALIGN_PARAGRAPH.CENTER,
                 indent_chars=0, after=8, line=CAP.get("line", 1.2))
        elif t == "table":
            n_tab += 1
            cap = "表%d　%s" % (n_tab, CITE.sub(citer.sub, b.get("caption", "")))
            para(doc, cap, size=CAP["size"], align=WD_ALIGN_PARAGRAPH.CENTER, indent_chars=0,
                 before=6, after=2, line=CAP.get("line", 1.2), keep_with_next=True)
            header, rows = b["header"], b["rows"]
            tb = doc.add_table(rows=1 + len(rows), cols=len(header))
            tb.alignment = WD_TABLE_ALIGNMENT.CENTER
            tb.autofit = False
            widths = b.get("widths_cm") or [15.5 / len(header)] * len(header)
            for j, h in enumerate(header):
                cell = tb.rows[0].cells[j]
                cell.text = ""
                pp = cell.paragraphs[0]
                pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                set_run(pp.add_run(h), size=TB["size"], bold=TB.get("header_bold", True), zh="黑体")
            for i, row in enumerate(rows, start=1):
                for j, v in enumerate(row):
                    cell = tb.rows[i].cells[j]
                    cell.text = ""
                    pp = cell.paragraphs[0]
                    pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    set_run(pp.add_run(str(v)), size=TB["size"])
            for row in tb.rows:
                for j, cell in enumerate(row.cells):
                    cell.width = Cm(widths[j])
            # 行内不跨页 + 表头重复 + 整表尽量不拆页
            for idx, row in enumerate(tb.rows):
                trPr = row._tr.get_or_add_trPr()
                cant = OxmlElement("w:cantSplit")
                trPr.append(cant)
                if idx == 0:
                    th = OxmlElement("w:tblHeader")
                    trPr.append(th)
                if idx < len(tb.rows) - 1:
                    for cell in row.cells:
                        for pp in cell.paragraphs:
                            pp.paragraph_format.keep_with_next = True
            for j in range(len(header)):
                _border(tb.rows[0].cells[j], "top", int(TB.get("top_bottom_pt", 1.5) * 8))
                _border(tb.rows[0].cells[j], "bottom", int(TB.get("mid_pt", 0.75) * 8))
                _border(tb.rows[-1].cells[j], "bottom", int(TB.get("top_bottom_pt", 1.5) * 8))
            para(doc, "", size=6, indent_chars=0, after=4)
        else:
            raise ValueError("未知块类型: %r" % t)

    para(doc, R.get("heading", "参考文献"), size=R["title_size"], bold=True, zh="黑体", indent_chars=0,
         before=16, after=8, line=1.4, keep_with_next=True)
    for i, key in enumerate(citer.order, 1):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.line_spacing = R.get("line", 1.3)
        pf.left_indent = Pt(R.get("hanging_pt", 21))
        pf.first_line_indent = Pt(-R.get("hanging_pt", 21))
        pf.space_after = Pt(2)
        set_run(p.add_run("[%d] " % i), size=R["size"])
        set_run(p.add_run(fmt_ref(spec["refs"][key])), size=R["size"])

    doc.save(out)
    print("saved:", out)
    print("引用条目:", len(citer.order), "| 图:", n_fig, "| 表:", n_tab)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--figs", default="figs")
    ap.add_argument("--out", required=True)
    ap.add_argument("--template", default=None, help="template.json（inspect_template.py 产出）")
    args = ap.parse_args()
    T = load_template(args.template)
    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)
    build(spec, args.figs, args.out, T)


if __name__ == "__main__":
    main()
