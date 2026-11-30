# -*- coding: utf-8 -*-
"""从 PDF 批量抽取嵌入位图，或批量抽取首页摘要文本。

抽图：
    python extract_pdf_images.py "04_智能悬架\\P30_Xxx.pdf" --out figs/cand --min-width 400 --pages 1-8
    python extract_pdf_images.py --dir "0*" --out figs/cand --min-width 400

抽摘要：
    python extract_pdf_images.py --abstracts --dir "0*" --out abstracts_dump.txt [--pages 1]
"""
import argparse
import glob
import io
import os
import sys

from pypdf import PdfReader


def parse_pages(s, total):
    if not s:
        return list(range(total))
    out = []
    for part in s.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a) - 1, min(int(b), total)))
        else:
            out.append(int(part) - 1)
    return [i for i in out if 0 <= i < total]


def collect(dir_pattern):
    files = []
    for pat in dir_pattern:
        files += glob.glob(pat)
        files += glob.glob(os.path.join(pat, "*.pdf"))
    return sorted({f for f in files if f.lower().endswith(".pdf")})


def do_images(args):
    os.makedirs(args.out, exist_ok=True)
    pdfs = collect(args.files) if args.files else []
    if args.dir:
        pdfs = collect(args.dir)
    if not pdfs:
        sys.exit("没有找到 PDF，请用 --dir 或直接给文件路径")

    ext = "png"
    rows = []
    for pdf in pdfs:
        stem = os.path.splitext(os.path.basename(pdf))[0][:40]
        try:
            reader = PdfReader(pdf)
        except Exception as e:
            print("BAD", pdf, e)
            continue
        for pi in parse_pages(args.pages, len(reader.pages)):
            try:
                imgs = list(reader.pages[pi].images)
            except Exception as e:
                print("  跳过 p%d: %s" % (pi + 1, e))
                continue
            for k, im in enumerate(imgs, 1):
                try:
                    from PIL import Image
                    img = Image.open(io.BytesIO(im.data))
                    w, h = img.size
                except Exception:
                    continue
                if w < args.min_width:
                    continue
                name = "%s_p%02d_%d.%s" % (stem, pi + 1, k, ext)
                path = os.path.join(args.out, name)
                try:
                    if img.mode not in ("RGB", "RGBA", "L"):
                        img = img.convert("RGB")   # CMYK/索引色直接存 PNG 会报错
                    img.save(path)
                except Exception as e:
                    print("  保存失败", name, e)
                    continue
                rows.append((name, w, h, len(im.data) // 1024))

    print("%-58s %6s %6s %8s" % ("文件", "宽", "高", "KB"))
    for r in sorted(rows, key=lambda x: -x[1] * x[2]):
        print("%-58s %6d %6d %8d" % r)
    print("\n共 %d 张，建议只选宽 ≥ %d 且内容完整的整幅图。" % (len(rows), args.min_width))


def do_abstracts(args):
    pdfs = collect(args.dir) if args.dir else collect(args.files)
    if not pdfs:
        sys.exit("没有找到 PDF")
    with open(args.out, "w", encoding="utf-8") as f:
        for pdf in pdfs:
            f.write("=" * 78 + "\n")
            f.write(os.path.basename(pdf) + "\n")
            f.write("=" * 78 + "\n")
            try:
                reader = PdfReader(pdf)
                for pi in parse_pages(args.pages or "1", len(reader.pages)):
                    f.write((reader.pages[pi].extract_text() or "")[: args.chars] + "\n")
            except Exception as e:
                f.write("!! 读取失败: %s\n" % e)
            f.write("\n")
    print("摘要已写入:", args.out, "| PDF 数:", len(pdfs))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", help="一个或多个 PDF")
    ap.add_argument("--dir", nargs="*", help="目录或通配符，如 0* 或 03_线控转向")
    ap.add_argument("--out", required=True, help="图片目录，或摘要 txt 路径")
    ap.add_argument("--min-width", type=int, default=400)
    ap.add_argument("--pages", default=None, help="如 1-6 或 1,3,5")
    ap.add_argument("--abstracts", action="store_true", help="改为抽首页文本")
    ap.add_argument("--chars", type=int, default=2500)
    args = ap.parse_args()

    if args.abstracts:
        do_abstracts(args)
    else:
        do_images(args)


if __name__ == "__main__":
    main()
