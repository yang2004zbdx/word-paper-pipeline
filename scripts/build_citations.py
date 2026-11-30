# -*- coding: utf-8 -*-
"""把正文上标文本替换为 ZOTERO_ITEM CSL_CITATION 域，把文末条目替换为 ZOTERO_BIBL 域。

用法:
    python build_citations.py <docx> --anchors work/anchors.json --map work/num2key.json \
        --items work/csl_items.json --ids work/item_ids.json --out work/draft.docx [--user-id 14657492]

num2key.json: {"1": "KEY1", "2": "KEY2", ...}
"""
import argparse
import copy
import json
import re

from docx import Document
from docx.oxml.ns import qn

SCHEMA = ("https://raw.githubusercontent.com/citation-style-language/schema/"
          "raw/master/csl-citation.json")
CIT = re.compile(r"^\[\d+(?:[,\-–]\d+)*\]$")


def make_run(doc, text=None, instr=None, fld=None, rpr=None):
    r = doc.element.makeelement(qn("w:r"), {})
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    if fld:
        fc = r.makeelement(qn("w:fldChar"), {qn("w:fldCharType"): fld})
        r.append(fc)
    if instr is not None:
        it = r.makeelement(qn("w:instrText"), {})
        it.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        it.text = instr
        r.append(it)
    if text is not None:
        t = r.makeelement(qn("w:t"), {})
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        t.text = text
        r.append(t)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("--anchors", required=True)
    ap.add_argument("--map", required=True)
    ap.add_argument("--items", required=True)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--user-id", default=None, help="Zotero 用户 ID；缺省从 csl id 的 URI 推断")
    ap.add_argument("--ref-heading", default="参考文献")
    args = ap.parse_args()

    anchors = json.load(open(args.anchors, encoding="utf-8"))
    num2key = {int(k): v for k, v in json.load(open(args.map, encoding="utf-8")).items()}
    items = json.load(open(args.items, encoding="utf-8"))
    ids = json.load(open(args.ids, encoding="utf-8"))

    user_id = args.user_id
    if not user_id:
        m = re.search(r"/users/(\d+)/", next(iter(items.values())).get("id", ""))
        user_id = m.group(1) if m else None

    doc = Document(args.docx)
    paras = doc.paragraphs

    # 按文档顺序收集所有上标引用 run
    cands = []
    for pi, p in enumerate(paras):
        for ri, r in enumerate(p.runs):
            if r.font.superscript and CIT.match(r.text.strip()):
                cands.append((pi, r))

    print("上标引用候选:", len(cands), "| anchors:", len(anchors))
    if len(cands) != len(anchors):
        print("!! 数量不一致，按顺序尽力对齐，请人工核对")

    n_ok = 0
    for k in range(min(len(cands), len(anchors))):
        pi, target = cands[k]
        want = anchors[k]["nums"]
        if [int(x) for x in re.findall(r"\d+", target.text)] != want:
            print("跳过（编号不匹配）", k, target.text, want)
            continue
        cit = []
        for n in want:
            key = num2key[n]
            cit.append({"id": ids.get(key, 0),
                        "uris": ["http://zotero.org/users/%s/items/%s" % (user_id, key)],
                        "itemData": items[key]})
        label = "[" + ",".join(str(x) for x in want) + "]"
        payload = {"citationID": "cit%d" % (n_ok + 1),
                   "properties": {"formattedCitation": label, "plainCitation": label, "noteIndex": 0},
                   "citationItems": cit, "schema": SCHEMA}
        instr = " ADDIN ZOTERO_ITEM CSL_CITATION " + json.dumps(payload, ensure_ascii=False) + " "
        rpr = target._element.find(qn("w:rPr"))
        parent, el = target._element.getparent(), target._element
        idx = list(parent).index(el)
        for j, nr in enumerate([make_run(doc, fld="begin", rpr=rpr),
                                make_run(doc, instr=instr, rpr=rpr),
                                make_run(doc, fld="separate", rpr=rpr),
                                make_run(doc, text=target.text, rpr=rpr),
                                make_run(doc, fld="end", rpr=rpr)]):
            parent.insert(idx + j, nr)
        parent.remove(el)
        n_ok += 1

    print("已插入引用域:", n_ok)

    # 文末文献表
    paras2 = doc.paragraphs
    title_idx = next((i for i, p in enumerate(paras2) if p.text.strip() == args.ref_heading), None)
    if title_idx is None:
        raise SystemExit("未找到参考文献标题")
    to_remove = []
    i = title_idx + 1
    while i < len(paras2):
        t = paras2[i].text.strip()
        if t == "":
            i += 1
            continue
        if re.match(r"^\[\d+\]", t):
            to_remove.append(paras2[i])
            i += 1
        else:
            break
    print("将移除的手写条目:", len(to_remove))
    if not to_remove:
        raise SystemExit("未找到以 [n] 开头的手写条目")

    bib = ' ADDIN ZOTERO_BIBL {"uncited":[],"omitted":[],"custom":[]} CSL_BIBLIOGRAPHY '
    new_p = copy.deepcopy(to_remove[0]._element)
    for child in list(new_p):
        if child.tag != qn("w:pPr"):
            new_p.remove(child)
    new_p.append(make_run(doc, fld="begin"))
    new_p.append(make_run(doc, instr=bib))
    new_p.append(make_run(doc, fld="separate"))
    new_p.append(make_run(doc, text="（参考文献将在此生成）"))
    new_p.append(make_run(doc, fld="end"))
    paras2[title_idx]._element.addnext(new_p)
    for p in to_remove:
        p._element.getparent().remove(p._element)

    doc.save(args.out)
    print("saved", args.out)


if __name__ == "__main__":
    main()
