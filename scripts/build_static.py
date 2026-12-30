# -*- coding: utf-8 -*-
"""從本機鏡像（ai-pose-gallery-zh-tw）產生「可上靜態主機」的版本（ai-pose-gallery-static）：
- 資料中的圖片路徑全部改成原站絕對 URL（https://ai-pose-gallery.anhao.app/...）
- JS 的 `/` 前綴模板、深度圖 helper、S() 解析器同步改成支援絕對 URL
- 不包含 serve.py / start.bat / README.md
可重跑：先清空輸出目錄再產生。
"""
import json, os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "ai-pose-gallery-zh-tw")
DST = os.path.join(ROOT, "ai-pose-gallery-static")
ORIGIN = "https://ai-pose-gallery.anhao.app"
IMG_KEYS = {"縮圖", "原圖", "預覽圖"}
stats = {}


def abs_url(v):
    if isinstance(v, str) and v and not v.startswith(("http://", "https://", "data:", "blob:")):
        return ORIGIN + "/" + v.lstrip("/")
    return v


def fix_obj(o):
    if isinstance(o, dict):
        out = {}
        for k, v in o.items():
            out[k] = abs_url(v) if k in IMG_KEYS and isinstance(v, str) else fix_obj(v)
        return out
    if isinstance(o, list):
        return [fix_obj(x) for x in o]
    return o


def patch_file(path, fn):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    new, info = fn(text)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(new)
    return info


def make_slashes_replacer(expected):
    def fn(text):
        new, n = re.subn(r"`/\$\{([^{}]+)\}`", r"\1", text)
        if n != expected:
            raise SystemExit("[static] slash template count expected %d got %d in %s" % (expected, n, "?"))
        return new, n
    return fn


def patch_aishared(text):
    # 1) depth helper t (thumbnails)
    t_start = text.find("function t(e,t=!!e.useDepth){")
    t_end = text.find("function n(e,t=!!e.useDepth){", t_start)
    if t_start < 0 or t_end < 0:
        raise SystemExit("[static] helper t anchor not found")
    new_t = (
        "function t(e,t=!!e.useDepth){let n=e.縮圖;if(e.source===`upload`||!t||/^(data:|blob:)/i.test(n))return n;"
        "let o=/^https?:\\/\\//i.test(n),r=o?n.replace(/^https?:\\/\\/[^/]+\\//i,``).replace(/^\\/+/,``):n.replace(/^\\/+/,``);"
        "if(r.startsWith(`thumbs/depth/`))return n;"
        "if(r.startsWith(`thumbs/`))return (o?n.slice(0,n.length-r.length):`" + ORIGIN + "/`)+`thumbs/depth/${r.slice(7).replace(/\\.(jpe?g|png)$/i,`.webp`)}`;"
        "return n}"
    )
    text = text[:t_start] + new_t + text[t_end:]
    # 2) depth helper n (originals)
    n_start = text.find("function n(e,t=!!e.useDepth){")
    n_end = text.find("function r(e,t,n,r,i){", n_start)
    if n_start < 0 or n_end < 0:
        raise SystemExit("[static] helper n anchor not found")
    new_n = (
        "function n(e,t=!!e.useDepth){let n=e.原圖||e.縮圖;if(e.source===`upload`||!t||/^(data:|blob:)/i.test(n))return n;"
        "let o=/^https?:\\/\\//i.test(n),r=o?n.replace(/^https?:\\/\\/[^/]+\\//i,``).replace(/^\\/+/,``):n.replace(/^\\/+/,``);"
        "if(r.startsWith(`img/depth/`))return n;"
        "if(r.startsWith(`img/`))return (o?n.slice(0,n.length-r.length):`" + ORIGIN + "/`)+`img/depth/${r.slice(4).replace(/\\.(png|jpe?g)$/i,`.webp`)}`;"
        "return n}"
    )
    text = text[:n_start] + new_n + text[n_end:]
    # 3) S(e) resolver
    s_start = text.find("function S(e){if(/^https?:\\/\\//i.test(e)||e.startsWith(`data:`))return e;")
    s_end = text.find("function C(){return typeof window", s_start)
    if s_start < 0 or s_end < 0:
        raise SystemExit("[static] S() anchor not found")
    new_s = (
        "function S(e){if(/^https?:\\/\\//i.test(e)||e.startsWith(`data:`)||e.startsWith(`blob:`))return e;"
        "return `" + ORIGIN + "/`+e.replace(/^\\/+/,``)}"
    )
    text = text[:s_start] + new_s + text[s_end:]
    return text, "helpers t/n/S"


ORIGINAL_LOADER = (
    "function b(t){return new Promise((n,r)=>{let i=new Image;i.crossOrigin=`anonymous`,"
    "i.onload=()=>n(i),i.onerror=()=>r(Error(`載入圖片失敗: ${t}`)),i.src=e(t)})}"
)

# 跨來源圖片（canvas 需要讀像素）改走支援 CORS 的圖片代理；先試直連再試代理。
NEW_LOADER = (
    "function b(t){return new Promise((n,r)=>{let s=e(t),"
    "L=(typeof window<`u`&&window.__apgCors?window.__apgCors(s):[s]),i=0,"
    "f=()=>{if(i>=L.length)return r(Error(`載入圖片失敗: ${t}`));"
    "let u=L[i++],m=new Image;m.crossOrigin=`anonymous`;m.onload=()=>n(m);m.onerror=f;m.src=u};f()})}"
)

ORIGINAL_PIXAI_FETCH = "n=await fetch(t(e),{signal:r})"
NEW_PIXAI_FETCH = "n=await window.__apgFetch(t(e),r)"

CORS_SCRIPT = """<script>
(function(){
  var P=["https://wsrv.nl/?url=","https://images.weserv.nl/?url="];
  function cors(u){
    if(typeof u!=="string"||!u)return [u];
    if(/^(data:|blob:)/i.test(u))return [u];
    var a;try{a=new URL(u,location.href)}catch(e){return [u]}
    if(a.protocol!=="http:"&&a.protocol!=="https:")return [u];
    if(a.origin===location.origin)return [u];
    var out=[u],t=encodeURIComponent(a.host+a.pathname+a.search);
    for(var i=0;i<P.length;i++)out.push(P[i]+t+"&output=webp&q=100");
    return out;
  }
  window.__apgCors=cors;
  window.__apgFetch=async function(u,sig){
    var L=cors(u),last;
    for(var i=0;i<L.length;i++){try{return await fetch(L[i],{signal:sig})}catch(e){last=e}}
    throw last||new Error("fetch failed");
  };
})();
</script>
"""


def patch_aishared_loader(text):
    if text.count(ORIGINAL_LOADER) != 1:
        raise SystemExit("[static] canvas loader anchor not found")
    return text.replace(ORIGINAL_LOADER, NEW_LOADER), "canvas loader -> CORS proxy chain"


def patch_pixai(text):
    if text.count(ORIGINAL_PIXAI_FETCH) != 1:
        raise SystemExit("[static] pixai fetch anchor not found")
    return text.replace(ORIGINAL_PIXAI_FETCH, NEW_PIXAI_FETCH), "pixai fetch -> CORS proxy chain"


def patch_index(text):
    m = re.search(r"<head[^>]*>", text, re.I)
    if not m:
        raise SystemExit("[static] <head> not found in index.html")
    return text[: m.end()] + "\n" + CORS_SCRIPT + text[m.end():], "inline CORS helper"


def main():
    if os.path.isdir(DST):
        shutil.rmtree(DST)
    os.makedirs(DST)
    # copy site files (index.html, assets, data) — skip serve.py/start.bat/README.md
    for name in ("index.html",):
        shutil.copyfile(os.path.join(SRC, name), os.path.join(DST, name))
    for d in ("assets", "data"):
        shutil.copytree(os.path.join(SRC, d), os.path.join(DST, d))

    # 1) data JSON -> absolute image URLs
    data_dir = os.path.join(DST, "data")
    for n in sorted(os.listdir(data_dir)):
        if not n.endswith(".json"):
            continue
        p = os.path.join(data_dir, n)
        d = json.load(open(p, encoding="utf-8"))
        d = fix_obj(d)
        with open(p, "w", encoding="utf-8", newline="") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    stats["data_files"] = len([n for n in os.listdir(data_dir) if n.endswith(".json")])

    assets = os.path.join(DST, "assets")
    stats["aishared"] = patch_file(os.path.join(assets, "aiShared-PITDRMok.js"), patch_aishared)
    stats["aishared_loader"] = patch_file(os.path.join(assets, "aiShared-PITDRMok.js"), patch_aishared_loader)
    stats["pixai_fetch"] = patch_file(os.path.join(assets, "pixai-CvscrdRZ.js"), patch_pixai)
    stats["index_cors"] = patch_file(os.path.join(DST, "index.html"), patch_index)
    stats["routes_slashes"] = patch_file(os.path.join(assets, "routes-DHCEc0sK.js"), make_slashes_replacer(5))
    stats["characters_slashes"] = patch_file(os.path.join(assets, "characters-BXZTDlUz.js"), make_slashes_replacer(4))
    stats["portraits_slashes"] = patch_file(os.path.join(assets, "portraits-BdbfE2Ow.js"), make_slashes_replacer(4))
    stats["poses_slashes"] = patch_file(os.path.join(assets, "poses-BflkhmUc.js"), make_slashes_replacer(7))

    # 2) 404.html fallback (for hosts that support it)
    shutil.copyfile(os.path.join(DST, "index.html"), os.path.join(DST, "404.html"))
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print("OK ->", DST)


if __name__ == "__main__":
    main()
