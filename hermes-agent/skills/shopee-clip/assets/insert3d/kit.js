// Shared stage of the 5-6 s 3D insert: 720x1280, one deterministic function renderAt(t). A template (chip.js, psu.js,
// powerbank.js, ssd.js, monitor.js, charger.js, gpu.js, hdd.js, flash.js, tool.js, fan.js, handfan.js, mainboard.js, pcset.js, turbine.js, watch.js, handheld.js, notebook.js) exports build(kit, spec) and gets back render(t). Times come from spec.beats (seconds into the insert).
import * as T from './three.min.js';
import { W, H, cl, lerp, io, rnd, tex } from './lib.js';
const $ = q => document.querySelector(q);

const THEMES = { red: ['#ffb23e', '#0b0406', '#ff2a14', '#ff9a2e'], blue: ['#5fd0ff', '#03060d', '#1456ff', '#27b7ff'], green: ['#8dff7a', '#030a06', '#0fbf55', '#b5ff3a'] };

function stage(theme) {
  const [hot, bg, c1, c2] = THEMES[theme] || THEMES.red;
  document.documentElement.style.setProperty('--hot', hot);
  const r = new T.WebGLRenderer({ canvas: $('#c'), antialias: true, preserveDrawingBuffer: true });
  r.setSize(W, H, false); r.shadowMap.enabled = true; r.shadowMap.type = T.PCFSoftShadowMap; r.toneMapping = T.NeutralToneMapping;
  const s = new T.Scene(); s.background = new T.Color(bg); s.fog = new T.Fog(bg, 11, 26);
  s.environment = new T.PMREMGenerator(r).fromScene(new T.RoomEnvironment(), .03).texture; s.environmentIntensity = .5;
  const cam = new T.PerspectiveCamera(33, W / H, .1, 100);
  cam.setViewOffset(W, H, 24, 128, W, H);          // what it looks at lands at x 336, y 512: the middle of the free area
  const key = new T.SpotLight('#fff0dc', 190, 30, .6, .7, 1.7); key.position.set(4, 8.5, 5); key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024); key.shadow.bias = -.0004; key.shadow.normalBias = .02; key.shadow.radius = 5; s.add(key, key.target);
  for (const [c, x, z] of [[c1, -5, -3.4], [c2, 5, -4]]) { const p = new T.PointLight(c, 75, 18, 1.8); p.position.set(x, 2.4, z); s.add(p); }
  const map = tex(1024, 1024, (g, w) => { g.fillStyle = '#0d0b0f'; g.fillRect(0, 0, w, w); for (let i = 0; i < 170; i++) { g.strokeStyle = rnd() < .14 ? c1 + '88' : '#25202a'; g.lineWidth = 2; let x = rnd() * w, y = rnd() * w; g.beginPath(); g.moveTo(x, y); for (let k = 0; k < 4; k++) { const d = 30 + rnd() * 100, a = Math.round(rnd() * 8) * Math.PI / 4; x += Math.cos(a) * d; y += Math.sin(a) * d; g.lineTo(x, y); } g.stroke(); } });
  const floor = new T.Mesh(new T.PlaneGeometry(26, 26), new T.MeshStandardMaterial({ map, roughness: .42, metalness: .5 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; s.add(floor);
  return { r, s, cam, key, floor, hot, c1, c2 };
}

const spec = await (await fetch('/spec.json')).json();
const st = stage(spec.theme);
const kit = { T, ...st,
  title(small, big, o) { const e = $('#title'); e.style.opacity = o; e.style.transform = `translateY(${(1 - o) * 18}px)`; e.innerHTML = `<i>${small}</i><b class="${big.length > 11 ? 's' : ''}">${big}</b>`; },
  // label at (x, y) = its centre, clamped to the free area; a line runs to the 3D point (none for p = null)
  label(html, obj, p, x, y, o) { if (o <= .01) return; const v = p ? obj.localToWorld(p.clone()).project(st.cam) : { x: 0, y: 0 }, px = (v.x + 1) / 2 * W, py = (1 - v.y) / 2 * H;
    const d = document.createElement('div'); d.className = 'lab'; d.innerHTML = html; d.style.opacity = o; $('#labs').append(d);
    const w = d.offsetWidth / 2, h = d.offsetHeight / 2; x = cl(x, 80 + w, 592 - w); y = cl(y, 336 + h, 640 - h); d.style.left = x - w + 'px'; d.style.top = y - h + 'px';
    if (!p) return;
    const ey = py > y + h ? y + h : py < y - h ? y - h : y, ex = ey === y ? x + (px > x ? w : -w) : x;
    $('#lines').innerHTML += `<line x1="${ex}" y1="${ey}" x2="${px}" y2="${py}" stroke="${st.hot}" stroke-width="3" opacity="${o}"/><circle cx="${px}" cy="${py}" r="7" fill="${st.hot}" opacity="${o}"/>`; },
};
await document.fonts.load('40px Fred'); await document.fonts.load('40px Mali', 'ก');
const render = (await import(`./${spec.template}.js`)).build(kit, spec);
window.renderAt = t => { $('#labs').innerHTML = $('#lines').innerHTML = ''; render(t); st.r.render(st.s, st.cam); };
// the text boxes of a frame, for the layout test: every one inside the safe box, none in the subtitle band
window.boxes = () => [...document.querySelectorAll('#title b,#title i,#sim,.lab')].filter(e => +getComputedStyle(e.closest('#title') || e).opacity > .3 && e.textContent.trim()).map(e => { const R = document.createRange(); R.selectNodeContents(e); const b = e.closest('#title') ? R.getBoundingClientRect() : e.getBoundingClientRect(); return [e.textContent, Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)]; });
window.ready = true;
