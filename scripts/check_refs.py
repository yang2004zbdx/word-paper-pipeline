# -*- coding: utf-8 -*-
"""交付前自检：域数量、结果区、上标、文档首选项、PDF 链接数。

用法:
    python check_refs.py <docx> [--pdf x.pdf] [--expect 42]
"""
import argparse
import re
import sys
import zipfile

from docx import Document
from docx.oxml.ns import qn

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def fields(doc):
    out = []
    body = list(doc.element.body.iter())
    for i, el in enumerate(body):
        if el.tag == W + "fldChar" and el.get(W + "fldCharType") == "begin":
            instr = ""
            j = i + 1
            while j < len(body) and body[j].tag != W + "fldChar":
                if body[j].tag == W + "instrText":
                    instr += body[j].text or ""
                j += 1
            out.append(instr)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("--pdf")
    ap.add_argument("--expect", type=int, default=0)
    args = ap.parse_args()

    doc = Document(args.docx)
    flds = fields(doc)
    cits = [f for f in flds if "CSL_CITATION" in f]
    bibs = [f for f in flds if "CSL_BIBLIOGRAPHY" in f]
    print("CSL_CITATION:", len(cits), "| CSL_BIBLIOGRAPHY:", len(bibs))

    ok = True
    if args.expect and len(cits) != args.expect:
        print("!! 引用域数量与预期不符", file=sys.stderr)
        ok = False
    if len(bibs) != 1:
        print("!! 文献表域应恰好 1 个", file=sys.stderr)
        ok = False

    # 结果区是否还是占位文字
    placeholder = [p.text[:40] for p in doc.paragraphs if "（参考文献将在此生成）" in p.text]
    if placeholder:
        print("!! 文献表仍是占位文字，说明未曾成功刷新", file=sys.stderr)
        ok = False

    # 文档首选项
    z = zipfile.ZipFile(args.docx)
    prefs = ""
    if "docProps/custom.xml" in z.namelist():
        import html
        s = html.unescape(z.read("docProps/custom.xml").decode("utf-8"))
        prefs = s
    m = re.search(r'name="ZOTERO_PREF_(\d+)"', prefs)
    if not m:
        print("!! 缺少 ZOTERO_PREF_* 文档偏好，刷新会弹对话框", file=sys.stderr)
        ok = False
    else:
        print("ZOTERO_PREF 分块:", len(re.findall(r'name="ZOTERO_PREF_\d+"', prefs)))

    # 文献条目数
    started = False
    n_ref = 0
    for p in doc.paragraphs:
        if p.text.strip() == "参考文献":
            started = True
            continue
        if started and re.match(r"^\[\d+\]", p.text.strip()):
            n_ref += 1
    print("文献条目:", n_ref)
    if n_ref == 0:
        print("!! 文献表为空", file=sys.stderr)
        ok = False

    if args.pdf:
        try:
            from pypdf import PdfReader
            r = PdfReader(args.pdf)
            na = sum(len(pg.get("/Annots") or []) for pg in r.pages)
            print("PDF 页数:", len(r.pages), "| 内部链接:", na)
            if na < len(cits):
                print("!! 链接数少于引用数（阅读版未生成？）", file=sys.stderr)
        except ImportError:
            print("(未安装 pypdf，跳过 PDF 检查)")

    print("RESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
