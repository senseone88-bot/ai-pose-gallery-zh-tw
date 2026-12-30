#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ai-pose-gallery-zh-tw 本地伺服器（只用 Python 標準庫）

- 靜態檔：index.html、assets/*、data/*
- 圖片代理：/thumbs/* 與 /img/* 即時向原站 https://ai-pose-gallery.anhao.app 取回
  （不存到本機磁碟，只透過瀏覽器快取）
- SPA 路由：沒有副檔名的路徑一律回傳 index.html

用法：python serve.py [--port 5180] [--host 127.0.0.1] [--open]
"""
import argparse
import http.server
import os
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

ORIGIN = "https://ai-pose-gallery.anhao.app"
ROOT = os.path.dirname(os.path.abspath(__file__))
PROXY_PREFIXES = ("/thumbs/", "/img/")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) pose-gallery-local/1.0"
MIME = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".ico": "image/x-icon",
    ".txt": "text/plain; charset=utf-8",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".ttf": "font/ttf",
}


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "PoseGalleryLocal/1.0"

    def log_message(self, fmt, *args):
        msg = fmt % args
        if "/thumbs/" in msg or "/img/" in msg:
            return
        try:
            sys.stderr.write("[pose-gallery] " + msg + "\n")
        except Exception:
            pass

    # ---------- helpers ----------
    def _send(self, code, body=b"", ctype="text/plain; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        if extra:
            for k, v in extra.items():
                self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD" and body:
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

    def _proxy(self, path_qs):
        url = ORIGIN + path_qs
        req = urllib.request.Request(
            url,
            method=self.command,
            headers={"User-Agent": UA, "Accept": "image/*,*/*;q=0.8"},
        )
        try:
            with urllib.request.urlopen(req, timeout=40) as resp:
                body = resp.read()
                ctype = resp.headers.get("Content-Type", "application/octet-stream")
                self._send(
                    200,
                    body,
                    ctype,
                    {"Cache-Control": "public, max-age=86400"},
                )
        except urllib.error.HTTPError as e:
            try:
                e.close()
            except Exception:
                pass
            self._send(e.code, ("原站回應 %d: %s" % (e.code, path_qs)).encode("utf-8"))
        except Exception as e:
            self._send(502, ("圖片代理失敗: %s (%s)" % (path_qs, e)).encode("utf-8"))

    def _serve_static(self, path):
        rel = path.lstrip("/")
        parts = [p for p in rel.split("/") if p not in ("", ".")]
        if any(p == ".." for p in parts):
            return self._send(400, b"bad path")
        target = os.path.join(ROOT, *parts) if parts else os.path.join(ROOT, "index.html")
        if os.path.isdir(target):
            target = os.path.join(target, "index.html")
        if not os.path.isfile(target):
            last = parts[-1] if parts else ""
            if "." not in last:
                target = os.path.join(ROOT, "index.html")
            else:
                return self._send(404, b"not found")
        with open(target, "rb") as f:
            body = f.read()
        ext = os.path.splitext(target)[1].lower()
        ctype = MIME.get(ext, "application/octet-stream")
        cache = "no-cache"  # 本地鏡像：一律重新驗證，改版後立即生效
        self._send(200, body, ctype, {"Cache-Control": cache})

    # ---------- HTTP ----------
    def _handle(self):
        try:
            u = urllib.parse.urlsplit(self.path)
            path = urllib.parse.unquote(u.path)
            if path.startswith(PROXY_PREFIXES):
                qs = ("?" + u.query) if u.query else ""
                self._proxy(path + qs)
            else:
                self._serve_static(path)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def do_GET(self):
        self._handle()

    def do_HEAD(self):
        self._handle()


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="ai-pose-gallery-zh-tw 本地伺服器")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5180)
    ap.add_argument("--open", action="store_true", help="啟動後自動開啟瀏覽器")
    args = ap.parse_args()

    httpd = None
    port = args.port
    for p in range(args.port, args.port + 20):
        try:
            httpd = Server((args.host, p), Handler)
            port = p
            break
        except OSError:
            continue
    if httpd is None:
        sys.exit("找不到可用的連接埠 (%d-%d)" % (args.port, args.port + 19))

    url = "http://%s:%d/" % (args.host, port)
    print("ai-pose-gallery-zh-tw 本地繁體鏡像已啟動：%s" % url)
    print("  /studio  /poses  /costumes  /portraits  /characters  /character-studio")
    print("圖片（/thumbs、/img）即時向原站代理取得，不存到本機。")
    print("按 Ctrl+C 停止。")
    sys.stdout.flush()
    if args.open:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")


if __name__ == "__main__":
    main()
