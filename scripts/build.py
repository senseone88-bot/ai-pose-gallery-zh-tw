# -*- coding: utf-8 -*-
"""將原站靜態檔（pose-source）轉成繁體中文（台灣用語）鏡像（ai-pose-gallery-zh-tw）。
可重跑：先清空輸出目錄，再重新轉換。

轉換規則：OpenCC s2twp（台灣用語）＋術語校正
- 保護原文本來就是「高阶」的詞（如「高阶指挥官制服」），不被 s2twp 誤轉成「高階→高級」校正波及
- 姿勢名稱裡的「打开」轉為「張開」（其餘「打开」維持「開啟」）
- s2twp 少數不適合本內容的詞彙替換，事後改回：分割槽→分區、高階→高級、三檢視→三視圖、
  相簿→圖庫、免責宣告→免責聲明、引數→參數、許可權→權限、影象→影像、高畫質畫質→高畫質、
  聯結器→連接器、全域性→全域
"""
import json, os, re, shutil, sys
from opencc import OpenCC

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "pose-source")
DST = os.path.join(ROOT, "ai-pose-gallery-zh-tw")
TEMPLATES = os.path.join(ROOT, "scripts", "templates")
ORIGIN = "https://ai-pose-gallery.anhao.app"

cc = OpenCC("s2twp")
stats = {"files": 0, "json": 0, "patches": []}

PROTECT = [("高阶", "\ue001")]
POST_FIX = [
    ("慄", "栗"),
    ("分割槽", "分區"),
    ("高階", "高級"),
    ("三檢視", "三視圖"),
    ("相簿", "圖庫"),
    ("免責宣告", "免責聲明"),
    ("引數", "參數"),
    ("許可權", "權限"),
    ("影象", "影像"),
    ("高畫質畫質", "高畫質"),
    ("聯結器", "連接器"),
    ("全域性", "全域"),
]


HAIR_NEXT = set("型色尾长量质丝梢根髻缝顶际环链片扣绳冠箍带夹簪钗圈饰结卷网套束卡蜡")
HAIR_PREV = set("中卷次盘尾湿撩扎抚骨灵挽妆层腰耳肩色短长直碎编束披黑金银白棕红蓝紫灰粉绿青齐头")
NON_HAIR_NEXT = set("光送放达表言挥生现起展布单售货薪财呆愁狂亮烧热霉酵电票")


def protect_hair(s):
    """簡體「发」在頭髮語境先標記成 \ue003，轉換後還原為「髮」，避免被誤轉成「發」。"""
    out = []
    n = len(s)
    for i, ch in enumerate(s):
        if ch == "发":
            prev = s[i - 1] if i > 0 else ""
            nxt = s[i + 1] if i + 1 < n else ""
            if nxt in HAIR_NEXT or (prev in HAIR_PREV and nxt not in NON_HAIR_NEXT):
                out.append("\ue003")
                continue
        out.append(ch)
    return "".join(out)


def conv(s, pose_names=False):
    for a, b in PROTECT:
        s = s.replace(a, b)
    if pose_names:
        s = s.replace("打开", "\ue002")
    s = protect_hair(s)
    s = cc.convert(s)
    for a, b in POST_FIX:
        s = s.replace(a, b)
    s = s.replace("\ue001", "高階").replace("\ue002", "張開").replace("\ue003", "髮")
    return s


def conv_obj(o, pose_names=False):
    if isinstance(o, dict):
        return {conv(k, pose_names): conv_obj(v, pose_names) for k, v in o.items()}
    if isinstance(o, list):
        return [conv_obj(v, pose_names) for v in o]
    if isinstance(o, str):
        return conv(o, pose_names)
    return o


def must_replace(text, old, new, label, count=1):
    n = text.count(old)
    if n != count:
        raise SystemExit(f"[patch] {label}: expected {count} occurrence(s), got {n}")
    stats["patches"].append(label)
    return text.replace(old, new)


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def clean_dst():
    os.makedirs(DST, exist_ok=True)
    for name in os.listdir(DST):
        p = os.path.join(DST, name)
        if os.path.isdir(p):
            shutil.rmtree(p)
        else:
            os.remove(p)
    os.makedirs(os.path.join(DST, "assets"), exist_ok=True)
    os.makedirs(os.path.join(DST, "data", "i18n"), exist_ok=True)


def build_html():
    with open(os.path.join(SRC, "index.html"), encoding="utf-8") as f:
        html = f.read()
    html = must_replace(html, '<html lang="zh-CN">', '<html lang="zh-Hant-TW">', "html lang")
    html = must_replace(html, 'content="zh_CN"', 'content="zh_TW"', "og:locale")
    html = must_replace(html, '"inLanguage": "zh-CN"', '"inLanguage": "zh-Hant-TW"', "ld+json inLanguage")
    html, n = re.subn(r'\s*<script defer src="https://u\.authbox\.cn/script\.js"[^>]*></script>', "", html)
    if n != 1:
        raise SystemExit(f"[patch] analytics script: expected 1, got {n}")
    stats["patches"].append("remove analytics script")
    write_text(os.path.join(DST, "index.html"), conv(html))
    stats["files"] += 1


def build_assets():
    src_dir = os.path.join(SRC, "assets")
    for name in sorted(os.listdir(src_dir)):
        p = os.path.join(src_dir, name)
        if not os.path.isfile(p):
            continue
        if not name.endswith((".js", ".css")):
            # 二進位資源（如字型 woff2）原樣複製
            shutil.copyfile(p, os.path.join(DST, "assets", name))
            stats["files"] += 1
            continue
        with open(p, encoding="utf-8") as f:
            text = f.read()
        out = conv(text)
        if name == "i18n-W3tHSmK-.js":
            out = must_replace(
                out,
                "let e=v()??_(typeof navigator>`u`?[]:navigator.languages||[navigator.language]);e!==`zh`&&T(e,await w(e))",
                "let e=v();e&&e!==`zh`&&T(e,await w(e))",
                "i18n default lang zh",
            )
            out = must_replace(out, "zh:`zh-CN`", "zh:`zh-Hant-TW`", "i18n html lang tag")
            out = must_replace(out, "`zh-CN`:m.lang", "`zh-TW`:m.lang", "i18n number locale")
        write_text(os.path.join(DST, "assets", name), out)
        stats["files"] += 1


def build_json():
    base = os.path.join(SRC, "data")
    paths = [os.path.join(base, n) for n in sorted(os.listdir(base)) if n.endswith(".json")]
    for lang in ("en", "th", "ko"):
        lp = os.path.join(base, "i18n", lang)
        if os.path.isdir(lp):
            paths += [os.path.join(lp, n) for n in sorted(os.listdir(lp)) if n.endswith(".json")]
    for p in paths:
        rel = os.path.relpath(p, base)
        pose_names = os.path.basename(p) == "pose-zh.json"
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        data = conv_obj(data, pose_names)
        out_path = os.path.join(DST, "data", rel)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8", newline="") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        stats["json"] += 1
        stats["files"] += 1


def build_extras():
    for name in ("serve.py", "start.bat", "README.md"):
        src = os.path.join(TEMPLATES, name)
        dst = os.path.join(DST, name)
        shutil.copyfile(src, dst)
        stats["files"] += 1


def main():
    clean_dst()
    build_html()
    build_assets()
    build_json()
    build_extras()
    import customize
    customize.apply(DST)
    stats["customize"] = ["7 個新主題", "首頁右上 AI夢幻工廠連結", "移除 GitHub · @anhao_ai"]
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print("OK ->", DST)


if __name__ == "__main__":
    main()
