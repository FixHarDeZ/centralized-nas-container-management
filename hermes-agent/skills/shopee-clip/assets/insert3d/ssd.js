// M.2 NVMe SSD: the sticker peels off, the memory fills up cell by cell, the data runs through the controller to the gold contacts.
// spec.facts: {gb (1 TB = 1000), pcie "4.0" | "", read_mbs | null}. How many memory chips sit on the board, or a DRAM chip, is not on a
// listing: one memory block is drawn and no count is named.
import { tex, rnd, cl, lerp, seg, fade, out, mesh, camera, steel, matte, glowTex } from './lib.js';
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, size = g => g >= 1000 && g % 1000 === 0 ? `${g / 1000} TB` : `${Math.round(g)} GB`;
  k.floor.position.y = -.75;
  // x runs along the board (contacts at +x, screw hole at -x), 22 x 80 mm = 1.21 x 4.4
  const L = 2.2, Z = .605, ssd = new T.Group(); s.add(ssd); ssd.position.set(.2, .25, .62);
  { const p = new T.Shape(); p.moveTo(-L, -Z); p.lineTo(L, -Z); p.lineTo(L, .3); p.lineTo(L - .2, .3); p.lineTo(L - .2, .37); p.lineTo(L, .37); p.lineTo(L, Z); p.lineTo(-L, Z); p.lineTo(-L, .17); p.absarc(-L, 0, .17, Math.PI / 2, -Math.PI / 2, true); p.lineTo(-L, -Z);
    const g = mesh(new T.ExtrudeGeometry(p, { depth: .06, bevelEnabled: false, curveSegments: 20 }), matte('#10241f', .5), ssd); g.rotation.x = -Math.PI / 2; }
  const traces = mesh(new T.PlaneGeometry(3.95, 1.16), new T.MeshStandardMaterial({ roughness: .45, metalness: .15, map: tex(1600, 470, (g, w, h) => { g.fillStyle = '#12302a'; g.fillRect(0, 0, w, h); for (let i = 0; i < 260; i++) { g.strokeStyle = rnd() < .5 ? '#1f5246' : '#0b1f1a'; g.lineWidth = 2; let x = rnd() * w, y = rnd() * h; g.beginPath(); g.moveTo(x, y); for (let q = 0; q < 3; q++) { const d = 20 + rnd() * 70, a = Math.round(rnd() * 8) * Math.PI / 4; x += Math.cos(a) * d; y += Math.sin(a) * d; g.lineTo(x, y); } g.stroke(); } }) }), ssd, 0, .0615); traces.rotation.x = -Math.PI / 2; traces.castShadow = false;
  const gold = new T.MeshStandardMaterial({ color: '#f0b954', roughness: .25, metalness: 1, emissive: k.hot, emissiveIntensity: 0 });
  for (let i = 0; i < 22; i++) { const z = -.55 + i * .0524; if (z > -.4 && z < -.27) continue; mesh(new T.BoxGeometry(.17, .012, .034), gold, ssd, L - .1, .066, z); }
  for (let i = 0; i < 15; i++) mesh(new T.BoxGeometry(.075, .05, .045), steel(i % 3 ? '#b79a78' : '#5b6068', .5, .3), ssd, 1.72, .085, -.46 + i * .064);
  const ctrl = mesh(new T.RoundedBoxGeometry(.7, .1, .7, 3, .02), new T.MeshStandardMaterial({ color: '#1b1e25', roughness: .35, metalness: .4, emissive: k.c2, emissiveIntensity: 0 }), ssd, 1.2, .11, 0);
  const rim = mesh(new T.RingGeometry(.2, .24, 4), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, side: T.DoubleSide }), ssd, 1.2, .163, 0); rim.rotation.set(-Math.PI / 2, 0, Math.PI / 4); rim.castShadow = false;
  // the memory: a dark case that turns clear, and the cells in it
  const X0 = -1.82, X1 = .62, CW = X1 - X0, pack = mesh(new T.RoundedBoxGeometry(CW + .08, .2, 1.02, 3, .025), new T.MeshStandardMaterial({ color: '#16181e', roughness: .4, metalness: .3, transparent: true, depthWrite: false }), ssd, (X0 + X1) / 2, .165, 0); pack.castShadow = false;
  const nx = 24, nz = 9, ny = 3, N = nx * nz * ny, cells = new T.InstancedMesh(new T.BoxGeometry(CW / nx * .74, .04, 1 / nz * .7), new T.MeshBasicMaterial({ toneMapped: false }), N), at = [], m4 = new T.Matrix4(), col = new T.Color(), off = new T.Color('#1a2433'), lo = new T.Color(k.c1), hi = new T.Color(k.hot);
  for (let x = 0, n = 0; x < nx; x++) for (let y = 0; y < ny; y++) for (let z = 0; z < nz; z++) at.push([n++, X0 + (x + .5) * CW / nx, .1 + y * .06, (z - (nz - 1) / 2) * .95 / nz, (x + rnd() * 2.2) / (nx + 1.2), rnd()]);
  cells.frustumCulled = false; ssd.add(cells);
  // data on its way out: memory -> controller -> contacts
  const lanes = 6, run = 5, bits = Array.from({ length: lanes * run }, (_, i) => { const b = mesh(new T.BoxGeometry(.2, .035, .045), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, toneMapped: false }), ssd); b.castShadow = false; return [b, i % lanes, Math.floor(i / lanes) / run + (i % lanes) * .37 % 1 / run]; });
  const halo = mesh(new T.PlaneGeometry(5.4, 2.8), new T.MeshBasicMaterial({ map: glowTex(), color: k.c2, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), ssd, -.4, -.1, 0); halo.rotation.x = -Math.PI / 2; halo.castShadow = false;
  // the sticker, bent round a roll that travels from the contacts to the screw hole
  const SW = 3.62, SX = -.17, R = .19, geo = new T.PlaneGeometry(SW, 1.14, 90, 1); geo.rotateX(-Math.PI / 2); const flat = geo.attributes.position.array.slice();
  const art = tex(1440, 456, (g, w, h) => { const q = g.createLinearGradient(0, 0, w, 0); q.addColorStop(0, '#2a2f38'); q.addColorStop(1, '#14161b'); g.fillStyle = q; g.fillRect(0, 0, w, h); g.fillStyle = k.c2; g.fillRect(0, h - 26, w, 26); g.fillStyle = '#fff'; g.font = '190px Fred'; g.fillText('SSD', 90, 270); g.font = '150px Fred'; g.textAlign = 'right'; g.fillText(size(f.gb), w - 90, 250); g.font = '58px Fred'; g.fillStyle = '#c4cad4'; g.fillText('M.2 NVMe', w - 90, 345); });
  const skin = new T.Group(); ssd.add(skin);
  for (const mat of [new T.MeshStandardMaterial({ map: art, roughness: .42, metalness: .25, transparent: true }), new T.MeshStandardMaterial({ color: '#c9ced6', roughness: .6, side: 1, transparent: true })]) mesh(geo, mat, skin, SX, .275);
  const peel = p => { const a = geo.attributes.position; for (let i = 0; i < a.count; i++) { const x = flat[i * 3], d = x - p; if (d <= 0) a.setXYZ(i, x, 0, flat[i * 3 + 2]); else { const g = d / R; if (g < Math.PI) a.setXYZ(i, p + R * Math.sin(g), R * (1 - Math.cos(g)), flat[i * 3 + 2]); else a.setXYZ(i, p - (d - Math.PI * R), 2 * R + (d - Math.PI * R) * .12, flat[i * 3 + 2]); } } a.needsUpdate = true; geo.computeVertexNormals(); };
  const last = B.read || END, go = camera(cam, [[0, [-1.2, 6.8, 10.0], [0, .1, 0]], [B.fill, [-.4, 8.0, 8.9], [0, .1, 0]], [last, [.2, 8.3, 8.4], [0, .1, 0]], [END + .01, [.7, 7.8, 8.0], [.1, .1, -.1]]]);
  const open = Math.min(.3, B.fill * .2), off_t = Math.max(open + .6, B.fill);
  return t => { go(t);
    ssd.rotation.y = lerp(.72, 1.02, seg(t, 0, B.fill, out)) + Math.sin(t * .8) * .025; ssd.position.y = .25 + Math.sin(t * 1.3) * .03;
    const p = seg(t, open, off_t, x => x); peel(lerp(SW / 2 + .01, -SW / 2 - .7, p)); const gone = seg(t, off_t - .25, off_t + .1); skin.position.set(-gone * 1.6, gone * 1.4, 0); skin.visible = gone < .98; skin.children.forEach(c => { c.material.opacity = 1 - gone; });
    const lv = seg(t, B.fill, B.fill + .95, out) * 1.06, go_out = B.read ? seg(t, B.read, B.read + .25) : 0;
    pack.material.opacity = lerp(1, .16, seg(t, B.fill - .3, B.fill + .1)); cells.visible = t > B.fill - .3;
    for (const [i, x, y, z, th, r] of at) { m4.makeTranslation(x, y, z); cells.setMatrixAt(i, m4); const on = cl((lv - th) * 12); col.copy(off).lerp(lo, on).lerp(hi, on * cl(.35 + .3 * Math.sin(t * 5 + r * 30) + .5 * Math.max(0, 1 - Math.abs(lv - th) * 9) + go_out * .25 * Math.sin(t * 16 - x * 6))); cells.setColorAt(i, col); }
    cells.instanceMatrix.needsUpdate = true; cells.instanceColor.needsUpdate = true;
    halo.material.opacity = cl(lv) * .35; ctrl.material.emissiveIntensity = go_out * (.55 + .25 * Math.sin(t * 13)); rim.material.opacity = go_out; gold.emissiveIntensity = go_out * (.7 + .3 * Math.sin(t * 15));
    for (const [b, lane, ph] of bits) { const u = (t * .95 + ph) % 1, x = lerp(X1 - .5, L + .9, u), z = (lane - (lanes - 1) / 2) * lerp(.15, .17, u), pinch = x > .85 && x < 1.55 ? .75 : 1; b.position.set(x, .2, z * pinch); b.material.opacity = go_out * Math.min(cl(u * 8), cl((1 - u) * 4)); }
    ssd.updateMatrixWorld(true);
    if (t < B.fill) k.title('เปิดดูข้างใน', 'SSD M.2', fade(t, 0, B.fill, .15));
    else if (t < last) { const v = f.gb * seg(t, B.fill, B.fill + .85, out); k.title('ความจุ', v > f.gb * .995 ? size(f.gb) : `${(Math.round(v / 10) * 10).toLocaleString('en-US')} GB`, fade(t, B.fill, last === END ? 99 : last, .15)); }
    else if (f.read_mbs) k.title('อ่านข้อมูลสูงสุด', `${Math.round(f.read_mbs * seg(t, B.read, B.read + .6, out) / 10) * 10}`.replace(/\B(?=(\d{3})+$)/g, ',') + ' MB/s', fade(t, B.read, 99, .15));
    else k.title('ส่งข้อมูลผ่าน', `PCIe ${f.pcie}`, fade(t, B.read, 99, .15));
    const V = (x, y, z) => new T.Vector3(x, y, z);
    k.label('ชิปเก็บข้อมูล', ssd, V(-.75, .27, -.45), 190, 400, fade(t, B.fill + .3, last)); k.label('ชิปควบคุม', ssd, V(1.2, .17, .3), 520, 600, fade(t, B.fill + .5, last));
    if (B.read) k.label(`ขั้วต่อ${f.pcie ? `<small>PCIe ${f.pcie}</small>` : ''}`, ssd, V(L - .1, .08, .1), 540, 560, fade(t, B.read + .2, 99));
  };
}
