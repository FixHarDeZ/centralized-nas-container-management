// Storage on chips that is no M.2 stick: the lid lifts off, the memory fills up cell by cell while the capacity counts up, then the data runs
// through the controller and out of the plug. One inside, four bodies: a 2.5" drive, a USB stick, a microSD, an SD card.
// spec.facts: {gb (1 TB = 1000), body "box" | "stick" | "microsd" | "sd", plugs "a" | "c" | "ac" (stick), read_mbs | null, colour, name, link}. How many
// chips are inside, or which, is not on a listing: one block is drawn and no count is named. No brand print on the lid.
import { tex, rnd, cl, lerp, seg, fade, out, mesh, camera, steel, matte, glowTex } from './lib.js';
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, body = f.body, size = g => g >= 1000 && g % 1000 === 0 ? `${g / 1000} TB` : `${Math.round(g)} GB`;
  k.floor.position.y = -.75;
  // x runs along the product, the plug is at +x. L, D = half length and depth, H = wall height; mem = [x0, x1, half depth] of the memory, cx = the controller
  const S = {
    box: { L: 1.75, D: 1.22, H: .26, r: .1, mem: [-1.35, .3, .82], cx: .88, cs: .56, cy: 0, yaw: [.3, .52], far: 1.18, text: [1.9, 1.3], art: 1 },
    stick: { L: 1.75, D: .56, H: .3, r: .2, mem: [-1.3, .45, .4], cx: 1.02, cs: .5, cy: 0, yaw: [.62, .84], far: 1.1, text: [1.6, .62], art: 1 },
    microsd: { L: 1.7, D: 1.22, H: .12, r: .14, mem: [-1.4, .12, .92], cx: .68, cs: .46, cy: .3, yaw: [.3, .52], far: 1.16, text: [2.2, 1.3], art: 0 },
    sd: { L: 1.7, D: 1.27, H: .18, r: .1, mem: [-1.35, .25, .92], cx: .8, cs: .5, cy: 0, yaw: [.3, .52], far: 1.18, text: [2.2, 1.4], art: 0 },
  }[body], { L, D, H, r } = S, card = body === 'microsd' || body === 'sd';
  const skin = { white: '#e4e7ec', blue: '#1f56b8', red: '#b3202b', pink: '#e59ab4', green: '#2d7a55', purple: '#6a4aa8', gray: '#7d848f', beige: '#d9cbb0', orange: '#e0722a', yellow: '#e2b935' }[f.colour] || '#23272f';
  const round = (w, d, q, P = T.Shape) => { const p = new P(), x = w / 2, y = d / 2; p.moveTo(-x + q, -y); p.lineTo(x - q, -y); p.absarc(x - q, -y + q, q, -Math.PI / 2, 0); p.lineTo(x, y - q); p.absarc(x - q, y - q, q, 0, Math.PI / 2); p.lineTo(-x + q, y); p.absarc(-x + q, y - q, q, Math.PI / 2, Math.PI); p.lineTo(-x, -y + q); p.absarc(-x + q, -y + q, q, Math.PI, Math.PI * 1.5); return p; };
  // outline seen from above, shape y = world -z. microSD: a step and a notch on one side; SD: one cut corner; `e` = how far inside the edge
  const line = (e, P = T.Shape) => { const x = L - e, y = D - e; if (!card) return round(2 * x, 2 * y, Math.max(.03, r - e), P);
    const p = new P(), pts = body === 'sd' ? [[-x, -y], [x, -y], [x, y - .42], [x - .42, y], [-x, y]] : [[-x, -y], [x, -y], [x, y - .3], [x - .95, y - .3], [x - 1.2, y], [x - 1.5, y], [x - 1.58, y - .13], [x - 1.8, y - .13], [x - 1.88, y], [-x, y]];
    pts.forEach(([a, b], i) => i ? p.lineTo(a, b) : p.moveTo(a, b)); p.closePath(); return p; };
  const slab = (shape, h, mat, parent, y, bevel = 0) => { const m = mesh(new T.ExtrudeGeometry(shape, { depth: h, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 3, curveSegments: 30 }), mat, parent, 0, y); m.rotation.x = -Math.PI / 2; return m; };
  const dev = new T.Group(); s.add(dev);
  const shell = new T.MeshStandardMaterial({ color: skin, roughness: .4, metalness: card ? .05 : .45 });
  slab(line(0), .04, shell, dev, -.04); { const w = line(0); w.holes.push(line(card ? .05 : .08, T.Path)); slab(w, H, shell, dev, 0); }
  // the board
  const board = slab(line(card ? .06 : .12), .03, matte('#10241f', .5), dev, .005);
  const traces = tex(1200, 760, (g, w, h) => { g.fillStyle = '#12302a'; g.fillRect(0, 0, w, h); for (let i = 0; i < 240; i++) { g.strokeStyle = rnd() < .5 ? '#1f5246' : '#0b1f1a'; g.lineWidth = 2; let x = rnd() * w, y = rnd() * h; g.beginPath(); g.moveTo(x, y); for (let q = 0; q < 3; q++) { const d = 20 + rnd() * 70, a = Math.round(rnd() * 8) * Math.PI / 4; x += Math.cos(a) * d; y += Math.sin(a) * d; g.lineTo(x, y); } g.stroke(); } });
  { const m = mesh(new T.PlaneGeometry(2 * L - (card ? 1.0 : .5), 2 * D - (card ? .5 : .4)), new T.MeshStandardMaterial({ map: traces, roughness: .45, metalness: .15 }), dev, card ? -.32 : 0, .037); m.rotation.x = -Math.PI / 2; m.castShadow = false; }
  // the plug(s): `gold` lights up when the data goes out, `exit` = where it leaves
  const gold = new T.MeshStandardMaterial({ color: '#f0b954', roughness: .25, metalness: 1, emissive: k.hot, emissiveIntensity: 0 }), tin = steel('#c3c8d1', .28, .95), dark = matte('#0d0e12', .6), y0 = H / 2;
  const plugA = (g, x) => { const w = .7, z = .62, h = .24; for (const [sx, sy, sz, py, pz] of [[w, .025, z, h / 2, 0], [w, .025, z, -h / 2, 0], [w, h, .025, 0, z / 2], [w, h, .025, 0, -z / 2]]) mesh(new T.BoxGeometry(sx, sy, sz), tin, g, x + w / 2, y0 + py, pz);
    for (const q of [-.15, .15]) mesh(new T.BoxGeometry(.13, .006, .13), dark, g, x + .34, y0 + h / 2 + .014, q); mesh(new T.BoxGeometry(w - .06, .09, z - .06), matte('#e9ecf1', .5), g, x + w / 2 - .04, y0 - .06, 0);
    for (let i = 0; i < 4; i++) mesh(new T.BoxGeometry(.34, .012, .07), gold, g, x + w - .26, y0 - .01, -.21 + i * .14); return x + w; };
  const plugC = (g, x, dir) => { const m = slab(round(.42, .2, .098), .34, tin, g, 0); m.rotation.set(0, dir * Math.PI / 2, 0); m.position.set(x, y0, 0); const c = slab(round(.34, .13, .064), .006, dark, g, 0); c.rotation.set(0, dir * Math.PI / 2, 0); c.position.set(x + dir * .341, y0, 0); mesh(new T.BoxGeometry(.012, .04, .24), gold, g, x + dir * .35, y0, 0); return x + dir * .34; };
  let exit = L;
  if (body === 'stick') { exit = (f.plugs === 'c' ? plugC(dev, L, 1) : plugA(dev, L)); if (f.plugs === 'ac') plugC(dev, -L, -1); }
  else if (body === 'box') { mesh(new T.BoxGeometry(.26, .12, 1.5), matte('#101216', .5), dev, L - .1, .1, 0); for (let i = 0; i < 23; i++) if (i !== 7) mesh(new T.BoxGeometry(.16, .012, .036), gold, dev, L - .04, .168, -.66 + i * .06); }
  else { const n = 8, wz = body === 'sd' ? .22 : .19; for (let i = 0; i < n; i++) { const z = -D + .26 + i * wz * 1.32; if (z > D - .5 && body === 'microsd' || z > D - .3) break; mesh(new T.BoxGeometry(.4, .014, wz), gold, dev, L - .34, .045, -z); } }
  for (let i = 0; i < (card ? 6 : 12); i++) mesh(new T.BoxGeometry(.06, .045, .04), steel(i % 3 ? '#b79a78' : '#5b6068', .5, .3), dev, S.cx + (card ? -.1 : .02) + (i % 6) * .075 - .2, .06, (i < 6 ? 1 : -1) * (S.cs / 2 + .09) + S.cy);
  const ctrl = mesh(new T.RoundedBoxGeometry(S.cs, .07, S.cs, 3, .02), new T.MeshStandardMaterial({ color: '#1b1e25', roughness: .35, metalness: .4, emissive: k.c2, emissiveIntensity: 0 }), dev, S.cx, .075, S.cy);
  const rim = mesh(new T.RingGeometry(S.cs * .28, S.cs * .34, 4), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, side: T.DoubleSide }), dev, S.cx, .113, S.cy); rim.rotation.set(-Math.PI / 2, 0, Math.PI / 4); rim.castShadow = false;
  // the memory: a dark case that turns clear, and the cells in it
  const [X0, X1, MZ] = S.mem, CW = X1 - X0, mh = Math.min(.17, H - .02), pack = mesh(new T.RoundedBoxGeometry(CW + .06, mh, 2 * MZ + .06, 3, .025), new T.MeshStandardMaterial({ color: '#16181e', roughness: .4, metalness: .3, transparent: true, depthWrite: false }), dev, (X0 + X1) / 2, .04 + mh / 2, 0); pack.castShadow = false;
  const nx = 18, nz = Math.max(6, Math.round(MZ * 11)), ny = 3, N = nx * nz * ny, cells = new T.InstancedMesh(new T.BoxGeometry(CW / nx * .74, mh / 5, 2 * MZ / nz * .72), new T.MeshBasicMaterial({ toneMapped: false }), N), at = [], m4 = new T.Matrix4(), col = new T.Color(), off = new T.Color('#1a2433'), lo = new T.Color(k.c1), hi = new T.Color(k.hot);
  for (let x = 0, n = 0; x < nx; x++) for (let y = 0; y < ny; y++) for (let z = 0; z < nz; z++) at.push([n++, X0 + (x + .5) * CW / nx, .04 + mh * (.2 + y * .3), (z - (nz - 1) / 2) * 2 * MZ / nz, (x + rnd() * 2.2) / (nx + 1.2), rnd()]);
  cells.frustumCulled = false; dev.add(cells);
  // data on its way out: memory -> controller -> plug
  const lanes = 5, run = 5, reach = body === 'stick' ? .5 : .75, half = body === 'stick' ? .2 : .5, bits = Array.from({ length: lanes * run }, (_, i) => { const b = mesh(new T.BoxGeometry(.18, .035, .045), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, depthWrite: false, toneMapped: false }), dev); b.castShadow = false; return [b, i % lanes, Math.floor(i / lanes) / run + (i % lanes) * .37 % 1 / run]; });
  const halo = mesh(new T.PlaneGeometry(2 * L + 1.4, 2 * D + 1.6), new T.MeshBasicMaterial({ map: glowTex(), color: k.c2, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), dev, -.3, -.06, 0); halo.rotation.x = -Math.PI / 2; halo.castShadow = false;
  // the lid, in its own group in the scene so that it rises straight up. Its print = the kind and the size, nothing else
  const lid = new T.Group(); s.add(lid); const clear = (o) => new T.MeshStandardMaterial({ transparent: true, ...o });
  slab(line(card ? 0 : .02), card ? .03 : .05, clear({ color: skin, roughness: .38, metalness: card ? .05 : .45 }), lid, H, card ? 0 : .02);
  let print; { const [tw, td] = S.text, light = ['white', 'beige', 'yellow', 'pink'].includes(f.colour), ink = card && light ? '#14161b' : '#fff', art = tex(1200, Math.round(1200 * td / tw), (g, w, h) => { if (S.art) { const q = g.createLinearGradient(0, 0, w, 0); q.addColorStop(0, '#2a2f38'); q.addColorStop(1, '#14161b'); g.fillStyle = q; g.fillRect(0, 0, w, h); g.fillStyle = k.c2; g.fillRect(0, h - 24, w, 24); }
      const fs = Math.min(h * .3, 230), name = f.name === 'แฟลชไดรฟ์' ? 'USB' : f.name; g.fillStyle = ink; g.font = `${fs}px Fred`; g.fillText(name, 70, h * .42); g.font = `${fs * 1.1}px Fred`; g.textAlign = 'right'; g.fillText(size(f.gb), w - 70, h * .84); });
    print = mesh(new T.PlaneGeometry(tw, td), clear({ map: art, roughness: .5, metalness: .1 }), lid, card ? -.3 : -.05, H + (card ? .034 : .075)); print.rotation.x = -Math.PI / 2; print.castShadow = false; }
  const last = B.read || END, z = S.far, P = a => a.map(v => v * z), go = camera(cam, [[0, P([-1.0, 7.6, 9.6]), [0, .1, 0]], [B.fill, P([-.4, 8.8, 7.9]), [0, 0, 0]], [last, P([.1, 8.8, 7.4]), [.05, 0, 0]], [END + .01, P([.7, 8.2, 7.6]), [body === 'stick' ? .1 : .2, 0, 0]]]);
  const open = Math.min(.3, B.fill * .2), done = Math.max(open + .6, B.fill - .05), step = f.gb < 200 ? 1 : 10;
  return t => { go(t);
    const yaw = lerp(S.yaw[0], S.yaw[1], seg(t, 0, B.fill, out)) + Math.sin(t * .8) * .02, bob = Math.sin(t * 1.3) * .02; dev.rotation.y = lid.rotation.y = yaw; dev.position.y = bob;
    const u = seg(t, open, done); lid.position.set(0, bob + u * 2.2, -u * 1.2); lid.rotation.x = u * .3; lid.visible = u < .98; lid.children.forEach(m => { m.material.opacity = 1 - cl((u - .15) / (m === print ? .25 : .55)); m.castShadow = u < .5; });
    const lv = seg(t, B.fill, B.fill + .95, out) * 1.06, go_out = B.read ? seg(t, B.read, B.read + .25) : 0;
    pack.material.opacity = lerp(1, .14, seg(t, B.fill - .3, B.fill + .1)); cells.visible = t > B.fill - .3;
    for (const [i, x, y, z, th, q] of at) { m4.makeTranslation(x, y, z); cells.setMatrixAt(i, m4); const on = cl((lv - th) * 12); col.copy(off).lerp(lo, on).lerp(hi, on * cl(.35 + .3 * Math.sin(t * 5 + q * 30) + .5 * Math.max(0, 1 - Math.abs(lv - th) * 9) + go_out * .25 * Math.sin(t * 16 - x * 6))); cells.setColorAt(i, col); }
    cells.instanceMatrix.needsUpdate = true; cells.instanceColor.needsUpdate = true;
    halo.material.opacity = cl(lv) * .3; ctrl.material.emissiveIntensity = go_out * (.55 + .25 * Math.sin(t * 13)); rim.material.opacity = go_out; gold.emissiveIntensity = go_out * (.7 + .3 * Math.sin(t * 15));
    for (const [b, lane, ph] of bits) { const u = (t * .95 + ph) % 1, x = lerp(X1 - .4, exit + reach, u), near = cl(1 - Math.abs(x - S.cx) / .6); b.position.set(x, body === 'stick' && x > L ? y0 + .17 : Math.max(.15, mh + .06), lerp((lane - (lanes - 1) / 2) / ((lanes - 1) / 2) * half, S.cy + (lane - (lanes - 1) / 2) * .06, near)); b.material.opacity = go_out * Math.min(cl(u * 8), cl((1 - u) * 4)); b.visible = go_out > 0; }
    dev.updateMatrixWorld(true);
    if (t < B.fill) k.title('เปิดดูข้างใน', f.name, fade(t, 0, B.fill, .15));
    else if (t < last) { const v = f.gb * seg(t, B.fill, B.fill + .85, out); k.title('ความจุ', v > f.gb * .995 ? size(f.gb) : `${(Math.round(v / step) * step).toLocaleString('en-US')} GB`, fade(t, B.fill, last === END ? 99 : last, .15)); }
    else if (f.read_mbs) k.title('ความเร็วสูงสุดตามสเปกร้าน', `${Math.round(f.read_mbs * seg(t, B.read, B.read + .6, out)).toLocaleString('en-US')} MB/s`, fade(t, B.read, 99, .15));
    else k.title('ส่งข้อมูลผ่าน', f.link, fade(t, B.read, 99, .15));
    const V = (x, y, z) => new T.Vector3(x, y, z);
    k.label('ชิปเก็บข้อมูล', dev, V(lerp(X0, X1, .4), .2, -MZ * .5), 190, 400, fade(t, B.fill + .3, last)); k.label('ชิปควบคุม', dev, V(S.cx, .12, S.cy + S.cs * .3), 520, 610, fade(t, B.fill + .5, last));
    if (B.read) k.label(body === 'stick' ? 'หัว USB' : card ? 'หน้าสัมผัส' : `ขั้วต่อ${f.link === 'SATA' ? '<small>SATA</small>' : ''}`, dev, body === 'stick' ? V(exit - .25, y0 + .12, .2) : V(L - .15, .16, D * .45), 520, 610, fade(t, B.read + .2, 99));
  };
}
