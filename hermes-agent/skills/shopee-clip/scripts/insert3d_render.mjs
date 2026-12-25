// Frames of a 3D insert: headless Chrome over plain CDP (node's own WebSocket, nothing to install).
//   node insert3d_render.mjs [--fresh] <chrome> <assets/insert3d> <fonts dir> <spec.json> <frames dir> [t,t,… = only these seconds, to look at]
// Writes f00000.jpg … and skips the ones already there, so a killed run goes on where it stopped. --fresh = take this renderer's own
// frames (f00000.jpg, t1.60.jpg) out of <frames dir> first: after an edit of the scene, no rm by hand. A text box outside the safe box
// or in the subtitle band, or a page error, ends it with exit 3 / 4 before the frames are used.
import { spawn } from 'node:child_process'; import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os';
const args = process.argv.slice(2), fresh = args.includes('--fresh');
const [chrome, assets, fonts, specFile, dir, only] = args.filter(a => a !== '--fresh'), spec = JSON.parse(fs.readFileSync(specFile, 'utf8'));
if (fresh && fs.existsSync(dir)) for (const f of fs.readdirSync(dir)) if (/^(?:f\d{5}|t\d+\.\d\d)\.jpg(?:\.tmp)?$/.test(f)) fs.unlinkSync(path.join(dir, f));
const mime = { '.js': 'text/javascript', '.html': 'text/html; charset=utf-8', '.ttf': 'font/ttf', '.json': 'application/json' };
const srv = http.createServer((q, s) => { const p = path.basename(q.url.split('?')[0]) || 'index.html', f = q.url.startsWith('/spec.json') ? specFile : path.join(q.url.startsWith('/fonts/') ? fonts : assets, p);
  if (!fs.existsSync(f)) { s.writeHead(404); return s.end(); } s.writeHead(200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(s); }).listen(0, '127.0.0.1');
// its own throwaway profile: flow_chrome.py only ever touches the Flow profile
const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'insert3d-'));
const soft = process.platform === 'linux' ? ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-dev-shm-usage'] : [];
const c = spawn(chrome, ['--headless', '--hide-scrollbars', '--mute-audio', '--no-first-run', ...soft, '--remote-debugging-port=0', `--user-data-dir=${prof}`, '--window-size=720,1280', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
let ended = false;
const end = (code, msg) => { if (ended) return; ended = true; if (msg) console.error(msg); srv.close(); c.once('exit', () => { fs.rmSync(prof, { recursive: true, force: true }); process.exit(code); }); c.kill(); setTimeout(() => { c.kill('SIGKILL'); process.exit(code); }, 4000); };
for (const s of ['SIGTERM', 'SIGINT', 'SIGHUP']) process.on(s, () => end(143));
const wsUrl = await new Promise((ok, no) => { c.stderr.on('data', d => { const m = /ws:\/\/\S+/.exec(d); if (m) ok(m[0]); }); c.on('exit', n => no(new Error(`chrome ended (${n})`))); setTimeout(() => no(new Error('chrome did not start in 40 s')), 40000).unref(); }).catch(e => { end(4, e.message); return null; });
if (wsUrl) try {
  const page = (await (await fetch(`http://127.0.0.1:${new URL(wsUrl).port}/json`)).json()).find(t => t.type === 'page');
  const w = new WebSocket(page.webSocketDebuggerUrl); await new Promise(r => { w.onopen = r; }); let id = 0; const wait = {}, errors = [];
  w.onmessage = e => { const m = JSON.parse(e.data); if (wait[m.id]) { wait[m.id](m.result || { error: m.error }); delete wait[m.id]; } else if (m.method === 'Runtime.exceptionThrown') errors.push((m.params.exceptionDetails.exception || {}).description || m.params.exceptionDetails.text); };
  const send = (method, params = {}) => new Promise(r => { wait[++id] = r; w.send(JSON.stringify({ id, method, params })); });
  const run = async x => { const r = await send('Runtime.evaluate', { expression: x, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error((r.exceptionDetails.exception || {}).description || r.exceptionDetails.text); return (r.result || {}).value; };
  await send('Runtime.enable'); await send('Emulation.setDeviceMetricsOverride', { width: 720, height: 1280, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url: `http://127.0.0.1:${srv.address().port}/index.html` });
  for (let i = 0; !(await run('!!window.ready')); i++) { const bad = await run('window.bad') || errors[0]; if (bad || i > 200) throw new Error(bad || 'the scene was not ready in 40 s'); await new Promise(r => setTimeout(r, 200)); }
  const n = Math.round(spec.dur * spec.fps), times = only ? only.split(',').map(t => [+t, `t${(+t).toFixed(2)}.jpg`]) : Array.from({ length: n }, (_, i) => [i / spec.fps, `f${String(i).padStart(5, '0')}.jpg`]);
  fs.mkdirSync(dir, { recursive: true });
  for (const [t, name] of times) { const f = path.join(dir, name); if (fs.existsSync(f)) continue;
    await run(`renderAt(${t})`);
    for (const [txt, x0, y0, x1, y1] of await run('boxes()')) if (x0 < 78 || x1 > 594 || y0 < 190 || y1 > 700) throw Object.assign(new Error(`LAYOUT: '${txt}' at ${t.toFixed(2)} s sits at x ${x0}-${x1}, y ${y0}-${y1}, outside x 80-592 / y 192-700`), { code: 3 });
    const shot = await send('Page.captureScreenshot', { format: 'jpeg', quality: 93 }); if (!shot.data) throw new Error('no picture from chrome');
    fs.writeFileSync(f + '.tmp', Buffer.from(shot.data, 'base64')); fs.renameSync(f + '.tmp', f); }
  end(0);
} catch (e) { end(e.code === 3 ? 3 : 4, e.message); }
