// LCD monitor: the panel tips back off its stand and comes apart into the layers a picture is made of, light runs through them, they close
// and the picture moves. spec.facts: {hz, inch | null, panel "IPS" | "VA" | ""}. Schematic: diffuser, polarisers and glass are left out.
// The crystals stand the way the panel type has them: IPS flat in the panel and turning in it, VA upright and tipping over (Wikipedia
// "IPS panel", TechSpot "TN vs VA vs IPS"). No type on the listing: round dots, nothing said.
import { tex, cl, lerp, seg, fade, out, mesh, camera, steel, matte, glowTex } from './lib.js';
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, PI = Math.PI;
  k.floor.position.y = -1.7;
  const wide = f.inch >= 48 ? 3.4 : f.inch === 34 || f.inch === 29 ? 3.2 : 2.95, high = wide / (f.inch >= 48 ? 32 / 9 : f.inch === 34 || f.inch === 29 ? 21 / 9 : 16 / 9), dark = matte('#1a1c21', .5);
  const foot = new T.Group(); s.add(foot); mesh(new T.CylinderGeometry(.09, .09, 1.5, 24), matte('#33363d', .45), foot, 0, -.95, -.2); mesh(new T.RoundedBoxGeometry(1.25, .07, .9, 3, .03), matte('#33363d', .45), foot, 0, -1.65, -.1);
  const yaw = new T.Group(), mon = new T.Group(); s.add(yaw); yaw.add(mon);
  // 1 back light: the housing with a bright sheet in it
  const back = new T.Group(); mon.add(back); mesh(new T.RoundedBoxGeometry(wide + .1, high + .1, .12, 3, .04), dark, back, 0, 0, -.09);
  const lamp = mesh(new T.PlaneGeometry(wide, high), new T.MeshBasicMaterial({ toneMapped: false, map: tex(960, 540, (g, w, h) => { g.fillStyle = '#c9bfa6'; g.fillRect(0, 0, w, h); for (let x = 0; x < 16; x++) for (let y = 0; y < 9; y++) { const a = (x + .5) * w / 16, b = (y + .5) * h / 9, q = g.createRadialGradient(a, b, 0, a, b, 34); q.addColorStop(0, '#fff'); q.addColorStop(1, '#fff0'); g.fillStyle = q; g.fillRect(a - 34, b - 34, 68, 68); } }) }), back, 0, 0, -.025); lamp.castShadow = false;
  // 2 liquid crystal between two edges of glass
  const lc = new T.Group(); mon.add(lc); const pane = mesh(new T.PlaneGeometry(wide, high), new T.MeshBasicMaterial({ color: '#4f8fd8', transparent: true, opacity: .16, depthWrite: false, side: T.DoubleSide }), lc); pane.castShadow = false; pane.renderOrder = 2;
  const edge = (g, m, z) => { for (const [w, h, x, y] of [[wide + .04, .025, 0, high / 2], [wide + .04, .025, 0, -high / 2], [.025, high, wide / 2, 0], [.025, high, -wide / 2, 0]]) mesh(new T.BoxGeometry(w, h, .05), m, g, x, y, z); };
  edge(lc, steel('#8fb7e6', .3, .4), 0);
  const nx = 20, ny = Math.round(20 * high / wide), N = nx * ny, rod = f.panel ? new T.RoundedBoxGeometry(.135, .044, .044, 3, .02) : new T.RoundedBoxGeometry(.07, .07, .07, 3, .033);
  const rods = new T.InstancedMesh(rod, new T.MeshStandardMaterial({ color: '#ffffff', roughness: .35, metalness: .1, emissive: k.c2, emissiveIntensity: .35 }), N), one = new T.Group(), col = new T.Color(), off = new T.Color('#3f6fb8'), lit = new T.Color('#7fe6ff'); rods.frustumCulled = false; lc.add(rods);
  // 3 colour filter: red, green and blue stripes in a black grid; drawn over the picture, which is the same sheet with the monitor closed
  const cf = new T.Group(); mon.add(cf); const cols = 14, rows = Math.round(cols * high / wide);
  const rgb = mesh(new T.PlaneGeometry(wide, high), new T.MeshBasicMaterial({ toneMapped: false, transparent: true, depthWrite: false, side: T.DoubleSide, map: tex(cols * 72, rows * 72, (g, w, h) => { g.fillStyle = '#0a0c10'; g.fillRect(0, 0, w, h); for (let x = 0; x < cols * 3; x++) for (let y = 0; y < rows; y++) { g.fillStyle = ['#ff3b3b', '#2fe05a', '#3f7bff'][x % 3]; g.fillRect(x * 24 + 3, y * 72 + 5, 18, 62); } }) }), cf); rgb.castShadow = false; rgb.renderOrder = 4;
  edge(cf, dark, 0);
  // the picture: hills that repeat, so it can run on for ever; a light line = the screen being drawn anew
  const hills = (n, base, amp, c1, c2) => tex(2048, 640, (g, w, h) => { g.clearRect(0, 0, w, h); if (n === 0) { const q = g.createLinearGradient(0, 0, 0, h); q.addColorStop(0, '#1b2a6b'); q.addColorStop(.55, '#d3568a'); q.addColorStop(.8, '#ffb35c'); g.fillStyle = q; g.fillRect(0, 0, w, h); return; } const q = g.createLinearGradient(0, h * (base - amp), 0, h); q.addColorStop(0, c1); q.addColorStop(1, c2); g.fillStyle = q; g.beginPath(); g.moveTo(0, h); for (let x = 0; x <= w; x += 8) { const u = x / w * PI * 2; g.lineTo(x, h * (base - amp * (.5 * Math.sin(u * n) + .3 * Math.sin(u * (n * 2 + 1) + 1) + .2 * Math.sin(u * (n * 5 + 2) + 2)))); } g.lineTo(w, h); g.fill(); });
  const shots = [[0, .5, 0, 0, 0], [2, .62, .16, '#7b4b9e', '#4a2f78', .1], [3, .76, .13, '#3f2f78', '#231d55', .25], [5, .92, .1, '#16204a', '#070b1e', .55]].map(([n, b, a, c1, c2, v], i) => { const map = hills(n, b, a, c1, c2); map.wrapS = T.RepeatWrapping; map.repeat.x = .5; const m = mesh(new T.PlaneGeometry(wide, high), new T.MeshBasicMaterial({ toneMapped: false, transparent: true, depthWrite: false, map }), cf, 0, 0, .004 + i * .002); m.castShadow = false; m.renderOrder = 5 + i; return [m, map, v || 0]; });
  const sweep = mesh(new T.PlaneGeometry(wide, .3), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, depthWrite: false, blending: T.AdditiveBlending, map: tex(8, 128, (g, w, h) => { const q = g.createLinearGradient(0, 0, 0, h); q.addColorStop(0, '#000'); q.addColorStop(.92, '#667'); q.addColorStop(.94, '#fff'); q.addColorStop(1, '#fff'); g.fillStyle = q; g.fillRect(0, 0, w, h); }) }), cf, 0, 0, .016); sweep.castShadow = false; sweep.renderOrder = 10;
  // light: white up to the filter, one colour each behind it
  const rays = [], hue = ['#ff4b4b', '#45f06f', '#5b8dff']; for (let x = 0; x < 9; x++) for (let y = 0; y < 4; y++) { const c = hue[(x + y) % 3], px = (x - 4) * wide / 9.6, py = (y - 1.5) * high / 4.4; for (const tint of ['#dff1ff', c]) { const m = mesh(new T.CylinderGeometry(.013, .013, 1, 6), new T.MeshBasicMaterial({ color: tint, transparent: true, opacity: 0, depthWrite: false, toneMapped: false, blending: T.AdditiveBlending }), mon, px, py, 0); m.rotation.x = PI / 2; m.castShadow = false; m.renderOrder = 3; rays.push([m, tint === c, (x * 7 + y * 5) % 9 / 9]); } }
  const halo = mesh(new T.PlaneGeometry(wide * 1.7, high * 2), new T.MeshBasicMaterial({ map: glowTex(), color: k.c2, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), mon, 0, 0, -.3); halo.castShadow = false;
  const open = Math.min(.35, B.layers * .25), shut = B.refresh + .35, GAP = .88, step = Math.min(.35, (B.refresh - B.layers) / 5);
  const go = camera(cam, [[0, [-1.6, .9, 11.6], [0, .04, 0]], [B.layers, [-.3, 1.6, 12.2], [0, .0, 0]], [B.refresh - .3, [.5, 1.8, 11.9], [0, .0, 0]], [shut, [.9, .6, 11.6], [0, .02, 0]], [END + .01, [.2, .5, 11.0], [0, .04, 0]]]);
  return t => { go(t);
    const apart = seg(t, open, B.layers + .1) * (1 - seg(t, B.refresh - .3, shut)), d = apart * GAP, on = seg(t, B.layers, B.layers + .3) * (1 - seg(t, B.refresh - .3, B.refresh));
    yaw.rotation.y = lerp(-.42, -.3, seg(t, 0, B.layers)) * (1 - seg(t, B.refresh - .3, shut) * .5) + Math.sin(t * .8) * .03; mon.rotation.x = -apart * 1.13; mon.rotation.z = apart * .3; mon.position.set(apart * .12, -apart * 1.02, 0); foot.position.y = -apart * 1.9;
    back.position.z = 0; lc.position.z = .01 + d; cf.position.z = .03 + 2 * d;
    lamp.material.color.setScalar(lerp(.35, 1.15, Math.max(on, 1 - apart)));
    const show = 1 - cl(apart * 3); for (const [m, map, v] of shots) { m.material.opacity = show; m.visible = show > .01; map.offset.x = v * (t * .12 + Math.max(0, t - B.refresh) * .55); }
    rgb.material.opacity = .82; rgb.visible = show < .99;
    for (let i = 0; i < N; i++) { const x = i % nx, y = Math.floor(i / nx), w = cl(.5 + .75 * Math.sin(x * .55 - t * 3.2 + y * .5)) * on; one.position.set((x - (nx - 1) / 2) * wide / (nx + .4), (y - (ny - 1) / 2) * high / (ny + .5), 0);
      one.rotation.set(0, f.panel === 'VA' ? PI / 2 - w * 1.25 : 0, f.panel === 'IPS' ? w * PI / 2 : 0); one.updateMatrix(); rods.setMatrixAt(i, one.matrix); rods.setColorAt(i, col.copy(off).lerp(lit, w)); }
    rods.instanceMatrix.needsUpdate = true; rods.instanceColor.needsUpdate = true; rods.visible = pane.visible = apart > .02;
    for (const [m, far, ph] of rays) { const a = far ? 2 * d + .04 : .02, len = far ? .55 * apart : 2 * d; m.visible = on > .01; m.scale.y = Math.max(.01, len); m.position.z = a + len / 2; m.material.opacity = on * (far ? .75 : .34) * (.65 + .35 * Math.sin(t * 8 + ph * 20)); }
    halo.material.opacity = Math.max(on * .3, seg(t, B.refresh, shut) * .35);
    const run = seg(t, shut - .1, shut + .15), u = (t * 1.7) % 1; sweep.position.y = lerp(high / 2 - .15, -high / 2 + .15, u); sweep.material.opacity = run * .5 * Math.min(1, u * 8, (1 - u) * 8);
    s.updateMatrixWorld(true);
    const V = (x, y, z) => new T.Vector3(x, y, z), L = B.layers, R = B.refresh - .1;
    if (t < L) k.title('เปิดดูข้างใน', f.inch ? `จอ ${f.inch}"` : 'จอคอม', fade(t, 0, L, .15));
    else if (t < B.refresh) { if (f.panel) k.title('ชนิดจอ', f.panel, fade(t, L, B.refresh, .15)); else k.title('แสงวิ่งผ่าน', 'ผลึกเหลว', fade(t, L, B.refresh, .15)); }
    else k.title('รีเฟรชเรตสูงสุด', `${Math.round(f.hz * seg(t, B.refresh, B.refresh + .7, out))}Hz`, fade(t, B.refresh, 99, .15));
    k.label('ไฟส่องหลัง', back, V(-wide * .42, -high * .3, 0), 160, 630, fade(t, L + .05, R)); k.label(`ผลึกเหลว${f.panel ? `<small>${f.panel}</small>` : ''}`, lc, V(wide * .46, -high * .1, 0), 530, 560, fade(t, L + .05 + step, R)); k.label('แผ่นสี RGB', cf, V(-wide * .36, high * .2, 0), 170, 365, fade(t, L + .05 + 2 * step, R));
    k.label(`ภาพเปลี่ยนได้ ${f.hz} ครั้งต่อวินาที`, mon, null, 336, 640, fade(t, B.refresh + .55, 99));
  };
}
