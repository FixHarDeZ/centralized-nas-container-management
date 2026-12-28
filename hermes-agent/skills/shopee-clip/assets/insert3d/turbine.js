// Machines that move air with one motor and one impeller: hair dryer, cordless blower, hand vacuum, stick vacuum, carpet washer. The near half of the
// shell lifts off, the motor lights up and turns the impeller, then the air runs its real way through that body while the number counts up.
// spec.facts: {body, intake, pa, watts, volt, cordless (a battery is drawn; without it the volts may be a car's socket), colour}. `intake` (dryer) = where the holes are on the product picture: "grip" = the foot of
// the handle, the motor sits in the handle; "rear" = the back of the barrel, the motor sits in there. Dirt stops in the cup, dirty water in its tank:
// only air reaches the impeller. How the motor is wound, its speed and ions are not drawn or named. No brand print.
import { rnd, cl, lerp, seg, fade, out, mesh, camera, steel, matte, glowTex } from './lib.js';
export const NAME = { dryer: 'ไดร์เป่าผม', blower: 'เครื่องเป่าลม', vacuum: 'เครื่องดูดฝุ่น', stick: 'เครื่องดูดฝุ่น', carpet: 'เครื่องซักพรม' };
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, PI = Math.PI, V = (x, y, z = 0) => new T.Vector3(x, y, z), Z = V(0, 0, 1);
  const body = f.body, sucks = body !== 'dryer' && body !== 'blower', carpet = body === 'carpet';
  const skin = { white: '#dfe3e9', black: '#363c48', blue: '#1f6fb4', red: '#a82a34', pink: '#e59ab4', green: '#2d8a68', purple: '#6a4aa8', gray: '#7d848f', beige: '#d9cbb0', orange: '#e0722a', yellow: '#e2b935' }[f.colour] || '#5b6472';
  k.floor.position.y = carpet ? -1.95 : -4.6;
  const rig = new T.Group(), still = new T.Group(), cover = new T.Group(); s.add(rig); rig.add(still, cover);
  const shell = new T.MeshStandardMaterial({ color: skin, roughness: .4, metalness: .2, side: T.DoubleSide }), lid = shell.clone(), dark = matte('#17191e', .55), chrome = steel('#c3c8d0', .25);
  lid.transparent = true; const lidDark = dark.clone(); lidDark.transparent = true;
  // a piece of round shell on its own axis (local y): the far half stays, the near half (towards us) belongs to the cover
  const axis = (rot, x = 0, y = 0) => { const a = new T.Group(), b = new T.Group(); for (const g of [a, b]) { g.rotation.z = rot; g.position.set(x, y, 0); } still.add(a); cover.add(b); return [a, b]; };
  const half = (ax, r1, r2, h, y, m = shell, l = lid) => { mesh(new T.CylinderGeometry(r1, r2, h, 40, 1, true, PI / 2, PI), m, ax[0], 0, y); mesh(new T.CylinderGeometry(r1, r2, h, 40, 1, true, -PI / 2, PI), l, ax[1], 0, y); };
  const ring = (g, r, w, y, m) => { const c = mesh(new T.TorusGeometry(r, w, 10, 64), m, g, 0, y); c.rotation.x = PI / 2; return c; };
  const grille = (g, r, y) => { for (const q of [.3, .55, .8]) ring(g, r * q, .014, y, chrome); for (let i = 0; i < 8; i++) { const b = mesh(new T.BoxGeometry(r * 2, .02, .02), chrome, g, 0, y); b.rotation.y = i * PI / 8; } };
  // motor and impeller, one unit: axis y, the air goes to +y, open towards us
  const coil = new T.MeshStandardMaterial({ color: '#c8733a', roughness: .32, metalness: .8, emissive: k.hot, emissiveIntensity: 0 }), fin = new T.MeshStandardMaterial({ color: '#dfe5ec', roughness: .3, metalness: .35, side: T.DoubleSide, emissive: k.c2, emissiveIntensity: 0 });
  const unit = new T.Group(), spin = new T.Group(), OPEN = .8 * PI, iron = new T.MeshStandardMaterial({ color: '#8a919d', roughness: .38, metalness: .8, side: T.DoubleSide });
  const cyl = (r1, r2, h, y, m, g, n = 40) => mesh(new T.CylinderGeometry(r1, r2, h, n), m, g, 0, y);
  for (const r of [.44, .3]) mesh(new T.CylinderGeometry(r, r, .52, 48, 1, true, OPEN / 2, 2 * PI - OPEN), iron, unit, 0, .2);
  for (const y of [-.06, .46]) { const r = mesh(new T.RingGeometry(.3, .44, 48, 1, OPEN / 2 - PI / 2, 2 * PI - OPEN), iron, unit, 0, y); r.rotation.x = -PI / 2; }
  for (let i = 0; i < 6; i++) { const a = OPEN / 2 + (i + .5) * (2 * PI - OPEN) / 6, g = new T.Group(); unit.add(g); g.position.set(Math.sin(a) * .365, .2, Math.cos(a) * .365); g.rotation.y = a; mesh(new T.RoundedBoxGeometry(.27, .7, .12, 3, .05), coil, g); }
  unit.add(spin); cyl(.225, .225, .5, .2, steel('#6f7784', .3, .85), spin); cyl(.05, .05, 1.36, .02, steel('#d5d9e0', .22), spin, 20);
  for (let i = 0; i < 8; i++) { const a = i * PI / 4, m = mesh(new T.BoxGeometry(.06, .5, .03), steel(i % 2 ? '#d7dbe2' : '#343942', .3, .7), spin, Math.sin(a) * .215, .2, Math.cos(a) * .215); m.rotation.y = a; }
  cyl(.24, .24, .26, -.5, dark, spin); cyl(.24, .07, .2, -.73, dark, spin);                                                                    // the nose looks into the air
  const N = 9, blade = (() => { const p = [], q = [], U = 8, W = 6; for (let j = 0; j <= W; j++) for (let i = 0; i <= U; i++) { const u = i / U - .5, v = j / W, r = lerp(.22, .5, v), a = u * lerp(.7, .62, v) + v * .12; p.push(r * Math.sin(a), -.5 + u * lerp(.3, .24, v), r * Math.cos(a)); }
    for (let j = 0; j < W; j++) for (let i = 0; i < U; i++) { const a = j * (U + 1) + i, b = a + U + 1; q.push(a, b, a + 1, b, b + 1, a + 1); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array(p), 3)); g.setIndex(q); g.computeVertexNormals(); return g; })();
  for (let i = 0; i < N; i++) mesh(blade, fin, spin).rotation.y = i * PI * 2 / N;
  const place = (x, y, rot, size) => { unit.position.set(x, y, 0); unit.rotation.z = rot; unit.scale.setScalar(size); still.add(unit); };
  const glass = (c, o) => new T.MeshPhysicalMaterial({ color: c, roughness: .12, metalness: 0, transparent: true, opacity: o, side: T.DoubleSide, depthWrite: false });
  const battery = (x, y) => { const g = new T.Group(); still.add(g); g.position.set(x, y, 0); mesh(new T.RoundedBoxGeometry(1.05, .5, .78, 4, .1), dark, g); mesh(new T.RoundedBoxGeometry(.8, .08, .8, 3, .03), new T.MeshStandardMaterial({ color: k.hot, emissive: k.hot, emissiveIntensity: .35, roughness: .5 }), g, 0, .08); return g; };
  // air: streaks on a path, spread round it. `span` = how wide at u
  const add = (c, o = 1) => new T.MeshBasicMaterial({ color: c, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false });
  const streams = [], stream = (pts, n, span, cols, rate = .9, len = .5) => { const c = new T.CatmullRomCurve3(pts.map(p => V(...p)), false, 'centripetal'), dir = V(0, 0), at = V(0, 0), nrm = V(0, 0);
    const bits = Array.from({ length: n }, (_, i) => { const m = mesh(new T.BoxGeometry(.022, .022, len), add(cols[i % cols.length]), rig); m.castShadow = m.receiveShadow = false; return [m, rnd() * PI * 2, .25 + Math.sqrt(rnd()) * .7, rnd(), .85 + rnd() * .4]; });
    streams.push((t, o) => { for (const [m, a, r, ph, v] of bits) { const u = (t * v * rate + ph) % 1; c.getPointAt(u, at); c.getTangentAt(u, dir); nrm.crossVectors(dir, Z).normalize(); const w = span(u) * r; m.position.copy(at).addScaledVector(nrm, Math.cos(a) * w); m.position.z += Math.sin(a) * w; m.quaternion.setFromUnitVectors(Z, dir); m.material.opacity = o * .8 * Math.min(cl(u * 7), cl((1 - u) * 5)); } }); };
  const more = [];                       // (t, flow 0-1, seconds into flow) of the bodies with dirt or water
  const feet = []; let look, inP, outP, motorP = V(.3, .2, .3), bladeP = V(0, -.55, .45), extra = [];
  if (body === 'dryer') {
    const grip = f.intake === 'grip', bar = axis(PI / 2, .1, .55), han = axis(0, .55, -1.35);
    half(bar, .74, .74, 1.35, -.1); half(bar, .56, .74, .34, .745); half(bar, .54, .56, .16, .99, dark, lidDark); half(bar, .74, .6, .22, -.885); ring(bar[0], .545, .03, 1.07, chrome);
    if (grip) cyl(.6, .6, .04, -.99, shell, bar[0]); else { grille(bar[0], .6, -.99); ring(bar[0], .6, .035, -.99, chrome); }
    half(han, .43, .39, 2.5, .05);
    if (grip) { const foot = matte('#59616e', .5), footLid = foot.clone(); feet.push(footLid); footLid.transparent = true; half(han, .4, .4, .62, -1.5, foot, footLid); const dot = new T.CylinderGeometry(.034, .034, .03, 10); for (let j = 0; j < 4; j++) for (let i = 0; i < 9; i++) { const a = -PI / 2 + (i + .5 + j % 2 * .5) * PI / 9.5, d = mesh(dot, chrome, han[1], Math.sin(a) * .4, -1.72 + j * .145, Math.cos(a) * .4); d.rotation.set(PI / 2, 0, 0); d.rotation.y = 0; d.lookAt(0, 0, 0); d.rotation.set(PI / 2, 0, -a); d.castShadow = false; } }
    else half(han, .39, .33, .12, -1.26);
    mesh(new T.RoundedBoxGeometry(.13, .5, .07, 2, .03), lidDark, han[1], 0, .75, .42);
    const pts = []; for (let i = 0; i <= 150; i++) { const a = i / 150 * PI * (grip ? 14 : 10); pts.push(V(Math.cos(a) * .4, lerp(grip ? -.35 : .4, .92, i / 150), Math.sin(a) * .4)); }
    const wire = new T.MeshStandardMaterial({ color: '#8d7466', roughness: .4, metalness: .7, emissive: '#ff5a1a', emissiveIntensity: 0 }); mesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts), 420, .024, 6), wire, bar[0]);
    for (const r of [0, PI / 2]) { const m = mesh(new T.BoxGeometry(.72, grip ? 1.2 : .56, .015), matte('#cfc6b4', .8), bar[0], 0, grip ? .24 : .66); m.rotation.y = r + .4; }
    if (grip) { place(.55, -1.12, 0, .78); stream([[.55, -4.2], [.55, -3], [.55, -1.8], [.55, -.6], [.35, .3], [-.3, .55], [-1.2, .55], [-3.6, .5]], 64, u => u < .2 ? .5 - u : u < .5 ? .28 : u < .75 ? .45 : .42 + (u - .75) * .9, [k.c2, k.hot, k.c2], .8); inP = V(.55, -1.95, .3); }
    else { place(.33, .55, PI / 2, 1.05); stream([[3.4, .55], [1.6, .55], [.3, .55], [-1.1, .55], [-3.6, .5]], 64, u => u < .3 ? .75 - u * .6 : u < .65 ? .5 : .45 + (u - .65) * .7, [k.c2, k.hot, k.c2], .8); inP = V(1.15, .55); }
    outP = V(-1.2, .5); more.push((t, o) => { wire.emissiveIntensity = o * (1.5 + .2 * Math.sin(t * 9)); });
    extra = [['ขดลวดความร้อน', V(-.5, .9, .3), 200, 372]];
    look = grip ? [[.1, .05], [.5, -1.25], [0, .1]] : [[.1, .1], [.25, .35], [0, .3]];
  } else if (body === 'blower') {
    const bar = axis(PI / 2, 0, .5), han = axis(-.16, .5, -1.2);
    half(bar, .8, .8, 1.3, -.35); half(bar, .5, .8, .75, .675); half(bar, .46, .5, .5, 1.3, dark, lidDark); half(bar, .8, .92, .22, -1.11, dark, lidDark); ring(bar[0], .46, .035, 1.55, chrome); ring(bar[0], .9, .04, -1.22, dark); grille(bar[0], .9, -1.2);
    half(han, .34, .36, 1.6, .05); mesh(new T.RoundedBoxGeometry(.16, .34, .2, 3, .05), dark, han[0], -.36, .45); if (f.cordless) { const b = battery(.38, -2.15); if (f.volt && f.watts) extra = [[`แบตเตอรี่ ${f.volt}V`, V(0, .1, .4), 470, 640, b]]; } else mesh(new T.RoundedBoxGeometry(.8, .3, .7, 4, .1), shell, still, .38, -2.05);
    place(.3, .5, PI / 2, 1.42); stream([[3.6, .5], [1.7, .5], [.3, .5], [-1.3, .5], [-3.8, .5]], 76, u => u < .3 ? .95 - u * .8 : u < .62 ? .62 - (u - .3) * .6 : .4 + (u - .62) * .6, [k.c2, k.hot, k.c2], 1, .6);
    inP = V(1.35, .5); outP = V(-1.6, .5); look = [[0, .1], [.25, .35], [-.05, .35]];
  } else if (!carpet) {
    const bar = axis(-PI / 2, 0, .45), han = axis(.22, .95, -.95), stick = body === 'stick';      // here local +y = to the back, where the air goes
    if (stick) { cyl(.17, .17, 4, -3.75, chrome, bar[0]); cyl(.24, .24, .4, -1.9, dark, bar[0]); cyl(.5, .24, .3, -1.6, shell, bar[0]); }
    else { mesh(new T.CylinderGeometry(.42, .2, .75, 4, 1, true, PI / 4), new T.MeshStandardMaterial({ color: '#23262d', roughness: .5, side: T.DoubleSide }), bar[0], 0, -1.95).scale.set(.75, 1, 1.5); cyl(.5, .4, .25, -1.5, shell, bar[0]); }
    cyl(.66, .66, 1.3, -.75, glass('#a9c4da', .2), bar[0]).castShadow = false; for (const y of [-1.4, -.1]) ring(bar[0], .665, .035, y, shell);
    const pleat = matte('#e6e2d6', .85); cyl(.3, .3, .85, -.5, pleat, bar[0]); for (let i = 0; i < 22; i++) { const a = i * PI / 11, m = mesh(new T.BoxGeometry(.03, .82, .1), pleat, bar[0], Math.sin(a) * .33, -.5, Math.cos(a) * .33); m.rotation.y = a; }
    half(bar, .66, .66, 1.25, .55); half(bar, .5, .66, .3, 1.32); half(bar, .5, .5, .1, 1.5, dark, lidDark); grille(bar[0], .5, 1.54);
    half(han, .3, .32, 1.5, .1); mesh(new T.RoundedBoxGeometry(.14, .3, .18, 3, .05), dark, han[0], -.31, .5); if (f.cordless) battery(1.1, -1.8); else mesh(new T.RoundedBoxGeometry(.7, .26, .62, 4, .1), shell, still, 1.1, -1.72);
    place(.62, .45, -PI / 2, 1.1);
    stream([[-3.4, .4], [-2.2, .45], [-1.3, .62], [-.6, .72], [-.1, .5], [.7, .45], [1.6, .45], [2.7, .75]], 60, u => u < .3 ? .16 : u < .5 ? .2 : u < .8 ? .4 : .35 + (u - .8), [k.c2, k.c2, k.hot], .8, .42);
    // dirt: in through the mouth, round the filter, down to the bottom of the cup. It never gets behind the filter
    const crumb = [matte('#b9925f', .9), matte('#8a8378', .95), matte('#d0b27c', .9)], bits = Array.from({ length: 46 }, (_, i) => { const m = mesh(new T.RoundedBoxGeometry(.075, .06, .07, 1, .02), crumb[i % 3], rig); return [m, i * .034, rnd(), rnd(), rnd()]; });
    more.push((t, o, x) => { for (const [m, d, a, b, c] of bits) { const q = x - d * 1.1; m.visible = q > 0; if (q <= 0) continue; const go = cl(q / .5), w = Math.max(0, q - .5), land = cl(w / .75), end = (a - .5) * 1.5, ang = lerp(PI * 3.5 + a * 2, end, 1 - Math.pow(1 - land, 2)), r = lerp(.45, .58 - c * .1, land);      // ang 0 = down
      m.position.set(go < 1 ? lerp(-3.2, -1.25, go) : lerp(-1.25, lerp(-1.3, -.25, b), land), go < 1 ? .42 + (a - .5) * .22 : .45 - Math.cos(ang) * r, go < 1 ? (b - .5) * .3 : Math.sin(ang) * r); m.rotation.set(t * 5 * (1 - land) + a * 6, b * 6, c * 6); } });
    inP = V(-2.2, .45); outP = V(1.6, .5); extra.unshift(['ฝุ่นตกในกล่องเก็บ', V(-.8, -.15, .4), 210, 640]); look = [[-.1, .1], [.45, .4], [-.25, .3]];
  } else {
    const water = (c, o) => new T.MeshPhysicalMaterial({ color: c, roughness: .15, transparent: true, opacity: o, depthWrite: false }), box = (w, h, d, x, y, z, m, g = still, r = .1) => mesh(new T.RoundedBoxGeometry(w, h, d, 4, r), m, g, x, y, z);
    box(3.3, .42, 1.4, 0, -1.2, 0, shell); box(1.1, 2.05, .1, 0, 0, -.6, shell); box(.08, 2.05, 1.2, -.52, 0, 0, shell, still, .03); box(.08, 2.05, 1.2, .52, 0, 0, shell, still, .03); box(1.14, .16, 1.3, 0, 1.08, 0, shell); box(1.1, 2.05, .1, 0, 0, .64, lid, cover); for (let i = 0; i < 5; i++) box(.7, .035, .03, 0, -.5 - i * .09, .7, lidDark, cover, .01);
    for (const x of [-1.1, 1.1]) { const g = box(1.02, 1.95, 1.2, x, .02, 0, glass(x < 0 ? '#9cc7ea' : '#9aa0a8', .22), still, .16); g.castShadow = false; box(1.06, .14, 1.24, x, 1.04, 0, dark, still, .06); }
    const clean = mesh(new T.BoxGeometry(.92, 1, 1.08), water('#4aa8ff', .5), still, -1.1), dirty = mesh(new T.BoxGeometry(.92, 1, 1.08), water('#8a6a42', .72), still, 1.1); clean.castShadow = dirty.castShadow = false;
    mesh(new T.TubeGeometry(new T.CatmullRomCurve3([V(-.75, 1.1), V(-.72, 1.55), V(0, 1.68), V(.72, 1.55), V(.75, 1.1)]), 40, .1, 12), shell, still);
    const hose = new T.CatmullRomCurve3([V(1.1, 1.05, .25), V(1.25, 1.55, .5), V(1.95, 1.3, .8), V(2.1, .1, 1.05), V(1.75, -.9, 1.25), V(1.1, -1.3, 1.35)]), tube = mesh(new T.TubeGeometry(hose, 90, .105, 12), glass('#c9d2dc', .38), still); tube.castShadow = false; for (let i = 0; i <= 44; i++) { const u = i / 44, m = mesh(new T.TorusGeometry(.107, .014, 6, 20), dark, still); m.position.copy(hose.getPointAt(u)); m.quaternion.setFromUnitVectors(Z, hose.getTangentAt(u)); }
    const head = new T.Group(); still.add(head); head.position.set(.85, -1.5, 1.4); box(.95, .34, .5, 0, 0, 0, glass('#c9d2dc', .5), head, .08); box(1.02, .1, .56, 0, .2, 0, dark, head, .04); for (let i = 0; i < 12; i++) box(.03, .16, .3, -.42 + i * .0765, -.24, 0, matte('#e8ecf1', .8), head, .01);
    place(0, .12, PI, .92); stream([[1.1, .85, 0], [.8, .98, 0], [.25, .95, 0], [0, .7, 0], [0, 0, 0], [0, -.6, .1], [0, -.75, .9], [0, -.9, 2.2]], 40, u => u < .35 ? .1 : u < .75 ? .34 : .3 + (u - .75) * .8, [k.c2, k.c2, k.hot], .75, .3);
    // dirty water: up the hose, into its tank, and down. The clean tank goes down a little
    const drop = new T.MeshStandardMaterial({ color: '#8a6a42', roughness: .2, metalness: .1 }), drops = Array.from({ length: 42 }, () => [mesh(new T.RoundedBoxGeometry(.1, .1, .1, 2, .05), drop, rig), rnd(), rnd(), rnd()]), LOW = -.9;
    const level = x => lerp(.18, 1.15, cl(x / 2.2));
    more.push((t, o, x) => { const h = level(x), c = lerp(1.6, 1.15, cl(x / 2.2)); dirty.scale.y = h; dirty.position.y = LOW + h / 2; clean.scale.y = c; clean.position.y = LOW + c / 2; drop.color.set('#8a6a42');
      for (const [m, a, b, c2] of drops) { const q = x * .75 - a * .9, u = q < 0 ? -1 : q % 1; m.visible = u >= 0; if (u < 0) continue; if (u < .7) { hose.getPointAt(1 - u / .7, m.position); m.position.x += (b - .5) * .09; m.position.y += (c2 - .5) * .09; } else { const v = (u - .7) / .3, top = .9, low = LOW + h; m.position.set(1.1 + (b - .5) * .6, lerp(top, low, v * v), (c2 - .5) * .7); m.visible = m.position.y > low - .02; } } });
    inP = V(.85, -1.55, 1.5); outP = V(0, -.75, .8); motorP = V(-.3, .2, .3); extra = [['ถังน้ำดี', V(-1.2, 0, .6), 150, 372], ['ถังน้ำเสีย', V(1.2, .1, .6), 520, 372]]; look = [[.25, .42], [0, .5], [.3, .48]];
  }
  const glow = mesh(new T.PlaneGeometry(2.2, 2.2), new T.MeshBasicMaterial({ map: glowTex(), color: k.hot, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), rig, unit.position.x, unit.position.y, .75); glow.castShadow = glow.receiveShadow = false;
  const near = body === 'dryer' && f.intake === 'grip' ? 8.8 : carpet ? 12.2 : 11.6, far = carpet ? 14.6 : 14, [a, b, c] = look, end = Math.min(END, B.flow + .8);
  const go = camera(cam, [[0, [a[0], a[1] + 1, far + 1], [...a, 0]], [B.rotor, [b[0] - .4, b[1] + .8, near], [...b, 0]], [B.flow, [b[0] - .2, b[1] + .8, near - .3], [...b, 0]], [end, [c[0] + .3, c[1] + 1, far], [...c, 0]], [END + .02, [c[0] + .5, c[1] + 1, far - .5], [...c, 0]]]);
  const open = Math.min(.35, B.rotor * .35), UP = .9, turn = t => { const x = Math.max(0, t - B.rotor + .1); return (x < UP ? x * x / (2 * UP) : x - UP / 2) * 13; };       // from t alone: frames render in any order
  const [small, value, big] = sucks && f.pa ? ['แรงดูดตามสเปกร้าน', f.pa, v => `${v.toLocaleString('en-US')} Pa`] : f.watts ? ['กำลังไฟตามสเปกร้าน', f.watts, v => `${v}W`] : ['แบตเตอรี่ตามสเปกร้าน', f.volt, v => `${v}V`];
  return t => { go(t);
    rig.rotation.y = lerp(carpet ? -.42 : .5, carpet ? -.2 : .22, seg(t, 0, B.rotor)) + Math.sin(t * .8) * .03; rig.position.y = Math.sin(t * 1.3) * (carpet ? 0 : .025);
    const off = seg(t, open, B.rotor + .05); cover.position.set(0, off * .5, off * 1.7); lid.opacity = lidDark.opacity = 1 - cl((off - .3) / .5); for (const m of feet) m.opacity = lid.opacity; cover.visible = off < .8; cover.traverse(m => { m.castShadow = off < .3; });
    const on = seg(t, B.rotor - .05, B.rotor + .35), fl = seg(t, B.flow - .05, B.flow + .4), x = Math.max(0, t - B.flow); spin.rotation.y = turn(t);
    coil.emissiveIntensity = on * (.42 + .16 * Math.sin(t * 15)); fin.emissiveIntensity = on * .1; glow.material.opacity = on * (.36 - fl * .2);
    for (const g of streams) g(t, fl); for (const g of more) g(t, fl, x);
    rig.updateMatrixWorld(true);
    if (t < B.rotor) k.title('เปิดดูข้างใน', NAME[body], fade(t, 0, B.rotor, .15));
    else if (t < B.flow) k.title('มอเตอร์หมุน', 'ใบพัด', fade(t, B.rotor, B.flow, .15));
    else { const v = value * seg(t, B.flow, B.flow + .9, out), full = v > value * .995; k.title(small, big(full ? value : value >= 1000 ? Math.round(v / 100) * 100 : Math.round(v)), fade(t, B.flow, 99, .15)); }
    const o1 = fade(t, B.rotor + .3, B.flow), o2 = fade(t, B.flow + .45, 99); k.label('มอเตอร์', unit, motorP, ...(sucks ? [500, 610] : [180, 372]), o1); k.label('ใบพัด', unit, bladeP, ...(sucks ? [180, 372] : [500, 610]), o1);
    for (const [txt, p, lx, ly, obj] of extra) k.label(txt, obj || rig, p, lx, ly, o2);
    if (body === 'dryer') { k.label('ลมเข้า', rig, inP, 520, 610, o2); k.label('ลมออก', rig, outP, 140, 560, o2); } else if (body === 'blower') { k.label('ลมเข้า', rig, inP, 520, 372, o2); k.label('ลมออก', rig, outP, 150, 372, o2); } else if (!carpet) k.label('ลมออก', rig, outP, 520, 372, o2);
  };
}
