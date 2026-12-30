# ai-pose-gallery-zh-tw

原站 <https://ai-pose-gallery.anhao.app/studio> 的**繁體中文（台灣用語）**鏡像：程式碼＋資料為本機檔案，圖片即時連回原站。

## 啟動

雙擊 `start.bat`，或在此資料夾執行：

```bat
python serve.py --open
```

預設網址 <http://127.0.0.1:5180/>（連接埠被佔用時會自動往後找）。頁面路由：`/studio`、`/poses`、`/costumes`、`/portraits`、`/characters`、`/character-studio`、`/guide`、`/mcp-guide`、`/settings`。

> 必須透過 `serve.py` 啟動（不要用其他靜態伺服器或直接開 `index.html`）：
> 一來 `/thumbs/*`、`/img/*` 是由 `serve.py` 即時向原站代理（所以圖片能顯示、能下載、能畫進 canvas），
> 二來它是 SPA，`/studio` 這類路徑需要回退到 `index.html`。

## 內容

| 檔案 | 說明 |
| --- | --- |
| `index.html` | 入口，已轉繁體、語系標記改為 `zh-Hant-TW`、移除了原站第三方統計腳本 |
| `assets/` | 32 個 JS/CSS ＋ 10 個字型 woff2（介面文字、提示詞、i18n 字典全部轉繁體） |
| `data/*.json` | 姿勢 1,439／服裝 3,224（含二次元）／人像 1,499／角色卡 1,000，鍵與值皆為繁體 |
| `data/i18n/{en,th,ko}/` | 英文／泰文／韓文語言包（字典鍵同步轉繁體，語言切換仍可用） |
| `serve.py` | 本地伺服器：靜態檔＋SPA 回退＋圖片代理 |
| `start.bat` | 一鍵啟動（開啟瀏覽器） |

## 轉換方式

全部文字以 OpenCC `s2twp`（台灣用語）轉換，包含 JS 內的中文字串與 JSON 的鍵名，兩邊同步轉換所以程式邏輯一致。
另外做了術語校正：`高級`（不轉成「高階」）、`分區`、`三視圖`、`圖庫`、`免責聲明`、`參數`、`權限`、`影像`、`栗`（髮色用字），以及姿勢名稱裡的「打开」改為「張開」；髮型語境的「发」另外保護成「髮」（中長髮、層次髮、盤髮、髮尾、鎖骨髮…），不會被誤轉成「發」。

## 驗證

- `scripts/verify2.py`：靜態檢查（髮／發用字、JS 中文屬性名與 JSON 鍵一致）。
- `scripts/test_routes.py`：無頭 Chrome 逐頁渲染 10 個路由，檢查無殘留簡體字。
- `scripts/cdp_test.mjs`：CDP 互動測試 51 項（點開詳情彈窗、圖片載入、深度圖切換、canvas 同源、語言切換 en／th／ko、版面溢出檢查、新主題套用、首頁連結 hover 動畫、GitHub 連結移除、無 JS／HTTP 錯誤）。原始未轉換檔案放在 `../pose-source/`，轉換腳本在 `../scripts/build.py`，可重跑：

```bat
python ..\scripts\build.py
```

## 客製化（相對原站）

由 `scripts/customize.py` 在 build 後套用（可重跑）：

- **主題切換器**：原本只有 淺色／深色／跟隨系統，新增 7 個主題：🌸 櫻花、🌊 海洋、🍵 抹茶、🌇 暖陽、🔮 紫羅蘭、🌌 星夜、⚡ 霓虹（前 5 個淺色、星夜與霓虹為深色系），選擇會記在 `todaynew-admin:theme`。
- **首頁右上連結**：標題列右側（MCP 接入旁邊）新增「✨ AI夢幻工廠」→ <https://dream-factory.ai>（新分頁開啟，hover 有漸層流動、浮起陰影、emoji 彈跳動畫）。
- **移除**：側邊欄的「GitHub · @anhao_ai」項目。

## 靜態部署（已上線）

- 線上網址（跨域修正版）：<https://ai-pose-gallery-cors.space.mcode.io>；舊版 <https://ai-pose-gallery.space.mcode.io> 仍可開，但 canvas 功能受限。
- 靜態版由 `scripts/build_static.py` 從本機鏡像產生到 `ai-pose-gallery-static/`：資料中的圖片路徑改成原站絕對網址（`https://ai-pose-gallery.anhao.app/...`），JS 的圖片解析與深度圖 helper 同步調整；不含 serve.py。
- 跨域修正：原站圖片沒有 `Access-Control-Allow-Origin`，canvas 讀不到像素。靜態版在 `index.html` 內嵌 `window.__apgCors`／`window.__apgFetch`，並改寫 aiShared 的載圖函式與 PixAI 的素材 fetch：同源、`data:`、`blob:` 直接讀；跨來源先試直連，失敗再走支援 CORS 的圖片代理（`wsrv.nl` → `images.weserv.nl`，`output=webp&q=100`）。參考拼圖、AI 生圖的 base64 轉換因此在線上版可用。
- 仍受限：代理是第三方服務，若暫時無法連線，canvas 功能會顯示載入失敗（一般圖片瀏覽、下載、深度圖切換、主題、語言切換不受影響）；`useProxy` 走的 `/api/proxy` 在靜態主機上不存在。

## 注意

- 圖片不落地：清單／詳情頁的圖片全部由 `serve.py` 即時向原站抓取（約 12,000 張，原站若改版或離線，圖片會跟著失效）。
- 預設語系固定為繁體中文，不受瀏覽器語言影響；仍可用原站的語言選單切到英文／泰文／韓文。
- AI 生成功能（`/studio` 呼叫 OpenAI、Gemini、PixAI、火山、阿里雲或本地 ComfyUI）與 `/mcp-guide` 的 MCP 端點屬於原站後端能力，這個靜態鏡像不包含；改設定 API Key 後部分直連供應商可用，需要 `/api/proxy` 的會失敗。
- 資料裡的圖片路徑維持相對路徑（`thumbs/...`、`img/...`），外站二次元服裝圖（`*.pages.dev`）維持原絕對網址。
