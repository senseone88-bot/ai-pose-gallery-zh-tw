# -*- coding: utf-8 -*-
"""在 build.py 產出的鏡像上套用客製化（可重跑）：
1. 主題切換器加入 7 個新主題（櫻花、海洋、抹茶、暖陽、紫羅蘭、星夜、霓虹）
2. 首頁標題列右側加入「✨ AI夢幻工廠」連結（https://dream-factory.ai，hover 動畫）
3. 移除側邊欄的 GitHub · @anhao_ai 項目
"""
import os

THEME_CSS = """
/* ===== 自訂主題（ai-pose-gallery-zh-tw 客製） ===== */
html[data-theme=sakura]{--background:oklch(98.5% .012 350);--foreground:oklch(22% .03 350);--card:oklch(100% 0 0);--card-foreground:oklch(22% .03 350);--popover:oklch(100% 0 0);--popover-foreground:oklch(22% .03 350);--primary:oklch(62% .22 355);--primary-foreground:oklch(99% .01 350);--secondary:oklch(96% .03 350);--secondary-foreground:oklch(30% .08 350);--muted:oklch(96.5% .022 350);--muted-foreground:oklch(50% .05 350);--accent:oklch(95% .035 350);--accent-foreground:oklch(30% .08 350);--border:oklch(92% .03 350);--input:oklch(92% .03 350);--ring:oklch(72% .15 355);--sidebar:oklch(97% .025 350);--sidebar-foreground:oklch(22% .03 350);--sidebar-primary:oklch(62% .22 355);--sidebar-primary-foreground:oklch(99% .01 350);--sidebar-accent:oklch(94% .035 350);--sidebar-accent-foreground:oklch(30% .08 350);--sidebar-border:transparent;--sidebar-ring:oklch(72% .15 355)}
html[data-theme=ocean]{--background:oklch(98.5% .012 230);--foreground:oklch(20% .04 240);--card:oklch(100% 0 0);--card-foreground:oklch(20% .04 240);--popover:oklch(100% 0 0);--popover-foreground:oklch(20% .04 240);--primary:oklch(55% .17 245);--primary-foreground:oklch(98.5% .01 230);--secondary:oklch(95.5% .025 230);--secondary-foreground:oklch(28% .08 245);--muted:oklch(96% .02 230);--muted-foreground:oklch(50% .04 240);--accent:oklch(94.5% .03 230);--accent-foreground:oklch(28% .08 245);--border:oklch(91% .025 230);--input:oklch(91% .025 230);--ring:oklch(65% .12 245);--sidebar:oklch(97% .02 230);--sidebar-foreground:oklch(20% .04 240);--sidebar-primary:oklch(55% .17 245);--sidebar-primary-foreground:oklch(98.5% .01 230);--sidebar-accent:oklch(94% .03 230);--sidebar-accent-foreground:oklch(28% .08 245);--sidebar-border:transparent;--sidebar-ring:oklch(65% .12 245)}
html[data-theme=matcha]{--background:oklch(98.5% .015 140);--foreground:oklch(22% .04 150);--card:oklch(100% 0 0);--card-foreground:oklch(22% .04 150);--popover:oklch(100% 0 0);--popover-foreground:oklch(22% .04 150);--primary:oklch(50% .12 150);--primary-foreground:oklch(98.5% .01 140);--secondary:oklch(95.5% .03 140);--secondary-foreground:oklch(28% .07 150);--muted:oklch(96% .025 140);--muted-foreground:oklch(48% .04 150);--accent:oklch(94.5% .035 140);--accent-foreground:oklch(28% .07 150);--border:oklch(90.5% .03 140);--input:oklch(90.5% .03 140);--ring:oklch(65% .1 150);--sidebar:oklch(97% .02 140);--sidebar-foreground:oklch(22% .04 150);--sidebar-primary:oklch(50% .12 150);--sidebar-primary-foreground:oklch(98.5% .01 140);--sidebar-accent:oklch(94% .035 140);--sidebar-accent-foreground:oklch(28% .07 150);--sidebar-border:transparent;--sidebar-ring:oklch(65% .1 150)}
html[data-theme=sunset]{--background:oklch(98.5% .015 75);--foreground:oklch(24% .04 60);--card:oklch(100% 0 0);--card-foreground:oklch(24% .04 60);--popover:oklch(100% 0 0);--popover-foreground:oklch(24% .04 60);--primary:oklch(62% .17 55);--primary-foreground:oklch(99% .01 75);--secondary:oklch(95.5% .03 75);--secondary-foreground:oklch(32% .07 55);--muted:oklch(96% .02 75);--muted-foreground:oklch(50% .04 60);--accent:oklch(94.5% .04 75);--accent-foreground:oklch(32% .07 55);--border:oklch(91% .03 75);--input:oklch(91% .03 75);--ring:oklch(70% .14 55);--sidebar:oklch(97% .025 75);--sidebar-foreground:oklch(24% .04 60);--sidebar-primary:oklch(62% .17 55);--sidebar-primary-foreground:oklch(99% .01 75);--sidebar-accent:oklch(94% .04 75);--sidebar-accent-foreground:oklch(32% .07 55);--sidebar-border:transparent;--sidebar-ring:oklch(70% .14 55)}
html[data-theme=violet]{--background:oklch(98.5% .012 300);--foreground:oklch(22% .04 300);--card:oklch(100% 0 0);--card-foreground:oklch(22% .04 300);--popover:oklch(100% 0 0);--popover-foreground:oklch(22% .04 300);--primary:oklch(55% .2 300);--primary-foreground:oklch(98.5% .01 300);--secondary:oklch(95.5% .03 300);--secondary-foreground:oklch(30% .08 300);--muted:oklch(96% .02 300);--muted-foreground:oklch(50% .05 300);--accent:oklch(94.5% .035 300);--accent-foreground:oklch(30% .08 300);--border:oklch(91% .025 300);--input:oklch(91% .025 300);--ring:oklch(66% .14 300);--sidebar:oklch(97% .02 300);--sidebar-foreground:oklch(22% .04 300);--sidebar-primary:oklch(55% .2 300);--sidebar-primary-foreground:oklch(98.5% .01 300);--sidebar-accent:oklch(94% .035 300);--sidebar-accent-foreground:oklch(30% .08 300);--sidebar-border:transparent;--sidebar-ring:oklch(66% .14 300)}
html[data-theme=midnight]{--background:oklch(17% .035 265);--foreground:oklch(95% .015 265);--card:oklch(21% .04 265);--card-foreground:oklch(95% .015 265);--popover:oklch(21% .04 265);--popover-foreground:oklch(95% .015 265);--primary:oklch(80% .11 240);--primary-foreground:oklch(18% .04 265);--secondary:oklch(26% .045 265);--secondary-foreground:oklch(95% .015 265);--muted:oklch(25% .04 265);--muted-foreground:oklch(73% .03 265);--accent:oklch(28% .06 265);--accent-foreground:oklch(95% .015 265);--border:oklch(100% 0 0/.12);--input:oklch(100% 0 0/.16);--ring:oklch(65% .09 250);--sidebar:oklch(19% .04 265);--sidebar-foreground:oklch(95% .015 265);--sidebar-primary:oklch(80% .11 240);--sidebar-primary-foreground:oklch(18% .04 265);--sidebar-accent:oklch(27% .05 265);--sidebar-accent-foreground:oklch(95% .015 265);--sidebar-border:transparent;--sidebar-ring:oklch(65% .09 250)}
html[data-theme=neon]{--background:oklch(14% .03 285);--foreground:oklch(96% .02 180);--card:oklch(19% .04 285);--card-foreground:oklch(96% .02 180);--popover:oklch(19% .04 285);--popover-foreground:oklch(96% .02 180);--primary:oklch(82% .19 185);--primary-foreground:oklch(15% .03 285);--secondary:oklch(25% .05 285);--secondary-foreground:oklch(96% .02 180);--muted:oklch(24% .045 285);--muted-foreground:oklch(75% .05 190);--accent:oklch(30% .09 320);--accent-foreground:oklch(96% .02 180);--border:oklch(100% 0 0/.13);--input:oklch(100% 0 0/.17);--ring:oklch(80% .16 185);--sidebar:oklch(16% .035 285);--sidebar-foreground:oklch(96% .02 180);--sidebar-primary:oklch(82% .19 185);--sidebar-primary-foreground:oklch(15% .03 285);--sidebar-accent:oklch(28% .08 320);--sidebar-accent-foreground:oklch(96% .02 180);--sidebar-border:transparent;--sidebar-ring:oklch(80% .16 185)}

/* ===== 首頁右上「AI夢幻工廠」連結與 hover 動畫 ===== */
.df-link{position:relative;display:inline-flex;align-items:center;gap:.35rem;flex-shrink:0;padding:.4rem .75rem;border-radius:9999px;font-size:.75rem;line-height:1rem;font-weight:600;letter-spacing:.02em;color:#fff;text-decoration:none;background-image:linear-gradient(110deg,#7c3aed 0%,#db2777 35%,#f59e0b 60%,#7c3aed 100%);background-size:200% 100%;background-position:0% 50%;box-shadow:0 4px 14px -4px rgba(219,39,119,.5);transition:transform .28s cubic-bezier(.34,1.56,.64,1),box-shadow .28s ease,background-position .6s ease;overflow:hidden;isolation:isolate;white-space:nowrap}
.df-link::after{content:"";position:absolute;inset:0;border-radius:inherit;background:linear-gradient(120deg,transparent 20%,rgba(255,255,255,.55) 50%,transparent 80%);transform:translateX(-130%);transition:transform .7s ease;pointer-events:none}
.df-link:hover,.df-link:focus-visible{transform:translateY(-2px) scale(1.05);box-shadow:0 8px 22px -4px rgba(219,39,119,.7);background-position:100% 50%;outline:none}
.df-link:hover::after{transform:translateX(130%)}
.df-link:active{transform:translateY(0) scale(.98)}
.df-link .df-emoji{display:inline-block;font-size:.95rem;line-height:1;transition:transform .45s cubic-bezier(.34,1.56,.64,1)}
.df-link:hover .df-emoji{animation:df-emoji-bounce .9s ease-in-out infinite}
@keyframes df-emoji-bounce{0%{transform:rotate(0deg) scale(1)}25%{transform:rotate(-14deg) scale(1.18)}50%{transform:rotate(12deg) scale(1.22)}75%{transform:rotate(-8deg) scale(1.15)}100%{transform:rotate(0deg) scale(1.1)}}
@media (prefers-reduced-motion:reduce){.df-link,.df-link::after,.df-link .df-emoji{transition:none;animation:none!important}}
"""

OLD_PROVIDER_JS = """function bt(){let e=localStorage.getItem(vt);return e===`light`||e===`dark`?e:`system`}function xt({children:e}){let[t,n]=(0,z.useState)(bt);return(0,z.useEffect)(()=>{let e=window.matchMedia(`(prefers-color-scheme: dark)`),n=()=>{let n=t===`dark`||t===`system`&&e.matches;document.documentElement.classList.toggle(`dark`,n)};if(n(),t===`system`)return e.addEventListener(`change`,n),()=>e.removeEventListener(`change`,n)},[t]),(0,B.jsx)(yt,{value:{theme:t,setTheme:e=>{localStorage.setItem(vt,e),n(e)}},children:e})}"""

NEW_PROVIDER_JS = """var _dth=new Set([`light`,`dark`,`system`,`sakura`,`ocean`,`matcha`,`sunset`,`violet`,`midnight`,`neon`]),_ddk=new Set([`dark`,`midnight`,`neon`]);function bt(){let e=localStorage.getItem(vt);return _dth.has(e)?e:`system`}function _dapply(t){let e=window.matchMedia(`(prefers-color-scheme: dark)`).matches,n=_ddk.has(t)||t===`system`&&e,d=document.documentElement;d.classList.toggle(`dark`,n);t===`light`||t===`dark`||t===`system`?d.removeAttribute(`data-theme`):d.setAttribute(`data-theme`,t)}function xt({children:e}){let[t,n]=(0,z.useState)(bt);return(0,z.useEffect)(()=>{let e=window.matchMedia(`(prefers-color-scheme: dark)`),r=()=>_dapply(t);if(r(),t===`system`)return e.addEventListener(`change`,r),()=>e.removeEventListener(`change`,r)},[t]),(0,B.jsx)(yt,{value:{theme:t,setTheme:e=>{localStorage.setItem(vt,e),n(e)}},children:e})}"""

NEW_THEME_ITEMS_JS = "(0,B.jsx)(hi,{value:`sakura`,children:`🌸 櫻花`}),(0,B.jsx)(hi,{value:`ocean`,children:`🌊 海洋`}),(0,B.jsx)(hi,{value:`matcha`,children:`🍵 抹茶`}),(0,B.jsx)(hi,{value:`sunset`,children:`🌇 暖陽`}),(0,B.jsx)(hi,{value:`violet`,children:`🔮 紫羅蘭`}),(0,B.jsx)(hi,{value:`midnight`,children:`🌌 星夜`}),(0,B.jsx)(hi,{value:`neon`,children:`⚡ 霓虹`})"

HOME_LINK_JS = "(0,A.jsxs)(`a`,{href:`https://dream-factory.ai`,target:`_blank`,rel:`noopener noreferrer`,title:`AI夢幻工廠`,className:`df-link`,children:[(0,A.jsx)(`span`,{className:`df-emoji`,children:`✨`}),(0,A.jsx)(`span`,{children:`AI夢幻工廠`})]})"


def _patch(path, fn):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    new = fn(text)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(new)


def apply(dst):
    assets = os.path.join(dst, "assets")

    # --- index JS：主題 provider、主題選單、移除 GitHub 側邊欄項目 ---
    def patch_index(s):
        if OLD_PROVIDER_JS not in s:
            raise SystemExit("[customize] theme provider anchor not found")
        s = s.replace(OLD_PROVIDER_JS, NEW_PROVIDER_JS, 1)

        anchor = "w(`跟隨系統`)]})]})}"
        if s.count(anchor) != 1:
            raise SystemExit("[customize] theme menu anchor count = %d" % s.count(anchor))
        prefix = "w(`跟隨系統`)]})"
        if not anchor.startswith(prefix):
            raise SystemExit("[customize] theme menu anchor shape unexpected")
        tail = anchor[len(prefix):]
        s = s.replace(anchor, prefix + "," + NEW_THEME_ITEMS_JS + tail, 1)

        gh_start = s.find("(0,B.jsx)(ia,{children:(0,B.jsx)(oa,{size:`sm`,asChild:!0,tooltip:w(`訪問 GitHub 倉庫`)")
        if gh_start < 0:
            raise SystemExit("[customize] github item anchor not found")
        gh_marker = "GitHub · @anhao_ai`})]})})})"
        gh_end = s.find(gh_marker, gh_start)
        if gh_end < 0:
            raise SystemExit("[customize] github item end not found")
        gh_end += len(gh_marker)
        s = s[:gh_start] + "null" + s[gh_end:]
        return s

    _patch(os.path.join(assets, "index-D23wWKwr.js"), patch_index)

    # --- routes JS：首頁標題列右側連結 ---
    def patch_routes(r):
        idx = r.find("actions:(0,A.jsx)(m,{")
        if idx < 0:
            raise SystemExit("[customize] home actions anchor not found")
        expr_start = r.find("(0,A.jsx)(m,{", idx)
        btn_marker = "children:`NEW`})]})})"
        btn_end = r.find(btn_marker, expr_start)
        if btn_end < 0:
            raise SystemExit("[customize] home actions end not found")
        btn_end += len(btn_marker)
        btn = r[expr_start:btn_end]
        replacement = "(0,A.jsxs)(A.Fragment,{children:[" + btn + "," + HOME_LINK_JS + "]})"
        return r[:expr_start] + replacement + r[btn_end:]

    _patch(os.path.join(assets, "routes-DHCEc0sK.js"), patch_routes)

    # --- CSS：主題變數與連結樣式 ---
    def patch_css(c):
        marker = "/* ===== 自訂主題（ai-pose-gallery-zh-tw 客製） ===== */"
        if marker in c:
            return c
        return c + THEME_CSS

    _patch(os.path.join(assets, "index-eP9c5Ay5.css"), patch_css)
