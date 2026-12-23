// 基础绘图工具：缓动、噪声、手绘线条、云团、粒子
import { createCanvas, Path2D } from '@napi-rs/canvas';
export { createCanvas, Path2D };
export const W = 1920, H = 1080, FPS = 30, TAU = Math.PI * 2;
export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const io = t => { t = clamp(t); return t * t * t * (t * (6 * t - 15) + 10); };      // 缓入缓出
export const seg = (t, a, b) => io((t - a) / (b - a));                                         // a→b 的缓动进度
export const hold = (t, a, b, i = .4, o = .4) => seg(t, a, a + i) * (1 - seg(t, b - o, b));   // 淡入-保持-淡出
export const back = t => { t = clamp(t); const c = 1.9; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2; }; // 回弹
export const mix2 = (p, q, t) => [lerp(p[0], q[0], t), lerp(p[1], q[1], t)];
export function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const wob = (t, f = 1, p = 0) => .6 * Math.sin(t * f * TAU + p) + .4 * Math.sin(t * f * TAU * 1.73 + p * 2.1 + 1);
const hex = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
export const mixc = (a, b, t) => { const A = hex(a), B = hex(b); return '#' + A.map((v, i) => Math.round(lerp(v, B[i], t)).toString(16).padStart(2, '0')).join(''); };
export const rgba = (c, a) => { const h = hex(c); return `rgba(${h[0]},${h[1]},${h[2]},${a})`; };

export const LINE = '#6d4536';
export function lin(ctx, x0, y0, x1, y1, stops) { const g = ctx.createLinearGradient(x0, y0, x1, y1); stops.forEach(([o, c]) => g.addColorStop(o, c)); return g; }
export function rad(ctx, x, y, r, stops, r0 = 0) { const g = ctx.createRadialGradient(x, y, r0, x, y, r); stops.forEach(([o, c]) => g.addColorStop(o, c)); return g; }
export function glow(ctx, x, y, r, c, a = 1) { ctx.fillStyle = rad(ctx, x, y, r, [[0, rgba(c, a)], [.4, rgba(c, a * .42)], [1, rgba(c, 0)]]); ctx.fillRect(x - r, y - r, 2 * r, 2 * r); }

// 闭合平滑曲线（Catmull-Rom → Bezier）
export function smooth(pts, closed = true, k = 1 / 6) {
  const p = new Path2D(), n = pts.length, at = i => closed ? pts[(i + n) % n] : pts[clamp(i, 0, n - 1)];
  p.moveTo(...pts[0]);
  for (let i = 0; i < (closed ? n : n - 1); i++) { const a = at(i - 1), b = at(i), c = at(i + 1), d = at(i + 2); p.bezierCurveTo(b[0] + (c[0] - a[0]) * k, b[1] + (c[1] - a[1]) * k, c[0] - (d[0] - b[0]) * k, c[1] - (d[1] - b[1]) * k, c[0], c[1]); }
  if (closed) p.closePath(); return p;
}
export function ell(x, y, rx, ry = rx, rot = 0) { const p = new Path2D(); p.ellipse(x, y, Math.max(rx, .01), Math.max(ry, .01), rot, 0, TAU); return p; }
export function rrect(x, y, w, h, r) { const p = new Path2D(); p.roundRect(x, y, w, h, r); return p; }
// 填色 + 内部柔影 + 手绘描边
export function shape(ctx, path, fill, { line = LINE, lw = 4, shade, light } = {}) {
  ctx.fillStyle = fill; ctx.fill(path);
  if (shade || light) { ctx.save(); ctx.clip(path); shade && shade(ctx); light && light(ctx); ctx.restore(); }
  if (lw) { ctx.strokeStyle = line; ctx.lineWidth = lw; ctx.lineJoin = ctx.lineCap = 'round'; ctx.stroke(path); }
}
export function curve(ctx, pts, c, lw, dash) { ctx.strokeStyle = c; ctx.lineWidth = lw; ctx.lineCap = ctx.lineJoin = 'round'; if (dash) ctx.setLineDash(dash); ctx.stroke(smooth(pts, false)); if (dash) ctx.setLineDash([]); }
// 圆团并集：先统一描边再统一填色 → 卷发/云朵的连续外轮廓
export function puffs(ctx, cs, fill, { line = LINE, lw = 4 } = {}) {
  if (lw) { ctx.fillStyle = line; ctx.beginPath(); for (const [x, y, r, q = 1] of cs) { ctx.moveTo(x + r + lw, y); ctx.ellipse(x, y, r + lw, r * q + lw, 0, 0, TAU); } ctx.fill(); }
  ctx.fillStyle = fill; ctx.beginPath(); for (const [x, y, r, q = 1] of cs) { ctx.moveTo(x + r, y); ctx.ellipse(x, y, r, r * q, 0, 0, TAU); } ctx.fill();
}
export function star(x, y, r, rot = 0, inner = .5, n = 5) { const a = []; for (let i = 0; i < n * 2; i++) { const R = i % 2 ? r * inner : r, t = rot - Math.PI / 2 + i * Math.PI / n; a.push([x + Math.cos(t) * R, y + Math.sin(t) * R]); } return smooth(a, true, .09); }
export function heart(x, y, s, rot = 0) { const p = new Path2D(), c = Math.cos(rot), n = Math.sin(rot), q = (a, b) => [x + (a * c - b * n) * s, y + (a * n + b * c) * s]; p.moveTo(...q(0, .95)); p.bezierCurveTo(...q(-1.35, .1), ...q(-.95, -1), ...q(0, -.35)); p.bezierCurveTo(...q(.95, -1), ...q(1.35, .1), ...q(0, .95)); p.closePath(); return p; }
// 水彩云
export function cloud(ctx, x, y, s, { top = '#ffffff', bot = '#e9dcef', a = 1, seed = 1, n = 9, flat = .55 } = {}) {
  const r = rng(seed); ctx.save(); ctx.globalAlpha *= a; ctx.translate(x, y); ctx.scale(s, s);
  const cs = []; for (let i = 0; i < n; i++) { const u = (i + .5) / n * 2 - 1, h = 1 - u * u; cs.push([u * 150, -h * 46 * (0.6 + r() * .7), 24 + 40 * h * (0.7 + r() * .5)]); }
  for (let i = 0; i < 6; i++) cs.push([(i / 5 * 2 - 1) * 120, 6, 34 * flat + 14]);
  puffs(ctx, cs, lin(ctx, 0, -110, 0, 46, [[0, top], [.55, top], [1, bot]]), { lw: 0 });
  ctx.globalAlpha *= .55; for (const [cx, cy, cr] of cs.slice(1, n - 1)) { ctx.fillStyle = rad(ctx, cx - cr * .25, cy - cr * .35, cr * .95, [[0, 'rgba(255,255,255,.9)'], [1, 'rgba(255,255,255,0)']]); ctx.beginPath(); ctx.arc(cx, cy, cr, 0, TAU); ctx.fill(); }
  ctx.restore();
}
// 水彩晕染：大量低透明色斑
export function wash(ctx, seed, n, x0, y0, w, h, cols, rmin, rmax, a = .06) { const r = rng(seed); for (let i = 0; i < n; i++) { const x = x0 + r() * w, y = y0 + r() * h, R = lerp(rmin, rmax, r()), c = cols[Math.floor(r() * cols.length)]; ctx.fillStyle = rad(ctx, x, y, R, [[0, rgba(c, a)], [.75, rgba(c, a * .8)], [1, rgba(c, 0)]]); ctx.beginPath(); ctx.ellipse(x, y, R, R * (.5 + r() * .5), r() * 3, 0, TAU); ctx.fill(); } }
export function layer(w, h, fn) { const c = createCanvas(w, h); fn(c.getContext('2d')); return c; }
const cacheMap = new Map();
export const cached = (k, fn) => { if (!cacheMap.has(k)) cacheMap.set(k, fn()); return cacheMap.get(k); };
// 镜头：z=缩放, x/y=注视偏移, p=视差深度(0 远 .. 1 主体 .. >1 前景)
export function cam(ctx, c, p, fn) { ctx.save(); const z = 1 + (c.z - 1) * p; ctx.translate(W / 2, H * .55); ctx.scale(z, z); ctx.translate(-W / 2 - (c.x || 0) * p, -H * .55 - (c.y || 0) * p); fn(ctx); ctx.restore(); }
// 光照合成：把角色层按场景色温重新打光
const L1 = createCanvas(W, H), l1 = L1.getContext('2d'), L2 = createCanvas(W, H), l2 = L2.getContext('2d');
export function lit(ctx, draw, tints) {
  l1.save(); l1.setTransform(1, 0, 0, 1, 0, 0); l1.clearRect(0, 0, W, H); l1.setTransform(ctx.getTransform()); draw(l1);
  l1.setTransform(1, 0, 0, 1, 0, 0); for (const [a, f, mode] of tints) {
    if (a <= .004) continue;
    if (mode) { // multiply / screen：先把光色裁成角色外形再混合，保持角色完全不透明
      l2.save(); l2.globalCompositeOperation = 'source-over'; l2.globalAlpha = 1; l2.clearRect(0, 0, W, H); l2.drawImage(L1, 0, 0); l2.globalCompositeOperation = 'source-in'; litFill(l2, 1, f); l2.restore();
      l1.save(); l1.globalAlpha = a; l1.globalCompositeOperation = mode; l1.drawImage(L2, 0, 0); l1.restore();
    } else { l1.save(); l1.globalCompositeOperation = 'source-atop'; litFill(l1, a, f); l1.restore(); }
  }
  l1.restore(); ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(L1, 0, 0); ctx.restore();
}
function litFill(c, a, f) { c.globalAlpha = a; c.fillStyle = typeof f === 'function' ? f(c) : f; c.fillRect(0, 0, W, H); }
