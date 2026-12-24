// Helpers the stage and the templates share.
import * as T from './three.min.js';
export const W = 720, H = 1280;
export const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lerp = (a, b, t) => a + (b - a) * t;
export const io = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2, out = t => 1 - Math.pow(1 - t, 3), fall = t => t * t * t;
export const seg = (t, a, b, e = io) => e(cl((t - a) / (b - a)));
export const fade = (t, a, b, d = .2) => Math.min(cl((t - a) / d), cl((b - t) / d));
let seed = 7;
export const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
export function tex(w, h, f) { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return t; }
export const glowTex = () => tex(128, 128, g => { const q = g.createRadialGradient(64, 64, 0, 64, 64, 64); q.addColorStop(0, '#fff'); q.addColorStop(.35, '#fff6'); q.addColorStop(1, '#fff0'); g.fillStyle = q; g.fillRect(0, 0, 128, 128); });
export const mesh = (geo, mat, parent, x = 0, y = 0, z = 0) => { const m = new T.Mesh(geo, mat); m.castShadow = m.receiveShadow = true; m.position.set(x, y, z); parent.add(m); return m; };
export const steel = (color, roughness = .35, metalness = .9) => new T.MeshStandardMaterial({ color, roughness, metalness });
export const matte = (color, roughness = .6) => new T.MeshStandardMaterial({ color, roughness, metalness: .05 });

// camera keys [[t, [position], [look at]], ...], eased between neighbours
export function camera(cam, keys) {
  return t => { let i = 0; while (i < keys.length - 2 && t >= keys[i + 1][0]) i++; const [a, p, l] = keys[i], [b, q, m] = keys[i + 1], u = io(cl((t - a) / (b - a)));
    cam.position.set(...p.map((v, k) => lerp(v, q[k], u))); cam.lookAt(...l.map((v, k) => lerp(v, m[k], u))); cam.updateMatrixWorld(); };
}
