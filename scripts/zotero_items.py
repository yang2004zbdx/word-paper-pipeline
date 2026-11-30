# -*- coding: utf-8 -*-
"""从 Zotero 本地 API + sqlite 取条目，生成 csl_items.json / item_ids.json，并打印一览表供人工核对。

用法:
    python zotero_items.py --collection ABCD1234 --out work [--api-key ... --server-id ... --user-id ...]
    python zotero_items.py --keys KEY1 KEY2 ... --out work

输出:
    work/csl_items.json   {key: {csl-json 对象}}
    work/item_ids.json    {key: itemID}
    work/collection_items.json  收藏夹条目一览
"""
import argparse
import json
import os
import re
import sqlite3
import urllib.request

API = "http://127.0.0.1:23119/api/users/0"


def fetch(url, headers):
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30).read()
    except Exception as e:
        raise SystemExit("无法访问 Zotero 本地 API (%s)：%s\n"
                         "请先启动 Zotero 桌面版，并在 设置→高级 中允许其他应用访问（端口 23119）。" % (url, e))


def find_data_dir():
    prof = os.path.expandvars(r"%APPDATA%\Zotero\Zotero\Profiles")
    if not os.path.isdir(prof):
        return os.path.expandvars(r"%USERPROFILE%\Zotero")
    for d in os.listdir(prof):
        p = os.path.join(prof, d, "prefs.js")
        if os.path.isfile(p):
            s = open(p, encoding="utf-8", errors="replace").read()
            m = re.search(r'extensions\.zotero\.dataDir",\s*"([^"]+)"', s)
            if m:
                return m.group(1).replace("\\\\", "\\")
    return os.path.expandvars(r"%USERPROFILE%\Zotero")


def load_ids(data_dir, keys):
    db = os.path.join(data_dir, "zotero.sqlite")
    conn = sqlite3.connect("file:%s?immutable=1" % db.replace("\\", "/"), uri=True)
    cur = conn.cursor()
    out = {}
    for k in keys:
        r = cur.execute("select itemID from items where key=?", (k,)).fetchone()
        if r:
            out[k] = r[0]
    conn.close()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--collection")
    ap.add_argument("--keys", nargs="*")
    ap.add_argument("--out", default="work")
    ap.add_argument("--api-key", default=os.environ.get("ZOTERO_API_KEY", ""))
    ap.add_argument("--server-id", default=os.environ.get("ZOTERO_SERVER_ID", ""))
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    headers = {}
    if args.api_key:
        headers["Zotero-API-Key"] = args.api_key
    if args.server_id:
        headers["Zotero-Server-ID"] = args.server_id

    if args.collection:
        url = "%s/collections/%s/items?format=csljson&limit=100" % (API, args.collection)
        data = json.loads(fetch(url, headers).decode())
    elif args.keys:
        data = []
        for k in args.keys:
            u = "%s/items/%s?format=csljson" % (API, k)
            data.append(json.loads(fetch(u, headers).decode())[0])
    else:
        raise SystemExit("需要 --collection 或 --keys")

    csl, listing = {}, []
    for it in data:
        uri = it.get("id", "")
        key = uri.rsplit("/", 1)[-1] if "/" in uri else uri
        it["id"] = key
        csl[key] = it
        auth = it.get("author", []) or []
        names = [a.get("literal") or (a.get("family", "") + " " + a.get("given", "")).strip() for a in auth]
        listing.append({"key": key, "year": (it.get("issued", {}) or {}).get("date-parts", [[None]])[0][0],
                        "authors": names[:3], "n_authors": len(names), "title": it.get("title", "")})

    json.dump(csl, open(os.path.join(args.out, "csl_items.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump(listing, open(os.path.join(args.out, "collection_items.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    data_dir = find_data_dir()
    ids = load_ids(data_dir, list(csl.keys()))
    json.dump(ids, open(os.path.join(args.out, "item_ids.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    print("items:", len(csl), "| itemID 命中:", len(ids), "| dataDir:", data_dir)
    for i, r in enumerate(listing, 1):
        flag = "" if r["n_authors"] else "  <<< 无作者"
        print("%3d %s %s %s | %s%s" % (i, r["key"], r["year"], "; ".join(r["authors"]), r["title"][:60], flag))
    print("\n下一步：按论文编号顺序手工建立 num2key.json（{编号: key}），再跑 build_citations.py")


if __name__ == "__main__":
    main()
