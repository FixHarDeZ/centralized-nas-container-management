// Graphics card: the cooler lifts off the board, the graphics chip and the memory round it light up and the GB count up, then the cooler
// closes and the fans blow through it.
// spec.facts: {model "RTX 5070 Ti", vram_gb, mem "GDDR7" | "", fans 1-3 (counted on the product picture), colour}. How many memory chips a card
// has is not on a listing: the ring round the chip grows with the GB and no count is named. No brand print on the shroud.
import { tex, rnd, cl, lerp, seg, fade, out, mesh, camera, steel, matte, glowTex } from './lib.js';
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, white = f.colour === 'white', flat = m => { m.rotation.x = -Math.PI / 2; return m; };
  k.floor.position.y = -.9;
  // x runs along the card (bracket at -x), the gold contacts are at +z, the fans look up
  const card = new T.Group(); s.add(card);
  const shell = new T.MeshStandardMaterial({ color: white ? '#e6e8ec' : '#2b2f37', roughness: .45, metalness: .35 }), trim = steel(white ? '#aab0ba' : '#8b929d', .4, .7), dark = matte('#15171c', .55);
  mesh(new T.RoundedBoxGeometry(4.4, .06, 1.8, 2, .02), shell, card, 0, -.08);
  mesh(new T.BoxGeometry(.05, 1.1, 1.95), steel('#a4aab3', .35), card, -2.25, .36, .04);
  const board = flat(mesh(new T.PlaneGeometry(3.7, 1.76), new T.MeshStandardMaterial({ roughness: .45, metalness: .15, map: tex(1600, 760, (g, w, h) => { g.fillStyle = '#10231f'; g.fillRect(0, 0, w, h); for (let i = 0; i < 420; i++) { g.strokeStyle = rnd() < .5 ? '#1f4a40' : '#0a1b17'; g.lineWidth = 2; let x = rnd() * w, y = rnd() * h; g.beginPath(); g.moveTo(x, y); for (let q = 0; q < 3; q++) { const d = 20 + rnd() * 80, a = Math.round(rnd() * 8) * Math.PI / 4; x += Math.cos(a) * d; y += Math.sin(a) * d; g.lineTo(x, y); } g.stroke(); } }) }), card, -.32, -.02)); board.castShadow = false;
  const gold = steel('#f0b954', .25, 1); mesh(new T.BoxGeometry(1.7, .05, .16), matte('#10231f'), card, -.7, -.05, .95); for (let i = 0; i < 26; i++) if (i !== 5) mesh(new T.BoxGeometry(.036, .012, .13), gold, card, -1.5 + i * .064, -.018, .955);
  // graphics chip
  const CX = -.55; mesh(new T.RoundedBoxGeometry(1, .06, 1, 2, .02), matte('#1c3a33', .5), card, CX, .02);
  const die = mesh(new T.RoundedBoxGeometry(.62, .06, .62, 2, .01), new T.MeshStandardMaterial({ color: '#767d89', roughness: .18, metalness: .85, emissive: k.c2, emissiveIntensity: 0 }), card, CX, .075);
  // memory: left, right, behind, in front of the chip
  const n = f.vram_gb >= 20 ? 12 : f.vram_gb > 12 ? 8 : f.vram_gb > 8 ? 6 : 4, [l, r, b, a] = { 4: [2, 2, 0, 0], 6: [2, 2, 2, 0], 8: [3, 3, 2, 0], 12: [3, 3, 3, 3] }[n], mem = [], row = (c, fn) => { for (let i = 0; i < c; i++) mem.push(fn((i - (c - 1) / 2) * .43)); };
  row(l, v => [CX - .74, v, 0]); row(b, v => [CX + v, -.7, 1]); row(r, v => [CX + .74, v, 0]); row(a, v => [CX - v, .7, 1]);
  const chips = mem.map(([x, z, side], i) => { const m = mesh(new T.RoundedBoxGeometry(side ? .36 : .27, .09, side ? .27 : .36, 2, .015), new T.MeshStandardMaterial({ color: '#20242c', roughness: .35, metalness: .4, emissive: k.c1, emissiveIntensity: 0 }), card, x, .03, z);
    const run = flat(mesh(new T.PlaneGeometry(side ? .1 : .2, side ? .16 : .1), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, depthWrite: false }), card, side ? x : lerp(x, CX, .32), .058, side ? lerp(z, 0, .22) : z)); run.castShadow = false; return [m, run, i / mem.length]; });
  for (let i = 0; i < 7; i++) { mesh(new T.BoxGeometry(.17, .15, .17), steel('#5d636d', .5, .5), card, .72, .06, -.72 + i * .235); mesh(new T.CylinderGeometry(.065, .065, .16, 18), matte('#262b36', .35), card, 1.0, .06, -.72 + i * .235); }
  mesh(new T.BoxGeometry(.5, .2, .24), dark, card, 1.2, .08, -.78);
  // cooler: fins on copper pipes, shroud with the fans
  const lift = new T.Group(), cool = new T.Group(); s.add(lift); lift.add(cool); const m4 = new T.Matrix4(), nf = 74, fins = new T.InstancedMesh(new T.BoxGeometry(.018, .4, 1.62), steel('#b6bcc6', .35, .75), nf);
  for (let i = 0; i < nf; i++) { m4.makeTranslation(-2.08 + i * .057, .36, 0); fins.setMatrixAt(i, m4); } fins.castShadow = true; cool.add(fins);
  for (const z of [-.54, -.18, .18, .54]) { const p = mesh(new T.CylinderGeometry(.055, .055, 4.2, 14), steel('#c97b45', .3, .85), cool, 0, .2, z); p.rotation.z = Math.PI / 2; }
  mesh(new T.BoxGeometry(.8, .06, .8), steel('#c98a58', .25, .9), cool, CX, .14);
  const R = { 1: .8, 2: .8, 3: .67 }[f.fans], gap = { 1: 0, 2: 2.02, 3: 1.45 }[f.fans], mids = Array.from({ length: f.fans }, (_, i) => (i - (f.fans - 1) / 2) * gap);
  { const sh = new T.Shape(), c = .16; sh.moveTo(-2.2 + c, -.92); sh.lineTo(2.2 - c, -.92); sh.lineTo(2.2, -.92 + c); sh.lineTo(2.2, .92 - c); sh.lineTo(2.2 - c, .92); sh.lineTo(-2.2 + c, .92); sh.lineTo(-2.2, .92 - c); sh.lineTo(-2.2, -.92 + c); sh.closePath();
    for (const x of mids) { const o = new T.Path(); o.absarc(x, 0, R + .035, 0, Math.PI * 2, true); sh.holes.push(o); }
    flat(mesh(new T.ExtrudeGeometry(sh, { depth: .2, bevelEnabled: true, bevelSize: .02, bevelThickness: .02, bevelSegments: 2, curveSegments: 48 }), shell, cool, 0, .6)); }
  for (const x of mids) { const t = mesh(new T.TorusGeometry(R + .045, .016, 8, 72), trim, cool, x, .825); t.rotation.x = Math.PI / 2; }
  const blade = new T.Shape(); blade.moveTo(.18, -.07); blade.quadraticCurveTo(R * .6, -.24, R * .95, -.12); blade.lineTo(R * .95, .1); blade.quadraticCurveTo(R * .55, .02, .18, .08);
  const bg = new T.ExtrudeGeometry(blade, { depth: .018, bevelEnabled: false, curveSegments: 10 }), bm = matte(white ? '#d5d8de' : '#3a3f49', .4);
  const fans = mids.map(x => { const g = new T.Group(); g.position.set(x, .7, 0); cool.add(g); mesh(new T.CylinderGeometry(.21, .21, .14, 36), dark, g, 0, .04); mesh(new T.CylinderGeometry(.13, .13, .01, 36), trim, g, 0, .115); const rim = mesh(new T.TorusGeometry(R * .955, .014, 6, 64), bm, g); rim.rotation.x = Math.PI / 2;
    for (let i = 0; i < 11; i++) { const h = new T.Group(); h.rotation.y = i * Math.PI * 2 / 11; const m = mesh(bg, bm, h); m.rotation.x = -Math.PI / 2 + .42; g.add(h); } return g; });
  // air: down into the fans, out along both long edges
  const air = []; mids.forEach((x, q) => { for (let i = 0; i < 14; i++) { const m = mesh(new T.BoxGeometry(.022, .34, .022), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), card), an = rnd() * 6.28, d = R * (.35 + rnd() * .55); m.castShadow = false; air.push([m, x + Math.cos(an) * d, Math.sin(an) * d, rnd(), i % 14 < 8 ? 0 : rnd() < .5 ? -1 : 1]); } });
  const halo = flat(mesh(new T.PlaneGeometry(4.2, 3.4), new T.MeshBasicMaterial({ map: glowTex(), color: k.c2, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), card, CX, .13)); halo.castShadow = false;
  const last = B.cool || END, go = camera(cam, [[0, [-1.5, 9.6, 13.0], [-.1, .2, 0]], [B.memory, [-.5, 11.2, 10.0], [0, .8, -.75]], [last, [.4, 10.9, 9.5], [0, .75, -.7]], [Math.min(END, last + .7) + .01, [1.0, 9.0, 11.0], [0, .35, 0]]]);
  const open = Math.min(.3, B.memory * .2), name = f.model, long = name.length > 12;
  const turn = t => { const w = x => x < last ? 3.2 * x : 3.2 * last + 3.2 * (x - last) + 9 * Math.max(0, x - last - .3); return -w(t); };   // angle from t alone: frames render in any order
  return t => { go(t);
    card.rotation.y = cool.rotation.y = lerp(.32, .48, seg(t, 0, B.memory, out)) + Math.sin(t * .8) * .02; card.position.y = Math.sin(t * 1.3) * .025;
    const up = seg(t, open, Math.max(open + .6, B.memory - .05)) * (B.cool ? 1 - seg(t, B.cool - .1, B.cool + .5) : 1);
    lift.position.set(0, card.position.y + up * 1.5, -up * 1.55); lift.rotation.x = up * .3;
    fans.forEach(g => { g.rotation.y = turn(t); });
    const lv = seg(t, B.memory, B.memory + .9, x => x) * 1.15, blow = B.cool ? seg(t, B.cool + .35, B.cool + .7) : 0;
    die.material.emissiveIntensity = seg(t, B.memory - .25, B.memory + .1) * (.75 + .2 * Math.sin(t * 9));
    for (const [m, run, th] of chips) { const on = cl((lv - th) * 7); m.material.emissiveIntensity = on * (1.1 + .3 * Math.sin(t * 7 + th * 20)); run.material.opacity = on * (.65 + .35 * Math.sin(t * 14 - th * 25)); }
    halo.material.opacity = cl(lv) * lerp(.3, .16, blow);
    for (const [m, x, z, ph, side] of air) { const u = (t * 1.5 + ph) % 1; if (side) { m.rotation.x = Math.PI / 2; m.position.set(x, .38, side * lerp(.95, 1.9, u)); } else m.position.set(x, lerp(2.3, .95, u), z); m.material.opacity = blow * .85 * Math.min(cl(u * 5), cl((1 - u) * 3)); }
    card.updateMatrixWorld(true);
    if (t < B.memory) k.title(long ? `เปิดดูข้างใน ${name.split(' ')[0]}` : 'เปิดดูข้างใน', long ? name.split(' ').slice(1).join(' ') : name, fade(t, 0, B.memory, .15));
    else if (t < last) k.title('แรมการ์ดจอ', `${Math.round(f.vram_gb * seg(t, B.memory, B.memory + .85, out))} GB`, fade(t, B.memory, last === END ? 99 : last, .15));
    else k.title('ระบายความร้อน', `${f.fans} พัดลม`, fade(t, B.cool, 99, .15));
    const V = (x, y, z) => new T.Vector3(x, y, z), [mx, mz] = mem[mem.length - 1 - a];
    k.label('ชิปกราฟิก', card, V(CX, .11, .1), 130, 515, fade(t, B.memory + .2, last)); k.label(`หน่วยความจำ${f.mem ? `<small>${f.mem}</small>` : ''}`, card, V(mx, .08, mz), 500, 545, fade(t, B.memory + .45, last));
  };
}
