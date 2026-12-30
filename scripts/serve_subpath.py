# -*- coding: utf-8 -*-
"""模擬 GitHub Pages 專案站：把目錄掛在 /<prefix>/ 子路徑下，未知路徑回 404.html（狀態 404）。

用法：python scripts/serve_subpath.py --dir ai-pose-gallery-pages --prefix /ai-pose-gallery-zh-tw --port 5191
"""
import argparse
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ap = argparse.ArgumentParser()
ap.add_argument("--dir", default="ai-pose-gallery-pages")
ap.add_argument("--prefix", default="/ai-pose-gallery-zh-tw")
ap.add_argument("--port", type=int, default=5191)
args = ap.parse_args()

ROOT = os.path.abspath(args.dir)
PREFIX = "/" + args.prefix.strip("/")


class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        p = path.split("?", 1)[0].split("#", 1)[0]
        if p == PREFIX:
            p = PREFIX + "/"
        if not p.startswith(PREFIX + "/"):
            return os.path.join(ROOT, "__not_found__")
        rel = p[len(PREFIX) + 1:]
        return os.path.join(ROOT, *rel.split("/")) if rel else os.path.join(ROOT, "index.html")

    def do_GET(self):
        p = self.path.split("?", 1)[0]
        if p == PREFIX:
            self.send_response(301)
            self.send_header("Location", PREFIX + "/")
            self.end_headers()
            return
        target = self.translate_path(self.path)
        if os.path.isdir(target):
            target = os.path.join(target, "index.html")
        if not os.path.isfile(target):
            body = open(os.path.join(ROOT, "404.html"), "rb").read()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        return SimpleHTTPRequestHandler.do_GET(self)

    def log_message(self, *a):
        pass


os.chdir(ROOT)
srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
print("serving", ROOT, "at http://127.0.0.1:%d%s/" % (args.port, PREFIX), flush=True)
srv.serve_forever()
