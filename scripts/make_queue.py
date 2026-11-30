#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把用户给的文献目录编译成可执行的下载队列 download_queue.csv。

支持四种输入：
  --from-text refs.txt     一行一条（复制来的题录、聊天里给的清单）
  --from-csv  refs.csv     表头自动识别 title/doi/year/authors
  --from-bib  refs.bib     Zotero/知网导出的 BibTeX
  --from-ris  refs.ris     Web of Science / 知网 RIS

输出列（也是断点续传的唯一事实来源）：
  id, title, authors, year, doi, url, bucket, status, pages, file, note

用法：
  python make_queue.py --from-text 文献目录.txt --buckets "01_综述,02_方法,03_应用" \
      --out 00_题录与获取状态/download_queue.csv --preview-md 00_题录与获取状态/队列预览.md
"""
import argparse
import csv
import re
import sys
import unicodedata
from pathlib import Path

DOI_RE = re.compile(r"10\.\d{4,9}/[-._;()/:<>A-Za-z0-9]+")
YEAR_RE = re.compile(r"(?<!\d)(19|20)\d{2}(?!\d)")
CJK_RE = re.compile(r"[\u4e00-\u9fa5]")

FIELDS = ["id", "title", "authors", "year", "doi", "url", "bucket",
          "status", "pages", "file", "note"]

HEADER_ALIAS = {
    "title": ["title", "题名", "标题", "篇名", "题目", "article title", "文献题名"],
    "authors": ["author", "authors", "作者", "第一作者", "creator"],
    "year": ["year", "年份", "年", "出版年", "date", "publication year"],
    "doi": ["doi", "digital object identifier"],
    "url": ["url", "链接", "link", "网址"],
    "source": ["source", "journal", "期刊", "来源", "刊名", "publication"],
}


def norm(s: str) -> str:
    return unicodedata.normalize("NFKC", (s or "")).strip()


def clean_doi(s: str) -> str:
    s = s.strip().rstrip(".,;)]}").strip()
    s = re.sub(r"^https?://(dx\.)?doi\.org/", "", s, flags=re.I)
    s = re.sub(r"^doi:\s*", "", s, flags=re.I)
    return s


NUM_PREFIX = re.compile(r"^\s*[\[\(（]?\d{1,3}[\]\)）\.、,]\s*")
DOC_TYPE = re.compile(r"\[(?:J|M|D|C|N|R|S|P|A|G|Z|EB/OL|J/OL|C/OL)\]", re.I)
# 期刊/卷期页的典型形态，用来在自由文本里排除"不是标题"的片段
JOURNALISH = re.compile(r"\d+\s*[\(（]\d+[\)）]|:\s*\d+\s*[\-–—]\s*\d+|^\d{4}\s*[,，]|(学报|杂志|期刊|出版社|大学)\s*$")
NAMEISH = re.compile(r"^[A-Z][a-zA-Z\-\.]+(\s+[A-Z][a-zA-Z\-\.]+){0,3}(\s*(,|;|and)\s*[A-Z][a-zA-Z\-\.]+(\s+[A-Z][a-zA-Z\-\.]+){0,3})*$")


def _gb_style(body: str):
    """GB/T 7714 风格：作者. 标题[J]. 期刊, 年, 卷(期): 页."""
    m = DOC_TYPE.search(body)
    if not m:
        return None
    left = body[: m.start()].strip(" .。")
    chunks = [c.strip(" .。") for c in re.split(r"[.。]", left) if c.strip(" .。")]
    if not chunks:
        return None
    title = chunks[-1]                     # 标题紧贴 [J] 之前
    authors = "; ".join(chunks[:-1])
    return title, authors


def guess_line(line: str):
    """从一行自由文本里猜出 标题/作者/年份/DOI。"""
    line = NUM_PREFIX.sub("", norm(line))
    doi = ""
    m = DOI_RE.search(line)
    if m:
        doi = clean_doi(m.group(0))
    year = ""
    ym = YEAR_RE.search(DOI_RE.sub(" ", line))
    if ym:
        year = ym.group(0)

    body = DOI_RE.sub(" ", line)
    body = body.replace("doi:", " ").replace("DOI:", " ")
    body = YEAR_RE.sub(" ", body)
    body = re.sub(r"\s+", " ", body).strip()

    gb = _gb_style(body)
    if gb:
        return gb[0], gb[1], year, doi

    chunks = [c.strip(" ,，、·—-") for c in re.split(r"[.;；。]", body)]
    chunks = [c for c in chunks if len(c) >= 4 and not re.fullmatch(r"[\W\d]+", c)]

    cjk_chunks = [c for c in chunks if len(CJK_RE.findall(c)) >= 4]
    if cjk_chunks:
        # 中文非标准格式：优先"像标题"的，排除期刊卷期片段，取最长
        pool = [c for c in cjk_chunks if not JOURNALISH.search(c)] or cjk_chunks
        title = max(pool, key=lambda c: len(CJK_RE.findall(c)))
        idx = chunks.index(title)
        authors = "; ".join(c for c in chunks[:idx] if len(c) <= 30) if idx > 0 else ""
        return title, authors, year, doi

    # 英文：标题在前，作者在后
    title, authors = body, ""
    for i, c in enumerate(chunks):
        if len(re.findall(r"[A-Za-z]{3,}", c)) >= 3 and not JOURNALISH.search(c):
            title = c
            nxt = chunks[i + 1] if i + 1 < len(chunks) else ""
            if NAMEISH.match(nxt.strip()):
                authors = nxt.strip()
            break
    return title, authors, year, doi


def parse_text(path: Path):
    items = []
    for raw in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        # 纯序号行跳过
        if re.fullmatch(r"[\d\.、\)\s]+", line):
            continue
        title, authors, year, doi = guess_line(line)
        if title:
            items.append(dict(title=title, authors=authors, year=year, doi=doi, url=""))
    return items


def _map_header(headers):
    m = {}
    low = [norm(h).lower() for h in headers]
    for key, alts in HEADER_ALIAS.items():
        for i, h in enumerate(low):
            if any(a.lower() == h or a.lower() in h for a in alts):
                m[key] = i
                break
    return m


def parse_csv(path: Path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    sample = text.splitlines()[:1]
    try:
        dialect = csv.Sniffer().sniff(text[:2048], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.reader(text.splitlines(), dialect))
    if not rows:
        return []
    head = rows[0]
    m = _map_header(head)
    if "title" not in m:
        # 没有表头：当成自由文本
        return [dict(zip(("title", "authors", "year", "doi"),
                         guess_line(" ".join(r)))) for r in rows if r]
    out = []
    for r in rows[1:]:
        def g(k):
            i = m.get(k)
            return norm(r[i]) if i is not None and i < len(r) else ""
        out.append(dict(title=g("title"), authors=g("authors"), year=g("year"),
                        doi=clean_doi(g("doi")) if g("doi") else "",
                        url=g("url")))
    return [x for x in out if x["title"]]


def parse_bib(path: Path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    out = []
    for block in re.findall(r"@\w+\s*\{[^@]*", text):
        def f(name):
            mm = re.search(rf"{name}\s*=\s*[{{\"](.+?)[}}\"]\s*,?\s*\n", block, re.S | re.I)
            return norm(mm.group(1).replace("{", "").replace("}", "")) if mm else ""
        title = f("title")
        if not title:
            continue
        out.append(dict(title=title, authors=f("author"), year=f("year"),
                        doi=clean_doi(f("doi")), url=f("url")))
    return out


def parse_ris(path: Path):
    out, cur = [], {}
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = line.rstrip("\n")
        m = re.match(r"^([A-Z][A-Z0-9])\s{1,2}-\s?(.*)$", line)
        if not m:
            continue
        tag, val = m.group(1), norm(m.group(2))
        if tag == "TY":
            cur = {"authors": []}
        elif tag == "TI" or tag == "T1":
            cur["title"] = val
        elif tag in ("AU", "A1"):
            cur["authors"].append(val)
        elif tag in ("PY", "Y1"):
            cur.setdefault("year", val[:4])
        elif tag == "DO":
            cur["doi"] = clean_doi(val)
        elif tag == "UR":
            cur["url"] = val
        elif tag == "ER":
            if cur.get("title"):
                out.append(dict(title=cur["title"], authors="; ".join(cur.get("authors", [])),
                                year=cur.get("year", ""), doi=cur.get("doi", ""),
                                url=cur.get("url", "")))
            cur = {}
    return out


def dedupe(items):
    seen, out = set(), []
    for it in items:
        k = clean_doi(it.get("doi", "")).lower() or re.sub(r"\W+", "", it["title"].lower())
        if k in seen:
            continue
        seen.add(k)
        out.append(it)
    return out


def main():
    ap = argparse.ArgumentParser(description="文献目录 -> 下载队列 CSV")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--from-text")
    g.add_argument("--from-csv")
    g.add_argument("--from-bib")
    g.add_argument("--from-ris")
    ap.add_argument("--buckets", default="", help="逗号分隔的主题桶，按顺序轮询分配；留空则待人工分桶")
    ap.add_argument("--out", default="download_queue.csv")
    ap.add_argument("--preview-md", default="")
    ap.add_argument("--append", action="store_true", help="追加到已有队列（按 doi/标题去重）")
    args = ap.parse_args()

    if args.from_text:
        items = parse_text(Path(args.from_text))
    elif args.from_csv:
        items = parse_csv(Path(args.from_csv))
    elif args.from_bib:
        items = parse_bib(Path(args.from_bib))
    else:
        items = parse_ris(Path(args.from_ris))

    items = dedupe(items)
    buckets = [b.strip() for b in args.buckets.split(",") if b.strip()]

    existing, start = [], 1
    op = Path(args.out)
    if args.append and op.exists():
        with op.open(encoding="utf-8-sig") as f:
            existing = list(csv.DictReader(f))
        start = len(existing) + 1
        known = {clean_doi(r.get("doi", "")).lower() or re.sub(r"\W+", "", r.get("title", "").lower())
                 for r in existing}
        items = [i for i in items
                 if (clean_doi(i.get("doi", "")).lower()
                     or re.sub(r"\W+", "", i["title"].lower())) not in known]

    rows = existing[:]
    for n, it in enumerate(items):
        rows.append({
            "id": f"{start + n:02d}",
            "title": it["title"],
            "authors": it.get("authors", ""),
            "year": it.get("year", ""),
            "doi": it.get("doi", ""),
            "url": it.get("url", ""),
            "bucket": buckets[n % len(buckets)] if buckets else "",
            "status": "待下载",
            "pages": "",
            "file": "",
            "note": "",
        })

    op.parent.mkdir(parents=True, exist_ok=True)
    with op.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    print(f"[ok] {len(rows)} 条 -> {op}  (新增 {len(rows) - len(existing)})")
    miss = [r for r in rows if not r["doi"]]
    if miss:
        print(f"[warn] {len(miss)} 条没有 DOI，下载时只能按标题检索：")
        for r in miss[:5]:
            print("   ", r["id"], r["title"][:48])

    if args.preview_md:
        lines = ["| 序号 | 年份 | 标题 | DOI | 主题桶 |", "|---|---|---|---|---|"]
        for r in rows:
            t = r["title"].replace("|", "/")
            t = t if len(t) <= 52 else t[:52] + "…"
            lines.append(f"| {r['id']} | {r['year']} | {t} | {r['doi'] or '—'} | {r['bucket'] or '待定'} |")
        Path(args.preview_md).parent.mkdir(parents=True, exist_ok=True)
        Path(args.preview_md).write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"[ok] 预览表 -> {args.preview_md}")


if __name__ == "__main__":
    sys.exit(main())
