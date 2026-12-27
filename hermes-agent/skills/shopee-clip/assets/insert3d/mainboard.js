// Desktop mainboard: the socket cover lifts off, memory sticks drop into their slots one by one, then the data runs from the CPU socket to
// memory, SSD and graphics card slot.
// spec.facts: {ddr 4 | 5, slots 2 | 4 (counted on the product picture), colour}. The sticks are glass: a mainboard is sold without memory.
// PCIe generation, chipset, VRM phases and M.2 count are not drawn as numbers. No brand print.
import { tex, rnd, cl, lerp, seg, fade, out, mesh, camera, steel, matte, glowTex } from './lib.js';
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, white = f.colour === 'white', flat = m => { m.rotation.x = -Math.PI / 2; return m; };
  k.floor.position.y = -.7;
  // seen from above as in a listing photo: the I/O sockets at -x, the top edge at -z
  const H = 1.8, pcb = white ? '#d9dce2' : '#262c38', bd = new T.Group(); s.add(bd);
  mesh(new T.RoundedBoxGeometry(2 * H, .06, 2 * H, 2, .02), matte(pcb, .5), bd);
  const face = flat(mesh(new T.PlaneGeometry(3.54, 3.54), new T.MeshStandardMaterial({ roughness: .5, metalness: .15, map: tex(1400, 1400, (g, w) => { g.fillStyle = pcb; g.fillRect(0, 0, w, w); for (let i = 0; i < 620; i++) { g.strokeStyle = white ? (rnd() < .5 ? '#c3c8d1' : '#eceef2') : (rnd() < .5 ? '#4b5567' : '#171b23'); g.lineWidth = 2; let x = rnd() * w, y = rnd() * w; g.beginPath(); g.moveTo(x, y); for (let q = 0; q < 3; q++) { const d = 20 + rnd() * 80, a = Math.round(rnd() * 8) * Math.PI / 4; x += Math.cos(a) * d; y += Math.sin(a) * d; g.lineTo(x, y); } g.stroke(); } }) }), bd, 0, .032)); face.castShadow = false;
  const sink = new T.MeshStandardMaterial({ color: white ? '#e4e7ec' : '#59616f', roughness: .4, metalness: .55 }), dark = matte(white ? '#2b303a' : '#343a46', .5), metal = steel('#b4bac4', .3), gold = steel('#e8b65a', .28, 1);
  const lit = (color, e) => new T.MeshStandardMaterial({ color, roughness: .4, metalness: .3, emissive: e, emissiveIntensity: 0 });
  // heatsinks: grooved blocks beside the socket, a flat one over the M.2 slot, one on the chipset
  const block = (w, h, d, x, z, n, along) => { mesh(new T.RoundedBoxGeometry(w, h, d, 2, .02), sink, bd, x, h / 2 + .03, z); for (let i = 0; i < n; i++) { const q = (i + .5) / n - .5; mesh(new T.BoxGeometry(along ? w * .94 : .02, .03, along ? .02 : d * .94), dark, bd, x + (along ? 0 : q * w), h + .035, z + (along ? q * d : 0)); } };
  block(.4, .4, 1.15, -1.08, -.72, 8, true); block(1.05, .32, .3, -.2, -1.52, 7, false); block(.72, .14, .72, 1.12, 1.12, 3, true);
  const m2 = lit(white ? '#e4e7ec' : '#59616f', k.c2); mesh(new T.RoundedBoxGeometry(1.2, .1, .34, 2, .02), m2, bd, -.12, .08, .2);
  // I/O sockets, power sockets, battery, capacitors
  for (const [z, d, h] of [[-1.42, .24, .36], [-1.1, .3, .42], [-.74, .3, .42], [-.38, .3, .42], [-.02, .3, .46], [.34, .26, .36]]) { mesh(new T.BoxGeometry(.44, h, d), metal, bd, -1.62, h / 2 + .03, z); mesh(new T.BoxGeometry(.01, h * .6, d * .7), dark, bd, -1.845, h / 2 + .03, z); }
  mesh(new T.BoxGeometry(.42, .2, .2), dark, bd, -1.0, .13, -1.62); mesh(new T.BoxGeometry(.17, .2, .86), dark, bd, 1.66, .13, -.5);
  mesh(new T.CylinderGeometry(.15, .15, .05, 36), metal, bd, .45, .06, .95);
  for (let i = 0; i < 7; i++) mesh(new T.CylinderGeometry(.045, .045, .12, 16), metal, bd, -1.6 + (i % 2) * .13, .09, .75 + i * .12);
  for (let i = 0; i < 6; i++) mesh(new T.BoxGeometry(.24, .09, .08), dark, bd, -1.2 + i * .36, .075, 1.7);
  // slots for cards: the long one takes the graphics card
  const pcie = lit(white ? '#f1f3f6' : '#c9ced6', k.c2); mesh(new T.BoxGeometry(1.32, .13, .1), pcie, bd, -.5, .095, .62); mesh(new T.BoxGeometry(1.2, .02, .025), dark, bd, -.5, .162, .62); mesh(new T.BoxGeometry(1.32, .12, .09), dark, bd, -.5, .09, 1.32);
  // CPU socket: frame, contact field, lever; its cover lifts off
  const CX = -.2, CZ = -.72; mesh(new T.RoundedBoxGeometry(.72, .07, .86, 2, .02), metal, bd, CX, .065, CZ);
  const pins = lit('#8a6a35', k.hot); mesh(new T.BoxGeometry(.54, .02, .66), pins, bd, CX, .105, CZ);
  { const n = 15, m = 18, dots = new T.InstancedMesh(new T.BoxGeometry(.018, .02, .018), gold, n * m), q = new T.Matrix4(); for (let i = 0; i < n * m; i++) { q.makeTranslation(CX + (i % n - (n - 1) / 2) * .034, .122, CZ + (Math.floor(i / n) - (m - 1) / 2) * .035); dots.setMatrixAt(i, q); } bd.add(dots); }
  const lever = mesh(new T.CylinderGeometry(.014, .014, .86, 10), metal, bd, CX + .41, .09, CZ); lever.rotation.x = Math.PI / 2;
  const lid = mesh(new T.RoundedBoxGeometry(.6, .06, .72, 2, .02), new T.MeshStandardMaterial({ color: '#23272f', roughness: .45, metalness: .2, transparent: true }), bd, CX, .15, CZ);
  // memory slots and glass sticks with glowing chips
  const n = f.slots, gap = n > 2 ? .19 : .26, X = i => .98 + (i - (n - 1) / 2) * gap, Z = -.62, LEN = 1.94;
  const slots = Array.from({ length: n }, (_, i) => { const m = lit(white ? '#2b303a' : '#3d4452', k.c1); mesh(new T.BoxGeometry(.085, .12, LEN + .16), m, bd, X(i), .09, Z); for (const e of [-1, 1]) mesh(new T.BoxGeometry(.1, .2, .07), dark, bd, X(i), .13, Z + e * (LEN / 2 + .1)); return m; });
  const sticks = Array.from({ length: n }, (_, i) => { const g = new T.Group(); bd.add(g); const body = new T.MeshStandardMaterial({ color: k.c2, roughness: .15, metalness: .1, transparent: true, opacity: .34, depthWrite: false, emissive: k.c2, emissiveIntensity: .35 }), chip = new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: .8 });
    mesh(new T.BoxGeometry(.04, .44, LEN), body, g).castShadow = false; for (let c = 0; c < 8; c++) mesh(new T.BoxGeometry(.062, .2, .15), chip, g, 0, .04, (c - 3.5) * .225).castShadow = false; mesh(new T.BoxGeometry(.046, .05, LEN * .96), gold, g, 0, -.2, 0); return [g, body, chip]; });
  // data: glowing lines from the socket and bits running along them
  const lines = [[[.18, -.95], [.62, -.95]], [[.18, -.72], [.62, -.72]], [[.18, -.49], [.62, -.49]], [[-.3, -.27], [-.3, .03]], [[-.1, -.27], [-.1, .03]], [[-.55, -.4], [-.84, -.05], [-.84, .57]], [[-.5, -.27], [-.92, .1], [-.92, .57]], [[.12, -.27], [.62, .35], [.95, .76]]].map((p, q) => {
    const mat = new T.MeshBasicMaterial({ color: k.c2, transparent: true, opacity: 0, depthWrite: false }), parts = []; let L = 0;
    for (let i = 1; i < p.length; i++) { const [a, b] = [p[i - 1], p[i]], dx = b[0] - a[0], dz = b[1] - a[1], d = Math.hypot(dx, dz), m = mesh(new T.BoxGeometry(d, .012, .03), mat, bd, (a[0] + b[0]) / 2, .045, (a[1] + b[1]) / 2); m.rotation.y = -Math.atan2(dz, dx); m.castShadow = false; parts.push([a, b, L, d]); L += d; }
    const bits = Array.from({ length: 3 }, (_, i) => { const m = mesh(new T.BoxGeometry(.075, .05, .075), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, toneMapped: false }), bd); m.castShadow = false; return [m, i / 3 + q * .13]; });
    return { mat, parts, L, bits }; });
  const halo = flat(mesh(new T.PlaneGeometry(2.6, 2.6), new T.MeshBasicMaterial({ map: glowTex(), color: k.c2, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), bd, CX, .17, CZ)); halo.castShadow = false;
  const last = B.link || END, go = camera(cam, [[0, [-1.2, 10.2, 11.4], [0, .1, 0]], [B.seat, [.4, 9.6, 10.6], [.1, .3, -.1]], [last, [1.0, 10.2, 9.6], [.1, .3, -.1]], [Math.min(END, last + .8) + .01, [.2, 12.6, 7.6], [0, 0, -.05]]]);
  const open = Math.min(.3, B.seat * .2), step = Math.min(.24, (last - B.seat) * .5 / n);
  return t => { go(t);
    bd.rotation.y = lerp(.42, .2, seg(t, 0, B.seat, out)) + Math.sin(t * .8) * .02; bd.position.y = Math.sin(t * 1.3) * .025;
    const up = seg(t, open, Math.max(open + .5, B.seat - .1)); lid.position.set(CX - up * .5, .15 + up * 1.3, CZ - up * .3); lid.rotation.z = up * .5; lid.material.opacity = 1 - seg(up, .55, 1, x => x); lid.visible = up < .99;
    const run = B.link ? seg(t, B.link, B.link + .35) : 0;
    sticks.forEach(([g, body, chip], i) => { const a = B.seat - .15 + i * step, p = seg(t, a, a + .38, x => x * x), on = seg(t, a + .34, a + .5); g.visible = t > a; g.position.set(X(i), lerp(1.7, .33, p), Z); body.opacity = .34 * cl((t - a) * 8); chip.opacity = cl((t - a) * 8) * lerp(.55, .95 + .05 * Math.sin(t * 12 + i), on); slots[i].emissiveIntensity = on * (.55 + .8 * Math.max(0, 1 - (t - a - .38) * 3)); });
    pins.emissiveIntensity = .12 * up + run * (.6 + .2 * Math.sin(t * 11)); m2.emissiveIntensity = run * (.45 + .15 * Math.sin(t * 9)); pcie.emissiveIntensity = run * (.55 + .2 * Math.sin(t * 9 + 1)); halo.material.opacity = run * .35;
    for (const { mat, parts, L, bits } of lines) { mat.opacity = run * .75; for (const [m, ph] of bits) { const u = (t * .9 + ph) % 1, d = u * L, [a, b, l0, w] = parts.find(q => d <= q[2] + q[3]) || parts[parts.length - 1], v = cl((d - l0) / w); m.position.set(lerp(a[0], b[0], v), .07, lerp(a[1], b[1], v)); m.material.opacity = run * Math.min(cl(u * 6), cl((1 - u) * 6)); } }
    bd.updateMatrixWorld(true);
    if (t < B.seat) k.title('ดูบนบอร์ด', 'เมนบอร์ด', fade(t, 0, B.seat, .15));
    else if (t < last) k.title('รองรับแรม', `DDR${f.ddr}`, fade(t, B.seat, last === END ? 99 : last, .15));
    else k.title('ศูนย์กลางของคอม', 'เชื่อมทุกชิ้น', fade(t, B.link, 99, .15));
    const V = (x, y, z) => new T.Vector3(x, y, z);
    k.label(`ช่องแรม<small>${n} ช่อง</small>`, bd, V(X(n - 1), .2, .3), 500, 610, fade(t, B.seat + .3, last)); k.label('ช่องซีพียู', bd, V(CX, .13, CZ), 150, 400, fade(t, Math.min(open + .5, B.seat - .2), last));
    if (B.link) { k.label('ช่องการ์ดจอ', bd, V(-.7, .17, .62), 170, 615, fade(t, B.link + .2, 99)); k.label('SSD M.2', bd, V(.35, .14, .2), 510, 590, fade(t, B.link + .35, 99)); k.label('ซีพียู', bd, V(CX, .13, CZ), 150, 380, fade(t, B.link + .1, 99)); }
  };
}
