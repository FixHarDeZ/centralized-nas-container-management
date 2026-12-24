// Power supply: the shell lifts, the fan spins over the parts, the power runs out of it, the rating shows.
// spec.facts: {watts, eff ("80 PLUS Gold"), modular: "full"|"semi"|"", fan_mm, colour}
import { tex, rnd, cl, lerp, seg, fade, out, fall, mesh, camera, steel, matte, glowTex } from './lib.js';
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, white = f.colour === 'white';
  const psu = new T.Group(); s.add(psu); const shell = matte(white ? '#e9ebee' : '#30343c', .42); shell.metalness = .35; const dark = matte('#15171b', .7);
  // body 3.4 x 1.9 x 3.2: floor, back and two low sides stay, the lid with the fan grille and the front lift away
  mesh(new T.BoxGeometry(3.4, .08, 3.2), shell, psu, 0, .04); mesh(new T.BoxGeometry(3.4, 1.86, .08), shell, psu, 0, .97, -1.56); for (const x of [-1.66, 1.66]) mesh(new T.BoxGeometry(.08, .5, 3.2), shell, psu, x, .29);
  mesh(new T.BoxGeometry(3.1, .06, 2.9), matte('#1d4a35', .5), psu, 0, .16);
  const box = (w, h, d, c, x, z, m) => mesh(new T.RoundedBoxGeometry(w, h, d, 2, .03), m || matte(c), psu, x, .19 + h / 2, z);
  // schematic parts: transformer, big capacitors, coils, heat sinks
  box(.85, .72, .75, '#d9b23a', -.1, .15); box(.9, .2, .8, '#22252b', -.1, .15);
  for (const [x, z, r, h] of [[-1.15, .75, .3, .85], [-1.15, .02, .3, .85], [1.2, .95, .15, .5], [1.2, .55, .15, .5], [1.2, .15, .15, .5], [.82, .95, .15, .5]]) { mesh(new T.CylinderGeometry(r, r, h, 28), matte('#20242e', .35), psu, x, .19 + h / 2, z); mesh(new T.CylinderGeometry(r * .92, r * .92, .02, 28), steel('#b9bec7', .3), psu, x, .2 + h, z); }
  for (const x of [.6, -.62]) for (let i = 0; i < 9; i++) mesh(new T.BoxGeometry(.05, .8, .09), steel('#8f959e', .4), psu, x, .6, -1.25 + i * .13);
  for (const [x, z] of [[1.15, -.6], [1.15, -1.1], [-1.2, -.95]]) { const c = mesh(new T.TorusGeometry(.2, .1, 12, 28), steel('#c97b35', .4, .7), psu, x, .32, z); c.rotation.x = Math.PI / 2; }
  const lid = new T.Group(); psu.add(lid); { // square frame with a round opening, wire grille, fan
    const sh = new T.Shape(); sh.moveTo(-1.7, -1.6); sh.lineTo(1.7, -1.6); sh.lineTo(1.7, 1.6); sh.lineTo(-1.7, 1.6); const ho = new T.Path(); ho.absarc(0, 0, 1.42, 0, Math.PI * 2, true); sh.holes.push(ho);
    const p = mesh(new T.ExtrudeGeometry(sh, { depth: .07, bevelEnabled: false, curveSegments: 40 }), shell, lid); p.rotation.x = -Math.PI / 2;
    for (let i = 1; i <= 5; i++) { const g = mesh(new T.TorusGeometry(.26 * i, .014, 6, 48), steel('#7c828c', .35), lid, 0, .09); g.rotation.x = Math.PI / 2; } for (const a of [0, Math.PI / 2]) { const g = mesh(new T.BoxGeometry(2.8, .02, .03), steel('#7c828c', .35), lid, 0, .09); g.rotation.y = a; }
    mesh(new T.CylinderGeometry(.34, .34, .05, 32), shell, lid, 0, .11); }
  const fan = new T.Group(); lid.add(fan); fan.position.y = -.16; mesh(new T.CylinderGeometry(.36, .36, .2, 32), dark, fan);
  { const b = new T.Shape(); b.moveTo(.3, -.16); b.quadraticCurveTo(.9, -.42, 1.34, -.2); b.lineTo(1.34, .22); b.quadraticCurveTo(.8, .1, .3, .16); const g = new T.ExtrudeGeometry(b, { depth: .025, bevelEnabled: false }); for (let i = 0; i < 9; i++) { const h = new T.Group(); h.rotation.y = i * Math.PI * 2 / 9; const m = mesh(g, matte('#2b2f37', .4), h); m.rotation.x = -Math.PI / 2 + .32; fan.add(h); } }
  const front = mesh(new T.BoxGeometry(3.4, 1.4, .07), shell, psu, 0, 1.2, 1.57); const plate = mesh(new T.PlaneGeometry(2.6, .9), new T.MeshStandardMaterial({ roughness: .5, map: tex(780, 270, (g, w, h) => { g.fillStyle = white ? '#e9ebee' : '#1b1d22'; g.fillRect(0, 0, w, h); g.fillStyle = white ? '#22252b' : '#f2f3f5'; g.textAlign = 'center'; g.font = '190px Fred'; g.fillText(`${f.watts}W`, w / 2, 200); }) }), front, 0, 0, .04); plate.castShadow = false;
  // power: glowing lines out of the right side, dashes run along them
  const dash = tex(256, 8, (g, w, h) => { g.fillStyle = '#000'; g.fillRect(0, 0, w, h); for (let i = 0; i < 4; i++) { const q = g.createLinearGradient(i * 64, 0, i * 64 + 46, 0); q.addColorStop(0, '#000'); q.addColorStop(1, '#fff'); g.fillStyle = q; g.fillRect(i * 64, 0, 46, h); } }); dash.wrapS = T.RepeatWrapping; dash.repeat.x = 2;
  const beams = []; for (let i = 0; i < 5; i++) { const z = -1 + i * .5, c = new T.CatmullRomCurve3([[.9, .45, z * .5], [1.8, .7, z], [2.7, .42, z * 1.3], [4.6, .1, z * 1.9]].map(p => new T.Vector3(...p))); mesh(new T.TubeGeometry(c, 40, .075, 8), matte('#101216', .6), psu); const m = mesh(new T.TubeGeometry(c, 40, .1, 8), new T.MeshBasicMaterial({ color: k.hot, map: dash, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), psu); m.castShadow = false; beams.push(m); }
  const halo = mesh(new T.PlaneGeometry(4.6, 4.6), new T.MeshBasicMaterial({ map: glowTex(), color: k.c2, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), psu, 0, .9, 0); halo.rotation.x = -Math.PI / 2; halo.castShadow = false;
  const last = B.badge || END, go = camera(cam, [[0, [-4.6, 5.2, 9.6], [0, 1.0, 0]], [B.power, [-1.6, 7.6, 8.4], [.1, .9, 0]], [last, [2.6, 7.4, 8.8], [.6, .7, 0]], [END + .01, [1.4, 6.6, 9.8], [.5, .8, 0]]]);
  const open = Math.min(.35, B.power * .25);
  return t => { go(t); psu.rotation.y = lerp(-.35, .12, seg(t, 0, B.power + .4, out)) + Math.sin(t * .6) * .03;
    fan.rotation.y = -t * 9; const up = seg(t, open, Math.max(open + .6, B.power - .05)); lid.position.set(0, 1.9 + up * 1.35, -up * .55); lid.rotation.x = up * .55;
    front.position.set(0, 1.2 - up * .3, 1.57 + up * 2.2); front.rotation.x = up * 1.2; front.visible = up < .96; for (const m of [front.material]) m.opacity = 1;
    const on = seg(t, B.power, B.power + .3); dash.offset.x = -t * 1.6; beams.forEach((b, i) => { b.material.opacity = on * (.75 + .25 * Math.sin(t * 9 + i)); }); halo.material.opacity = on * .3;
    psu.updateMatrixWorld(true);
    if (t < B.power) k.title('เปิดดูข้างใน', `PSU ${f.watts}W`, fade(t, 0, B.power, .15));
    else if (t < last) k.title('จ่ายไฟรวม', `${Math.round(lerp(0, f.watts, seg(t, B.power, B.power + .5, out)) / 10) * 10}W`, fade(t, B.power, last === END ? 99 : last, .15));
    else k.title('มาตรฐานประหยัดไฟ', f.eff, fade(t, B.badge, 99, .15));
    const V = (x, y, z) => new T.Vector3(x, y, z);
    if (f.fan_mm) k.label(`พัดลม ${f.fan_mm} มม.`, lid, null, 170, 380, fade(t, open + .5, last));
    if (f.modular) k.label(f.modular === 'full' ? 'ถอดสายได้ทุกเส้น' : 'ถอดสายได้บางเส้น', psu, V(2.6, .45, .3), 440, 610, fade(t, B.power + .4, 99));
  };
}
