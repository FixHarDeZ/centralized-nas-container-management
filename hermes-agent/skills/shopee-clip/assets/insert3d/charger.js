// USB charger: the shell lifts off, the power runs from the switch through the transformer to the front, the ports fire.
// spec.facts: {out_w, gan, usb_c, usb_a, desk, colour}. The switch is called GaN, and ports are drawn, only when the listing says so (no count:
// the front leaves with the shell and the power runs out over the edge); no plug is drawn (its shape is not on the title). Parts: ChargerLAB / TechInsights teardowns (transformer, switch, capacitors, sockets on one board).
import { tex, cl, lerp, seg, fade, out, mesh, camera, steel, matte, glowTex } from './lib.js';
const COL = { black: '#23262d', white: '#eceef1', blue: '#3b6fd8', pink: '#f2a7bd', green: '#6fae8a', purple: '#8f7bd1', gray: '#7d838d', beige: '#d9c9b0', orange: '#e8803a', red: '#c63a3a', yellow: '#e8c64a' };
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, W = f.desk ? 2.75 : 2.05, D = f.desk ? 2.3 : 2.5, H = f.desk ? 1.0 : 1.25, Z = D / 2;
  const ch = new T.Group(); s.add(ch); const skin = matte(COL[f.colour] || COL.black, .42);
  mesh(new T.RoundedBoxGeometry(W, .1, D, 3, .04), skin, ch, 0, .05); mesh(new T.BoxGeometry(W - .16, .05, D - .16), matte('#14503a', .5), ch, 0, .14);
  // the shell: a rounded box without its floor and front; it lifts off with the number on its lid
  const shell = new T.Group(); ch.add(shell); mesh(new T.RoundedBoxGeometry(W, .12, D, 4, .05), skin, shell, 0, H); for (const x of [-1, 1]) mesh(new T.BoxGeometry(.07, H - .1, D - .06), skin, shell, x * (W / 2 - .035), H / 2 + .05); mesh(new T.BoxGeometry(W - .06, H - .1, .07), skin, shell, 0, H / 2 + .05, -Z + .035);
  const print = mesh(new T.PlaneGeometry(1.7, .8), new T.MeshStandardMaterial({ transparent: true, roughness: .5, map: tex(680, 320, (g, w) => { g.fillStyle = ['white', 'beige', 'pink', 'yellow'].includes(f.colour) ? '#33363d' : '#fff'; g.textAlign = 'center'; g.font = '190px Fred'; g.fillText(`${f.out_w}W`, w / 2, 220); }) }), shell, 0, H + .065); print.rotation.x = -Math.PI / 2; print.castShadow = false;
  // the front and its sockets, upright ones side by side
  const face = matte(['white', 'beige', 'pink', 'yellow'].includes(f.colour) ? '#d3d6db' : '#565a66', .4), front = mesh(new T.RoundedBoxGeometry(W - .04, H - .08, .1, 3, .04), face, f.usb_c || f.usb_a ? ch : shell, 0, H / 2 + .05, Z - .05), kinds = [...Array(f.usb_c || 0).fill('c'), ...Array(f.usb_a || 0).fill('a')], n = kinds.length, pitch = Math.min(.42, (W - .3) / Math.max(1, n)), xs = kinds.map((_, i) => (i - (n - 1) / 2) * pitch);
  const beam = tex(64, 256, (g, w, h) => { const q = g.createLinearGradient(0, h, 0, 0); q.addColorStop(0, '#fff'); q.addColorStop(1, '#000'); g.fillStyle = q; g.beginPath(); g.moveTo(w * .34, h); g.lineTo(w * .66, h); g.lineTo(w, 0); g.lineTo(0, 0); g.fill(); });
  const hole = new T.MeshStandardMaterial({ color: '#07080a', roughness: .5, emissive: k.hot, emissiveIntensity: 0 });
  const jets = kinds.map((c, i) => { const w = c === 'c' ? .13 : .2, h = c === 'c' ? .4 : .46; mesh(new T.RoundedBoxGeometry(w, h, .05, 3, c === 'c' ? .06 : .02), steel('#c5cad2', .25), ch, xs[i], H / 2 + .05, Z + .005); mesh(new T.RoundedBoxGeometry(w - .05, h - .05, .05, 3, c === 'c' ? .035 : .01), hole, ch, xs[i], H / 2 + .05, Z + .012);
    const m = mesh(new T.PlaneGeometry(.3, 1.25), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide, map: beam }), ch, xs[i], H / 2 + .02, Z + .66); m.rotation.set(Math.PI / 2, Math.PI, 0); m.castShadow = false; return m; });
  // parts on the board: transformer in the middle, big capacitors, a coil, the switch behind it
  const Y = .165, put = (w, h, d, m, x, z) => mesh(new T.RoundedBoxGeometry(w, h, d, 3, .03), m, ch, x, Y + h / 2, z), TX = W * .13, CX = -W * .15, CZ = -.22; put(.72, .5, .5, matte('#d9b23a', .5), TX, -.25); put(.84, .56, .2, matte('#23262c', .6), TX, -.25); put(.78, .1, .62, matte('#23262c', .6), TX, -.25);
  const X = W / 2 - .42; for (const [x, z, r, h] of [[-X, -Z + .33, .22, .56], [-X + .5, -Z + .33, .22, .56], [X + .06, .58, .13, .42], [X - .24, .58, .13, .42]]) { mesh(new T.CylinderGeometry(r, r, h, 28), matte('#2a3f78', .35), ch, x, Y + h / 2, z); mesh(new T.CylinderGeometry(r * .92, r * .92, .02, 28), steel('#b9bec7', .3), ch, x, Y + .01 + h, z); }
  const coil = mesh(new T.TorusGeometry(.17, .085, 12, 28), steel('#c97b35', .4, .7), ch, X, Y + .1, -.82); coil.rotation.x = Math.PI / 2;
  const chip = new T.MeshStandardMaterial({ color: '#15181f', roughness: .35, metalness: .4, emissive: k.c2, emissiveIntensity: 0 }), sw = put(.5, .1, .5, chip, CX, CZ); for (let i = 0; i < 6; i++) for (const q of [-1, 1]) mesh(new T.BoxGeometry(.045, .03, .1), steel('#c5cad2', .3), ch, CX + (i - 2.5) * .076, Y + .02, CZ + q * .28);
  const rim = mesh(new T.RingGeometry(.27, .32, 4), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, side: T.DoubleSide }), ch, CX, Y + .115, CZ); rim.rotation.set(-Math.PI / 2, 0, Math.PI / 4); rim.castShadow = false;
  // the power: back edge -> switch -> transformer -> every socket (no port count: over the front edge)
  const dash = tex(256, 8, (g, w, h) => { g.fillStyle = '#4a4a4a'; g.fillRect(0, 0, w, h); for (let i = 0; i < 4; i++) { const q = g.createLinearGradient(i * 64, 0, i * 64 + 46, 0); q.addColorStop(0, '#4a4a4a'); q.addColorStop(1, '#fff'); g.fillStyle = q; g.fillRect(i * 64, 0, 46, h); } }); dash.wrapS = T.RepeatWrapping;
  const tube = (pts, r) => { const m = mesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts.map(p => new T.Vector3(...p))), 40, r, 8), new T.MeshBasicMaterial({ color: k.hot, map: dash, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), ch); m.castShadow = false; return m; };
  const ins = [tube([[CX, .3, -Z + .12], [CX - .04, .5, -Z + .4], [CX, .3, CZ]], .045), tube([[CX, .3, CZ], [CX + .15, .72, CZ + .1], [TX - .15, .86, -.2], [TX, .74, -.25]], .045)], outs = (n ? xs : [-.6, -.2, .2, .6]).map(x => tube([[TX, .74, -.1], [lerp(TX, x, .5), .85, .3], [x, .66, .72], [x, H / 2 + .05, Z - .08], ...(n ? [] : [[x * 1.15, .3, Z + .5], [x * 1.4, .12, Z + 1.3]])], .035));
  const halo = mesh(new T.PlaneGeometry(3.8, 3.6), new T.MeshBasicMaterial({ map: glowTex(), color: k.c2, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), ch, 0, .5, 0); halo.rotation.x = -Math.PI / 2; halo.castShadow = false;
  const last = B.ports || END, go = camera(cam, [[0, [-3.6, 5.0, 9.8], [0, .85, 0]], [B.power, [-1.3, 8.7, 6.7], [0, .45, .1]], [last, [.3, 8.3, 7.1], [0, .45, .15]], ...(B.ports ? [[Math.min(END, B.ports + .7), [.9, 5.5, 9.3], [0, .6, .35]]] : []), [END + .02, [1.2, B.ports ? 5.0 : 8.0, B.ports ? 9.6 : 7.3], [0, .6, .35]]]);
  const open = Math.min(.35, B.power * .25);
  return t => { go(t); ch.rotation.y = lerp(-.62, .2, seg(t, 0, B.power + .3, out)) + Math.sin(t * .7) * .03;
    const up = seg(t, open, Math.max(open + .6, B.power)); shell.position.set(up * .5, up * 2.7, -up * 1.3); shell.rotation.x = up * .5; shell.visible = up < .97;
    const on = seg(t, B.power, B.power + .3), fire = B.ports ? seg(t, B.ports, B.ports + .25) : 0; dash.offset.x = -t * 1.7;
    for (const m of ins) m.material.opacity = on * .95; outs.forEach((m, i) => { m.material.opacity = seg(t, B.power + .2, B.power + .5) * (.7 + .25 * Math.sin(t * 9 + i)); });
    chip.emissiveIntensity = on * (.45 + .2 * Math.sin(t * 13)); rim.material.opacity = on; halo.material.opacity = on * .25; hole.emissiveIntensity = fire * 1.2;
    jets.forEach((m, i) => { m.material.opacity = fire * (.6 + .2 * Math.sin(t * 14 + i * 2)); m.scale.y = .92 + .1 * Math.sin(t * 11 + i); });
    ch.updateMatrixWorld(true);
    const V = (x, y, z) => new T.Vector3(x, y, z), groups = [['USB-C', f.usb_c || 0, 0], ['USB-A', f.usb_a || 0, f.usb_c || 0]].filter(g => g[1]);
    if (t < B.power) k.title('เปิดดูข้างใน', f.gan ? 'หัวชาร์จ GaN' : 'หัวชาร์จ', fade(t, 0, B.power, .15));
    else if (t < last) k.title('กำลังไฟ', `${Math.round(f.out_w * seg(t, B.power, B.power + .6, out))}W`, fade(t, B.power, last === END ? 99 : last, .15));
    else k.title('ช่องชาร์จ', groups.map(g => g[0]).join(' + '), fade(t, B.ports, 99, .15));
    if (f.gan) k.label('ชิป GaN', ch, V(CX, Y + .12, CZ), 180, 370, fade(t, B.power + .25, last === END ? 99 : last)); k.label('หม้อแปลง', ch, V(TX + .1, .72, -.1), 490, 370, fade(t, B.power + .45, last === END ? 99 : last));
    groups.forEach(([name, c, i0], i) => k.label(`${name}<small>${c} ช่อง</small>`, ch, V(xs[i0 + (c - 1) / 2 | 0], H / 2 + .27, Z + .03), groups.length === 1 ? 336 : [190, 490][i], 370, B.ports ? fade(t, B.ports + .15 + i * .15, 99) : 0));
  };
}
