# -*- coding: utf-8 -*-
"""统一文末文献表的字体与字号，修复 PDF 导出时中文标题字形重叠。

用法:
    python fix_bib_fonts.py <docx> [--latin "Times New Roman"] [--eastasia 宋体] [--size 21] [--heading 参考文献]
"""
import argparse

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("--latin", default="Times New Roman")
    ap.add_argument("--eastasia", default="宋体")
    ap.add_argument("--size", default="21", help="半磅值：21=五号10.5pt，24=小四12pt")
    ap.add_argument("--heading", default="参考文献")
    args = ap.parse_args()

    doc = Document(args.docx)
    started = False
    count = 0
    for p in doc.paragraphs:
        if p.text.strip() == args.heading:
            started = True
            continue
        if not started:
            continue
        for r in p.runs:
            rpr = r._element.get_or_add_rPr()
            f = rpr.find(qn("w:rFonts"))
            if f is None:
                f = OxmlElement("w:rFonts")
                rpr.insert(0, f)
            f.set(qn("w:ascii"), args.latin)
            f.set(qn("w:hAnsi"), args.latin)
            f.set(qn("w:cs"), args.latin)
            f.set(qn("w:eastAsia"), args.eastasia)
            for tag in ("w:sz", "w:szCs"):
                el = rpr.find(qn(tag))
                if el is None:
                    el = OxmlElement(tag)
                    rpr.append(el)
                el.set(qn("w:val"), args.size)
            count += 1
    doc.save(args.docx)
    print("runs fixed:", count)


if __name__ == "__main__":
    main()
