// Portable fan, two bodies off the product picture: "jet" = a barrel (the motor and a small fan sit in the tube, the air shoots out of the front),
// "round" = a flat round grille on a handle. The shell opens, the motor lights up and turns the blades, then the air runs through while the number the
// listing prints counts up. spec.facts: {form, ms (wind speed), levels, inch, colour}, every number may be missing. How many blades, how fast the
// motor runs, the battery and what else sits in the grip are not on a listing: nothing of it is named, the grip stays closed. No brand print.
import { rnd, cl, lerp, seg, fade, out, mesh, camera, steel, matte, glowTex } from './lib.js';
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, PI = Math.PI, V = (x, y, z = 0) => new T.Vector3(x, y, z), jet = f.form === 'jet';
  const skin = { white: '#dfe3e9', black: '#363c48', blue: '#1f6fb4', red: '#a82a34', pink: '#e59ab4', green: '#2d8a68', purple: '#6a4aa8', gray: '#7d848f', beige: '#d9cbb0', orange: '#e0722a', yellow: '#e2b935' }[f.colour] || '#5b6472';
  k.floor.position.y = jet ? -2.75 : -4.3;
  const rig = new T.Group(), head = new T.Group(), cover = new T.Group(), spin = new T.Group(); s.add(rig); rig.add(head); head.add(cover);
  const shell = new T.MeshStandardMaterial({ color: skin, roughness: .4, metalness: .15, side: T.DoubleSide }), lid = shell.clone(), dark = matte('#17191e', .55), lidDark = dark.clone(), wire = steel('#59616e', .3, .75), lidWire = wire.clone();
  for (const m of [lid, lidDark, lidWire]) m.transparent = true;
  // the head's own axis is z, the front looks to +z: cz = a cylinder on it, r1 = the front end
  const cz = (r1, r2, h, z, m, g, n = 48) => { const c = mesh(new T.CylinderGeometry(r1, r2, h, n), m, g, 0, 0, z); c.rotation.x = PI / 2; return c; };
  const ring = (r, w, z, m, g) => mesh(new T.TorusGeometry(r, w, 10, 72), m, g, 0, 0, z);
  const coil = new T.MeshStandardMaterial({ color: '#c8733a', roughness: .32, metalness: .8, emissive: k.hot, emissiveIntensity: 0 }), fin = new T.MeshStandardMaterial({ color: '#dfe5ec', roughness: .3, metalness: .3, side: T.DoubleSide, emissive: k.c2, emissiveIntensity: 0 });
  // blades: twisted sheets between r0 and r1, `deep` = how far they lean along the axis
  const fan = (n, r0, r1, wide, deep, z) => { const U = 10, W = 8, p = [], q = []; for (let j = 0; j <= W; j++) for (let i = 0; i <= U; i++) { const u = i / U - .5, v = j / W, tip = r1 - .16 * r1 * Math.pow(Math.abs(u) * 2, 3), r = lerp(r0, tip, v), a = u * wide * lerp(.7, 1, v) + v * .3; p.push(r * Math.cos(a), r * Math.sin(a), -u * deep); }
    for (let j = 0; j < W; j++) for (let i = 0; i < U; i++) { const a = j * (U + 1) + i, b = a + U + 1; q.push(a, b, a + 1, b, b + 1, a + 1); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array(p), 3)); g.setIndex(q); g.computeVertexNormals(); for (let i = 0; i < n; i++) mesh(g, fin, spin, 0, 0, z).rotation.z = i * PI * 2 / n; };
  // motor: six coils round a rotor, open towards the side we look from
  const motor = (r, h, z, gap, bare) => { const m = new T.Group(); head.add(m); m.position.z = z; const iron = new T.MeshStandardMaterial({ color: '#8a919d', roughness: .38, metalness: .8, side: T.DoubleSide }), OPEN = .8 * PI, arc = 2 * PI - OPEN, from = gap + OPEN / 2;
    for (const q of [r, r * .7]) { const c = mesh(new T.CylinderGeometry(q, q, h, 48, 1, true, from, arc), iron, m); c.rotation.x = PI / 2; }
    for (const e of bare ? [-h / 2] : [-h / 2, h / 2]) mesh(new T.RingGeometry(r * .7, r, 48, 1, 0, arc), iron, m, 0, 0, e).rotation.z = from - PI / 2;
    for (let i = 0; i < 6; i++) { const a = from + (i + .5) * arc / 6 - PI / 2, g = new T.Group(); m.add(g); g.position.set(Math.cos(a) * r * .84, Math.sin(a) * r * .84, 0); g.rotation.z = a; mesh(new T.RoundedBoxGeometry(r * .28, r * .62, h * 1.3, 3, r * .1), coil, g); }
    cz(r * .52, r * .52, h, z, steel('#6f7784', .3, .85), spin); for (let i = 0; i < 8; i++) { const a = i * PI / 4, b = mesh(new T.BoxGeometry(.03, r * .14, h), steel(i % 2 ? '#d7dbe2' : '#343942', .3, .7), spin, Math.cos(a) * r * .5, Math.sin(a) * r * .5, z); b.rotation.z = a - PI / 2; } };
  let mP, bP, inP, outP, airR, air0, air1, look, turnTo;
  if (jet) {
    // barrel: the far half stays, the near half is the cover. rotation: the cylinder's y becomes z, its angle PI/2 = the side at +x
    const half = (r1, r2, h, z, m, l) => { const a = mesh(new T.CylinderGeometry(r1, r2, h, 48, 1, true, PI, PI), m, head, 0, 0, z), b = mesh(new T.CylinderGeometry(r1, r2, h, 48, 1, true, 0, PI), l, cover, 0, 0, z); a.rotation.x = b.rotation.x = PI / 2; };
    half(.98, .86, 2.5, 0, shell, lid); half(1.02, .98, .2, 1.34, wire, lidWire); half(.86, .7, .22, -1.36, shell, lid);
    ring(1, .05, 1.44, wire, head); for (const q of [.3, .55, .78]) ring(q, .014, 1.4, wire, head); for (let i = 0; i < 9; i++) mesh(new T.BoxGeometry(1.94, .022, .022), wire, head, 0, 0, 1.4).rotation.z = i * PI / 9;
    ring(.7, .04, -1.47, wire, head); for (const q of [.24, .46]) ring(q, .014, -1.46, wire, head); for (let i = 0; i < 6; i++) mesh(new T.BoxGeometry(1.4, .02, .02), wire, head, 0, 0, -1.46).rotation.z = i * PI / 6;
    motor(.42, .62, -.35, PI / 2); cz(.05, .05, 1.5, .05, steel('#d5d9e0', .22), spin, 20); cz(.13, .27, .3, .92, dark, spin); cz(.27, .27, .3, .62, dark, spin); fan(9, .25, .88, .62, .34, .64);
    for (let i = 0; i < 3; i++) { const a = PI * (.75 + i * .25), b = mesh(new T.BoxGeometry(.48, .04, .4), dark, head, Math.cos(a) * .65, Math.sin(a) * .65, -.35); b.rotation.z = a; }            // struts to the far wall
    // joint and grip, closed
    mesh(new T.CylinderGeometry(.2, .26, .34, 32), wire, rig, 0, -1.08, 0); mesh(new T.RoundedBoxGeometry(1.02, 1.35, .72, 5, .2), shell, rig, 0, -1.88, 0); mesh(new T.CylinderGeometry(.09, .09, .05, 24), wire, rig, .1, -1.6, .37).rotation.x = PI / 2;
    mP = V(.3, .25, -.35); bP = V(.6, -.3, .64); inP = V(.3, .3, -1.6); outP = V(.2, .3, 1.7); airR = .74; air0 = -3; air1 = 5; look = [[0, -.35], [0, .05], [-.25, -.1]]; turnTo = [-.55, -1.12, -.86];
  } else {
    const RR = 1.3, dome = (r, d) => d * (1 - Math.pow(r / RR, 4)), dummy = new T.Group();
    for (const [d, n, g, m, rs] of [[.36, 40, cover, lidWire, [.55, .85, 1.1]], [-.34, 32, head, wire, [.6, .95]]]) { const pts = Array.from({ length: 9 }, (_, i) => { const r = lerp(RR, .28, i / 8); return V(r, 0, dome(r, d)); }), w = new T.InstancedMesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts), 14, .011, 5), m, n); w.castShadow = true;
      for (let i = 0; i < n; i++) { dummy.rotation.z = i * PI * 2 / n; dummy.updateMatrix(); w.setMatrixAt(i, dummy.matrix); } g.add(w); for (const r of rs) ring(r, .012, dome(r, d), m, g); }
    ring(RR, .05, .04, lid, cover); cz(.27, .3, .06, .38, lid, cover); ring(RR, .06, -.04, shell, head);
    cz(.44, .4, .2, -.42, shell, head); motor(.5, .24, .16, PI, true); cz(.06, .06, .8, -.05, steel('#d5d9e0', .22), spin, 20); cz(.34, .36, .14, -.1, dark, spin); fan(5, .32, 1.14, .95, .3, -.1);
    mesh(new T.CylinderGeometry(.2, .24, .3, 32), wire, rig, 0, -1.46, 0); mesh(new T.RoundedBoxGeometry(.62, 2.1, .52, 5, .22), shell, rig, 0, -2.62, 0); mesh(new T.CylinderGeometry(.1, .1, .05, 24), wire, rig, 0, -2.1, .27).rotation.x = PI / 2;
    mP = V(-.2, .2, .3); bP = V(.75, -.35, 0); inP = V(.5, .5, -1); outP = V(-.4, -.5, 1); airR = 1.05; air0 = -2.2; air1 = 3.8; look = [[0, -.8], [0, .05], [.2, -.3]]; turnTo = [.35, .3, .85];
  }
  head.add(spin); cover.traverse(m => { m.castShadow = false; });
  const glow = mesh(new T.PlaneGeometry(2.2, 2.2), new T.MeshBasicMaterial({ map: glowTex(), color: k.hot, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), rig, 0, 0, .9); glow.castShadow = glow.receiveShadow = false;
  const air = Array.from({ length: 80 }, (_, i) => { const m = mesh(new T.BoxGeometry(.02, .02, .55), new T.MeshBasicMaterial({ color: i % 3 ? k.c2 : k.hot, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), head); m.castShadow = m.receiveShadow = false; return [m, rnd() * PI * 2, .32 + Math.sqrt(rnd()) * .62, rnd(), .85 + rnd() * .4]; });
  const end = Math.min(END, B.gust + .85), near = jet ? 10.6 : 10.4, far = jet ? 13.6 : 14.4, [a, b, c] = look;
  const go = camera(cam, [[0, [a[0], a[1] + 1.1, 15], [...a, 0]], [B.whirl, [b[0], b[1] + 1.2, near], [...b, 0]], [B.gust, [b[0] + .1, b[1] + 1.1, near - .4], [...b, 0]], [end, [c[0], c[1] + 1, far], [...c, 0]], [END + .02, [c[0] + .1, c[1] + .9, far - .5], [...c, 0]]]);
  const open = Math.min(.35, B.whirl * .35), UP = .9, turn = t => { const x = Math.max(0, t - B.whirl + .1); return (x < UP ? x * x / (2 * UP) : x - UP / 2) * 9; };       // from t alone: frames render in any order
  const [small, value, unit] = f.ms ? ['ความเร็วลมตามสเปกร้าน', f.ms, ' m/s'] : f.levels ? ['ปรับแรงลมได้', f.levels, ' ระดับ'] : f.inch ? ['พัดลมขนาด', f.inch, ' นิ้ว'] : ['เป่าลมออก', 0, 'ด้านหน้า'];
  return t => { go(t);
    const yaw = lerp(lerp(turnTo[0], turnTo[1], seg(t, 0, B.whirl)), turnTo[2], seg(t, B.gust - .05, B.gust + .75)) + Math.sin(t * .8) * .025; head.rotation.y = yaw; rig.position.y = jet ? 0 : Math.sin(t * 1.3) * .025;
    const off = seg(t, open, B.whirl + .05) * (jet ? 1 : 1 - seg(t, B.gust - .05, B.gust + .5)); if (jet) cover.position.set(off * 1.7, off * .5, 0); else cover.position.set(0, off * .5, off * 1.7);
    lid.opacity = lidDark.opacity = lidWire.opacity = 1 - cl((off - .3) / .5); cover.visible = off < .8;
    const on = seg(t, B.whirl - .05, B.whirl + .35), fl = seg(t, B.gust + (jet ? 0 : .3), B.gust + .6); spin.rotation.z = -turn(t);
    coil.emissiveIntensity = on * ((jet ? .42 : .6) + .16 * Math.sin(t * 15)); fin.emissiveIntensity = on * .08; glow.material.opacity = on * (.32 - fl * .22);
    for (const [m, an, r, ph, v] of air) { const u = (t * v * .95 + ph) % 1, z = lerp(air0, air1, u), w = an - u * 1.1, q = r * airR * (z < -.4 ? 1 + (-.4 - z) * .16 : 1 + Math.max(0, z - 1.4) * .1); m.position.set(Math.cos(w) * q, Math.sin(w) * q, z); m.material.opacity = fl * .8 * Math.min(cl(u * 6), cl((1 - u) * 3)); }
    rig.updateMatrixWorld(true);
    if (t < B.whirl) k.title('เปิดดูข้างใน', 'พัดลมพกพา', fade(t, 0, B.whirl, .15));
    else if (t < B.gust) k.title('มอเตอร์หมุน', 'ใบพัด', fade(t, B.whirl, B.gust, .15));
    else { const v = value * seg(t, B.gust, B.gust + .9, out); k.title(small, value ? `${v > value * .995 ? value : Math.round(v)}${unit}` : unit, fade(t, B.gust, 99, .15)); }
    const o1 = fade(t, B.whirl + .3, B.gust), o2 = fade(t, B.gust + .75, 99); k.label('มอเตอร์', head, mP, ...(jet ? [500, 372] : [170, 372]), o1); k.label('ใบพัด', head, bP, ...(jet ? [170, 620] : [510, 620]), o1);
    if (jet) { k.label('ลมเข้า', head, inP, 520, 372, o2); k.label('ลมออก', head, outP, 150, 620, o2); } else k.label('ลมออก', head, outP, 500, 620, o2);
  };
}
