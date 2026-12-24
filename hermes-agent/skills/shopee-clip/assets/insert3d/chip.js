// CPU: the heat spreader lifts, the cores light up, an X3D part gets its extra cache slab, the L3 total counts up.
// spec.facts: {brand, series, model, cores, threads, p, e, l3, base_l3 (X3D only), socket, layout: chiplet|mono}
import { tex, rnd, cl, lerp, seg, fade, out, fall, mesh, camera, steel, glowTex } from './lib.js';
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, stacked = f.base_l3 > 0;
  k.floor.position.y = -.62;
  const cpu = new T.Group(); s.add(cpu);
  const traces = (g, w, n, a, b) => { for (let i = 0; i < n; i++) { g.strokeStyle = rnd() < .5 ? a : b; g.lineWidth = 1.6; let x = rnd() * w, y = rnd() * w; g.beginPath(); g.moveTo(x, y); for (let q = 0; q < 3; q++) { const d = 14 + rnd() * 55, r = Math.round(rnd() * 8) * Math.PI / 4; x += Math.cos(r) * d; y += Math.sin(r) * d; g.lineTo(x, y); } g.stroke(); } };
  const sub = mesh(new T.RoundedBoxGeometry(4, .14, 4, 3, .04), steel('#14372a', .5, 0), cpu);
  const top = mesh(new T.PlaneGeometry(3.93, 3.93), new T.MeshStandardMaterial({ roughness: .4, metalness: .1, map: tex(1024, 1024, (g, w) => { g.fillStyle = '#153a2c'; g.fillRect(0, 0, w, w); traces(g, w, 420, '#1f5240', '#0e2c21'); g.fillStyle = '#d8a848'; g.beginPath(); g.moveTo(15, w - 15); g.lineTo(65, w - 15); g.lineTo(15, w - 65); g.fill(); }) }), cpu, 0, .0715); top.rotation.x = -Math.PI / 2; top.castShadow = false;
  { // pins under an AM4 package, flat pads elsewhere
    const m = new T.Matrix4(), pin = f.socket === 'AM4', im = new T.InstancedMesh(pin ? new T.CylinderGeometry(.018, .014, .24, 6) : new T.BoxGeometry(.06, .02, .06), steel('#f0b954', .25, 1), 1521); let n = 0;
    for (let i = 0; i < 39; i++) for (let q = 0; q < 39; q++) { if (i > 11 && i < 27 && q > 13 && q < 25) continue; m.makeTranslation((i - 19) * .099, pin ? -.19 : -.078, (q - 19) * .099); im.setMatrixAt(n++, m); } im.count = n; cpu.add(im);
    const caps = new T.InstancedMesh(new T.BoxGeometry(.1, .045, .045), steel('#b79a78', .5, .3), 40); n = 0; for (let i = 0; i < 12; i++) for (const z of [1.42, -1.42]) { m.makeTranslation(-.8 + i * .14, .095, z); caps.setMatrixAt(n++, m); } caps.count = n; cpu.add(caps);
  }
  const side = steel('#4a4f58', .28, .75);
  const die = (w, d, h, map, emi) => { const g = new T.Group(); mesh(new T.BoxGeometry(w, h, d), side, g); g.top = mesh(new T.PlaneGeometry(w * .995, d * .995), new T.MeshStandardMaterial({ map, metalness: .5, roughness: .28, emissiveMap: emi || null, emissive: emi ? '#fff' : '#000', emissiveIntensity: 0 }), g, 0, h / 2 + .002); g.top.rotation.x = -Math.PI / 2; g.top.castShadow = false; cpu.add(g); return g; };
  const noise = (g, x, y, w, h, cs, n) => { g.globalAlpha = .55; for (let i = 0; i < n; i++) { g.fillStyle = cs[Math.floor(rnd() * cs.length)]; const a = 3 + rnd() * w * .14, b = 2 + rnd() * h * .09; g.fillRect(x + rnd() * (w - a), y + rnd() * (h - b), a, b); } g.globalAlpha = 1; };
  // two rows of cores with the shared cache between them. A chiplet has 8 places and the unused ones stay dark;
  // a one-piece die shows its working cores only (small ones = E-cores)
  const mono = f.layout === 'mono', big = f.p || f.cores, places = mono ? big : 8, rows = Math.ceil(places / 2), small = f.e || 0;
  const DW = mono ? 1.5 : 1.36, DD = mono ? 2.5 : 1.92, TW = 640, TH = Math.round(TW * DD / DW), X0 = mono ? 1.02 : 1;
  const cell = [], area = mono ? TH * (small ? .62 : .78) : TH, ch = (area - 24) / rows;
  for (let i = 0; i < places; i++) cell.push([i % 2 ? TW - 24 - TW * .26 : 24, 16 + Math.floor(i / 2) * ch, TW * .26, ch - 14, mono || Math.floor(i / 2) + (i % 2) * rows < 0 ? true : i < big]);
  for (let i = 0; i < small; i++) { const n = Math.ceil(small / 2), w = (TW - 48) / n; cell.push([24 + (i % n) * w, area + 6 + Math.floor(i / n) * TH * .09, w - 12, TH * .09 - 12, true]); }
  const l3 = [TW * .26 + 40, 20, TW * .48 - 80, area - 40];
  const map = tex(TW, TH, (g, w, h) => { g.fillStyle = '#39414f'; g.fillRect(0, 0, w, h); if (mono) noise(g, 10, area, w - 20, h - area - 10, ['#4a5266', '#2d3340', '#566079'], 260);
    for (const [x, y, a, b, on] of cell) { g.fillStyle = on ? '#3a4358' : '#20232b'; g.fillRect(x, y, a, b); if (on) noise(g, x, y, a, b, ['#465068', '#323b50', '#55607c'], 60); g.strokeStyle = '#1c2029'; g.lineWidth = 4; g.strokeRect(x, y, a, b); }
    const n = 14; for (let i = 0; i < 4; i++) for (let q = 0; q < n; q++) { g.fillStyle = (i + q) % 2 ? '#7a6a52' : '#8c7a5e'; g.fillRect(l3[0] + i * l3[2] / 4, l3[1] + q * l3[3] / n, l3[2] / 4 - 4, l3[3] / n - 4); } });
  const cores = tex(TW, TH, (g, w, h) => { g.fillStyle = '#000'; g.fillRect(0, 0, w, h); for (const [x, y, a, b, on] of cell) { if (!on) continue; const q = g.createRadialGradient(x + a / 2, y + b / 2, 8, x + a / 2, y + b / 2, Math.max(a, b) * .62); q.addColorStop(0, k.c2); q.addColorStop(1, k.c1); g.fillStyle = q; g.fillRect(x + 7, y + 7, a - 14, b - 14); } });
  const cache = tex(TW, TH, (g, w, h) => { g.fillStyle = '#000'; g.fillRect(0, 0, w, h); const n = 14; g.fillStyle = k.hot; for (let i = 0; i < 4; i++) for (let q = 0; q < n; q++) g.fillRect(l3[0] + i * l3[2] / 4, l3[1] + q * l3[3] / n, l3[2] / 4 - 4, l3[3] / n - 4); });
  const px = mono ? 0 : .66, ccd = die(DW, DD, .075, map, cores); ccd.position.set(px, .11, 0);
  const glow = mesh(new T.PlaneGeometry(DW * .995, DD * .995), new T.MeshBasicMaterial({ map: cache, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), cpu, px, .152); glow.rotation.x = -Math.PI / 2; glow.castShadow = false;
  if (!mono) { const iod = die(1, 1.36, .075, tex(400, 544, (g, w, h) => { g.fillStyle = '#3a4150'; g.fillRect(0, 0, w, h); noise(g, 8, 8, w - 16, h - 16, ['#4a5266', '#2d3340', '#566079', '#39405a'], 700); })); iod.position.set(-.78, .11, 0); }
  let vc, ring;
  if (stacked) { const cells = (g, w, h, a, b, c) => { g.fillStyle = a; g.fillRect(0, 0, w, h); for (let i = 0; i < 6; i++) for (let q = 0; q < 22; q++) { g.fillStyle = (i + q) % 2 ? b : c; g.fillRect(8 + i * 45, 8 + q * 32, 40, 27); } };
    vc = die(.56, 1.84, .06, tex(280, 710, (g, w, h) => cells(g, w, h, '#8a4a1c', '#d98532', '#c26f26')), tex(280, 710, (g, w, h) => cells(g, w, h, '#2a0d02', '#ff7a1e', '#ff7a1e')));
    ring = mesh(new T.RingGeometry(.9, 1, 48), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, side: T.DoubleSide, depthWrite: false }), cpu, px, .2); ring.rotation.x = -Math.PI / 2; ring.castShadow = false; }
  const halo = mesh(new T.PlaneGeometry(3.4, 4), new T.MeshBasicMaterial({ map: glowTex(), color: k.c2, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), cpu, px, .2); halo.rotation.x = -Math.PI / 2; halo.castShadow = false;
  const lid = new T.Group(); cpu.add(lid);
  { const metal = steel('#c9ccd1', .3, 1); mesh(new T.RoundedBoxGeometry(3.2, .12, 3.2, 3, .05), metal, lid, 0, .15); mesh(new T.RoundedBoxGeometry(2.86, .16, 2.86, 3, .05), metal, lid, 0, .27);
    const p = lid.print = mesh(new T.PlaneGeometry(2.74, 2.74), new T.MeshStandardMaterial({ transparent: true, metalness: .85, roughness: .36, map: tex(1000, 1000, (g, w) => { g.fillStyle = '#c3c6cb'; g.fillRect(0, 0, w, w); for (let i = 0; i < 900; i++) { g.fillStyle = rnd() < .5 ? '#ffffff12' : '#00000010'; g.fillRect(0, rnd() * w, w, 1 + rnd() * 2); } g.fillStyle = '#2c2f35'; g.textAlign = 'center'; g.font = '110px Fred'; g.fillText(f.series, w / 2, 440); g.font = '140px Fred'; g.fillText(f.model, w / 2, 590); g.font = '50px Fred'; g.fillText(f.socket, w / 2, 690); }) }), lid, 0, .3515); p.rotation.x = -Math.PI / 2; p.castShadow = false; }
  const land = stacked ? B.stack + .55 : 99, go = camera(cam, [[0, [-2.2, 7.6, 9.8], [0, .1, 0]], [B.core, mono ? [1.0, 8.6, 7.6] : [1.6, 7.2, 6.6], [px * .8, .1, mono ? -.25 : -.1]], ...(stacked ? [[B.stack, [3.0, 4.6, 4.7], [px, .25, 0]], [land + .2, [3.0, 4.0, 4.6], [px, .2, 0]]] : []), [B.cache, mono ? [1.9, 8.2, 7.4] : [2.3, 5.8, 5.8], [px * .9, .05, mono ? -.25 : -.1]], [END, mono ? [.9, 8.0, 7.0] : [1.3, 6.4, 6.0], [px * .8, .05, mono ? -.25 : -.1]]]);
  const open = Math.min(.35, B.core * .3);
  return t => { go(t);
    cpu.rotation.y = lerp(-.6, .1, seg(t, 0, B.core + .3, out)) + Math.sin(t * .7) * .03;
    const up = seg(t, open, Math.max(open + .55, B.core), fall); lid.position.y = up * 4.2; lid.rotation.z = up * .25; lid.visible = up < .985; lid.print.material.opacity = 1 - cl(up * 14);
    const lit = seg(t, B.core - .1, B.core + .35), cz = seg(t, B.cache, B.cache + .4);
    ccd.top.material.emissiveIntensity = lit * (stacked && t > B.stack ? .55 : lerp(1.05, .4, cz)) + lit * .1 * Math.sin(t * 8); halo.material.opacity = lit * .16;
    glow.material.opacity = stacked ? 0 : cz * (.85 + .12 * Math.sin(t * 7));
    let hot = 0;
    if (stacked) { const dn = seg(t, B.stack - .2, land, fall); vc.visible = t > B.stack - .2; vc.position.set(px, lerp(2.4, .183, dn), 0); vc.rotation.y = lerp(1, 0, seg(t, B.stack - .2, land - .1, out));
      hot = cl((t - land) / .1) * Math.exp(-Math.max(0, t - land) * 1.7); vc.top.material.emissiveIntensity = .28 + hot * 1.1 + cz * .45 + .08 * Math.sin(t * 8);
      const q = cl((t - land) / .55); ring.scale.setScalar(.4 + q * 2.2); ring.material.opacity = t > land ? (1 - q) * .8 : 0;
      if (t > land && t < land + .28) { const a = (land + .28 - t) * .13; cam.position.x += Math.sin(t * 95) * a; cam.position.y += Math.cos(t * 80) * a; cam.updateMatrixWorld(); } }
    cpu.updateMatrixWorld(true);
    const after = stacked ? B.stack : B.cache, name = f.name;
    if (t < B.core) k.title('เปิดดูข้างใน', name, fade(t, 0, B.core, .15));
    else if (t < after) k.title(f.e ? `ข้างในมี ${f.p}P + ${f.e}E` : 'ข้างในมี', `${f.cores} คอร์ ${f.threads} เธรด`, fade(t, B.core, after, .15));
    else if (stacked && t < B.cache) k.title('ซ้อนแคชเพิ่ม', 'อีกหนึ่งชั้น', fade(t, B.stack, B.cache, .15));
    else k.title('แคช L3 รวม', `${Math.round(lerp(f.base_l3 || 0, f.l3, seg(t, B.cache, B.cache + .5, out)))} MB`, fade(t, B.cache, 99, .15));
    const V = (x, y, z) => new T.Vector3(x, y, z);
    k.label(`${f.cores} คอร์`, cpu, V(px + DW * .34, .16, mono ? -DD * .16 : -.2), 560, 372, fade(t, B.core + .25, after));
    if (stacked) { k.label(`แคชเดิม<small>${f.base_l3} MB</small>`, cpu, V(px, .16, DD * .25), 160, 560, fade(t, B.core + .55, after)); k.label(`3D V-Cache<small>+${f.l3 - f.base_l3} MB</small>`, cpu, V(px, vc.position.y + .03, -.3), 190, 420, fade(t, land - .05, 99)); }
    else k.label('แคช L3', cpu, V(px, .16, -DD * .1), 170, 420, fade(t, B.cache + .2, 99));
  };
}
