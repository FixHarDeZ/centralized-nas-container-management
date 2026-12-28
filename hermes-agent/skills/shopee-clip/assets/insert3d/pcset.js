// Desktop PC built to order: the side glass slides off and the parts float out, then the CPU with its cooler, the memory and (only when the listing
// names one) the graphics card slot in and light up one by one; the machine starts, the fans turn and air runs from the front to the back.
// spec.facts: {cpu "Core i5-14400F", gpu "RTX 5060 Ti" | "", vram_gb | null, colour}. A "NO VGA" set is drawn without a card. Size and number of the
// memory sticks, the drive and the watts are on no title: drawn plain, never named. No brand print; the case is a neutral tower, not the listing's.
import { rnd, cl, lerp, seg, fade, out, mesh, camera, steel, matte, glowTex } from './lib.js';
export function build(k, spec) {
  const { T, s, cam } = k, f = spec.facts, B = spec.beats, END = spec.dur, white = f.colour === 'white', PI = Math.PI;
  // x: back (-) to front (+), y up, the glass side looks at +z
  const W = 2.36, H = 2.36, D = 1.16; k.floor.position.y = -H / 2 - .1;
  const pc = new T.Group(); s.add(pc);
  const shell = new T.MeshStandardMaterial({ color: white ? '#e4e7ec' : '#454c59', roughness: .45, metalness: .4 }), inner = matte(white ? '#c4c9d2' : '#2c323d', .7), dark = matte('#15181e', .55), metal = steel('#aeb5c0', .35);
  const lit = (color, e, o = {}) => new T.MeshStandardMaterial({ color, roughness: .4, metalness: .3, emissive: e, emissiveIntensity: 0, ...o });
  const box = (w, h, d, m, p, x, y, z, r = .03) => mesh(new T.RoundedBoxGeometry(w, h, d, 2, r), m, p, x, y, z);
  const glass = o => new T.MeshStandardMaterial({ color: '#9fc4e6', roughness: .08, metalness: .1, transparent: true, opacity: o, depthWrite: false });
  // case: back wall, floor, roof, rear wall, front posts with clear glass between, feet, supply cover
  box(W, H, .05, inner, pc, 0, 0, -D / 2); box(W, .07, D, shell, pc, 0, H / 2, 0); box(W, .07, D, shell, pc, 0, -H / 2, 0); box(.06, H, D, shell, pc, -W / 2, 0, 0);
  for (const z of [-1, 1]) box(.07, H, .08, shell, pc, W / 2, 0, z * (D / 2 - .04));
  for (const x of [-1, 1]) for (const z of [-1, 1]) box(.3, .1, .12, dark, pc, x * .85, -H / 2 - .06, z * .42);
  mesh(new T.BoxGeometry(.015, H - .08, D - .16), glass(.12), pc, W / 2, 0, 0).castShadow = false;
  box(W - .5, .44, D - .12, shell, pc, -.22, -H / 2 + .25, 0); for (let i = 0; i < 9; i++) mesh(new T.BoxGeometry(.05, .012, .6), dark, pc, -.95 + i * .11, -H / 2 + .476, .05);
  const pane = mesh(new T.BoxGeometry(W - .02, H - .06, .025), glass(.2), pc, 0, 0, D / 2); pane.castShadow = false;
  // mainboard on the back wall
  const Z = -D / 2 + .06; box(1.42, 1.5, .04, matte(white ? '#d9dce2' : '#1d3040', .5), pc, -.34, .3, Z);
  for (let i = 0; i < 46; i++) { const h = rnd() < .5; mesh(new T.BoxGeometry(h ? .1 + rnd() * .25 : .012, h ? .012 : .1 + rnd() * .25, .006), matte(white ? '#b9c0cb' : '#38566b'), pc, -.95 + rnd() * 1.2, -.36 + rnd() * 1.32, Z + .024); }
  box(.2, .72, .2, metal, pc, -.93, .66, Z + .1); box(.62, .13, .12, metal, pc, -.42, .98, Z + .08); box(.3, .3, .06, metal, pc, .12, -.18, Z + .05);
  const slot = lit(white ? '#8b94a3' : '#4b5464', k.c2); mesh(new T.BoxGeometry(.95, .06, .07), slot, pc, -.42, -.14, Z + .05); mesh(new T.BoxGeometry(.95, .05, .06), dark, pc, -.42, -.38, Z + .05);
  const sock = lit('#8a929f', k.c1); const CX = -.46, CY = .56; box(.4, .4, .05, sock, pc, CX, CY, Z + .04);
  // fan: glowing ring, hub, blades; looks along its own z
  const blade = new T.Shape(); blade.moveTo(.2, -.1); blade.quadraticCurveTo(.6, -.3, .92, -.14); blade.lineTo(.92, .14); blade.quadraticCurveTo(.55, .02, .2, .1); const bg = new T.ExtrudeGeometry(blade, { depth: .05, bevelEnabled: false, curveSegments: 8 });
  const spins = [], fan = (p, r, x, y, z, ry, side) => { const g = new T.Group(), rot = new T.Group(), ring = lit('#59616f', side ? k.c1 : k.c2), bm = matte(white ? '#eef0f4' : '#8d96a5', .45); g.position.set(x, y, z); g.rotation.y = ry; p.add(g); g.add(rot);
    mesh(new T.TorusGeometry(r, r * .085, 10, 56), ring, g); const hub = mesh(new T.CylinderGeometry(r * .24, r * .24, .07, 24), dark, rot); hub.rotation.x = PI / 2;
    for (let i = 0; i < 9; i++) { const b = new T.Group(); b.rotation.z = i * 2 * PI / 9; const m = mesh(bg, bm, b); m.scale.set(r, r, r); m.rotation.x = .45; rot.add(b); } spins.push([rot, ring, x]); return g; };
  for (const y of [-.72, 0, .72]) fan(pc, .32, W / 2 - .1, y, 0, PI / 2, 0); fan(pc, .3, -W / 2 + .1, .62, .1, PI / 2, 1);
  // the parts that float out: [group, where it sits, how far out, spread x / y]
  const part = (x, y, z) => { const g = new T.Group(); g.userData.home = [x, y, z]; pc.add(g); return g; };
  const cpu = part(CX, CY, Z + .1), chip = lit('#c6ccd6', k.hot, { metalness: .8, roughness: .3 }); box(.34, .34, .03, matte('#1f5a45'), cpu, 0, 0, 0, .01); box(.26, .26, .05, chip, cpu, 0, 0, .03, .02);
  const cooler = part(CX, CY, Z + .5); { const n = 20, fins = new T.InstancedMesh(new T.BoxGeometry(.34, .016, .5), steel('#b9c0cb', .35, .7), n), q = new T.Matrix4(); for (let i = 0; i < n; i++) { q.makeTranslation(0, (i - (n - 1) / 2) * .037, 0); fins.setMatrixAt(i, q); } fins.castShadow = true; cooler.add(fins); box(.38, .05, .54, shell, cooler, 0, .4, 0); for (const y of [-.2, 0, .2]) { const p = mesh(new T.CylinderGeometry(.022, .022, .62, 10), steel('#c97b45', .3, .85), cooler, 0, y, -.04); p.rotation.x = PI / 2; } }
  box(.3, .3, .06, steel('#c98a58', .25, .9), cooler, 0, 0, -.33); const cap = lit(white ? '#e4e7ec' : '#3a414d', k.c1); mesh(new T.CylinderGeometry(.1, .1, .02, 32), cap, cooler, 0, 0, .27).rotation.x = PI / 2; fan(cooler, .29, .25, 0, 0, PI / 2, 1);
  const ram = part(.16, .5, Z + .2), sticks = [0, .13].map(x => { const edge = lit('#6b7484', k.hot); box(.055, .86, .22, dark, ram, x, 0, 0, .015); box(.06, .86, .07, edge, ram, x, 0, .14, .015); return edge; });
  const card = f.gpu ? part(-.2, -.2, Z + .42) : null, strip = lit('#4b5464', k.hot), back = lit('#59616f', k.c2);
  if (card) { box(1.56, .24, .72, new T.MeshStandardMaterial({ color: '#2b303a', roughness: .45, metalness: .35 }), card, 0, 0, 0, .04); box(1.5, .03, .66, back, card, 0, .135, 0, .01); box(1.3, .05, .02, strip, card, 0, .03, .365, .01); for (let i = 0; i < 16; i++) mesh(new T.BoxGeometry(.03, .1, .012), metal, card, -.62 + i * .083, -.06, .362); mesh(new T.BoxGeometry(.03, .34, .74), metal, card, -.8, -.02, 0); }
  // light on the board and air from the front fans to the back one
  const glow = new T.PointLight(k.c2, 0, 5, 1.6); glow.position.set(.3, .3, .5); pc.add(glow);
  const halo = mesh(new T.PlaneGeometry(2.6, 2.4), new T.MeshBasicMaterial({ map: glowTex(), color: k.c2, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), pc, -.2, .2, .1); halo.castShadow = false;
  const air = Array.from({ length: 46 }, (_, i) => { const m = mesh(new T.BoxGeometry(.24, .018, .018), new T.MeshBasicMaterial({ color: k.hot, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), pc), y = [-.72, 0, .72][i % 3] + (rnd() - .5) * .46; m.castShadow = false; return [m, y, lerp(y, .62, .75) + (rnd() - .5) * .3, .2 + rnd() * .34, rnd()]; });
  const last = B.boot || END, D1 = last - B.parts, at = card ? [0, D1 * .3, D1 * .5] : [0, D1 * .5];
  const go = camera(cam, [[0, [2.4, 2.2, 15.8], [0, .13, 0]], [B.parts, [-.6, 2.8, 15.8], [-.25, .13, 0]], [last, [-.2, 2.4, 15.0], [-.12, .13, 0]], [Math.min(END, last + .9) + .01, [1.6, 1.9, 15.4], [.05, .13, 0]]]);
  const open = Math.min(.25, B.parts * .2), name = f.cpu.replace(/^Core /, ''), brand = f.cpu.startsWith('Core') ? 'Intel Core' : 'AMD', spread = [[cpu, .75, -.1, .1], [cooler, 1.15, -.62, .12], [ram, .95, .3, .16], ...(card ? [[card, 1.05, -.12, -.3]] : [])];
  const turn = t => 1.2 * t + (B.boot ? 13 * Math.max(0, t - B.boot - .15) : 0);          // from t alone: frames render in any order
  return t => { go(t);
    pc.rotation.y = lerp(-.72, -.5, seg(t, 0, B.parts, out)) - .16 * (B.boot ? seg(t, B.boot, B.boot + 1) : 0) + Math.sin(t * .8) * .02;
    const off = seg(t, open * .4, Math.max(open + .3, B.parts * .55)); pane.position.set(-off * .5, off * .9, D / 2 + off * .75); pane.material.opacity = .2 * (1 - seg(off, .5, 1, x => x)); pane.visible = off < .99;
    const apart = seg(t, open + .15, Math.max(open + .6, B.parts - .05)), run = B.boot ? seg(t, B.boot, B.boot + .4) : 0;
    const on = i => seg(t, B.parts + at[i] + .3, B.parts + at[i] + .5), back2 = i => seg(t, B.parts + at[i], B.parts + at[i] + .4), late = Math.min(.4, D1 * .16);         // the cooler comes down on a chip that already glows
    spread.forEach(([g, z, x, y], i) => { const u = apart * (1 - (i === 1 ? seg(t, B.parts + late, B.parts + late + .4) : back2(i ? i - 1 : 0))), h = g.userData.home; g.position.set(h[0] + x * u, h[1] + y * u, h[2] + z * u + (u > 0 ? Math.sin(t * 2 + i) * .02 * u : 0)); });
    const beat = (i, q) => on(i) * (.75 + .9 * Math.max(0, 1 - (t - B.parts - at[i] - .4) * 2.5) + .12 * Math.sin(t * 9 + q));
    chip.emissiveIntensity = seg(t, B.parts - .2, B.parts + .1) * 1.3; sock.emissiveIntensity = beat(0, 0) * .8; const cold = seg(t, B.parts + late + .3, B.parts + late + .5); cap.emissiveIntensity = cold * beat(0, 1); sticks.forEach((m, i) => { m.emissiveIntensity = beat(1, i * 2); });
    if (card) { strip.emissiveIntensity = beat(2, 3); back.emissiveIntensity = beat(2, 4) * .4; } slot.emissiveIntensity = card ? beat(2, 0) * .5 : 0;
    for (const [rot, ring, x] of spins) { rot.rotation.z = turn(t); ring.emissiveIntensity = x === .25 ? Math.max(cold * beat(0, 2) * .6, run) : .1 + run * (1 + .15 * Math.sin(t * 6)); }
    glow.intensity = apart * 3 + on(0) * 1.5 + run * 4; halo.material.opacity = on(0) * .1 + run * .16;
    for (const [m, y0, y1, z, ph] of air) { const u = (t * .75 + ph) % 1; m.position.set(lerp(W / 2 + .55, -W / 2 - .55, u), lerp(y0, y1, cl((u - .2) / .6)), z); m.material.opacity = run * .9 * Math.min(cl(u * 6), cl((1 - u) * 6)); }
    pc.updateMatrixWorld(true);
    const g0 = card ? B.parts + at[2] : last, end = last === END ? 99 : last;
    if (t < B.parts) k.title('เปิดดูข้างใน', 'คอมประกอบ', fade(t, 0, B.parts, .15));
    else if (t < g0) k.title(`ซีพียู ${brand}`, name, fade(t, B.parts, card ? g0 : end, .15));
    else if (t < last) k.title(`การ์ดจอ${f.vram_gb ? ` ${f.vram_gb} GB` : ''}`, f.gpu, fade(t, g0, end, .15));
    else k.title('เปิดเครื่อง', 'ลมไหลผ่านเคส', fade(t, B.boot, 99, .15));
    const V = (x, y, z) => new T.Vector3(x, y, z);
    k.label('ซีพียู', cpu, V(0, .05, .05), 130, 420, fade(t, B.parts + .02, g0)); k.label('แรม', ram, V(.13, .2, .17), 530, 400, fade(t, B.parts + at[1] + .1, last));
    if (card) k.label('การ์ดจอ', card, V(-.3, .1, .37), 140, 620, fade(t, g0 + .1, last));
    if (B.boot) { k.label('ลมเข้า', pc, V(W / 2, .1, .1), 540, 380, fade(t, B.boot + .3, 99)); k.label('ลมออก', pc, V(-W / 2, .5, .1), 120, 560, fade(t, B.boot + .45, 99)); }
  };
}
