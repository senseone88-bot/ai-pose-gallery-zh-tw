# -*- coding: utf-8 -*-
"""從靜態版（ai-pose-gallery-static）產生「GitHub Pages 專案站」版本（ai-pose-gallery-pages）。

GitHub Pages 的專案站放在 /<repo>/ 子路徑下，所以必須把根路徑改成帶 base path：
- index.html / 404.html 的 /assets/…
- CSS 的 url(/assets/…woff2)
- i18n 與 index chunk 的 /data/…
- TanStack Router 加 basepath（讓 to:`/studio` 這類連結留在子路徑內）
另外寫入 .nojekyll（避免 Jekyll 處理靜態檔）與 window.__apgBase（供測試腳本組路徑）。

可重跑：先清空輸出目錄再產生。用法：
    python scripts/build_pages.py [base_path]
"""
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "ai-pose-gallery-static")
DST = os.path.join(ROOT, "ai-pose-gallery-pages")
BASE = (sys.argv[1] if len(sys.argv) > 1 else "/ai-pose-gallery-zh-tw").rstrip("/")
if not BASE.startswith("/"):
    BASE = "/" + BASE

stats = {}


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(p, text):
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def patch(p, fn, expect=None, label=""):
    text = read(p)
    new, n = fn(text)
    if expect is not None and n != expect:
        raise SystemExit("[pages] %s 預期替換 %d 處，實際 %d 處：%s" % (label, expect, n, p))
    write(p, new)
    stats[label] = n


def sub_prefix(text, needle, repl):
    n = text.count(needle)
    return text.replace(needle, repl), n


def main():
    if not os.path.isdir(SRC):
        raise SystemExit("[pages] 找不到 ai-pose-gallery-static，請先跑 scripts/build_static.py")
    # 只清空內容、不刪目錄本身（避免目錄被測試伺服器占用時失敗）
    if os.path.isdir(DST):
        for name in os.listdir(DST):
            target = os.path.join(DST, name)
            if os.path.isdir(target):
                shutil.rmtree(target)
            else:
                os.remove(target)
    else:
        os.makedirs(DST)
    shutil.copytree(SRC, DST, dirs_exist_ok=True)

    assets = os.path.join(DST, "assets")

    # 1) HTML：/assets/… → <BASE>/assets/…，並注入 window.__apgBase
    def html_fn(text):
        text, n = sub_prefix(text, '"/assets/', '"%s/assets/' % BASE)
        n2 = text.count("'/assets/")
        text = text.replace("'/assets/", "'%s/assets/" % BASE)
        m = re.search(r"<head[^>]*>", text, re.I)
        if not m:
            raise SystemExit("[pages] <head> not found")
        inject = '\n<script>window.__apgBase=%s;</script>' % ('"%s"' % BASE)
        return text[: m.end()] + inject + text[m.end():], n + n2

    for name in ("index.html", "404.html"):
        patch(os.path.join(DST, name), html_fn, 8, name + " assets")

    # 2) CSS：url(/assets/…) 字型
    patch(os.path.join(assets, "index-eP9c5Ay5.css"),
          lambda t: sub_prefix(t, "url(/assets/", "url(%s/assets/" % BASE), 10, "css fonts")

    # 3) i18n chunk：/data/i18n/…
    patch(os.path.join(assets, "i18n-W3tHSmK-.js"),
          lambda t: sub_prefix(t, "`/data/i18n/", "`%s/data/i18n/" % BASE), 6, "i18n data")

    # 3b) Vite 動態載入的 modulepreload 路徑（/assets/…）→ 帶 base path
    def preload_fn(text):
        anchor = "i=function(e){return`/`+e}"
        if text.count(anchor) != 1:
            raise SystemExit("[pages] vite preload helper anchor not found")
        return text.replace(anchor, "i=function(e){return(window.__apgBase||``)+`/`+e}"), 1

    patch(os.path.join(assets, "i18n-W3tHSmK-.js"), preload_fn, 1, "vite preload base")

    # 4) index chunk：/data/*.json
    def data_fn(text):
        return re.subn(r"(?<=[\"'`])/data/", BASE + "/data/", text)

    patch(os.path.join(assets, "index-D23wWKwr.js"), data_fn, 7, "index data")

    # 5) TanStack Router basepath
    def router_fn(text):
        anchor = "za=d({routeTree:La,"
        if text.count(anchor) != 1:
            raise SystemExit("[pages] router anchor not found")
        return text.replace(anchor, "za=d({basepath:`%s`,routeTree:La," % BASE), 1

    patch(os.path.join(assets, "index-D23wWKwr.js"), router_fn, 1, "router basepath")

    # 6) .nojekyll
    write(os.path.join(DST, ".nojekyll"), "")

    print("BASE =", BASE)
    for k, v in stats.items():
        print("  %-18s %d" % (k, v))
    print("OK ->", DST)


if __name__ == "__main__":
    main()
