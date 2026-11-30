# -*- coding: utf-8 -*-
"""向 docx 注入 Zotero 文档首选项（ZOTERO_PREF_1..n），避免刷新时弹"文档首选项"对话框。

用法:
    python inject_prefs.py inject <docx> [--style URL] [--locale zh-CN] [--session ID]
    python inject_prefs.py dump   <docx>
"""
import argparse
import os
import re
import shutil
import zipfile

PREFS = ('<data data-version="3" zotero-version="7.0">'
         '<session id="{session}"/>'
         '<style id="{style}" locale="{locale}" hasBibliography="1" bibliographyStyleHasBeenSet="0"/>'
         '<prefs><pref name="fieldType" value="Field"/></prefs>'
         '</data>')

CHUNK = 255
REL_TYPE = ("http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
            "custom-properties")
CT_TYPE = ("application/vnd.openxmlformats-officedocument.custom-properties+xml")


def inject(path, style, locale, session):
    prefs = PREFS.format(style=style, locale=locale, session=session)
    chunks = [prefs[i:i + CHUNK] for i in range(0, len(prefs), CHUNK)]

    props = []
    for idx, ch in enumerate(chunks, 1):
        esc = (ch.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                 .replace('"', "&quot;"))
        props.append('<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="%d" '
                     'name="ZOTERO_PREF_%d"><vt:lpwstr>%s</vt:lpwstr></property>'
                     % (idx + 1, idx, esc))
    custom = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
              '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
              'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
              + "".join(props) + "</Properties>")

    tmp = path + ".tmp.docx"
    zin = zipfile.ZipFile(path)
    zout = zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED)
    for it in zin.infolist():
        if it.filename == "docProps/custom.xml":
            continue
        data = zin.read(it.filename)
        if it.filename == "_rels/.rels":
            s = data.decode("utf-8")
            if "custom-properties" not in s:
                s = s.replace("</Relationships>",
                              '<Relationship Id="rIdZoteroPrefs" Type="%s" '
                              'Target="docProps/custom.xml"/></Relationships>' % REL_TYPE)
            data = s.encode("utf-8")
        elif it.filename == "[Content_Types].xml":
            s = data.decode("utf-8")
            if "/docProps/custom.xml" not in s:
                s = s.replace("</Types>",
                              '<Override PartName="/docProps/custom.xml" ContentType="%s"/></Types>' % CT_TYPE)
            data = s.encode("utf-8")
        zout.writestr(it, data)
    zout.writestr("docProps/custom.xml", custom)
    zout.close()
    zin.close()
    os.remove(path)
    shutil.move(tmp, path)
    return chunks


def dump(path):
    z = zipfile.ZipFile(path)
    if "docProps/custom.xml" not in z.namelist():
        return "(无 docProps/custom.xml)"
    import html
    s = html.unescape(z.read("docProps/custom.xml").decode("utf-8"))
    return re.sub(r"<[^>]+>", " ", s).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["inject", "dump"])
    ap.add_argument("docx")
    ap.add_argument("--style", default="http://www.zotero.org/styles/china-national-standard-gb-t-7714-2015-numeric")
    ap.add_argument("--locale", default="zh-CN")
    ap.add_argument("--session", default="a1b2c3d4-0000-4000-8000-000000000001")
    args = ap.parse_args()

    if args.mode == "inject":
        chunks = inject(args.docx, args.style, args.locale, args.session)
        print("injected %d chunks: %s" % (len(chunks), [len(c) for c in chunks]))
    else:
        print(dump(args.docx))


if __name__ == "__main__":
    main()
