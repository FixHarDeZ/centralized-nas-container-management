// Smartwatch: it turns its back to us, the back cover lifts off, the light sensor blinks, then the sensor board moves aside and the battery fills.
// spec.facts: {shape: "round" | "square" (off the product picture), days, atm, gps, colour (strap), frame (metal of the case)}. No health value, no
// accuracy, no wrist: only the light blinks. Days and water rating come on when the listing prints them, GPS waves when the title says GPS. The dial
// is a plain clock; the inside is a neutral one (sensor, battery, board, antenna in the rim). No brand print.
import { rnd, cl, lerp, seg, fade, out, mesh, camera, steel, matte, glowTex, tex } from './lib.js';
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, PI = Math.PI, V = (x, y, z = 0) => new T.Vector3(x, y, z), round = f.shape === 'round';
  const strap = { white: '#e6e8ec', black: '#2d313a', blue: '#2a64a8', red: '#a82a34', pink: '#e2a0b4', green: '#3a7a62', purple: '#6a4aa8', gray: '#7d848f', beige: '#cdb894', orange: '#e0722a', yellow: '#e2b935', brown: '#7a5236' }[f.colour] || '#3b414d';
  const metal = { gold: '#e6c696', silver: '#cfd4db', black: '#343842', gray: '#8a9099' }[f.frame] || '#a4abb6';
  k.floor.position.y = -4.4;
  const rig = new T.Group(), w = new T.Group(); s.add(rig); rig.add(w);
  const cm = steel(metal, .28, .92), sm = matte(strap, .62), dark = matte('#14161b', .5), X = round ? 1.22 : 1.08, Y = round ? 1.22 : 1.3;      // half sizes of the case
  // a plate in the outline of the case: q = how much smaller, thick along z
  const outline = q => { const a = new T.Shape(), x = X - q, y = Y - q, r = .46 - q * .7; if (round) a.absarc(0, 0, X - q, 0, PI * 2); else { a.moveTo(-x + r, -y); a.lineTo(x - r, -y); a.quadraticCurveTo(x, -y, x, -y + r); a.lineTo(x, y - r); a.quadraticCurveTo(x, y, x - r, y); a.lineTo(-x + r, y); a.quadraticCurveTo(-x, y, -x, y - r); a.lineTo(-x, -y + r); a.quadraticCurveTo(-x, -y, -x + r, -y); } return a; };
  const plate = (q, h, z, m, g, hole = null, bev = .03) => { const a = outline(q); if (hole !== null) a.holes.push(new T.Path(outline(hole).getPoints(round ? 110 : 24))); return mesh(new T.ExtrudeGeometry(a, { depth: h - bev * 2, bevelEnabled: bev > 0, bevelSize: bev, bevelThickness: bev, bevelSegments: 3, curveSegments: round ? 110 : 24 }), m, g, 0, 0, z + bev); };
  // front (+z): rim, glass, dial with the time and nothing else
  plate(.03, .56, -.28, cm, w, .14); plate(.02, .06, .27, cm, w, .1, .02);
  const dial = tex(512, 512, g => { g.fillStyle = '#05070b'; g.fillRect(0, 0, 512, 512); g.translate(256, 256); for (let i = 0; i < 60; i++) { g.save(); g.rotate(i * PI / 30); g.fillStyle = i % 5 ? '#ffffff38' : k.hot; g.fillRect(-3, -226, i % 5 ? 4 : 7, i % 5 ? 12 : 26); g.restore(); } g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = '600 132px Fred, sans-serif'; g.fillText('10:09', 0, 6); });
  const face = mesh(round ? new T.CircleGeometry(X * .91, 72) : new T.PlaneGeometry(X * 1.8, X * 1.8), new T.MeshBasicMaterial({ map: dial }), w, 0, 0, .295); face.castShadow = false; plate(.1, .02, .27, matte('#05070b', .3), w, null, 0);
  const glass = plate(.1, .03, .3, new T.MeshPhysicalMaterial({ color: '#0a0d12', roughness: .05, transparent: true, opacity: .16, depthWrite: false }), w, null, .008); glass.castShadow = false;
  for (const y of [.42, -.42]) { const c = mesh(new T.CylinderGeometry(.11, .11, .16, 24), cm, w, X + .06, y); c.rotation.z = PI / 2; }
  // strap: two bands that bend away behind the case
  for (const d of [1, -1]) { const a = new T.Shape(), pts = Array.from({ length: 15 }, (_, i) => { const u = i / 14; return [Y - .12 + 2.3 * Math.sin(u * 1.25) / 1.25 * 1.05, -.02 - 1.15 * u * u]; }), n = pts.map(([y, z], i) => [y - .055 * i / 14, z - .15]);
    pts.concat(n.reverse()).forEach(([y, z], i) => i ? a.lineTo(-z, y) : a.moveTo(-z, y)); a.closePath(); const wide = round ? 1.24 : 1.42;
    const g = new T.ExtrudeGeometry(a, { depth: wide - .06, bevelEnabled: true, bevelSize: .03, bevelThickness: .03, bevelSegments: 2 }), m = mesh(g, sm, w, 0, 0, 0); m.rotation.y = PI / 2; m.position.x = -wide / 2 + .03; m.scale.y = d; if (d < 0) { m.material = sm.clone(); m.material.side = T.BackSide; }
    if (d < 0) for (let i = 0; i < 5; i++) { const u = .42 + i * .11, h = mesh(new T.CylinderGeometry(.055, .055, .2, 16), dark, w, 0, -(Y - .12 + 2.3 * Math.sin(u * 1.25) / 1.25 * 1.05), -.1 - 1.15 * u * u); h.rotation.x = PI / 2 - u * .9; h.castShadow = false; } }
  // inside, from the back: antenna in the rim, board, battery, sensor board on its flex
  plate(.17, .04, -.02, matte('#123a34', .55), w, null, .01);
  const ant = mesh(new T.TubeGeometry(new T.CatmullRomCurve3(outline(.2).getPoints(30).slice(0, -1).filter((p, i, a) => !i || p.distanceTo(a[i - 1]) > .02).map(p => V(p.x, p.y, -.12)), true), 160, .028, 8), new T.MeshStandardMaterial({ color: '#d0a45c', roughness: .3, metalness: .9, emissive: k.hot, emissiveIntensity: 0 }), w);
  const cw = round ? 1.3 : 1.42, ch = round ? 1.24 : 1.62, cell = new T.Group(); w.add(cell); cell.position.z = -.11;
  mesh(new T.RoundedBoxGeometry(cw, ch, .16, 4, .07), steel('#b9bfc9', .38, .75), cell); mesh(new T.BoxGeometry(cw * .7, .08, .18), matte('#d39a3c'), cell, 0, ch / 2 - .08);
  for (let i = 0; i < 9; i++) { const a = round ? PI * (.02 + i * .245) : 0, c = mesh(new T.RoundedBoxGeometry(.2, .13, .06, 2, .015), matte(i % 2 ? '#20252d' : '#3a424e'), w, round ? Math.cos(a) * .88 : (i % 2 ? .82 : -.82), round ? Math.sin(a) * .88 : -.8 + i * .2, -.06); if (round) c.rotation.z = a + PI / 2; }
  const F = 8, fills = Array.from({ length: F }, (_, i) => { const h = (ch - .32) / F, m = mesh(new T.RoundedBoxGeometry(cw - .2, h - .035, .03, 2, .012), new T.MeshStandardMaterial({ color: '#2b3038', emissive: k.hot, emissiveIntensity: 0, roughness: .4 }), cell, 0, -ch / 2 + .1 + (i + .5) * h, -.09); m.castShadow = false; return m; });
  const sensor = new T.Group(); w.add(sensor); const pcb = mesh(new T.CylinderGeometry(.56, .56, .05, 48), matte('#15181e', .4), sensor); pcb.rotation.x = PI / 2; const trim = mesh(new T.TorusGeometry(.56, .025, 10, 60), steel('#d9b56c', .3), sensor);
  trim.castShadow = false; const led = (x, y, c, r = .085) => { const m = mesh(new T.CylinderGeometry(r, r, .05, 24), new T.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: .15, roughness: .3 }), sensor, x, y, -.04); m.rotation.x = PI / 2; m.castShadow = false; return m; };
  const leds = [led(0, 0, '#35ff7a', .11), ...[45, 135, 225, 315].map(d => led(Math.cos(d * PI / 180) * .27, Math.sin(d * PI / 180) * .27, '#35ff7a', .055))];
  for (let i = 0; i < 4; i++) { const a = i * PI / 2, m = mesh(new T.RoundedBoxGeometry(.2, .15, .04, 2, .012), new T.MeshStandardMaterial({ color: '#28304a', roughness: .15, metalness: .5 }), sensor, Math.cos(a) * .37, Math.sin(a) * .37, -.04); m.rotation.z = a + PI / 2; }
  const flex = mesh(new T.BoxGeometry(.16, .5, .015), matte('#c88a35'), sensor, 0, -.72, .02); flex.castShadow = false;
  const light = (r, z, o) => { const m = mesh(new T.PlaneGeometry(r, r), new T.MeshBasicMaterial({ map: glowTex(), color: '#35ff7a', transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide }), sensor, 0, 0, z); m.castShadow = m.receiveShadow = false; m.userData.o = o; return m; }, lights = [light(1, -.09, 1), light(1.9, -.35, .5), light(2.6, -.75, .24)];
  const parts = new Set(); sensor.traverse(m => { if (m.material && m.material.blending !== T.AdditiveBlending) { m.material.transparent = true; parts.add(m.material); } });
  // back cover: a dark plate with the window the sensor looks through
  const cover = new T.Group(); w.add(cover); const bm = new T.MeshStandardMaterial({ color: '#23262e', roughness: .25, metalness: .35, transparent: true }), wm = new T.MeshPhysicalMaterial({ color: '#0b0f16', roughness: .06, metalness: .2, transparent: true }), rm = steel(metal, .3); rm.transparent = true;
  plate(.06, .1, -.36, bm, cover); const win = mesh(new T.CylinderGeometry(.62, .7, .09, 56), wm, cover, 0, 0, -.39); win.rotation.x = -PI / 2; mesh(new T.TorusGeometry(.7, .02, 10, 64), rm, cover, 0, 0, -.365);
  for (const [x, y] of [[-.42, 0], [.42, 0]]) { const c = mesh(new T.CylinderGeometry(.05, .05, .02, 20), rm, cover, x, y, -.44); c.rotation.x = PI / 2; }
  // GPS: arcs that spread from the rim
  const waves = f.gps ? Array.from({ length: 4 }, (_, i) => { const m = mesh(new T.TorusGeometry(1, .012, 8, 40, PI * .55), new T.MeshBasicMaterial({ color: k.c2, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), rig, 0, 0, .1); m.rotation.z = PI * .225; m.castShadow = m.receiveShadow = false; return [m, i / 4]; }) : [];
  const BACK = PI - .42, two = Math.min(END, B.cell + .75);
  const go = camera(cam, [[0, [0, .9, 14], [0, .3, 0]], [B.sense, [.1, 1.1, 11.4], [0, .3, 0]], [B.cell, [.1, 1.1, 11], [0, .3, 0]], [two, [.1, 1.1, 12], [.05, .32, 0]], [END + .02, [.3, 1, 11.5], [.05, .32, 0]]]);
  return t => { go(t);
    const back = seg(t, .05, B.sense * .86); w.rotation.y = lerp(-.35, BACK, back) + Math.sin(t * .9) * .05 * back; w.rotation.x = -.06; rig.position.y = Math.sin(t * 1.3) * .025;
    const off = seg(t, B.sense * .5, B.sense + .12); cover.position.set(0, off * .9, -off * 1.7); cover.rotation.x = off * .5; const o = 1 - cl((off - .35) / .5); bm.opacity = wm.opacity = rm.opacity = o; cover.visible = off < .84; cover.traverse(m => { m.castShadow = off < .3; });
    const on = seg(t, B.sense, B.sense + .3), side = seg(t, B.cell - .1, B.cell + .55), beat = (.5 + .5 * Math.sin((t - B.sense) * 9 - PI / 2)) * on * (1 - cl(side * 1.4));
    sensor.position.set(0, -side * 1.3, lerp(-.27, -1.5, side)); sensor.rotation.x = -side * .5; sensor.visible = side < .82; for (const m of parts) m.opacity = 1 - cl((side - .3) / .5); sensor.traverse(m => { m.castShadow = side < .3 && m.material && m.material.blending !== T.AdditiveBlending; });
    for (const l of leds) l.material.emissiveIntensity = .15 + beat * 2.6; for (const l of lights) l.material.opacity = beat * l.userData.o * .8;
    const run = cl((t - B.cell - .3) / .95) * F; fills.forEach((m, i) => { m.material.emissiveIntensity = cl(run - i) * (.8 + .1 * Math.sin(t * 5 + i)); });
    const sig = f.gps ? seg(t, B.cell + .3, B.cell + .7) : 0; ant.material.emissiveIntensity = sig * (.7 + .3 * Math.sin(t * 7)); for (const [m, ph] of waves) { const u = (t * .55 + ph) % 1; m.scale.setScalar(lerp(1.35, 2.9, u)); m.material.opacity = sig * Math.min(cl(u * 5), 1 - u) * .8; }
    rig.updateMatrixWorld(true);
    if (t < B.sense) k.title('เปิดดูข้างใน', 'สมาร์ทวอทช์', fade(t, 0, B.sense, .15));
    else if (t < B.cell) k.title('ใต้ตัวเรือน', 'เซนเซอร์แสง', fade(t, B.sense, B.cell, .15));
    else if (f.days) k.title('ใช้งานนานสุดตามสเปกร้าน', `${Math.round(f.days * seg(t, B.cell + .1, B.cell + 1.1, out))} วัน`, fade(t, B.cell, 99, .15));
    else k.title('จ่ายไฟทุกส่วน', 'แบตเตอรี่', fade(t, B.cell, 99, .15));
    const o1 = fade(t, B.sense + .3, B.cell), o2 = fade(t, B.cell + .6, 99); k.label('ไฟเซนเซอร์', sensor, V(0, 0, -.06), 500, 620, o1); k.label('ตัวรับแสง', sensor, V(.37, 0, -.06), 170, 372, o1);
    if (f.atm) k.label(`กันน้ำ ${f.atm} ATM ตามสเปกร้าน`, null, null, 336, 640, o2); else if (f.days) k.label('แบตเตอรี่', cell, V(0, -ch * .3, -.1), 500, 640, o2); else k.label('แผงวงจร', w, V(-X * .78, -Y * .3, -.06), 510, 640, o2); if (f.gps) k.label('รับสัญญาณ GPS', ant, V(-X * .72, Y * .68, -.12), 520, 372, o2);
  };
}
