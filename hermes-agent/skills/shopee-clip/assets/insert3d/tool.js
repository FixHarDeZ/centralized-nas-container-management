// Cordless hand tool (drill, screwdriver, wrench): the near half of the body lifts off, power runs up from the foot of the grip and the motor
// turns, then the gear stage slides apart and the force comes out at the tip while the torque counts up.
// spec.facts: {nm, volt (one of them at least), brushless, body "pistol" | "straight" | "ratchet", tip "chuck" | "bit" | "socket", colour}.
// The gear ratio, the rpm, a hammer or what the motor looks like is not on a listing: one plain planetary stage is drawn and none of it is
// named. No battery pack is drawn: many listings sell the bare tool. No brand print.
import { cl, lerp, io, seg, fade, out, mesh, camera, steel, matte, glowTex } from './lib.js';
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, PI = Math.PI, pistol = f.body === 'pistol', angle = f.body === 'ratchet';
  const skin = { white: '#e4e7ec', black: '#2b2f37', blue: '#1f7fc4', red: '#b3202b', pink: '#e59ab4', green: '#2d8a68', purple: '#6a4aa8', gray: '#7d848f', beige: '#d9cbb0', orange: '#e0722a', yellow: '#e2b935' }[f.colour] || '#4a515e';
  const V = (x, y, z) => new T.Vector3(x, y, z), roll = pistol ? 0 : -.5;
  // `rig` stands in the scene; `tool` = the far half and the works, `near` = the half that comes off, straight toward the viewer
  const rig = new T.Group(); s.add(rig); const tool = new T.Group(), near = new T.Group(); rig.add(tool, near);
  k.floor.position.y = pistol ? -2.75 : -2.1;
  const flat = (shape, z, h, mat, parent, bevel = 0) => mesh(new T.ExtrudeGeometry(shape, { depth: h, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 5, curveSegments: 24 }), mat, parent, 0, 0, z);
  const poly = (pts, r, P = T.Shape) => { const p = new P(), n = pts.length; pts.forEach((q, i) => { const a = pts[(i + n - 1) % n], b = pts[(i + 1) % n], to = (u) => { const d = Math.hypot(u[0] - q[0], u[1] - q[1]), w = Math.min(q[2] ?? r, d * .48) / d; return [q[0] + (u[0] - q[0]) * w, q[1] + (u[1] - q[1]) * w]; }, s1 = to(a), s2 = to(b); i ? p.lineTo(...s1) : p.moveTo(...s1); p.quadraticCurveTo(q[0], q[1], ...s2); }); p.closePath(); return p; };
  const see = (color, roughness = .4, metalness = .15) => new T.MeshStandardMaterial({ color, roughness, metalness, transparent: true, side: T.DoubleSide });
  // the axis: motor, gears and tip in a row. Local +y of `ax` runs to the nose (world -x)
  const ax = new T.Group(); tool.add(ax); ax.rotation.z = PI / 2;
  const R = pistol ? .5 : .4, REAR = pistol ? 1.2 : 1.8, NOSE = -.62;
  const outer = pistol ? [[NOSE, R], [REAR - .1, R], [REAR, R - .2], [REAR, -R + .16], [.98, -R - .04], [.86, -.98], [1.02, -1.98], [1.24, -2.12], [1.24, -2.56], [-.46, -2.56], [-.46, -2.2], [.16, -1.98], [.12, -1.05], [-.1, -.62], [NOSE, -R]]
    : [[NOSE, R], [REAR - .16, R - .02], [REAR, R - .16], [REAR, -R + .16], [REAR - .16, -R + .02], [NOSE, -R]];
  const inner = pistol ? [[NOSE + .06, R - .08], [REAR - .16, R - .08], [REAR - .1, -R + .16], [.84, -R - .02], [.72, -1], [.88, -2.06], [1.12, -2.2], [1.12, -2.46], [-.34, -2.46], [-.34, -2.28], [.3, -2.06], [.26, -1.02], [.06, -.5], [NOSE + .06, -R + .08]]
    : [[NOSE + .06, R - .08], [REAR - .14, R - .1], [REAR - .14, -R + .1], [NOSE + .06, -R + .08]];
  const skinF = see(skin), darkF = see('#17191e', .62), BV = .1;
  flat(poly(outer, .14), -.44, .06, skinF, tool, BV);
  { const w = poly(outer, .14); w.holes.push(poly(inner, .1, T.Path)); flat(w, -.34, .3, skinF, tool); }
  flat(poly(inner, .1), -.33, .01, darkF, tool);
  const skinN = see(skin), darkN = see('#17191e', .62), grey = see('#aab0ba', .3, .85);
  flat(poly(outer, .14), 0, .34, skinN, near, BV);
  const pad = (pts, r) => flat(poly(pts, r), .4, .05, darkN, near, .025);
  if (pistol) {
    pad([[.36, -.86], [.76, -.8], [.9, -1.9], [.3, -1.9]], .1); pad([[.52, .36], [1.12, .36], [1.12, -.3], [.62, -.3]], .1);
    for (let i = 0; i < 3; i++) { const b = mesh(new T.RoundedBoxGeometry(.34, .06, .03, 2, .012), skinN, near, .86, .2 - i * .17, .49); b.castShadow = false; }
  } else { pad([[.2, R - .16], [REAR - .4, R - .16], [REAR - .4, -R + .16], [.2, -R + .16]], .14); }
  const trig = pistol ? poly([[.18, -.62], [.0, -.66], [-.08, -.9], [.02, -1.12], [.2, -1.12]], .06) : poly([[-.3, .02], [-.02, .02], [-.02, -.18], [-.3, -.18]], .08);
  const trigger = flat(trig, pistol ? -.16 : .44, pistol ? .32 : .05, pistol ? matte('#16181d', .5) : darkN, pistol ? tool : near, .03);
  // front case round the gears: a far half that stays, a near half that goes. Metal on a wrench, dark on the others
  const metal = f.tip === 'socket', caseF = see(metal ? '#b9bec7' : '#23262d', metal ? .32 : .5, metal ? .85 : .2), caseN = caseF.clone();
  const CR = Math.max(R, .46), cone = (r1, r2, h, y, m, parent, a = 0) => mesh(new T.CylinderGeometry(r1, r2, h, 40, 1, true, a - PI / 2, PI), m, parent, 0, y);
  const axN = new T.Group(); near.add(axN); axN.rotation.z = PI / 2;
  for (const [m, g, a] of [[caseF, ax, PI], [caseN, axN, 0]]) { cone(CR, CR + .03, .3, .72, m, g, a); cone(.24, CR, .26, 1, m, g, a); }
  // motor: the far half of the windings, the rotor turns in front of it
  const cop = steel('#c8733a', .32, .85), M0 = -.52, motor = new T.Group(); ax.add(motor); motor.position.y = M0;
  mesh(new T.CylinderGeometry(.37, .37, .56, 40, 1, true, PI / 2, PI), new T.MeshStandardMaterial({ color: '#59606c', roughness: .4, metalness: .8, side: T.DoubleSide }), motor);
  const coils = new T.MeshStandardMaterial({ color: '#c8733a', roughness: .32, metalness: .8, emissive: k.hot, emissiveIntensity: 0 });
  for (let i = 0; i < 7; i++) { const a = PI / 2 + (i + .5) * PI / 7; const c = mesh(new T.RoundedBoxGeometry(.13, .72, .11, 3, .05), coils, motor, Math.sin(a) * .32, 0, Math.cos(a) * .32); c.rotation.y = a; }
  const rotor = new T.Group(); motor.add(rotor);
  mesh(new T.CylinderGeometry(.2, .2, .58, 40), steel('#7d8490', .35), rotor);
  for (let i = 0; i < 4; i++) { const a = i * PI / 2, m = mesh(new T.RoundedBoxGeometry(.15, .52, .05, 2, .02), steel(i % 2 ? '#d7dbe2' : '#3a3f4a', .3, .7), rotor, Math.sin(a) * .195, 0, Math.cos(a) * .195); m.rotation.y = a; }
  mesh(new T.CylinderGeometry(.045, .045, 1.24, 20), steel('#d5d9e0', .25), rotor, 0, .06);
  for (let i = 0; i < 9; i++) { const a = i * PI * 2 / 9, b = mesh(new T.BoxGeometry(.02, .1, .2), matte('#2a2e36', .5), rotor, Math.sin(a) * .2, -.46, Math.cos(a) * .2); b.rotation.y = a + .35; }
  mesh(new T.CylinderGeometry(.1, .1, .1, 24), matte('#2a2e36', .5), rotor, 0, -.46);
  const glow = mesh(new T.PlaneGeometry(1.7, 1.7), new T.MeshBasicMaterial({ map: glowTex(), color: k.hot, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), tool, -M0, 0, .45); glow.castShadow = false;
  // planetary stage: sun 12, three planets 12, ring 36 -> the carrier turns at a quarter of the motor. Teeth mesh at every angle
  const MOD = .0205, gear = (n, hole) => { const p = new T.Shape(), r = n * MOD / 2; for (let i = 0; i < n; i++) { const a = i * PI * 2 / n, w = PI * 2 / n; for (const [u, q] of [[-.29, -1.15], [-.13, .95], [.13, .95], [.29, -1.15]]) { const x = r + q * MOD, b = a + u * w; i || u > -.29 ? p.lineTo(x * Math.cos(b), x * Math.sin(b)) : p.moveTo(x * Math.cos(b), x * Math.sin(b)); } } p.closePath(); if (hole) { const h = new T.Path(); h.absarc(0, 0, hole, 0, PI * 2); p.holes.push(h); } return p; };
  const wheel = (shape, h, m, parent, y = 0) => { const g = new T.Group(); parent.add(g); g.position.y = y; const q = mesh(new T.ExtrudeGeometry(shape, { depth: h, bevelEnabled: true, bevelSize: .006, bevelThickness: .008, bevelSegments: 1, curveSegments: 40 }), m, g); q.rotation.x = -PI / 2; return g; };
  const stage = new T.Group(); ax.add(stage); const brass = steel('#d9a441', .3, .85), bright = steel('#cdd3dc', .25, .9);
  const sun = wheel(gear(12), .16, bright, stage), planets = new T.Group(); stage.add(planets); const CD = 12 * MOD;
  const pl = [0, 1, 2].map(i => { const a = i * PI * 2 / 3, g = wheel(gear(12, .035), .14, brass, planets, .01); g.position.x = Math.cos(a) * CD; g.position.z = -Math.sin(a) * CD; mesh(new T.CylinderGeometry(.032, .032, .2, 20), bright, planets, g.position.x, .08, g.position.z); return [g, a]; });
  { const p = new T.Shape(); p.absarc(0, 0, 36 * MOD / 2 + .075, 0, PI * 2); const n = 36, r = n * MOD / 2, h = new T.Path(); for (let i = 0; i < n; i++) { const a = i * PI * 2 / n, w = PI * 2 / n; for (const [u, q] of [[-.24, 1.15], [-.1, -.8], [.1, -.8], [.24, 1.15]]) { const x = r + q * MOD, b = a + u * w; i || u > -.24 ? h.lineTo(x * Math.cos(b), x * Math.sin(b)) : h.moveTo(x * Math.cos(b), x * Math.sin(b)); } } h.closePath(); p.holes.push(h); wheel(p, .16, steel('#747c89', .35, .85), stage); }
  // the tip: its own group on the axis, turns with the carrier
  const HEAD = angle ? 1.52 : 1.12, hold = new T.Group(), link = new T.Group(), tip = new T.Group(); ax.add(hold, link); hold.add(tip); if (angle) hold.rotation.x = PI / 2; const blk = steel('#3b3f49', .34, .75), cyl = (r1, r2, h, y, m = blk, n = 40) => mesh(new T.CylinderGeometry(r1, r2, h, n), m, tip, 0, y);
  mesh(new T.CylinderGeometry(.3, .3, .05, 40), bright, link, 0, -.3); mesh(new T.CylinderGeometry(.09, .09, .5, 24), bright, link, 0, -.06);
  if (angle) {          // the flat round head: a case that opens with the body, a toothed wheel, the socket on it
    const lid = new T.Group(); axN.add(lid); lid.position.y = HEAD; lid.rotation.x = PI / 2;
    mesh(new T.CylinderGeometry(.47, .43, .26, 48), caseF, hold, 0, -.17); mesh(new T.CylinderGeometry(.43, .47, .22, 48, 1, true), caseN, lid, 0, .1);
    const lidS = new T.Shape(), eye = new T.Path(); lidS.absarc(0, 0, .43, 0, PI * 2); eye.absarc(0, 0, .2, 0, PI * 2); lidS.holes.push(eye); const m = mesh(new T.ExtrudeGeometry(lidS, { depth: .03, bevelEnabled: false, curveSegments: 40 }), caseN, lid, 0, .2); m.rotation.x = -PI / 2;
  }
  let TOP = .8;
  if (f.tip === 'chuck') { cyl(.3, .3, .3, .2); cyl(.17, .3, .28, .49); for (let i = 0; i < 20; i++) { const a = i * PI / 10, r = mesh(new T.BoxGeometry(.03, .2, .02), steel('#3a3e47', .4), tip, Math.sin(a) * .3, .2, Math.cos(a) * .3); r.rotation.y = a; } for (let i = 0; i < 3; i++) { const a = i * PI * 2 / 3; mesh(new T.BoxGeometry(.06, .12, .06), bright, tip, Math.sin(a) * .08, .67, Math.cos(a) * .08); } cyl(.05, .05, .5, .9, bright, 24); cyl(.004, .05, .1, 1.2, bright, 24); TOP = 1.2; }
  else if (f.tip === 'bit') { cyl(.17, .2, .24, .14, blk); cyl(.12, .12, .16, .32, bright); cyl(.075, .075, .42, .58, bright, 6); cyl(.05, .07, .1, .84, bright, 6); { const p = mesh(new T.BoxGeometry(.03, .12, .1), bright, tip, 0, .93); const q = mesh(new T.BoxGeometry(.1, .12, .03), bright, tip, 0, .93); p.castShadow = q.castShadow = false; } TOP = .95; }
  else { mesh(new T.RoundedBoxGeometry(.18, .3, .18, 2, .02), bright, tip, 0, .24); cyl(.22, .19, .2, .32); const hex = new T.Shape(); hex.absarc(0, 0, .27, 0, PI * 2); const h = new T.Path(); for (let i = 0; i < 6; i++) h[i ? 'lineTo' : 'moveTo'](Math.cos(i * PI / 3) * .19, Math.sin(i * PI / 3) * .19); h.closePath(); hex.holes.push(h); wheel(hex, .42, blk, tip, .42); mesh(new T.CylinderGeometry(.2, .2, .02, 30), matte('#0c0d10'), tip, 0, .5); TOP = .84; }
  if (angle) wheel(gear(32), .14, brass, tip, .01).scale.set(1.15, 1, 1.15);
  // the force: two arrows that turn round the tip
  const swirl = new T.Group(); hold.add(swirl); const amber = new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, toneMapped: false });
  for (const a of [0, PI]) { const g = new T.Group(); swirl.add(g); g.rotation.y = a; const arc = mesh(new T.TorusGeometry(.5, .028, 10, 40, PI * .68), amber, g); arc.rotation.x = -PI / 2; const e = PI * .68, h = mesh(new T.CylinderGeometry(0, .095, .2, 20), amber, g, Math.cos(e) * .5, 0, -Math.sin(e) * .5); h.rotation.set(-PI / 2, 0, e, 'YXZ'); h.rotation.set(0, 0, 0); h.quaternion.setFromUnitVectors(V(0, 1, 0), V(-Math.sin(e), 0, -Math.cos(e)).normalize()); arc.castShadow = h.castShadow = false; }
  // the way of the power: from the foot of the grip (straight tools: the rear end) to the motor
  const way = pistol ? [[.4, -2.36], [.56, -1.9], [.5, -1.1], [.52, -.56], [.52, -.3]] : [[REAR - .16, 0], [1.45, .06], [1.25, -.04], [1.08, .02], [.9, 0]], curve = new T.CatmullRomCurve3(way.map(([x, y]) => V(x, y, -.16)));
  for (const [dz, c] of [[-.05, '#b3202b'], [.05, '#15171c']]) { const m = mesh(new T.TubeGeometry(new T.CatmullRomCurve3(way.map(([x, y]) => V(x + (pistol ? dz : 0), y + (pistol ? 0 : dz), -.24))), 40, .03, 8), matte(c, .5), tool); m.castShadow = false; }
  const NB = 12, bits = Array.from({ length: NB }, (_, i) => { const m = mesh(new T.RoundedBoxGeometry(.1, .1, .1, 3, .05), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, toneMapped: false }), tool); m.castShadow = false; return [m, i / NB]; });
  const L = f.tip === 'chuck' ? -.16 : 0, far = L ? .9 : 0, nose = B.drive ? [[B.drive + .75, [-8.2, 1.9, 7.4 + far], [-1.4 + L, -.05, 0]], [END + .01, [-8.5, 2.1, 6.6 + far], [-1.45 + L, -.05, 0]]] : [];
  const go = camera(cam, pistol ? [[0, [-3.2, 1.5, 12.8 + far], [-.42 + L, -.28, 0]], [B.motor, [-1.6, 1, 11.8 + far], [-.4 + L, -.3, 0]], [B.drive || END, [-1.2, .8, 11.4 + far], [-.4 + L, -.26, 0]], ...nose]
    : [[0, [-3, 1.6, 13.6 + far], [-.12 + L, .32, 0]], [B.motor, [-1.4, 1.2, 12.6 + far], [-.05 + L, .36, 0]], [B.drive || END, [-1, 1, 12.2 + far], [-.05 + L, .4, 0]], ...nose]);
  const open = Math.min(.3, B.motor * .2), done = Math.max(open + .6, B.motor - .05), W0 = 6;
  const spin = t => { const a = Math.max(0, t - B.motor + .1), up = .6; return (a < up ? a * a / (2 * up) : a - up / 2) * W0; };      // from t alone: frames render in any order
  return t => { go(t);
    const u = seg(t, open, done), dr = B.drive ? seg(t, B.drive, B.drive + .8) : 0, on = seg(t, B.motor - .05, B.motor + .3);
    rig.position.y = Math.sin(t * 1.3) * .02; near.position.set(-u * .3, -u * .35, u * 2.4); near.rotation.y = -u * .3; near.visible = u < .98;
    for (const m of [skinN, darkN, caseN]) m.opacity = 1 - cl((u - .4) / .5); near.traverse(m => { m.castShadow = u < .4; });
    for (const m of [skinF, darkF]) m.opacity = 1 - dr * .72; caseF.opacity = 1 - dr; caseF.visible = dr < .98;
    const a = spin(t); rotor.rotation.y = sun.rotation.y = a; planets.rotation.y = a / 4; for (const [g, p] of pl) g.rotation.y = p + PI / 12 - a * .75; tip.rotation.y = a / 4;
    stage.position.y = .56 + dr * .42; stage.scale.setScalar(1 + dr * .75); hold.position.y = HEAD + dr * 1.05; link.position.y = 1.12 + dr * 1.05; link.rotation.y = a / 4; rig.rotation.z = roll * (1 - dr);
    coils.emissiveIntensity = on * (.35 + .15 * Math.sin(t * 15)); glow.material.opacity = on * (1 - dr) * .4;
    swirl.position.y = TOP * .45; swirl.rotation.y = a / 4; amber.opacity = B.drive ? seg(t, B.drive + .5, B.drive + .85) : 0;
    for (const [m, ph] of bits) { const q = (t * .9 + ph) % 1; m.position.copy(curve.getPoint(q)); m.material.opacity = on * (1 - dr * .6) * Math.min(cl(q * 8), cl((1 - q) * 8)); }
    rig.updateMatrixWorld(true);
    const name = { chuck: 'สว่านไฟฟ้า', bit: 'ไขควงไฟฟ้า', socket: 'ประแจไฟฟ้า' }[f.tip], last = B.drive || 99;
    if (t < B.motor) k.title('เปิดดูข้างใน', name, fade(t, 0, B.motor, .15));
    else if (t < last) { const v = f.volt ? f.volt * seg(t, B.motor, B.motor + .7, out) : 0; f.volt ? k.title(f.volt > 60 ? 'แรงดันไฟตามสเปกร้าน' : 'แรงดันไฟ', v > f.volt * .995 ? `${f.volt} V` : `${v.toFixed(f.volt % 1 ? 1 : 0)} V`, fade(t, B.motor, last, .15)) : k.title('ส่งไฟเข้า', 'มอเตอร์', fade(t, B.motor, last, .15)); }
    else { const v = f.nm ? f.nm * seg(t, B.drive + .1, B.drive + 1, out) : 0; f.nm ? k.title('แรงบิดตามสเปกร้าน', `${(v > f.nm * .995 ? f.nm : Math.round(v)).toLocaleString('en-US')} N.m`, fade(t, B.drive, 99, .15)) : k.title('ส่งแรงผ่าน', 'ชุดเฟือง', fade(t, B.drive, 99, .15)); }
    k.label(f.brushless ? 'มอเตอร์ไร้แปรงถ่าน' : 'มอเตอร์', motor, V(0, 0, .25), pistol ? 215 : 460, pistol ? 590 : 360, fade(t, B.motor + .25, last));
    if (B.drive) { if (f.nm) k.label('ชุดเฟือง', stage, V(.3, .1, .22), 540, 350, fade(t, B.drive + .7, 99)); k.label(f.tip === 'chuck' ? 'หัวจับ' : f.tip === 'bit' ? 'หัวไขควง' : 'หัวบล็อก', tip, V(0, TOP * .5, 0), 330, 630, fade(t, B.drive + .85, 99)); }
  };
}
