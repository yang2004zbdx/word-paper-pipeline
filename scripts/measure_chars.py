# -*- coding: utf-8 -*-
"""按 Word「字符数(不计空格)」口径统计 docx，并给出分节明细。

    python measure_chars.py 报告.docx [--min 6000] [--strict]

输出：总字符数、总字数（含空格）、按一级标题分节的字符数、距下限差多少。
"""
import argparse
import re
import sys

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph


def iter_blocks(doc):
    body = doc.element.body
    for child in body.iterchildren():
        if child.tag.endswith("}p"):
            yield Paragraph(child, doc)
        elif child.tag.endswith("}tbl"):
            yield Table(child, doc)


def count(s):
    return len(re.sub(r"\s", "", s or ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("--min", type=int, default=0)
    ap.add_argument("--strict", action="store_true", help="低于下限时以退出码 1 结束")
    args = ap.parse_args()

    doc = Document(args.docx)
    total = 0
    with_space = 0
    cur = "（题名/摘要）"
    sections = {}
    order = []

    for blk in iter_blocks(doc):
        if isinstance(blk, Paragraph):
            text = blk.text
            style = (blk.style.name or "") if blk.style is not None else ""
            head = text.strip()
            if head == "参考文献":
                cur = "参考文献"
            elif style.lower().startswith("heading 1") or (re.match(r"^\d+\s+\S", head) and len(head) < 30):
                cur = head or cur
            if cur not in sections:
                sections[cur] = 0
                order.append(cur)
        else:
            text = "".join(c.text for row in blk.rows for c in row.cells)
        n = count(text)
        total += n
        with_space += len(text or "")
        sections[cur] = sections.get(cur, 0) + n
        if cur not in order:
            order.append(cur)

    print("文件:", args.docx)
    print("字符数(不计空格):", total)
    print("字符数(计空格):", with_space)
    print("-" * 46)
    for k in order:
        print("%7d  %s" % (sections[k], k))
    print("-" * 46)

    if args.min:
        diff = args.min - total
        if diff > 0:
            print("距下限 %d 还差 %d 字（约 %.0f%%）" % (args.min, diff, total * 100.0 / args.min))
            if args.strict:
                sys.exit(1)
        else:
            print("已达下限 %d，余量 %d 字" % (args.min, -diff))


if __name__ == "__main__":
    main()
