# AI 角色參考庫 · 繁體鏡像 — 原始碼封存

這個 `source` 分支保存 GitHub Pages 備援站的完整原始碼；實際部署的網站放在 `main` 分支。

## 線上站

- 備援站（GitHub Pages）：<https://senseone88-bot.github.io/ai-pose-gallery-zh-tw/>
- 主站（MCode 託管）：<https://ai-pose-gallery-cors.space.mcode.io>
- 舊站（未套用跨域修正）：<https://ai-pose-gallery.space.mcode.io>

## 目錄

| 目錄 | 內容 |
| --- | --- |
| `pose-source/` | 從原站 <https://ai-pose-gallery.anhao.app> 下載的未轉換原始檔（HTML／JS／CSS／字型／資料 JSON） |
| `ai-pose-gallery-zh-tw/` | 本機鏡像（繁體中文），需用 `serve.py` 啟動，`/thumbs/*`、`/img/*` 由它即時向原站代理 |
| `ai-pose-gallery-static/` | 靜態版（給 MCode 託管），圖片改為原站絕對網址並內建 CORS 代理 |
| `scripts/` | 建置與測試腳本 |

## 重建流程

```powershell
# 1) 由原始檔轉繁體並套用自訂（主題、AI夢幻工廠連結、移除 GitHub 連結）
& "F:\AI\MinimaxH3-Video studio\walkingwithai\python.exe" scripts\build.py
# 2) 產生靜態版
& "F:\AI\MinimaxH3-Video studio\walkingwithai\python.exe" scripts\build_static.py
# 3) 產生 GitHub Pages 子路徑版（base path 預設 /ai-pose-gallery-zh-tw）
& "F:\AI\MinimaxH3-Video studio\walkingwithai\python.exe" scripts\build_pages.py
```

## 測試

```powershell
# 本機子路徑模擬（回 404.html，狀態 404，與 GitHub Pages 行為相同）
& "C:\Python311\python.exe" scripts\serve_subpath.py --port 5191
$env:BASE='http://127.0.0.1:5191/ai-pose-gallery-zh-tw'; node scripts\cdp_test.mjs
```

## 已知限制

- 圖片不落地，仍連回原站；canvas 讀像素需經第三方圖片代理 `wsrv.nl`（`images.weserv.nl` 為同後端別名）。
- `useProxy` 使用的 `/api/proxy` 在靜態主機上不存在。
- `main` 分支的 `404.html` 讓 SPA 深層連結可用，但 GitHub Pages 會以 HTTP 404 狀態回應（屬預期）。
