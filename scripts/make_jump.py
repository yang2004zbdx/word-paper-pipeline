# -*- coding: utf-8 -*-
"""生成“可跳转阅读版”：文末条目加书签 ref_n，正文引用域结果包 superlink 指回书签。

Zotero 域本身点击不跳转；此脚本产出的是只读副本，Word 里再 Refresh 会冲掉超链接。

用法:
    python make_jump.py <docx> --out <new.docx> [--heading 参考文献]
"""
import argparse
import copy
import re

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def add_bookmarks(doc, heading):
    started = False
    bid = 9000
    n = 0
    for p in doc.paragraphs:
        if p.text.strip() == heading:
            started = True
            continue
        if not started:
            continue
        m = re.match(r"^\[(\d+)\]", p.text.strip())
        if not m:
            continue
        num = m.group(1)
        bid += 1
        bs = OxmlElement("w:bookmarkStart")
        bs.set(qn("w:id"), str(bid))
        bs.set(qn("w:name"), "ref_%s" % num)
        be = OxmlElement("w:bookmarkEnd")
        be.set(qn("w:id"), str(bid))
        body = p._element
        body.insert(0 if body.find(qn("w:pPr")) is None else 1, bs)
        body.append(be)
        n += 1
    return n


def wrap_results(doc):
    body = doc.element.body
    nl = list(body.iter())
    n_cit = 0
    i = 0
    while i < len(nl):
        el = nl[i]
        if el.tag == W + "fldChar" and el.get(W + "fldCharType") == "begin":
            # 找 instrText
            instr = ""
            j = i + 1
            while j < len(nl):
                if nl[j].tag == W + "instrText":
                    instr += nl[j].text or ""
                if nl[j].tag == W + "fldChar" and nl[j].get(W + "fldCharType") == "separate":
                    break
                j += 1
            if "CSL_CITATION" not in instr:
                i += 1
                continue
            # 收集 separate 与 end 之间的 run
            start = j + 1
            k = start
            while k < len(nl) and not (nl[k].tag == W + "fldChar" and nl[k].get(W + "fldCharType") == "end"):
                k += 1
            runs = [x for x in nl[start:k] if x.tag == W + "r"]
            text = "".join((t.text or "") for r in runs for t in r.iter(W + "t"))
            m = re.search(r"\d+", text)
            if not m or not runs:
                i = k + 1
                continue
            num = m.group(0)
            parent = runs[0].getparent()
            idx = list(parent).index(runs[0])
            parent.remove(runs[0])
            hl = OxmlElement("w:hyperlink")
            hl.set(qn("w:anchor"), "ref_%s" % num)
            hl.set(qn("w:history"), "1")
            hl.append(runs[0])
            parent.insert(idx, hl)
            prev = hl
            for r in runs[1:]:
                rp = r.getparent()
                rp.remove(r)
                prev.append(r)
                prev = r
            # 去掉蓝色下划线
            for r in runs:
                rpr = r.find(qn("w:rPr"))
                if rpr is None:
                    rpr = OxmlElement("w:rPr")
                    r.insert(0, rpr)
                for tag, val in (("w:color", "000000"), ("w:u", "none")):
                    e = rpr.find(qn(tag))
                    if e is None:
                        e = OxmlElement(tag)
                        rpr.append(e)
                    e.set(qn("w:val"), val)
            n_cit += 1
            i = k + 1
            continue
        i += 1
    return n_cit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("--out", required=True)
    ap.add_argument("--heading", default="参考文献")
    args = ap.parse_args()

    doc = Document(args.docx)
    nb = add_bookmarks(doc, args.heading)
    nc = wrap_results(doc)
    doc.save(args.out)
    print("bookmarks:", nb, "| hyperlinks:", nc, "->", args.out)


if __name__ == "__main__":
    main()
