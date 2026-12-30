# -*- coding: utf-8 -*-
import os, re, json, glob, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DST = os.path.join(ROOT, "ai-pose-gallery-zh-tw")
blob = ""
for p in glob.glob(os.path.join(DST, "assets", "*.js")) + glob.glob(os.path.join(DST, "data", "*.json")):
    blob += open(p, encoding="utf-8").read() + "\n"
print("bad hair patterns:", {w: blob.count(w) for w in ["中發", "卷發", "盤發", "層次發", "發尾", "鎖骨發", "金屬發", "發縫", "妝發", "慄"]})
print("good hair samples:", {w: blob.count(w) for w in ["中長髮", "層次髮", "盤髮", "髮尾", "鎖骨髮", "金屬髮環", "髮縫", "妝髮", "深栗棕", "髮型", "髮色"]})
print("legit 發 words:", {w: blob.count(w) for w in ["分發", "開發", "發送", "發光", "發布", "發生", "發現", "激發", "收發"]})
# key consistency
keys = set()
for p in glob.glob(os.path.join(DST, "data", "*.json")):
    for it in json.load(open(p, encoding="utf-8")):
        keys.update(it.keys())
js = "".join(open(p, encoding="utf-8").read() for p in glob.glob(os.path.join(DST, "assets", "*.js")))
props = set(re.findall(r'\.([\u4e00-\u9fff][\u4e00-\u9fffA-Za-z0-9]*)', js))
local_ok = {k for k in props if (k + ":") in js or ("'" + k + "'") in js or ('"' + k + '"') in js or ("`" + k + "`") in js}
missing = sorted(k for k in props if k not in keys and k not in local_ok)
print("JS props total:", len(props), "missing:", missing)
print("sample json keys:", sorted(keys)[:16])
# pose name samples
poses = json.load(open(os.path.join(DST, "data", "pose-zh.json"), encoding="utf-8"))
names = sorted({p["姿勢名稱"] for p in poses if "張開" in p["姿勢名稱"]})
print("pose names with 張開:", names)
chars = json.load(open(os.path.join(DST, "data", "character-zh.json"), encoding="utf-8"))
print("char 001:", {k: chars[0][k] for k in list(chars[0].keys())[:8]})
hi = [c for c in chars if "高階" in c["標題"]]
print("高階 char titles:", [c["標題"] for c in hi[:4]])
