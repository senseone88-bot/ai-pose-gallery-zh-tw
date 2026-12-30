// 線上跨域修正版視覺驗證：/studio 首屏截圖 + 參考拼圖（contact sheet）實際輸出圖
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const BASE = process.env.BASE || 'https://ai-pose-gallery-cors.space.mcode.io';
const OUT = process.env.OUT || 'test-artifacts';
const PORT = 9345;
const profile = mkdtempSync(join(tmpdir(), 'pgshot_'));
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
async function goto(path) {
  await send('Page.navigate', { url: BASE + path });
  await sleep(500);
  for (let i = 0; i < 80; i++) {
    try {
      if (await evalJs(`document.readyState === 'complete' && !!document.querySelector('#root') && document.querySelector('#root').children.length > 0`)) break;
    } catch {}
    await sleep(250);
  }
  await sleep(1500);
}
async function shot(file) {
  const r = await send('Page.captureScreenshot', { format: 'jpeg', quality: 60 });
  writeFileSync(file, Buffer.from(r.data, 'base64'));
}

ws = new WebSocket(await getWs());
await new Promise(r => ws.addEventListener('open', r));
ws.addEventListener('message', (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id).resolve(m.result); pending.delete(m.id); }
});
await send('Page.enable');
await send('Runtime.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false });

await goto('/');
await shot(join(OUT, 'cors-home.jpg'));
await goto('/studio');
await shot(join(OUT, 'cors-studio.jpg'));

const sheet = await evalJs(`(async () => { const B = window.__apgBase || ''; const m = await import(B + '/assets/aiShared-PITDRMok.js'); const j = async (p) => (await (await fetch(B + '/data/' + p)).json())[0]; const recipe = { mode: 'default', portrait: await j('portrait-zh.json'), costume: await j('costume-zh.json'), pose: await j('pose-zh.json') }; const url = await m.A(recipe); return { url, info: { portrait: recipe.portrait['\u6a19\u984c'], costume: recipe.costume['\u670d\u88dd\u540d\u7a31'], pose: recipe.pose['\u59ff\u52e2\u540d\u7a31'] } }; })()`);
const b64 = sheet.url.split(',')[1];
writeFileSync(join(OUT, 'cors-sheet.jpg'), Buffer.from(b64, 'base64'));
console.log(JSON.stringify({ sheetBytes: Buffer.from(b64, 'base64').length, info: sheet.info }));

// 把拼圖直接顯示在頁面上再截一張，模擬「參考拼圖」彈窗
await evalJs(`(() => { const o = document.createElement('div'); o.id = 'sheet-overlay'; o.style.cssText = 'position:fixed;inset:0;z-index:99999;background:#111318;display:flex;align-items:center;justify-content:center;padding:24px'; const i = new Image(); i.src = ${JSON.stringify(sheet.url)}; i.style.cssText = 'max-width:100%;max-height:100%'; o.appendChild(i); document.body.appendChild(o); return true; })()`);
await sleep(800);
await shot(join(OUT, 'cors-sheet-overlay.jpg'));

ws.close();
chrome.kill();
process.exit(0);
