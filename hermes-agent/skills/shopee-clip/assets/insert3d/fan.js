// Electric fan with a grille (floor, desk, wall): it turns its back to us, the motor cover slides off, the motor lights up and turns the blades,
// then it turns round again and the air runs out through the grille while the size counts up.
// spec.facts: {inch, blades 3-7 (counted on the product picture), colour}. The speed, the watts and how the motor is wound are not on a
// listing: one plain motor is drawn and none of it is named. The foot differs per model: the pole runs out of the picture. No brand print.
import { rnd, cl, lerp, seg, fade, out, mesh, camera, steel, matte, glowTex } from './lib.js';
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, PI = Math.PI, V = (x, y, z) => new T.Vector3(x, y, z);
  const skin = { white: '#dfe3e9', black: '#23262d', blue: '#1f6fb4', red: '#a82a34', pink: '#e59ab4', green: '#2d8a68', purple: '#6a4aa8', gray: '#7d848f', beige: '#d9cbb0', orange: '#e0722a', yellow: '#e2b935' }[f.colour] || '#3a404b';
  k.floor.position.y = -5.3;
  // the axis is local z, the front looks to +z; `head` turns, the pole stays
  const rig = new T.Group(), head = new T.Group(); s.add(rig); rig.add(head);
  const body = new T.MeshStandardMaterial({ color: skin, roughness: .42, metalness: .25 }), wire = new T.MeshStandardMaterial({ color: f.colour === 'white' ? '#eef1f5' : '#59616e', roughness: .3, metalness: .75 }), dark = matte('#17191e', .55);
  const cz = (r1, r2, h, z, m, parent, n = 48) => { const c = mesh(new T.CylinderGeometry(r1, r2, h, n), m, parent, 0, 0, z); c.rotation.x = PI / 2; return c; };      // r1 = the front end
  // grille: radial wires bent from the rim to the hub, rings on the same dome
  const R = 1.35, dome = (r, d) => d * (1 - Math.pow(r / R, 4)), dummy = new T.Group();
  for (const [d, n, rings, hub] of [[.44, 64, [.55, .85, 1.12], .29], [-.36, 40, [.6, .98], .4]]) {
    const pts = Array.from({ length: 9 }, (_, i) => { const r = lerp(R, hub, i / 8); return V(r, 0, dome(r, d)); });
    const g = new T.InstancedMesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts), 14, .0085, 5), wire, n); g.castShadow = true;
    for (let i = 0; i < n; i++) { dummy.rotation.z = i * PI * 2 / n; dummy.updateMatrix(); g.setMatrixAt(i, dummy.matrix); } head.add(g);
    for (const r of rings) mesh(new T.TorusGeometry(r, .011, 6, 72), wire, head, 0, 0, dome(r, d));
  }
  mesh(new T.TorusGeometry(R, .036, 12, 96), body, head); cz(.27, .3, .05, .45, body, head); cz(.2, .2, .01, .48, steel('#8b929d', .35, .8), head);
  // blades: a twisted sheet each, wide in the middle, round at the tip
  const N = f.blades, wide = PI * 2 / N * .74, spin = new T.Group(); head.add(spin);
  const blade = (() => { const U = 14, W = 12, p = [], q = []; for (let j = 0; j <= W; j++) for (let i = 0; i <= U; i++) { const u = i / U - .5, v = j / W, tip = 1.19 - .3 * Math.pow(Math.abs(u) * 2, 3), r = lerp(.16, tip, v), a = u * wide * lerp(.62, 1, Math.sin(Math.min(1, v * 1.25) * PI / 2)) + v * .32; p.push(r * Math.cos(a), r * Math.sin(a), -u * lerp(.26, .2, v) + .03 * Math.sin(v * PI)); }
    for (let j = 0; j < W; j++) for (let i = 0; i < U; i++) { const a = j * (U + 1) + i, b = a + U + 1; q.push(a, b, a + 1, b, b + 1, a + 1); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array(p), 3)); g.setIndex(q); g.computeVertexNormals(); return g; })();
  const bm = new T.MeshStandardMaterial({ color: f.colour === 'white' ? '#cfd6df' : f.colour && f.colour !== 'black' ? skin : '#3b414c', roughness: .32, metalness: .2, side: T.DoubleSide, emissive: k.c2, emissiveIntensity: 0 });
  for (let i = 0; i < N; i++) mesh(blade, bm, spin).rotation.z = i * PI * 2 / N;
  cz(.17, .21, .24, .02, dark, spin); cz(.1, .17, .05, .16, dark, spin);
  // motor behind the rear grille. Cylinder angles: PI = up, 1.5 PI = the side we see from behind; the core is open there
  const plate = cz(.46, .46, .06, -.4, body, head), MZ = -.86, GAP = 1.38 * PI, OPEN = .74 * PI, from = GAP + OPEN / 2, arc = 2 * PI - OPEN;
  const iron = new T.MeshStandardMaterial({ color: '#8a919d', roughness: .38, metalness: .8, side: T.DoubleSide }), part = (r, h, z, m) => { const c = mesh(new T.CylinderGeometry(r, r, h, 48, 1, true, from, arc), m, head, 0, 0, z); c.rotation.x = PI / 2; return c; };
  part(.47, .44, MZ, iron); part(.33, .44, MZ, iron);
  for (const z of [-.22, .22]) { const r = mesh(new T.RingGeometry(.33, .47, 48, 1, 0, arc), iron, head, 0, 0, MZ + z); r.rotation.z = from - PI / 2; }
  for (let i = 0; i < 6; i++) { const l = part(.474, .012, MZ - .18 + i * .072, matte('#4d535e', .5)); l.castShadow = false; }
  const coil = new T.MeshStandardMaterial({ color: '#c8733a', roughness: .32, metalness: .8, emissive: k.hot, emissiveIntensity: 0 }), NC = 7;
  for (let i = 0; i < NC; i++) { const a = from + (i + .5) * arc / NC - PI / 2, g = new T.Group(); head.add(g); g.position.set(Math.cos(a) * .39, Math.sin(a) * .39, MZ); g.rotation.z = a; mesh(new T.RoundedBoxGeometry(.13, .27, .64, 3, .06), coil, g); }
  const rotor = new T.Group(); head.add(rotor); cz(.25, .25, .5, MZ, steel('#6f7784', .3, .85), rotor); cz(.055, .055, 1.36, -.62, steel('#d5d9e0', .22), rotor, 24);
  for (let i = 0; i < 8; i++) { const a = i * PI / 4, m = mesh(new T.BoxGeometry(.03, .06, .5), steel(i % 2 ? '#d7dbe2' : '#343942', .3, .7), rotor, Math.cos(a) * .235, Math.sin(a) * .235, MZ); m.rotation.z = a - PI / 2; }
  const glow = mesh(new T.PlaneGeometry(2.4, 2.4), new T.MeshBasicMaterial({ map: glowTex(), color: k.hot, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), rig); glow.castShadow = glow.receiveShadow = false;
  // the cover slides off along the axis
  const cover = new T.Group(); head.add(cover); const cm = body.clone(), cv = matte('#0d0e12', .6); cm.transparent = cv.transparent = true;
  cz(.54, .54, .72, -.8, cm, cover); cz(.54, .4, .16, -1.24, cm, cover); cz(.4, .3, .05, -1.345, cm, cover);
  for (let i = 0; i < 16; i++) { const a = i * PI / 8, m = mesh(new T.BoxGeometry(.012, .05, .4), cv, cover, Math.cos(a) * .538, Math.sin(a) * .538, -.84); m.rotation.z = a; m.castShadow = false; }
  // neck, collar, pole: they do not turn with the head
  mesh(new T.RoundedBoxGeometry(.3, .5, .3, 3, .06), body, rig, 0, -.66, 0); mesh(new T.CylinderGeometry(.13, .15, .5, 32), body, rig, 0, -1.08, 0);
  const arm = mesh(new T.RoundedBoxGeometry(.24, .2, .62, 3, .06), body, head, 0, -.52, -.36);
  mesh(new T.CylinderGeometry(.075, .075, 2.6, 28), steel('#c3c8d0', .25), rig, 0, -2.4, 0); mesh(new T.CylinderGeometry(.13, .13, .36, 28), dark, rig, 0, -3.5, 0); mesh(new T.CylinderGeometry(.1, .1, 1.8, 28), body, rig, 0, -4.4, 0);
  arm.castShadow = false; plate.receiveShadow = true;
  // air: drawn in behind, blown out in front, a slow twist on the way
  const air = Array.from({ length: 84 }, (_, i) => { const m = mesh(new T.BoxGeometry(.02, .02, .6), new T.MeshBasicMaterial({ color: i % 3 ? k.c2 : k.hot, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), head); m.castShadow = m.receiveShadow = false; return [m, rnd() * PI * 2, .34 + Math.sqrt(rnd()) * .82, rnd(), i < 62, .8 + rnd() * .5]; });
  const BACK = 2.02, FRONT = .56, blowEnd = Math.min(END, B.blow + .85);
  const go = camera(cam, [[0, [0, 1.2, 15], [0, .12, 0]], [B.spin, [-.3, 1.7, 12.8], [-.42, .3, 0]], [B.blow, [-.3, 1.6, 12.4], [-.42, .3, 0]], [blowEnd, [.2, 1.3, 14.2], [.3, .2, 0]], [END + .02, [.2, 1.1, 13.7], [.3, .22, 0]]]);
  const open = Math.min(.4, B.spin * .4), W1 = 7.5, UP = 1.1;
  const angle = t => { const a = Math.max(0, t - B.spin + .1); return -(a < UP ? a * a / (2 * UP) : a - UP / 2) * W1; };       // from t alone: frames render in any order
  return t => { go(t);
    const back = seg(t, .05, B.spin), fr = seg(t, B.blow - .1, B.blow + .75), yaw = lerp(lerp(.3, BACK, back), FRONT, fr) + Math.sin(t * .8) * .025;
    head.rotation.y = yaw; rig.position.y = Math.sin(t * 1.3) * .02;
    const off = seg(t, open, B.spin + .05) * (1 - seg(t, B.blow - .05, B.blow + .5)); cover.position.z = -off * 1.5; cm.opacity = cv.opacity = 1 - cl((off - .35) / .5); cover.visible = off < .84; cover.traverse(m => { m.castShadow = off < .35; });
    const on = seg(t, B.spin - .05, B.spin + .35), a = angle(t); spin.rotation.z = rotor.rotation.z = a;
    coil.emissiveIntensity = on * (.42 + .16 * Math.sin(t * 15)); bm.emissiveIntensity = on * .05;
    glow.position.set(Math.sin(yaw) * MZ, 0, Math.cos(yaw) * MZ + .7); glow.material.opacity = on * (1 - fr) * .34;
    const blow = seg(t, B.blow + .35, B.blow + .8);
    for (const [m, an, r, ph, front, v] of air) { const u = (t * v * 1.1 + ph) % 1, w = an - u * .7; const z = front ? lerp(.45, 3.7, u) : lerp(-2.3, -.5, u), q = r * (front ? 1 + u * .18 : 1.25 - u * .25); m.position.set(Math.cos(w) * q, Math.sin(w) * q, z); m.material.opacity = blow * (front ? .8 : .4) * Math.min(cl(u * 6), cl((1 - u) * 2.5)); }
    rig.updateMatrixWorld(true);
    if (t < B.spin) k.title('เปิดดูข้างใน', 'พัดลม', fade(t, 0, B.spin, .15));
    else if (t < B.blow) k.title('มอเตอร์หมุน', `${N} ใบพัด`, fade(t, B.spin, B.blow, .15));
    else { const v = f.inch * seg(t, B.blow, B.blow + .9, out); k.title('พัดลมขนาด', `${v > f.inch * .995 ? f.inch : Math.round(v)} นิ้ว`, fade(t, B.blow, 99, .15)); }
    k.label('มอเตอร์', head, V(-.42, .2, MZ), 170, 400, fade(t, B.spin + .3, B.blow)); k.label('ใบพัด', spin, V(0, 0, .1), 500, 610, fade(t, B.spin + .6, B.blow));
    k.label('ลมพุ่งผ่านตะแกรง', head, V(.5, -.55, .4), 420, 640, fade(t, B.blow + .75, 99));
  };
}
