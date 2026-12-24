// Power bank: the front cover slides off, the energy level rises, the ports fire.
// spec.facts: {mah, ports: [["USB-C", 45], ...] (1-3), wireless_w, colour}
import { tex, cl, lerp, seg, fade, out, mesh, camera, steel, matte, glowTex } from './lib.js';
const COL = { black: '#23262d', white: '#eceef1', blue: '#3b6fd8', pink: '#f2a7bd', green: '#6fae8a', purple: '#8f7bd1', gray: '#7d838d', beige: '#d9c9b0', orange: '#e8803a', red: '#c63a3a', yellow: '#e8c64a' };
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur;
  k.floor.position.y = -.85;
  const pb = new T.Group(); s.add(pb); pb.position.y = .95; const skin = matte(COL[f.colour] || COL.black, .42);
  mesh(new T.RoundedBoxGeometry(1.9, 3.4, .34, 5, .16), skin, pb, 0, 0, -.17); const inner = mesh(new T.RoundedBoxGeometry(1.74, 3.24, .06, 4, .03), matte('#14161b', .6), pb, 0, 0, .02);
  const cover = new T.Group(); pb.add(cover); mesh(new T.RoundedBoxGeometry(1.9, 3.4, .3, 5, .14), skin, cover, 0, 0, .15);
  const print = mesh(new T.PlaneGeometry(1.5, .5), new T.MeshStandardMaterial({ transparent: true, roughness: .5, map: tex(600, 200, (g, w, h) => { g.fillStyle = ['white', 'beige', 'pink', 'yellow'].includes(f.colour) ? '#33363d' : '#fff'; g.textAlign = 'center'; g.font = '84px Fred'; g.fillText(`${f.mah.toLocaleString('en-US')} mAh`, w / 2, 125); }) }), cover, 0, .3, .305); print.castShadow = false;
  // one energy block (how many cells sit inside is not on the listing, so none are drawn), board and ports on top
  const PH = 2.15, bat = mesh(new T.RoundedBoxGeometry(1.5, PH, .2, 4, .06), matte('#2c3440', .4), pb, 0, -.42, .14);
  const fill = mesh(new T.PlaneGeometry(1.4, PH - .1), new T.MeshBasicMaterial({ transparent: true, map: tex(280, 410, (g, w, h) => { const q = g.createLinearGradient(0, h, 0, 0); q.addColorStop(0, k.c1); q.addColorStop(1, k.hot); g.fillStyle = q; g.fillRect(0, 0, w, h); g.fillStyle = '#0005'; for (let i = 1; i < 10; i++) g.fillRect(0, i * h / 10 - 3, w, 6); }) }), pb, 0, -.42, .247); fill.castShadow = false;
  mesh(new T.BoxGeometry(1.55, .62, .06), matte('#1c5a40', .5), pb, 0, 1.17, .08); for (const [x, y, w, h] of [[-.45, 1.12, .3, .26], [.1, 1.1, .22, .22], [.5, 1.05, .26, .16]]) mesh(new T.BoxGeometry(w, h, .08), matte('#111318', .4), pb, x, y, .14);
  const n = f.ports.length, xs = f.ports.map((_, i) => (i - (n - 1) / 2) * .58), jets = xs.map(x => { mesh(new T.RoundedBoxGeometry(.36, .24, .16, 3, .05), steel('#c5cad2', .25), pb, x, 1.55, .1);
    const m = mesh(new T.PlaneGeometry(.42, .95), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide, map: tex(64, 256, (g, w, h) => { const q = g.createLinearGradient(0, h, 0, 0); q.addColorStop(0, '#fff'); q.addColorStop(1, '#000'); g.fillStyle = q; g.beginPath(); g.moveTo(w * .3, h); g.lineTo(w * .7, h); g.lineTo(w, 0); g.lineTo(0, 0); g.fill(); }) }), pb, x, 2.14, .1); m.castShadow = false; return m; });
  const rings = f.wireless_w ? [0, 1, 2].map(() => { const m = mesh(new T.RingGeometry(.92, 1, 48), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, side: T.DoubleSide, depthWrite: false }), pb, 0, -.3, .4); m.castShadow = false; return m; }) : [];
  const halo = mesh(new T.PlaneGeometry(4.4, 5.4), new T.MeshBasicMaterial({ map: glowTex(), color: k.c2, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), pb, 0, 0, -.5); halo.castShadow = false;
  const last = B.ports || END, go = camera(cam, [[0, [-3.2, 2.6, 9.4], [0, 1.7, 0]], [B.power, [-1.5, 2.4, 9.2], [0, 1.65, 0]], [last, [1.6, 3.2, 9.0], [0, 1.95, 0]], [END + .01, [.8, 3.0, 9.6], [0, 1.95, 0]]]);
  const open = Math.min(.35, B.power * .25);
  return t => { go(t); pb.rotation.y = lerp(-.55, -.12, seg(t, 0, B.power, out)) + Math.sin(t * .8) * .06; pb.rotation.x = -.06;
    const up = seg(t, open, Math.max(open + .55, B.power)); cover.position.set(up * 2.6, -up * .3, up * 1.7); cover.rotation.y = up * .9; cover.visible = up < .97;
    const lv = seg(t, B.power, B.power + .8, out); fill.scale.y = Math.max(.001, lv); fill.position.y = -.42 - (PH - .1) / 2 * (1 - lv); fill.material.opacity = .92 + .08 * Math.sin(t * 6); halo.material.opacity = lv * .4;
    const on = B.ports ? seg(t, B.ports, B.ports + .25) : 0; jets.forEach((j, i) => { j.material.opacity = on * (.5 + .2 * Math.sin(t * 14 + i * 2)); j.scale.y = .9 + .12 * Math.sin(t * 11 + i); });
    rings.forEach((r, i) => { const q = ((t * .9 + i / 3) % 1); r.scale.setScalar(.25 + q * .8); r.material.opacity = on * (1 - q) * .8; });
    pb.updateMatrixWorld(true);
    if (t < B.power) k.title('เปิดดูข้างใน', 'พาวเวอร์แบงค์', fade(t, 0, B.power, .15));
    else if (t < last) k.title('ความจุ', `${(Math.round(lerp(0, f.mah, seg(t, B.power, B.power + .7, out)) / 100) * 100).toLocaleString('en-US')} mAh`, fade(t, B.power, last === END ? 99 : last, .15));
    else if (n) k.title('ช่องจ่ายไฟ', n === 1 && f.ports[0][1] ? `${f.ports[0][0]} ${f.ports[0][1]}W` : [...new Set(f.ports.map(p => p[0]))].slice(0, 2).join(' + '), fade(t, B.ports, 99, .15));   // no "สูงสุด": the list may be partial
    else k.title('ชาร์จไร้สาย', `${f.wireless_w}W`, fade(t, B.ports, 99, .15));
    const V = (x, y, z) => new T.Vector3(x, y, z);
    f.ports.forEach(([name, w], i) => k.label(`${name}${w ? `<small>${w}W</small>` : ''}`, pb, V(xs[i], 1.5, .2), n === 1 ? 480 : [150, n === 2 ? 520 : 336, 520][i], n === 3 && i === 1 ? 520 : 450, B.ports ? fade(t, B.ports + .15 + i * .1, 99) : 0));
    if (f.wireless_w) k.label(`ไร้สาย<small>${f.wireless_w}W</small>`, pb, V(.5, -.3, .35), 520, 590, B.ports ? fade(t, B.ports + .45, 99) : 0);
  };
}
