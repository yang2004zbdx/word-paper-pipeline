#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量校验下载到的 PDF，并把结果回写到 download_queue.csv。

判定的四件事：
  1. 文件头是不是 %PDF-      （否则是登录页/HTML 错误页）
  2. 页数                    （<3 页多半是摘要页或占位页）
  3. 首页文本与队列标题的重合度（防下错文献）
  4. 文件大小                （<20KB 基本是错误页）

用法：
  # 只体检，不动队列
  python verify_pdfs.py --dir 01_总体架构与综述 02_线控制动与驱动

  # 体检 + 回写状态（推荐，下载循环里每轮跑一次）
  python verify_pdfs.py --dir "0*" --queue 00_题录与获取状态/download_queue.csv

  # 同时按队列的顺序号给文件改名：03_Tian_2021_xxx.pdf
  python verify_pdfs.py --queue ... --rename
"""
import argparse
import csv
import logging
import re
import shutil
import sys
from pathlib import Path

# pypdf 对部分中文 PDF 会刷 "Multiple definitions in dictionary" 警告，压掉
for _n in ("pypdf", "pypdf._reader", "pypdf.generic"):
    logging.getLogger(_n).setLevel(logging.ERROR)
logging.getLogger().setLevel(logging.ERROR)

CJK = re.compile(r"[\u4e00-\u9fa5]")
STATUS_OK = "已下载"
STATUS_BAD = "页面异常"
STATUS_MISMATCH = "标题不符"


def page_count(path: Path, data: bytes):
    try:
        from pypdf import PdfReader
        return len(PdfReader(str(path)).pages)
    except Exception:
        pass
    n = len(re.findall(rb"/Type\s*/Page[^s]", data))
    return n


def first_page_text(path: Path) -> str:
    try:
        from pypdf import PdfReader
        r = PdfReader(str(path))
        if not r.pages:
            return ""
        return r.pages[0].extract_text() or ""
    except Exception:
        return ""


def tokens(s: str):
    s = re.sub(r"\s+", " ", s or "")
    cjk = [s[i:i + 2] for i in range(len(s) - 1) if CJK.match(s[i]) and CJK.match(s[i + 1])]
    words = [w.lower() for w in re.findall(r"[A-Za-z]{4,}", s)]
    return set(cjk), set(words)


def similarity(title: str, text: str) -> float:
    tc, tw = tokens(title)
    xc, xw = tokens(text)
    hit = len(tc & xc) + len(tw & xw)
    total = len(tc) + len(tw)
    return hit / total if total else 0.0


def inspect(path: Path):
    data = path.read_bytes()
    size = len(data)
    head = data[:5] == b"%PDF-"
    pages = page_count(path, data) if head else 0
    txt = first_page_text(path) if head else ""
    return dict(is_pdf=head, size=size, pages=pages, text=txt)


def safe_name(s: str, limit=28):
    s = re.sub(r"[\\/:*?\"<>|\r\n\t]", "", s).strip()
    s = re.sub(r"\s+", "", s)
    return s[:limit]


def main():
    ap = argparse.ArgumentParser(description="校验已下载 PDF 并回写队列状态")
    ap.add_argument("--dir", nargs="*", default=[". "], help="要扫描的目录（可多个）")
    ap.add_argument("--queue", default="", help="download_queue.csv，给了就回写状态")
    ap.add_argument("--min-pages", type=int, default=3)
    ap.add_argument("--min-kb", type=int, default=20)
    ap.add_argument("--thresh", type=float, default=0.12, help="标题重合度下限，低于则判『标题不符』")
    ap.add_argument("--rename", action="store_true", help="按队列给文件重命名")
    args = ap.parse_args()

    roots = [Path(d) for d in args.dir] or [Path(".")]
    pdfs = []
    for r in roots:
        if r.is_file():
            pdfs.append(r)
        else:
            pdfs.extend(sorted(r.glob("**/*.pdf")))

    rows, qpath = [], None
    if args.queue:
        qpath = Path(args.queue)
        with qpath.open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))

    print(f"{'页':>4}  {'KB':>7}  {'相似':>5}  判定  文件")
    print("-" * 78)
    ok = bad = 0
    matched = {}
    for p in pdfs:
        info = inspect(p)
        if not info["is_pdf"]:
            verdict = "非PDF"
        elif info["size"] < args.min_kb * 1024:
            verdict = "过小"
        elif info["pages"] < args.min_pages:
            verdict = "页数少"
        else:
            verdict = "ok"
        sim = 0.0
        if rows and info["is_pdf"]:
            best, bestsim = None, -1
            for r in rows:
                s = similarity(r["title"], info["text"])
                if s > bestsim:
                    best, bestsim = r, s
            sim = bestsim
            if best is not None and bestsim >= args.thresh:
                matched[p] = best
                if verdict == "ok":
                    verdict = "ok+match"
            elif verdict == "ok":
                verdict = "未匹配"
        if verdict.startswith("ok"):
            ok += 1
        else:
            bad += 1
        print(f"{info['pages']:>4}  {info['size']//1024:>7}  {sim:>5.2f}  {verdict:<8} {p.name[:60]}")

        if qpath and info["is_pdf"]:
            r = matched.get(p)
            if r is not None:
                r["pages"] = str(info["pages"])
                r["file"] = str(p)
                r["status"] = STATUS_OK if verdict.startswith("ok") else (
                    STATUS_BAD if verdict in ("非PDF", "过小", "页数少") else STATUS_MISMATCH)
                if args.rename and r.get("id") and r.get("bucket"):
                    parts = [x for x in (r.get("authors", "").split(";")[0].split(",")[0].strip(),
                                         r.get("year", ""), safe_name(r.get("title", ""))) if x]
                    newname = f"{r['id']}_{'_'.join(parts)}.pdf"
                    dst = p.with_name(newname)
                    if dst != p and not dst.exists():
                        shutil.move(str(p), str(dst))
                        r["file"] = str(dst)
                        print(f"      -> 改名 {newname}")

    print("-" * 78)
    print(f"可用 {ok} 篇，异常 {bad} 篇，扫描 {len(pdfs)} 个文件")
    if rows:
        for r in rows:
            if r["status"] == "待下载" and r.get("file"):
                pass
        with qpath.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        done = sum(1 for r in rows if r["status"] == STATUS_OK)
        print(f"队列回写：{done}/{len(rows)} 已下载 -> {qpath}")
        left = [r for r in rows if r["status"] == "待下载"]
        if left:
            print("仍待下载：")
            for r in left[:10]:
                print(f"   {r['id']}  {r['title'][:52]}  doi={r['doi'] or '—'}")
            if len(left) > 10:
                print(f"   …共 {len(left)} 条")


if __name__ == "__main__":
    sys.exit(main())
