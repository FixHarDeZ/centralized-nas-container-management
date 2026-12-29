// External hard drive: the case and the steel lid come off, the platter spins up and its tracks fill while the capacity counts up, then the
// head jumps from track to track and the data runs out through the USB socket.
// spec.facts: {gb (1 TB = 1000), usb "3.2" | "", colour}. How many platters a drive has, its rpm or the shape of its socket is not on a
// listing: one platter and a plain slot are drawn and none of it is named. No brand print on the case.
// facts.internal = the bare drive: no plastic round the casting, a paper label on the steel lid, a black SATA plug instead of the USB socket.
import { tex, rnd, cl, lerp, io, seg, fade, out, mesh, camera, steel, matte, glowTex } from './lib.js';
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, inn = !!f.internal, size = g => g >= 1000 && g % 1000 === 0 ? `${g / 1000} TB` : `${Math.round(g)} GB`;
  k.floor.position.y = -.75;
  // 107 x 75 mm = 3.3 x 2.3; x runs along the case, the USB socket is at +x, the platter at -x
  const hdd = new T.Group(); s.add(hdd);
  const skin = { white: '#e4e7ec', blue: '#1f56b8', red: '#b3202b', pink: '#e59ab4', green: '#2d7a55', purple: '#6a4aa8', gray: '#7d848f', beige: '#d9cbb0', orange: '#e0722a', yellow: '#e2b935' }[f.colour] || '#23272f';
  const box = (w, d, r, P = T.Shape) => { const p = new P(), x = w / 2, y = d / 2; p.moveTo(-x + r, -y); p.lineTo(x - r, -y); p.absarc(x - r, -y + r, r, -Math.PI / 2, 0); p.lineTo(x, y - r); p.absarc(x - r, y - r, r, 0, Math.PI / 2); p.lineTo(-x + r, y); p.absarc(-x + r, y - r, r, Math.PI / 2, Math.PI); p.lineTo(-x, -y + r); p.absarc(-x + r, -y + r, r, Math.PI, Math.PI * 1.5); return p; };
  // a flat shape pushed up from height y; shape y = world -z
  const slab = (shape, h, mat, parent, y, bevel = 0) => { const m = mesh(new T.ExtrudeGeometry(shape, { depth: h, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 3, curveSegments: 40 }), mat, parent, 0, y); m.rotation.x = -Math.PI / 2; return m; };
  const shell = new T.MeshStandardMaterial({ color: skin, roughness: .38, metalness: .2 });
  if (!inn) slab(box(3.3, 2.3, .17), .04, shell, hdd, -.22);
  if (!inn) { const w = box(3.3, 2.3, .17); w.holes.push(box(3.14, 2.14, .11, T.Path)); slab(w, .34, shell, hdd, -.2); }
  // the casting: round room for the platter, open on the right into the room of the arm
  const CX = -.5, alu = steel('#a9afb9', .42, .8), cast = box(3.08, 2.1, .08), room = new T.Path(), a0 = Math.asin(.95), a1 = Math.PI * 2 - Math.asin(.35);
  room.absarc(CX, 0, 1, a0, a1); room.lineTo(1.42, -.35); room.lineTo(1.42, .95); room.closePath(); cast.holes.push(room);
  slab(cast, .24, alu, hdd, -.17); mesh(new T.BoxGeometry(3.02, .02, 2.04), matte('#1b1e25', .5), hdd, 0, -.15);
  for (const [x, z] of [[-1.44, -.95], [-1.44, .95], [.55, .95], [1.44, .95], [1.47, -.99]]) mesh(new T.CylinderGeometry(.04, .04, .02, 20), steel('#4a4f59', .3), hdd, x, .078, z);
  // platter and hub
  const disc = new T.Group(); hdd.add(disc); disc.position.set(CX, 0, 0);
  mesh(new T.CylinderGeometry(.95, .95, .022, 128), new T.MeshStandardMaterial({ color: '#c3c9d3', roughness: .16, metalness: 1 }), disc);
  mesh(new T.CylinderGeometry(.25, .25, .06, 64), steel('#d5d9e0', .28), disc, 0, .03);
  for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3; mesh(new T.CylinderGeometry(.026, .026, .012, 16), steel('#3b404a', .4), disc, Math.cos(a) * .165, .064, Math.sin(a) * .165); }
  // tracks of data, filled from the rim inwards
  const hot = new T.Color(k.hot), NT = 15, R1 = .9, R0 = .36, tracks = [];
  for (let i = 0; i < NT; i++) { const r = lerp(R1, R0, i / (NT - 1)), n = 5 + Math.floor(rnd() * 3), mat = new T.MeshBasicMaterial({ color: k.c2, transparent: true, opacity: 0, depthWrite: false, side: T.DoubleSide, toneMapped: false });
    for (let q = 0; q < n; q++) { const m = mesh(new T.RingGeometry(r - .012, r + .012, 40, 1, (q + rnd() * .35) * Math.PI * 2 / n, Math.PI * 2 / n * (.35 + rnd() * .4)), mat, disc, 0, .0135); m.rotation.x = -Math.PI / 2; m.castShadow = m.receiveShadow = false; }
    tracks.push([mat, r, i / NT]); }
  // arm: turns on its pivot, the head sits AL away, DP = pivot to the middle of the platter
  const PX = .98, PZ = -.55, AL = 1.3, DP = Math.hypot(PX - CX, PZ), F0 = Math.atan2(-PZ, CX - PX), arm = new T.Group(); hdd.add(arm); arm.position.set(PX, .055, PZ);
  const turn = r => F0 + Math.acos(cl((AL * AL + DP * DP - r * r) / (2 * AL * DP), -1, 1));
  { const p = new T.Shape(); p.moveTo(0, -.15); p.lineTo(.5, -.085); p.lineTo(AL - .12, -.03); p.lineTo(AL + .02, -.03); p.lineTo(AL + .02, .03); p.lineTo(AL - .12, .03); p.lineTo(.5, .085); p.lineTo(0, .15); p.closePath(); const hole = new T.Path(); hole.absarc(.34, 0, .05, 0, Math.PI * 2); p.holes.push(hole); slab(p, .022, steel('#e0c48c', .3, .85), arm, -.005); }
  mesh(new T.CylinderGeometry(.16, .16, .1, 40), steel('#8f96a2', .3), arm); mesh(new T.CylinderGeometry(.07, .07, .012, 30), steel('#3b404a', .4), arm, 0, .056);
  const coil = mesh(new T.TorusGeometry(.13, .03, 10, 40), steel('#c97b45', .35, .8), arm, -.27, 0); coil.rotation.x = Math.PI / 2;
  const tip = mesh(new T.BoxGeometry(.075, .03, .075), new T.MeshStandardMaterial({ color: '#2a2e37', emissive: k.hot, emissiveIntensity: 0 }), arm, AL, -.012);
  const spot = mesh(new T.PlaneGeometry(.42, .42), new T.MeshBasicMaterial({ map: glowTex(), color: k.hot, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), arm, AL, .02); spot.rotation.x = -Math.PI / 2; spot.castShadow = false;
  // the USB socket and the data on its way to it
  if (inn) { mesh(new T.BoxGeometry(.2, .1, 1.3), matte('#14161b', .5), hdd, 1.6, -.12, -.2); const pin = steel('#f0b954', .3, 1); for (let i = 0; i < 21; i++) if (i < 14 || i > 14) mesh(new T.BoxGeometry(.13, .012, .03), pin, hdd, 1.625, -.064, -.8 + i * .06); }
  else mesh(new T.RoundedBoxGeometry(.06, .13, .44, 2, .02), steel('#8d949f', .3), hdd, 1.63, -.03);
  mesh(new T.BoxGeometry(...(inn ? [.012, .05, 1.2] : [.03, .05, .32])), new T.MeshStandardMaterial({ color: '#0c0d11', emissive: k.hot, emissiveIntensity: 0 }), hdd, inn ? 1.705 : 1.655, inn ? -.115 : -.03, inn ? -.2 : 0);
  const port = hdd.children[hdd.children.length - 1], NB = 16, bits = Array.from({ length: NB }, (_, i) => { const m = mesh(new T.RoundedBoxGeometry(.062, .062, .062, 2, .031), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, toneMapped: false }), hdd); m.castShadow = false; return [m, i / NB]; });
  const halo = mesh(new T.PlaneGeometry(3.6, 3.6), new T.MeshBasicMaterial({ map: glowTex(), color: k.c1, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), hdd, CX, .02); halo.rotation.x = -Math.PI / 2; halo.castShadow = false;
  // what comes off: the case top, then the steel lid. Their own groups in the scene, so that they rise straight up
  const clear = (c, r, m) => new T.MeshStandardMaterial({ color: c, roughness: r, metalness: m, transparent: true }), top = new T.Group(), lid = new T.Group(); s.add(top, lid);
  slab(box(3.26, 2.26, .15), .05, clear(skin, .42, .2), top, .16, .02); slab(box(3.0, 2.0, .09), .012, clear(skin, .08, .35), top, .228);
  { const m = clear('#b4bac4', .34, .85), d = clear('#8b929e', .4, .8); slab(box(3.06, 2.08, .08), .025, m, lid, .08); const ring = mesh(new T.TorusGeometry(.86, .016, 8, 90), d, lid, CX, .107); ring.rotation.x = Math.PI / 2; mesh(new T.CylinderGeometry(.11, .11, .012, 30), d, lid, CX, .11); mesh(new T.CylinderGeometry(.09, .09, .012, 30), d, lid, PX, .11, PZ);
    for (const [x, z] of [[-1.44, -.95], [-1.44, .95], [.55, .95], [1.44, .95], [1.47, -.99]]) mesh(new T.CylinderGeometry(.045, .045, .02, 20), d, lid, x, .112, z); }
  let print; if (inn) { top.clear(); const art = tex(1200, 720, (g, w, h) => { g.fillStyle = '#e9ebef'; g.fillRect(0, 0, w, h); g.fillStyle = k.c1; g.fillRect(0, 0, w, 120); g.fillStyle = '#fff'; g.font = '92px Fred'; g.fillText('HDD', 50, 92); g.fillStyle = '#20242c'; g.font = '230px Fred'; g.fillText(size(f.gb), 50, 400); g.fillStyle = '#9aa1ad'; for (let i = 0; i < 4; i++) g.fillRect(50, 480 + i * 46, 620 - i * 90, 16); for (let x = 800, i = 0; x < 1140; i++) { const b = 4 + (i * 7) % 11; g.fillRect(x, 500, b, 150); x += b + 7; } });
    print = mesh(new T.PlaneGeometry(1.9, 1.14), new T.MeshStandardMaterial({ map: art, roughness: .6, transparent: true }), lid, -.5, .128); print.rotation.x = -Math.PI / 2; }
  const last = B.seek || END, go = camera(cam, [[0, [-1.2, 8.4, 10.2], [0, .1, 0]], [B.store, [-.5, 9.8, 7.6], [0, 0, 0]], [last, [.1, 9.6, 6.9], [-.05, 0, 0]], [END + .01, [.8, 8.7, 7.4], [.12, 0, 0]]]);
  const open = Math.min(.3, B.store * .2), end = Math.max(open + .6, B.store - .05), mid = (open + end) / 2;
  const spin = t => { const a = Math.max(0, t - mid), up = .7; return -(a < up ? a * a / (2 * up) : a - up / 2) * 7; };       // angle from t alone: frames render in any order
  const stops = [R0, .74, .5, .86, .42, .66, .8, .47, .7, .39], hop = .34;
  return t => { go(t);
    const yaw = lerp(.2, .42, seg(t, 0, B.store, out)) + Math.sin(t * .8) * .02, bob = Math.sin(t * 1.3) * .02;
    hdd.rotation.y = top.rotation.y = lid.rotation.y = yaw; hdd.position.y = bob;
    const u1 = seg(t, open, lerp(open, end, .75)), u2 = seg(t, lerp(open, end, inn ? 0 : .3), end);
    top.position.set(0, bob + u1 * 2.4, -u1 * 1.3); lid.position.set(0, bob + u2 * 2.0, -u2 * 1.1); top.rotation.x = u1 * .3; lid.rotation.x = u2 * .3;
    for (const [g, u] of [[top, u1], [lid, u2]]) { g.visible = u < .98; g.children.forEach(m => { m.material.opacity = 1 - (m === print ? cl((u - .15) / .25) : cl((u - .45) / .5)); m.castShadow = u < .5; }); }
    disc.rotation.y = spin(t);
    const lv = seg(t, B.store, B.store + .9, x => x), run = B.seek ? seg(t, B.seek, B.seek + .25) : 0;
    let r = lerp(R1, R0, lv);
    if (B.seek && t > B.seek) { const h = (t - B.seek) / hop, i = Math.floor(h); r = lerp(stops[i % stops.length], stops[(i + 1) % stops.length], io(cl((h - i) / .55))); }
    arm.rotation.y = -turn(r);
    const lit = seg(t, B.store - .2, B.store + .1); tip.material.emissiveIntensity = lit * 1.4; spot.material.opacity = lit * (.75 + .2 * Math.sin(t * 17));
    for (const [m, tr, th] of tracks) { const on = cl((lv * 1.12 - th) * 9), near = run * cl(1 - Math.abs(tr - r) / .06); m.opacity = on * lerp(.85, .5, run) + near * .5; m.color.set(k.c2).lerp(hot, Math.max(near, on * cl(1 - (lv * 1.12 - th) * 4) * (1 - run))); }
    halo.material.opacity = cl(lv) * .3; port.material.emissiveIntensity = run * (1 + .5 * Math.sin(t * 14));
    const a = turn(r), way = [[PX + AL * Math.cos(a), PZ + AL * Math.sin(a)], [PX, PZ], [1.25, -.12], [1.62, 0], [2.35, 0]];
    for (const [m, ph] of bits) { const u = (t * .8 + ph) % 1, q = u * (way.length - 1), i = Math.min(way.length - 2, Math.floor(q)); m.position.set(lerp(way[i][0], way[i + 1][0], q - i), u > .7 ? lerp(.14, -.02, cl((u - .7) * 12)) : .14, lerp(way[i][1], way[i + 1][1], q - i)); m.material.opacity = run * Math.min(cl(u * 8), cl((1 - u) * 5)); m.visible = run > 0; }
    hdd.updateMatrixWorld(true);
    if (t < B.store) k.title('เปิดดูข้างใน', inn ? 'HDD' : 'External HDD', fade(t, 0, B.store, .15));
    else if (t < last) { const v = f.gb * seg(t, B.store, B.store + .85, out); k.title('ความจุ', v > f.gb * .995 ? size(f.gb) : `${(Math.round(v / 10) * 10).toLocaleString('en-US')} GB`, fade(t, B.store, last === END ? 99 : last, .15)); }
    else k.title('ส่งข้อมูลผ่าน', inn ? f.link : f.usb ? `USB ${f.usb}` : 'USB', fade(t, B.seek, 99, .15));
    const V = (x, y, z) => new T.Vector3(x, y, z);
    k.label('จานแม่เหล็ก', hdd, V(CX - .45, .02, .45), 190, 610, fade(t, B.store + .3, last)); k.label('หัวอ่าน-เขียน', arm, V(AL * .55, .03, 0), 500, 380, fade(t, B.store + .45, B.seek ? 99 : last));
    if (B.seek) k.label(inn ? `ขั้วต่อ${f.link === 'SATA' ? '<small>SATA</small>' : ''}` : 'ช่องต่อ USB', hdd, V(1.64, .02, .1), 520, 610, fade(t, B.seek + .2, 99));
  };
}
