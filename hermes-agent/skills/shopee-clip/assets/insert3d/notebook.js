// Notebook: open on the table, the keyboard deck lifts off, the chip, the memory and the storage light up, then the fan drives the warm air of the heat pipe out.
// spec.facts: {colour, ram_gb, rom_gb, inch, hz}: colour off the product picture, every number off the listing, none is needed. The inside is a neutral one:
// one fan is drawn and never counted, no chip name, no clock, no frames per second, no battery hours. The screen shows a plain glow. No brand print.
import { rnd, cl, lerp, seg, fade, out, mesh, camera, steel, matte, glowTex, tex } from './lib.js';
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, PI = Math.PI, V = (x, y, z = 0) => new T.Vector3(x, y, z), flat = m => { m.rotation.x = -PI / 2; return m; };
  const col = { white: '#e4e6ea', black: '#30343d', blue: '#3a5f8f', red: '#a82a34', pink: '#e2b4c2', green: '#4a7a68', purple: '#7a66a8', gray: '#8a909a', silver: '#c3c8d0', beige: '#d6ccba', orange: '#e0722a', yellow: '#e2c955' }[f.colour] || '#6d747f', light = !['black', 'blue', 'red', 'green', 'purple', ''].includes(f.colour || '');
  k.floor.position.y = -.12;
  // the base lies flat: x across, the hinge at -z, the palm rest at +z
  const X = 1.78, Z = 1.2, rig = new T.Group(); s.add(rig); rig.position.z = .5;
  const std = (color, roughness = .45, metalness = .35) => new T.MeshStandardMaterial({ color, roughness, metalness }), lit = (color, e) => new T.MeshStandardMaterial({ color, roughness: .35, metalness: .35, emissive: e, emissiveIntensity: 0 });
  const shell = std(col), inner = std(light ? '#9aa0aa' : '#1d2129', .65, .2), dark = std('#14161b', .5, .1), metal = steel('#b8bec8', .3), gold = steel('#e8b65a', .28, 1), copper = steel('#c98a58', .28, .9);
  mesh(new T.RoundedBoxGeometry(2 * X, .05, 2 * Z, 3, .02), shell, rig); mesh(new T.BoxGeometry(2 * X - .1, .01, 2 * Z - .1), inner, rig, 0, .03);
  for (const e of [-1, 1]) { mesh(new T.BoxGeometry(.05, .17, 2 * Z), shell, rig, e * (X - .025), .085); mesh(new T.BoxGeometry(2 * X, .17, .05), shell, rig, 0, .085, e * (Z - .025)); }
  // screen on its hinge
  const lid = new T.Group(); lid.position.set(0, .16, -Z + .02); rig.add(lid); const H = 2.16;
  mesh(new T.RoundedBoxGeometry(2 * X, H, .06, 3, .025), shell, lid, 0, H / 2, -.03); mesh(new T.PlaneGeometry(2 * X - .06, H - .06), dark, lid, 0, H / 2, .003);
  const glow = tex(640, 400, (g, w, h) => { const q = g.createLinearGradient(0, 0, w, h); q.addColorStop(0, '#0a1430'); q.addColorStop(.5, k.c1); q.addColorStop(1, k.hot); g.fillStyle = q; g.fillRect(0, 0, w, h); for (let i = 0; i < 6; i++) { g.globalAlpha = .16; g.fillStyle = i % 2 ? '#fff' : '#06102a'; g.beginPath(); g.moveTo(0, h * (.45 + i * .1)); g.bezierCurveTo(w * .3, h * (.15 + i * .12), w * .6, h * (.85 + i * .02), w, h * (.3 + i * .13)); g.lineTo(w, h); g.lineTo(0, h); g.fill(); } });
  const pic = new T.MeshBasicMaterial({ map: glow, toneMapped: false }); mesh(new T.PlaneGeometry(2 * X - .16, H - .26), pic, lid, 0, H / 2 + .03, .008).castShadow = false;
  const bar = mesh(new T.CylinderGeometry(.045, .045, 2.5, 20), dark, rig, 0, .15, -Z + .04); bar.rotation.z = PI / 2;
  // board, chip, memory, storage
  const Y0 = .06, pcb = '#12302a', trace = tex(1200, 520, (g, w, h) => { g.fillStyle = pcb; g.fillRect(0, 0, w, h); for (let i = 0; i < 330; i++) { g.strokeStyle = rnd() < .5 ? '#2a6152' : '#0b211c'; g.lineWidth = 2; let x = rnd() * w, y = rnd() * h; g.beginPath(); g.moveTo(x, y); for (let q = 0; q < 3; q++) { const d = 18 + rnd() * 70, a = Math.round(rnd() * 8) * PI / 4; x += Math.cos(a) * d; y += Math.sin(a) * d; g.lineTo(x, y); } g.stroke(); } });
  mesh(new T.BoxGeometry(2.36, .04, 1.16), std(pcb, .55, .1), rig, .48, Y0, -.5); flat(mesh(new T.PlaneGeometry(2.34, 1.14), new T.MeshStandardMaterial({ map: trace, roughness: .5, metalness: .15 }), rig, .48, Y0 + .022, -.5)).castShadow = false;
  const CX = -.08, CZ = -.52; mesh(new T.RoundedBoxGeometry(.52, .04, .44, 2, .012), std('#1c3a33'), rig, CX, Y0 + .04, CZ); const die = lit('#8b93a1', k.c2); mesh(new T.RoundedBoxGeometry(.32, .04, .26, 2, .01), die, rig, CX, Y0 + .075, CZ);
  const stick = (x, z, w, d, n, nx) => { mesh(new T.BoxGeometry(w, .03, d), std('#1a3d58', .5, .1), rig, x, Y0 + .06, z); mesh(new T.BoxGeometry(nx ? .03 : w * .94, .034, nx ? d * .9 : .03), gold, rig, nx ? x - w / 2 + .02 : x, Y0 + .06, nx ? z : z + d / 2 - .02); return Array.from({ length: n }, (_, i) => { const m = lit('#22262e', k.c1), q = ((i + .5) / n - .5); mesh(new T.RoundedBoxGeometry(nx ? w * .8 / n : w * .86 / n, .04, d * .62, 2, .008), m, rig, x + q * w * .9 + (nx ? .03 : 0), Y0 + .09, z); return m; }); };
  const RAM = [.95, -.74], ROM = [.98, -.22], ram = stick(...RAM, 1.0, .36, 4, false), rom = stick(...ROM, .92, .28, 3, true);
  for (let i = 0; i < 22; i++) { const x = -.6 + rnd() * 2.16, z = i % 2 ? -1.02 : .02; mesh(new T.BoxGeometry(.07, .05, .045), i % 3 ? metal : gold, rig, x, Y0 + .045, z); }
  for (const z of [-.8, -.45]) mesh(new T.BoxGeometry(.12, .1, .2), metal, rig, X - .1, Y0 + .05, z);
  // battery along the front, and the trackpad side speakers
  mesh(new T.RoundedBoxGeometry(2.5, .1, .74, 3, .03), std('#262b35', .6, .1), rig, 0, Y0 + .02, .66); for (let i = 1; i < 4; i++) mesh(new T.BoxGeometry(.012, .012, .66), dark, rig, -1.25 + i * .625, Y0 + .072, .66);
  const cells = Array.from({ length: 4 }, (_, i) => { const m = new T.MeshBasicMaterial({ color: k.c2, transparent: true, opacity: 0, toneMapped: false }); mesh(new T.RoundedBoxGeometry(.5, .012, .05, 2, .005), m, rig, -.9375 + i * .625, Y0 + .078, .93).castShadow = false; return m; });
  for (const e of [-1, 1]) mesh(new T.RoundedBoxGeometry(.26, .08, .62, 2, .02), dark, rig, e * 1.52, Y0 + .02, .66);
  // fan, fins at the left edge, heat pipe from the chip
  const FX = -1.12, FZ = -.52, R = .44; mesh(new T.CylinderGeometry(R + .06, R + .06, .1, 56), std('#2a2f39', .5, .3), rig, FX, Y0 + .02, FZ); const fan = new T.Group(); fan.position.set(FX, Y0 + .09, FZ); rig.add(fan);
  mesh(new T.CylinderGeometry(.14, .14, .06, 32), steel('#9aa2ae', .35), fan); const bm = std('#78828f', .4, .3); for (let i = 0; i < 21; i++) { const h = new T.Group(); h.rotation.y = i * PI * 2 / 21; const m = mesh(new T.BoxGeometry(.27, .05, .018), bm, h, .28); m.rotation.y = .55; fan.add(h); }
  const ring = mesh(new T.TorusGeometry(R + .02, .02, 8, 64), metal, rig, FX, Y0 + .1, FZ); ring.rotation.x = PI / 2;
  const fins = lit('#c98a58', '#ff5a1e'); for (let i = 0; i < 15; i++) mesh(new T.BoxGeometry(.13, .12, .02), fins, rig, -X + .11, Y0 + .035, FZ - .36 + i * .051);
  const pm = lit('#c98a58', '#ff5a1e'), pipe = new T.CatmullRomCurve3([V(CX - .12, 0, CZ - .02), V(CX - .28, 0, CZ - .16), V(-.52, 0, -.96), V(-.85, 0, -1.08), V(-1.4, 0, -1.08), V(-1.66, 0, -.92), V(-1.68, 0, -.25)]); mesh(new T.TubeGeometry(pipe, 40, .036, 12), pm, rig, 0, Y0 + .06, 0);      // below the keyboard deck, which is still on at the start
  const heat = Array.from({ length: 9 }, (_, i) => { const m = mesh(new T.RoundedBoxGeometry(.09, .05, .09, 2, .02), new T.MeshBasicMaterial({ color: '#ff9a4a', transparent: true, opacity: 0, toneMapped: false }), rig); m.castShadow = false; return [m, i / 9]; });
  // warm air: down into the fan, out through the fins at the left edge
  const air = Array.from({ length: 30 }, (_, i) => { const m = mesh(new T.BoxGeometry(.02, .26, .02), new T.MeshBasicMaterial({ color: i % 3 ? '#ff9a4a' : k.hot, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), rig), a = rnd() * 6.28, d = .16 + rnd() * .24; m.castShadow = false; return [m, i % 3 === 0, rnd(), FX + Math.cos(a) * d, FZ + Math.sin(a) * d, rnd()]; });
  const runs = [[[CX, CZ], [RAM[0] - .5, RAM[1]]], [[CX, CZ], [ROM[0] - .46, ROM[1]]], [[CX, .3], [CX, CZ]]], bits = runs.flatMap((p, q) => Array.from({ length: 4 }, (_, i) => { const m = mesh(new T.BoxGeometry(.05, .03, .05), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, toneMapped: false }), rig); m.castShadow = false; return [m, p, i / 4 + q * .13]; }));
  const halo = flat(mesh(new T.PlaneGeometry(1.9, 1.5), new T.MeshBasicMaterial({ map: glowTex(), color: k.c2, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), rig, CX, Y0 + .13, CZ)); halo.castShadow = false;
  // keyboard deck: lifts off as one plate and fades
  const deck = new T.Group(); rig.add(deck); const face = std(col), kd = std(light ? '#5b616c' : '#171a20', .55, .1), pad = std(light ? '#aeb4bd' : '#2b3039', .35, .3), mats = [face, kd, pad]; for (const m of mats) m.transparent = true;
  mesh(new T.RoundedBoxGeometry(2 * X - .02, .05, 2 * Z - .02, 3, .02), face, deck, 0, .19); mesh(new T.RoundedBoxGeometry(1.1, .01, .66, 2, .004), pad, deck, 0, .218, .74);
  { const cols = 14, rows = 5, keys = new T.InstancedMesh(new T.RoundedBoxGeometry(.19, .03, .19, 2, .01), kd, cols * rows - 5), q = new T.Matrix4(); let n = 0; for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) { if (r === 4 && c > 4 && c < 10) continue; q.makeTranslation((c - 6.5) * .228, .225, -.86 + r * .228); keys.setMatrixAt(n++, q); } mesh(new T.RoundedBoxGeometry(1.1, .03, .19, 2, .01), kd, deck, .114, .225, -.86 + 4 * .228); deck.add(keys); }
  // ---- moves
  const last = B.vent || END, open = Math.min(.35, B.logic * .22), go = camera(cam, [[0, [-4.6, 6.6, 13.4], [0, .78, 0]], [B.logic, [-.9, 11.9, 9.9], [0, .42, 0]], [last, [.5, 12.2, 9.2], [0, .4, 0]], [Math.min(END, last + .9) + .01, [-1.9, 11.1, 11.2], [-.22, .5, 0]]]);
  return t => { go(t);
    rig.rotation.y = Math.sin(t * .8) * .02; lid.rotation.x = lerp(-.3, -.06, seg(t, 0, B.logic));
    const up = seg(t, open, Math.max(open + .6, B.logic - .05)), o = 1 - seg(up, .4, .95, x => x); deck.position.set(0, up * 2.0, up * .7); deck.rotation.x = up * .22; for (const m of mats) m.opacity = o; deck.visible = o > .02;
    const lv = seg(t, B.logic - .1, B.logic + .8, x => x), vent = B.vent ? seg(t, B.vent, B.vent + .6) : 0;
    die.emissiveIntensity = cl(lv * 2.5) * (.8 + .2 * Math.sin(t * 9)); halo.material.opacity = cl(lv * 2) * lerp(.3, .14, vent);
    ram.forEach((m, i) => { m.emissiveIntensity = cl(lv * 5 - 1 - i * .5) * (.6 + .18 * Math.sin(t * 7 + i * 2)); }); rom.forEach((m, i) => { m.emissiveIntensity = cl(lv * 5 - 2.6 - i * .6) * (.6 + .18 * Math.sin(t * 6 + i * 2)); }); cells.forEach((m, i) => { m.opacity = cl(lv * 5 - i) * .9; });
    for (const [m, [a, b], ph] of bits) { const u = (t * .95 + ph) % 1; m.position.set(lerp(a[0], b[0], u), Y0 + .1, lerp(a[1], b[1], u)); m.material.opacity = lv * Math.min(cl(u * 6), cl((1 - u) * 6)); }
    pm.emissiveIntensity = vent * .5; fins.emissiveIntensity = vent * (.55 + .1 * Math.sin(t * 8)); for (const [m, ph] of heat) { const u = (t * .7 + ph) % 1; m.position.copy(pipe.getPointAt(u)).add(V(0, Y0 + .1, 0)); m.material.opacity = vent * Math.min(cl(u * 6), cl((1 - u) * 6)); }
    fan.rotation.y = -(5 * t + 11 * Math.max(0, t - last));
    for (const [m, inn, ph, x, z, q] of air) { const u = (t * 1.25 + ph) % 1; if (inn) { m.rotation.set(0, 0, 0); m.position.set(x, lerp(1.2, .25, u), z); } else { m.rotation.set(0, 0, PI / 2 + (q - .5) * .3); m.position.set(lerp(-X + .1, -X - .85, u), Y0 + .1 + u * .25, FZ - .4 + q * .75); } m.material.opacity = vent * .9 * Math.min(cl(u * 5), cl((1 - u) * 3)); }
    rig.updateMatrixWorld(true);
    const shown = [f.inch ? `${f.inch} นิ้ว` : '', f.hz ? `${f.hz}Hz` : ''].filter(Boolean).join(' '), gb = n => n >= 1000 && n % 1000 === 0 ? `${n / 1000} TB` : `${n} GB`, hold = last === END ? 99 : last;
    if (t < B.logic) k.title('เปิดดูข้างใน', 'โน้ตบุ๊ก', fade(t, 0, B.logic, .15));
    else if (t < last) f.ram_gb ? k.title('แรมในเครื่อง', gb(Math.max(1, Math.round(f.ram_gb * seg(t, B.logic, B.logic + .7, out)))), fade(t, B.logic, hold, .15)) : k.title('ศูนย์กลางของเครื่อง', 'ชิปประมวลผล', fade(t, B.logic, hold, .15));
    else k.title('พัดลมเป่าลมร้อนออก', 'ระบายความร้อน', fade(t, B.vent, 99, .15));
    if (shown) k.label(`จอ<small>${shown}</small>`, lid, V(1.2, H * .55, .02), 500, 400, fade(t, .1, Math.min(open + .45, B.logic)));
    k.label('ชิปประมวลผล', rig, V(CX, Y0 + .1, CZ + .1), 175, 610, f.ram_gb ? fade(t, B.logic + .15, last) : 0);
    k.label('แรม', rig, V(RAM[0], Y0 + .12, RAM[1]), 480, 380, fade(t, B.logic + .35, last)); k.label(`ที่เก็บข้อมูล${f.rom_gb ? `<small>${gb(f.rom_gb)}</small>` : ''}`, rig, V(ROM[0], Y0 + .12, ROM[1] + .08), 500, 625, fade(t, B.logic + .55, last));
    if (B.vent) { k.label('พัดลม', rig, V(FX, Y0 + .13, FZ + .1), 150, 600, fade(t, B.vent + .2, 99)); k.label('ท่อนำความร้อน', rig, V(...pipe.getPointAt(.3).add(V(0, Y0 + .09, 0)).toArray()), 330, 400, fade(t, B.vent + .4, 99)); }
  };
}
