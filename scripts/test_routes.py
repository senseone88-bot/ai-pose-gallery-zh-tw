# -*- coding: utf-8 -*-
import subprocess, tempfile, shutil, re, sys, os

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = "http://127.0.0.1:5180"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "test-artifacts")
os.makedirs(OUT, exist_ok=True)
routes = ["/", "/characters", "/character-studio", "/costumes", "/guide", "/mcp-guide", "/portraits", "/poses", "/settings", "/studio"]
SIMP = ["参考", "姿势", "服装", "原创", "加载", "原图", "缩略", "检索", "数据", "设置", "链接", "下载", "上传", "选择", "搜索", "查看", "复制", "随机", "深度图", "保存", "高级", "发型", "双人", "类型", "标签", "点击", "已选", "角色设定", "图像", "个", "为"]
TRAD = ["姿勢", "服裝", "原創", "載入", "原圖", "縮圖", "檢索", "資料", "設定", "連結", "下載", "上傳", "選擇", "搜尋", "檢視", "複製", "隨機", "深度圖", "儲存", "高級", "髮型", "雙人", "類型", "標籤", "點選", "已選"]

def run(route, shot=False):
    d = tempfile.mkdtemp(prefix="pgt_")
    args = [CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
            "--user-data-dir=" + d, "--virtual-time-budget=9000", "--window-size=1440,1000"]
    if shot:
        shotp = os.path.join(OUT, route.strip("/").replace("/", "_") or "home" + ".png")
        args += ["--screenshot=" + shotp, BASE + route]
    else:
        args += ["--dump-dom", BASE + route]
    p = subprocess.run(args, capture_output=True, timeout=120)
    shutil.rmtree(d, ignore_errors=True)
    return p.stdout.decode("utf-8", "replace")

ok = True
for rt in routes:
    dom = run(rt)
    body = re.sub(r"<script[\s\S]*?</script>", " ", dom)
    body = re.sub(r"<style[\s\S]*?</style>", " ", body)
    text = re.sub(r"<[^>]+>", " ", body)
    text = re.sub(r"\s+", " ", text)
    simp = sorted({w for w in SIMP if w in text})
    trad = sorted({w for w in TRAD if w in text})
    imgs = re.findall(r'<img[^>]+src="([^"]+)"', dom)
    n_thumbs = sum(1 for u in imgs if u.startswith("/thumbs/"))
    n_ext = sum(1 for u in imgs if u.startswith("http"))
    n_other = [u for u in imgs if not (u.startswith("/thumbs/") or u.startswith("http") or u.startswith("data:"))][:3]
    root_len = len(dom)
    err = ("" if simp == [] and len(trad) > 0 else "<<< CHECK")
    if err: ok = False
    print(f"{rt:18s} dom={root_len:7d} imgs={len(imgs):3d} thumbs={n_thumbs:3d} ext={n_ext:2d} other={n_other} simp={simp} trad_hits={len(trad)} {err}")
    print("    text:", text.strip()[:110])
print("ALL OK" if ok else "HAS ISSUES")
