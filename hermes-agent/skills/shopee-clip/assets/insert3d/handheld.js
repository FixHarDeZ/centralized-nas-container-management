// Hand-held game console: the front with its screen, sticks and buttons lifts off, the chip, the memory and the storage light up, then the battery
// feeds everything (and the fan blows the warm air out, when this console has one).
// spec.facts: {form: "wide" (screen between two grips) | "tall" (screen above the buttons) | "duo" (folds, a screen on each half), fan, colour, ram_gb,
// rom_gb, inch, hz, mah}. Form, fan and colour come off the product picture, every number off the listing; none is needed. The inside is a neutral one:
// no chip name, no clock, no frames per second, no hours of play. The screens show a plain glow, no game. No brand print.
import { rnd, cl, lerp, seg, fade, out, mesh, camera, steel, matte, glowTex, tex } from './lib.js';
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, PI = Math.PI, V = (x, y, z = 0) => new T.Vector3(x, y, z), form = f.form, wide = form === 'wide', duo = form === 'duo', tall = form === 'tall';
  const col = { white: '#e4e6ea', black: '#30343d', blue: '#2a64a8', red: '#a82a34', pink: '#e2a0b4', green: '#3a7a62', purple: '#6a4aa8', gray: '#8a909a', silver: '#c3c8d0', beige: '#d6ccba', orange: '#e0722a', yellow: '#e2b935' }[f.colour] || '#3d434f';
  const light = ['white', 'silver', 'beige', 'yellow', 'pink'].includes(f.colour);
  k.floor.position.y = -2.3;
  const rig = new T.Group(); s.add(rig);
  // half sizes of the body that opens; the upper half of a duo sits on its hinge
  const [X, Y, R] = wide ? [2.0, .86, .34] : tall ? [.9, 1.42, .2] : [1.28, .92, .2], D = .2;
  const outline = q => { const a = new T.Shape(), x = X - q, y = Y - q, r = Math.max(.03, R - q); if (wide) {      // the grips hang lower than the middle
      const g = y - .2, m = 1.02; a.moveTo(-x + r, y); a.lineTo(x - r, y); a.quadraticCurveTo(x, y, x, y - r); a.lineTo(x, -y + .42); a.quadraticCurveTo(x, -y, x - .36, -y); a.quadraticCurveTo(m + .22, -y, m, -g); a.lineTo(-m, -g); a.quadraticCurveTo(-m - .22, -y, -x + .36, -y); a.quadraticCurveTo(-x, -y, -x, -y + .42); a.lineTo(-x, y - r); a.quadraticCurveTo(-x, y, -x + r, y); return a; }
    a.moveTo(-x + r, -y); a.lineTo(x - r, -y); a.quadraticCurveTo(x, -y, x, -y + r); a.lineTo(x, y - r); a.quadraticCurveTo(x, y, x - r, y); a.lineTo(-x + r, y); a.quadraticCurveTo(-x, y, -x, y - r); a.lineTo(-x, -y + r); a.quadraticCurveTo(-x, -y, -x + r, -y); return a; };
  const plate = (shape, depth, mat, parent, z, bevel = .02) => { const m = mesh(new T.ExtrudeGeometry(shape, { depth, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 2, curveSegments: 20 }), mat, parent, 0, 0, z); return m; };
  const std = (color, roughness = .5, metalness = .15) => new T.MeshStandardMaterial({ color, roughness, metalness }), lit = (color, e, i = 0) => new T.MeshStandardMaterial({ color, roughness: .35, metalness: .35, emissive: e, emissiveIntensity: i });
  const glow = tex(512, 320, (g, w, h) => { const q = g.createLinearGradient(0, 0, w, h); q.addColorStop(0, '#0a1430'); q.addColorStop(.45, k.c1); q.addColorStop(1, k.hot); g.fillStyle = q; g.fillRect(0, 0, w, h); g.globalAlpha = .35; for (let i = 0; i < 7; i++) { g.fillStyle = i % 2 ? '#fff' : '#081026'; g.beginPath(); g.ellipse(w * (.1 + i * .14), h * (1.05 - (i % 3) * .12), w * .16, h * (.3 + (i % 3) * .1), 0, 0, PI * 2); g.fill(); } g.globalAlpha = .16; g.fillStyle = '#fff'; g.beginPath(); g.moveTo(0, 0); g.lineTo(w * .4, 0); g.lineTo(w * .1, h); g.lineTo(0, h); g.fill(); });
  // ---- the tray: back shell with a rim, the board and everything on it
  const box = new T.Group(); rig.add(box);
  const shell = std(col), inner = std(light ? '#8d929b' : '#1b1e25', .7);
  plate(outline(0), .06, shell, box, -D - .06);
  { const rim = outline(0); rim.holes.push(new T.Path(outline(.07).getPoints(14).reverse())); plate(rim, D * 2, shell, box, -D, .01); }
  plate(outline(.08), .01, inner, box, -D, 0);
  const IX = wide ? 1.12 : X - .12, TOP = Y - .13, BZ = -D + .05;                              // the room for the board: half width, upper edge
  const L = wide ? { board: [.36, .3, 1.42, .72], chip: [.16, .3, .36], ram: [[.62, .5], [.62, .12]], rom: [.92, .3], bat: [0, -.38, 2.0, .42], fan: [-.74, .3, .32] }
    : tall ? { board: [0, .72, 1.52, 1.1], chip: [.12, .84, .34], ram: [[.52, 1.04], [.52, .68]], rom: [.02, .36], bat: [0, -.62, 1.4, 1.2], fan: [-.42, .84, .27] }
      : { board: [.1, .42, 2.1, .66], chip: [.02, .42, .34], ram: [[.44, .58], [.44, .24]], rom: [.84, .42], bat: [0, -.42, 2.0, .62], fan: [-.72, .42, .27] };
  const pcb = '#12302a', trace = tex(900, 500, (g, w, h) => { g.fillStyle = pcb; g.fillRect(0, 0, w, h); for (let i = 0; i < 260; i++) { g.strokeStyle = rnd() < .5 ? '#2a6152' : '#0b211c'; g.lineWidth = 2; let x = rnd() * w, y = rnd() * h; g.beginPath(); g.moveTo(x, y); for (let q = 0; q < 3; q++) { const d = 18 + rnd() * 60, a = Math.round(rnd() * 8) * PI / 4; x += Math.cos(a) * d; y += Math.sin(a) * d; g.lineTo(x, y); } g.stroke(); } });
  mesh(new T.RoundedBoxGeometry(L.board[2], L.board[3], .05, 2, .015), std(pcb), box, L.board[0], L.board[1], BZ);
  mesh(new T.PlaneGeometry(L.board[2] - .02, L.board[3] - .02), new T.MeshStandardMaterial({ map: trace, roughness: .5, metalness: .15 }), box, L.board[0], L.board[1], BZ + .027).castShadow = false;
  const [cx, cy, cs] = L.chip, metal = steel('#b8bec8', .3), gold = steel('#e8b65a', .28, 1);
  mesh(new T.RoundedBoxGeometry(cs, cs, .05, 2, .012), std('#1c3a33'), box, cx, cy, BZ + .05); const die = lit('#8b93a1', k.c2); mesh(new T.RoundedBoxGeometry(cs * .62, cs * .62, .04, 2, .01), die, box, cx, cy, BZ + .09);
  const ram = L.ram.map(([x, y]) => { const m = lit('#22262e', k.c1); mesh(new T.RoundedBoxGeometry(.24, .26, .05, 2, .01), m, box, x, y, BZ + .055); return m; });
  const rom = lit('#22262e', k.c1); mesh(new T.RoundedBoxGeometry(.24, .36, .05, 2, .01), rom, box, L.rom[0], L.rom[1], BZ + .055);
  for (let i = 0; i < 16; i++) { const x = L.board[0] + (rnd() - .5) * (L.board[2] - .16), y = L.board[1] + (i % 2 ? 1 : -1) * (L.board[3] / 2 - .06); mesh(new T.BoxGeometry(.05, .035, .03), i % 3 ? metal : gold, box, x, y, BZ + .04); }
  // battery: a flat pack whose charge runs along it, and its ribbon to the board
  const [bx, by, bw, bh] = L.bat; mesh(new T.RoundedBoxGeometry(bw, bh, .14, 2, .03), std('#262b35', .55), box, bx, by, BZ + .05);
  const cells = Array.from({ length: 10 }, (_, i) => { const m = new T.MeshBasicMaterial({ color: k.c2, transparent: true, opacity: 0, toneMapped: false }), w = (bw - .16) / 10; mesh(new T.RoundedBoxGeometry(w - .03, bh - .14, .02, 2, .008), m, box, bx - bw / 2 + .08 + w * (i + .5), by, BZ + .125).castShadow = false; return m; });
  // fan and its fins at the upper edge
  const [fx, fy, fr] = L.fan; let fan = null; const air = [];
  if (f.fan) { mesh(new T.CylinderGeometry(fr + .05, fr + .05, .1, 48), std('#2a2f39', .5), box, fx, fy, BZ + .03).rotation.x = PI / 2; fan = new T.Group(); fan.position.set(fx, fy, BZ + .1); box.add(fan);
    const hub = mesh(new T.CylinderGeometry(fr * .34, fr * .34, .07, 32), steel('#9aa2ae', .35), fan); hub.rotation.x = PI / 2; const bm = std(light ? '#c4cad4' : '#6b7482', .4, .3);
    for (let i = 0; i < 15; i++) { const h = new T.Group(); h.rotation.z = i * PI * 2 / 15; const m = mesh(new T.BoxGeometry(fr * .62, .02, .06), bm, h, fr * .64, 0, 0); m.rotation.z = .5; fan.add(h); }
    for (let i = 0; i < 9; i++) mesh(new T.BoxGeometry(.02, .1, .12), steel('#c98a58', .3, .85), box, fx - .24 + i * .06, TOP - .02, BZ + .06);
    const pipe = new T.CatmullRomCurve3([V(cx, cy, 0), V(lerp(cx, fx, .45), cy + .18, 0), V(fx + .1, TOP - .06, 0)]); mesh(new T.TubeGeometry(pipe, 24, .03, 10), steel('#c98a58', .28, .9), box, 0, 0, BZ + .13);
    for (let i = 0; i < 16; i++) { const m = mesh(new T.BoxGeometry(.018, .2, .018), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), box); m.castShadow = false; air.push([m, fx - .26 + (i % 8) * .075, rnd()]); } }
  // light running from the battery to the chip, and between the chips
  const runs = [[[cx, cy], [L.ram[0][0], L.ram[0][1]]], [[cx, cy], [L.ram[1][0], L.ram[1][1]]], [[cx, cy], [L.rom[0], L.rom[1]]]], feed = [[-.3, 0], [.3, 0]].map(([d]) => [[cx + d, by + bh / 2], [cx + d * .5, cy - cs / 2]]);
  const bits = [...runs.map(p => [p, 0]), ...feed.map(p => [p, 1])].flatMap(([p, kind], q) => Array.from({ length: 3 }, (_, i) => { const m = mesh(new T.BoxGeometry(.045, .045, .03), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, toneMapped: false }), box); m.castShadow = false; return [m, p, kind, i / 3 + q * .17]; }));
  const halo = mesh(new T.PlaneGeometry(1.7, 1.5), new T.MeshBasicMaterial({ map: glowTex(), color: k.c2, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), box, cx, cy, BZ + .14); halo.castShadow = false;
  // ---- the front: plate, screen, sticks, cross, buttons. All of it lifts as one
  const lid = new T.Group(); rig.add(lid); const face = std(col), dark = std('#14161b', .4), key = std(light ? '#5b616c' : '#767e8b', .45), mats = [face, dark, key];
  plate(outline(.005), .05, face, lid, D + .015);
  const screen = (w, h, x, y, z, g) => { mesh(new T.RoundedBoxGeometry(w + .1, h + .1, .03, 3, .014), dark, g, x, y, z); const m = new T.MeshBasicMaterial({ map: glow, transparent: true, toneMapped: false }); mesh(new T.PlaneGeometry(w, h), m, g, x, y, z + .018).castShadow = false; return m; };
  const Z = D + .085, stick = (x, y, r = .17) => { const ring = mesh(new T.TorusGeometry(r, .022, 10, 40), key, lid, x, y, Z + .01); mesh(new T.CylinderGeometry(r * .5, r * .55, .14, 28), dark, lid, x, y, Z + .05).rotation.x = PI / 2; mesh(new T.CylinderGeometry(r * .78, r * .72, .05, 32), key, lid, x, y, Z + .13).rotation.x = PI / 2; return ring; };
  const cross = (x, y, q = .3) => { for (const v of [0, 1]) mesh(new T.RoundedBoxGeometry(v ? .1 : q, v ? q : .1, .06, 2, .015), key, lid, x, y, Z + .02); }, four = (x, y, d = .13) => { for (let i = 0; i < 4; i++) mesh(new T.CylinderGeometry(.06, .06, .07, 24), key, lid, x + Math.round(Math.cos(i * PI / 2)) * d, y + Math.round(Math.sin(i * PI / 2)) * d, Z + .02).rotation.x = PI / 2; };
  let shows;
  if (wide) { shows = [screen(2.02, 1.26, 0, .1, Z - .01, lid)]; stick(-1.5, .42); cross(-1.5, -.06); stick(1.5, -.02); four(1.5, .46); }
  else if (tall) { shows = [screen(1.42, 1.08, 0, .7, Z - .01, lid)]; cross(-.48, -.32, .36); four(.48, -.32, .15); stick(-.34, -.98, .15); stick(.34, -.98, .15); }
  else { shows = [screen(1.2, .96, 0, .24, Z - .01, lid)]; cross(-.96, .5, .3); stick(-.96, .02, .15); four(.96, .5, .12); stick(.96, .02, .15); for (const x of [-.3, 0, .3]) mesh(new T.RoundedBoxGeometry(.18, .06, .04, 2, .012), key, lid, x, -.6, Z); }
  mats.push(...shows);
  // upper half of a folding one: stays where it is
  let upper = null; if (duo) { upper = new T.Group(); upper.position.set(0, Y + .06, D - .02); rig.add(upper); const g = new T.Group(); g.position.y = Y + .02; upper.add(g); plate(outline(0), .16, shell, g, -.2); shows = [...shows, screen(1.92, 1.36, 0, 0, -.01, g)]; for (const x of [-.8, .8]) { const h = mesh(new T.CylinderGeometry(.09, .09, .46, 24), key, rig, x, Y + .05, D - .04); h.rotation.z = PI / 2; } }
  // ---- moves
  const last = B.supply || END, open = Math.min(.35, B.logic * .22), home = wide ? [0, 0] : tall ? [0, -.34] : [0, -1.24];
  const go = camera(cam, wide ? [[0, [-1.6, 1.8, 14.4], [0, -.1, 0]], [B.logic, [.4, 2.3, 13.3], [0, .1, 0]], [last, [.8, 2.2, 13.0], [0, .08, 0]], [END + .01, [-.4, 2.1, 13.5], [0, .1, 0]]]
    : tall ? [[0, [-1.5, 1.4, 14.2], [0, .15, 0]], [B.logic, [.4, 1.5, 12.6], [0, .12, 0]], [last, [.8, 1.5, 12.2], [0, .1, 0]], [END + .01, [-.3, 1.4, 12.8], [0, .1, 0]]]
      : [[0, [-1.5, 1.2, 16.4], [0, .2, 0]], [B.logic, [.4, 1.5, 15.4], [0, .1, 0]], [last, [.8, 1.6, 15.1], [0, .05, 0]], [END + .01, [-.3, 1.5, 15.5], [0, .1, 0]]]);
  rig.position.set(home[0], home[1], 0);
  return t => { go(t);
    rig.rotation.set(-.16, lerp(.34, .1, seg(t, 0, B.logic, out)) + Math.sin(t * .8) * .02, 0); rig.position.y = home[1] + Math.sin(t * 1.3) * .02;
    if (upper) upper.rotation.x = -.16;
    const up = seg(t, open, Math.max(open + .6, B.logic - .05));
    if (wide) { lid.position.set(0, up * .66, -up * .5); lid.rotation.x = -up * 1.08; box.position.y = -up * .8; }
    else if (tall) { lid.position.set(-up * 1.02, 0, up * .5); lid.rotation.y = up * .5; box.position.x = up * .92; lid.scale.setScalar(1 - up * .1); }
    else { lid.position.set(0, -up * .9, up * 2.2); lid.rotation.x = up * .5; const o = 1 - seg(up, .35, .95, x => x); for (const m of mats) { m.transparent = true; m.opacity = o; } lid.visible = o > .02; }
    const lv = seg(t, B.logic - .1, B.logic + .8, x => x), run = B.supply ? seg(t, B.supply, B.supply + .7) : 0, pow = Math.max(cl(lv * 2.5), 0);
    die.emissiveIntensity = pow * (.8 + .2 * Math.sin(t * 9)); ram.forEach((m, i) => { m.emissiveIntensity = cl(lv * 3 - .7 - i * .5) * (.5 + .16 * Math.sin(t * 7 + i * 2)); }); rom.emissiveIntensity = cl(lv * 3 - 1.8) * (.5 + .16 * Math.sin(t * 6)); halo.material.opacity = pow * .3;
    cells.forEach((m, i) => { m.opacity = cl(run * 11 - i) * (.8 + .15 * Math.sin(t * 6 - i * .7)); });
    for (const [m, [a, b], kind, ph] of bits) { const u = (t * 1.1 + ph) % 1; m.position.set(lerp(a[0], b[0], u), lerp(a[1], b[1], u), BZ + .12); m.material.opacity = (kind ? cl(run * 3) : lv) * Math.min(cl(u * 6), cl((1 - u) * 6)); }
    if (fan) { fan.rotation.z = -(6 * t + 10 * Math.max(0, t - last)); const blow = B.supply ? seg(t, B.supply + .25, B.supply + .7) : 0; for (const [m, x, ph] of air) { const u = (t * 1.3 + ph) % 1; m.position.set(x, lerp(Y - .02, Y + .55, u), BZ + .1); m.material.opacity = blow * .9 * Math.min(cl(u * 5), cl((1 - u) * 3)); } }
    rig.updateMatrixWorld(true);
    const shown = [f.inch ? `${f.inch} นิ้ว` : '', f.hz ? `${f.hz}Hz` : ''].filter(Boolean).join(' '), gb = n => n >= 1000 && n % 1000 === 0 ? `${n / 1000} TB` : `${n} GB`, hold = last === END ? 99 : last;
    if (t < B.logic) k.title('เปิดดูข้างใน', 'เครื่องเกมพกพา', fade(t, 0, B.logic, .15));
    else if (t < last) f.ram_gb ? k.title('แรมในเครื่อง', gb(Math.max(1, Math.round(f.ram_gb * seg(t, B.logic, B.logic + .7, out)))), fade(t, B.logic, hold, .15)) : k.title('ศูนย์กลางของเครื่อง', 'ชิปประมวลผล', fade(t, B.logic, hold, .15));
    else f.mah ? k.title('ความจุแบตเตอรี่', `${Math.round(f.mah * seg(t, B.supply, B.supply + .8, out)).toLocaleString('en-US')} mAh`, fade(t, B.supply, 99, .15)) : k.title('จ่ายไฟทั้งเครื่อง', 'แบตเตอรี่', fade(t, B.supply, 99, .15));
    const P = wide ? { scr: [470, 620], ram: [365, 400], rom: [530, 470], chip: [165, 470], bat: [500, 640], fan: [345, 480] } : tall ? { scr: [180, 620], ram: [180, 350], rom: [180, 600], chip: [180, 440], bat: [190, 610], fan: [180, 370] } : { scr: [480, 620], ram: [500, 440], rom: [530, 520], chip: [165, 500], bat: [180, 630], fan: [300, 470] };
    if (shown) k.label(`จอ<small>${shown}</small>`, duo ? upper : lid, duo ? V(.6, Y - .4, .02) : V(wide ? .6 : 0, wide ? -.3 : .5, Z + .02), ...P.scr, fade(t, .1, Math.min(open + .35, B.logic)));
    k.label('ชิปประมวลผล', box, V(cx - cs * .2, cy, BZ + .11), ...P.chip, f.ram_gb ? fade(t, B.logic + .15, last) : 0);
    k.label('แรม', box, V(L.ram[0][0], L.ram[0][1] + .06, BZ + .08), ...P.ram, fade(t, B.logic + .35, last)); k.label(`ที่เก็บข้อมูล${f.rom_gb ? `<small>${gb(f.rom_gb)}</small>` : ''}`, box, V(L.rom[0], L.rom[1] + (tall ? -.08 : .1), BZ + .08), ...P.rom, fade(t, B.logic + .55, last));
    if (B.supply) { if (f.mah && !wide && !(duo && f.fan)) k.label('แบตเตอรี่', box, V(bx - bw * .3, by, BZ + .13), ...P.bat, fade(t, B.supply + .2, 99)); if (f.fan) k.label('พัดลม<small>ลมร้อนออก</small>', box, V(fx, fy, BZ + .12), ...P.fan, fade(t, B.supply + .35, 99)); }
  };
}
