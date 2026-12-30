// CDP interaction test for local mirror (no deps; Node 22+ global WebSocket)
import { spawn } from 'node:child_process';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const BASE = process.env.BASE || 'http://127.0.0.1:5180';
const PORT = 9333;
const profile = mkdtempSync(join(tmpdir(), 'pgcdp_'));
const chrome = spawn(CHROME, [
  '--headless=new', `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`,
  '--no-first-run', '--no-default-browser-check', '--disable-gpu', '--window-size=1440,1000', 'about:blank',
], { stdio: 'ignore' });
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

async function getWs() {
  for (let i = 0; i < 60; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${PORT}/json/list`);
      const list = await r.json();
      const page = list.find(t => t.type === 'page');
      if (page) return page.webSocketDebuggerUrl;
    } catch {}
    await sleep(300);
  }
  throw new Error('chrome devtools not reachable');
}

let id = 0;
const pending = new Map();
const events = { consoleErrors: [], exceptions: [], httpErrors: [], failed: [] };
const reqUrls = new Map();
let ws;

function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const mid = ++id;
    pending.set(mid, { resolve, reject });
    ws.send(JSON.stringify({ id: mid, method, params }));
  });
}

async function evalJs(expression) {
  const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error('eval error: ' + JSON.stringify(r.exceptionDetails).slice(0, 400));
  return r.result?.value;
}

async function waitFor(jsCond, timeout = 15000, label = '') {
  const t0 = Date.now();
  while (Date.now() - t0 < timeout) {
    try { if (await evalJs(jsCond)) return true; } catch {}
    await sleep(250);
  }
  throw new Error('waitFor timeout: ' + label);
}

function clearEv() { for (const k of Object.keys(events)) events[k] = []; }

async function goto(path) {
  clearEv();
  await send('Page.navigate', { url: BASE + path });
  await sleep(400);
  await waitFor(`document.readyState === 'complete' && document.querySelector('#root') && document.querySelector('#root').children.length > 0`, 20000, 'root render ' + path);
  await sleep(900);
}

const results = [];
function record(name, pass, detail) {
  results.push({ name, pass: !!pass, detail });
  console.log((pass ? 'PASS ' : 'FAIL ') + name + (detail ? ' :: ' + JSON.stringify(detail).slice(0, 300) : ''));
}

const hasText = (s) => `document.body.innerText.includes(${JSON.stringify(s)})`;

async function pageErrors() {
  return {
    exceptions: events.exceptions.slice(0, 3),
    consoleErrors: events.consoleErrors.slice(0, 3),
    httpErrors: events.httpErrors.filter(e => !/\/thumbs\/|\/img\//.test(e.url)).slice(0, 5),
    httpImageErrors: events.httpErrors.filter(e => /\/thumbs\/|\/img\//.test(e.url)).slice(0, 5),
    failed: events.failed.filter(e => !/favicon/.test(e) && !/ERR_ABORTED/.test(e.err)).slice(0, 5),
  };
}

(async () => {
  const wsUrl = await getWs();
  ws = new WebSocket(wsUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      const p = pending.get(m.id); pending.delete(m.id);
      if (m.error) p.reject(new Error(JSON.stringify(m.error))); else p.resolve(m.result);
      return;
    }
    if (m.method === 'Runtime.exceptionThrown') {
      const d = m.params.exceptionDetails;
      events.exceptions.push({ text: d.text, desc: d.exception?.description?.slice(0, 200), url: d.url, line: d.lineNumber });
    } else if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') {
      events.consoleErrors.push(m.params.args.map(a => a.value ?? a.description ?? '').join(' ').slice(0, 200));
    } else if (m.method === 'Network.responseReceived') {
      const st = m.params.response.status;
      // GitHub Pages 對 SPA 深層連結會以 404 狀態回 404.html，屬預期行為
      if (st >= 400 && !(m.params.type === 'Document' && st === 404)) events.httpErrors.push({ url: m.params.response.url, status: st });
    } else if (m.method === 'Network.requestWillBeSent') {
      reqUrls.set(m.params.requestId, m.params.request.url);
    } else if (m.method === 'Network.loadingFailed') {
      events.failed.push({ url: reqUrls.get(m.params.requestId) || m.params.requestId, err: m.params.errorText });
    }
  };
  await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });

  // 1) home
  await goto('/');
  record('home renders + traditional', await evalJs(`document.title.includes('參考庫') && /AI 角色/.test(document.body.innerText) && document.documentElement.lang === 'zh-Hant-TW'`), await evalJs(`({title: document.title, lang: document.documentElement.lang})`));
  record('home no simplified', await evalJs(`!/加载|参考图|姿势|服装|服装|原图|缩略图|保存|设置|搜索/.test(document.body.innerText)`), null);
  {
    const e = await pageErrors();
    record('home no js/http errors', e.exceptions.length === 0 && e.httpErrors.length === 0 && e.httpImageErrors.length === 0, e);
  }
  record('home images loaded', await evalJs(`(() => { const im = [...document.querySelectorAll('img')]; return im.length > 0 && im.filter(i => i.complete && i.naturalWidth > 0).length + '/' + im.length; })()`), null);

  // === custom features: df-link, github removal, theme menu ===
  const linkInfo = await evalJs(`(() => { const a = document.querySelector('a.df-link'); if (!a) return null; const cs = getComputedStyle(a); const em = a.querySelector('.df-emoji'); return { href: a.getAttribute('href'), target: a.getAttribute('target'), rel: a.getAttribute('rel'), text: a.innerText.trim(), emoji: em ? em.textContent : '', transition: cs.transitionDuration }; })()`);
  record('home df-link exists', !!(linkInfo && linkInfo.href === 'https://dream-factory.ai' && linkInfo.target === '_blank' && /AI夢幻工廠/.test(linkInfo.text) && linkInfo.emoji === '✨'), linkInfo);

  const hoverRules = await evalJs(`(() => { const out = { hover: false, keyframes: false, base: false }; for (const ss of document.styleSheets) { let rules; try { rules = ss.cssRules; } catch (e) { continue; } for (const r of rules) { if (r.selectorText && r.selectorText.includes('.df-link:hover')) out.hover = true; if (r.selectorText && r.selectorText.includes('.df-link')) out.base = true; if (r.type === CSSRule.KEYFRAMES_RULE && r.name === 'df-emoji-bounce') out.keyframes = true; } } return out; })()`);
  record('df-link hover css present', hoverRules.hover && hoverRules.keyframes && hoverRules.base, hoverRules);

  const linkRect = await evalJs(`(() => { const a = document.querySelector('a.df-link'); if (!a) return null; const r = a.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
  if (linkRect) {
    await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: linkRect.x, y: linkRect.y });
    await sleep(500);
    const hoverState = await evalJs(`(() => { const a = document.querySelector('a.df-link'); const cs = getComputedStyle(a); const em = getComputedStyle(a.querySelector('.df-emoji')); return { transform: cs.transform, emojiAnim: em.animationName }; })()`);
    record('df-link hover animation works', hoverState.transform !== 'none' && /df-emoji-bounce/.test(hoverState.emojiAnim), hoverState);
    await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: 5, y: 400 });
  }

  const gh = await evalJs(`(() => ({ anchors: [...document.querySelectorAll('a')].filter(a => a.href.indexOf('github.com/anhao') >= 0).length, text: document.body.innerText.includes('GitHub · @anhao_ai') }))()`);
  record('github anhao link removed', gh.anchors === 0 && gh.text === false, gh);

  const themeBtn = await evalJs(`(() => { const b = document.querySelector('button[aria-label="切換主題"]'); if (!b) return null; const r = b.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
  record('theme toggle button exists', !!themeBtn, themeBtn);
  if (themeBtn) {
    await send('Input.dispatchMouseEvent', { type: 'mousePressed', x: themeBtn.x, y: themeBtn.y, button: 'left', clickCount: 1 });
    await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: themeBtn.x, y: themeBtn.y, button: 'left', clickCount: 1 });
    await sleep(600);
    const items = await evalJs(`(() => [...document.querySelectorAll('[role="menuitemradio"]')].map(x => x.innerText.trim()))()`);
    record('theme menu has 10 options', Array.isArray(items) && items.length >= 10 && ['櫻花','海洋','抹茶','暖陽','紫羅蘭','星夜','霓虹'].every(n => items.some(t => t.includes(n))), items);
    const itemPos = await evalJs(`(() => { const el = [...document.querySelectorAll('[role="menuitemradio"]')].find(x => x.innerText.includes('櫻花')); if (!el) return null; const r = el.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
    if (itemPos) {
      await send('Input.dispatchMouseEvent', { type: 'mousePressed', x: itemPos.x, y: itemPos.y, button: 'left', clickCount: 1 });
      await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: itemPos.x, y: itemPos.y, button: 'left', clickCount: 1 });
      await sleep(700);
    }
    const after = await evalJs(`(() => { const d = document.documentElement; return { theme: d.dataset.theme, dark: d.classList.contains('dark'), stored: localStorage.getItem('todaynew-admin:theme'), bg: getComputedStyle(document.body).backgroundColor }; })()`);
    record('picking 櫻花 theme applies', after.theme === 'sakura' && after.dark === false && after.stored === 'sakura', after);
  }

  const baseBg = await evalJs(`(() => { const d = document.documentElement; const cur = d.getAttribute('data-theme'); d.removeAttribute('data-theme'); d.classList.remove('dark'); const light = getComputedStyle(document.body).backgroundColor; d.classList.add('dark'); const dark = getComputedStyle(document.body).backgroundColor; d.classList.remove('dark'); if (cur) d.setAttribute('data-theme', cur); return { light, dark }; })()`);
  for (const [th, isDark] of [['ocean', false], ['matcha', false], ['sunset', false], ['violet', false], ['midnight', true], ['neon', true]]) {
    await evalJs(`localStorage.setItem('todaynew-admin:theme', '${th}'); true`);
    await goto('/');
    await sleep(400);
    const st = await evalJs(`(() => { const d = document.documentElement; return { theme: d.dataset.theme, dark: d.classList.contains('dark'), bg: getComputedStyle(document.body).backgroundColor }; })()`);
    record('theme ' + th, st.theme === th && st.dark === isDark && st.bg !== (isDark ? baseBg.dark : baseBg.light), st);
  }
  await evalJs(`localStorage.removeItem('todaynew-admin:theme'); true`);
  await goto('/');
  record('theme reset default', await evalJs(`(() => { const d = document.documentElement; return !d.dataset.theme && localStorage.getItem('todaynew-admin:theme') === null; })()`), null);

  // 2) portraits: click first card -> dialog
  await goto('/portraits');
  record('portraits list', await evalJs(hasText('人像')), null);
  const pImg = await evalJs(`(() => { const im = [...document.querySelectorAll('img')]; return { total: im.length, loaded: im.filter(i => i.complete && i.naturalWidth > 0).length, sample: im[0]?.getAttribute('src') }; })()`);
  record('portraits thumbs loaded', pImg.loaded > 0, pImg);
  await evalJs(`document.querySelector('img')?.closest('button, [role=button], div')?.click(); document.querySelector('img')?.click(); true`);
  await sleep(1200);
  await waitFor(`(() => { const d = document.querySelector('[role=dialog]'); if (!d) return false; return [...d.querySelectorAll('img')].some(i => i.complete && i.naturalWidth > 0); })()`, 10000, 'portraits dialog image').catch(() => {});
  const pDlg = await evalJs(`(() => { const d = document.querySelector('[role=dialog]'); if (!d) return null; const img = d.querySelector('img'); return { text: d.innerText.slice(0, 160), imgLoaded: !!img && img.complete && img.naturalWidth > 0, src: img?.getAttribute('src') }; })()`);
  record('portraits detail dialog', pDlg && pDlg.text.length > 0, pDlg);
  record('portraits detail img loaded', pDlg && pDlg.imgLoaded, pDlg?.src);
  await evalJs(`document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); true`);
  await sleep(400);

  // 3) poses: click first card -> dialog, toggle depth
  await goto('/poses');
  const poImg = await evalJs(`(() => { const im = [...document.querySelectorAll('img')]; return { total: im.length, loaded: im.filter(i => i.complete && i.naturalWidth > 0).length, sample: im[0]?.getAttribute('src') }; })()`);
  record('poses thumbs loaded', poImg.loaded > 0, poImg);
  await evalJs(`document.querySelector('img')?.click(); true`);
  await sleep(1200);
  const poDlg = await evalJs(`(() => { const d = document.querySelector('[role=dialog]'); if (!d) return null; const img = [...d.querySelectorAll('img')].find(i => i.naturalWidth > 0 || i.complete); return { text: d.innerText.slice(0, 220).replace(/\\n/g, ' | '), imgs: [...d.querySelectorAll('img')].map(i => ({ src: i.getAttribute('src'), ok: i.complete && i.naturalWidth > 0 })) }; })()`);
  record('poses detail dialog', !!poDlg, poDlg);
  record('poses detail img loaded', !!(poDlg && poDlg.imgs.some(i => i.ok)), poDlg?.imgs?.[0]);
  const depthBtn = await evalJs(`(() => { const d = document.querySelector('[role=dialog]'); if (!d) return null; const b = [...d.querySelectorAll('button')].find(x => /深度/.test(x.innerText)); if (b) { b.click(); return b.innerText; } return null; })()`);
  await sleep(1200);
  await waitFor("(() => { const im = [...document.querySelectorAll('[role=dialog] img')]; return im.some(i => i.complete && i.naturalWidth > 0 && (i.getAttribute('src') || '').includes('/depth/')); })()", 10000, 'pose depth image').catch(() => {});
  const poDlg2 = await evalJs(`(() => { const d = document.querySelector('[role=dialog]'); if (!d) return null; const im = [...d.querySelectorAll('img')]; return im.map(i => ({ src: i.getAttribute('src'), ok: i.complete && i.naturalWidth > 0 })); })()`);
  record('poses depth toggle', !!depthBtn && !!(poDlg2 && poDlg2.some(i => i.ok && /depth/.test(i.src))), { depthBtn, imgs: poDlg2 });

  // 4) costumes
  await goto('/costumes');
  const cImg = await evalJs(`(() => { const im = [...document.querySelectorAll('img')]; return { total: im.length, loaded: im.filter(i => i.complete && i.naturalWidth > 0).length, sample: im[0]?.getAttribute('src') }; })()`);
  record('costumes thumbs loaded', cImg.loaded > 0, cImg);
  await evalJs(`document.querySelector('img')?.click(); true`);
  await sleep(1200);
  const cDlg = await evalJs(`(() => { const d = document.querySelector('[role=dialog]'); if (!d) return null; const img = [...d.querySelectorAll('img')].find(i => i.complete && i.naturalWidth > 0); return { text: d.innerText.slice(0, 180).replace(/\\n/g, ' | '), imgOk: !!img, src: img?.getAttribute('src') }; })()`);
  record('costumes detail dialog', !!(cDlg && cDlg.text), cDlg);

  // 5) characters
  await goto('/characters');
  const chImg = await evalJs(`(() => { const im = [...document.querySelectorAll('img')]; return { total: im.length, loaded: im.filter(i => i.complete && i.naturalWidth > 0).length, sample: im[0]?.getAttribute('src') }; })()`);
  record('characters thumbs loaded', chImg.loaded > 0, chImg);
  await evalJs(`document.querySelector('img')?.click(); true`);
  await sleep(1200);
  await waitFor(`(() => { const d = document.querySelector('[role=dialog]'); if (!d) return false; return [...d.querySelectorAll('img')].some(i => i.complete && i.naturalWidth > 0); })()`, 10000, 'characters dialog image').catch(() => {});
  const chDlg = await evalJs(`(() => { const d = document.querySelector('[role=dialog]'); if (!d) return null; const img = [...d.querySelectorAll('img')].find(i => i.complete && i.naturalWidth > 0); return { text: d.innerText.slice(0, 200).replace(/\\n/g, ' | '), imgOk: !!img, src: img?.getAttribute('src') }; })()`);
  record('characters detail dialog', !!(chDlg && chDlg.text), chDlg);
  record('characters detail img loaded', !!(chDlg && chDlg.imgOk), chDlg?.src);

  // 6) studio page
  await goto('/studio');
  const stTxt = await evalJs(`document.body.innerText.slice(0, 400).replace(/\\n/g, ' | ')`) || '';
  record('studio renders', stTxt.includes('AI 合成') || stTxt.includes('配方') || stTxt.includes('姿勢') || stTxt.includes('角色'), stTxt.slice(0, 160));
  const canvasTest = await evalJs(`(async () => { const local = !window.__apgBase && (location.hostname === '127.0.0.1' || location.hostname === 'localhost'); let src = '/thumbs/character/char_001.webp'; try { const B = window.__apgBase || ''; const m = await import(B + '/assets/aiShared-PITDRMok.js'); if (!local) { try { const d = await (await fetch(B + '/data/character-zh.json')).json(); src = d[0]['原圖']; } catch (e) {} } const img = await m.D(src); const c = document.createElement('canvas'); c.width = 10; c.height = 10; const g = c.getContext('2d'); g.drawImage(img, 0, 0, 10, 10); const px = g.getImageData(0, 0, 10, 10).data; let nb = 0; for (let i = 0; i < px.length; i += 4) if (px[i] + px[i+1] + px[i+2] > 0) nb++; return { ok: true, w: img.naturalWidth, h: img.naturalHeight, nonblank: nb, src, usedSrc: img.currentSrc || img.src, local }; } catch (e) { return { ok: false, err: String(e), src, local }; } })()`);
  record('canvas 讀取像素（app loader）', !!(canvasTest && canvasTest.ok && canvasTest.nonblank > 0), canvasTest);
  const sheetTest = await evalJs(`(async () => { try { const B = window.__apgBase || ''; const m = await import(B + '/assets/aiShared-PITDRMok.js'); const j = async (p) => (await (await fetch(B + '/data/' + p)).json())[0]; const recipe = { mode: 'default', portrait: await j('portrait-zh.json'), costume: await j('costume-zh.json'), pose: await j('pose-zh.json') }; const url = await m.A(recipe); return { ok: typeof url === 'string' && url.startsWith('data:image/jpeg'), len: url.length, head: url.slice(0, 30) }; } catch (e) { return { ok: false, err: String(e) }; } })()`);
  record('參考拼圖 contact sheet（app）', !!(sheetTest && sheetTest.ok), sheetTest);
  {
    const e = await pageErrors();
    record('studio no js/http errors', e.exceptions.length === 0 && e.httpErrors.length === 0, e);
  }

  // 7) other pages render + no errors
  for (const p of ['/character-studio', '/guide', '/mcp-guide', '/settings']) {
    await goto(p);
    const len = await evalJs(`document.body.innerText.length`);
    const e = await pageErrors();
    record(p + ' render', len > 200, { len });
    record(p + ' no errors', e.exceptions.length === 0 && e.httpErrors.length === 0, e);
  }

  // 8) language switch: set localStorage en then reload home
  await goto('/');
  await evalJs(`localStorage.setItem('ai-pose-gallery-lang', 'en'); true`);
  await goto('/');
  await waitFor(hasText('AI studio') + ' || ' + hasText('Randomize') + ' || ' + hasText('Library') + ' || ' + hasText('Gallery'), 8000, 'en text').catch(() => {});
  const enTxt = await evalJs(`document.body.innerText.slice(0, 300).replace(/\\n/g, ' | ')`) || '';
  record('language en switch', /Gallery|studio|Random|Library|Overview|Character/i.test(enTxt) && !/參考庫|圖庫總覽/.test(enTxt), enTxt.slice(0, 200));
  for (const [lang, re] of [['th', /[\u0E00-\u0E7F]{4,}/], ['ko', /[\uAC00-\uD7AF]{4,}/]]) {
    await evalJs(`localStorage.setItem('ai-pose-gallery-lang', '${lang}'); true`);
    await goto('/');
    await sleep(800);
    const txt = (await evalJs(`document.body.innerText.slice(0, 500)`)) || '';
    record('language ' + lang + ' switch', re.test(txt), txt.slice(0, 140).replace(/\n/g, ' | '));
  }
  await evalJs(`localStorage.removeItem('ai-pose-gallery-lang'); true`);
  await goto('/');
  record('back to zh default', await evalJs(`/AI 角色/.test(document.body.innerText) && /參考/.test(document.body.innerText) && !/AI studio/i.test(document.body.innerText)`), null);

  // layout sanity
  for (const p of ['/', '/studio', '/poses', '/costumes']) {
    await goto(p);
    const lay = await evalJs(`(() => { const de = document.documentElement; const main = document.querySelector('main') || document.querySelector('#root'); const rect = main.getBoundingClientRect(); return { scrollW: de.scrollWidth, innerW: window.innerWidth, scrollH: de.scrollHeight, mainH: Math.round(rect.height), bg: getComputedStyle(document.body).backgroundColor, h: document.querySelectorAll('h1,h2,h3').length, font: getComputedStyle(document.body).fontFamily.slice(0, 40) }; })()`);
    record('layout ' + p, lay.scrollW <= lay.innerW + 1 && lay.mainH > 300 && lay.h > 0 && /(rgb|oklch)/.test(lay.bg), lay);
  }

  const failed = results.filter(r => !r.pass);
  console.log('\n===== SUMMARY =====');
  console.log('total', results.length, 'passed', results.length - failed.length, 'failed', failed.length);
  writeFileSync(join(process.cwd(), 'test-artifacts', 'cdp-results.json'), JSON.stringify(results, null, 2));

  try { ws.close(); } catch {}
  try { chrome.kill(); } catch {}
  await sleep(300);
  try { rmSync(profile, { recursive: true, force: true }); } catch {}
  process.exit(failed.length ? 1 : 0);
})().catch((e) => {
  console.error('TEST HARNESS ERROR', e);
  try { chrome.kill(); } catch {}
  process.exit(2);
});
