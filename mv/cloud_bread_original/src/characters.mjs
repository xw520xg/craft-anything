// 小满 / 阿澈 / 团团 —— 全部矢量骨骼，逐帧由参数求姿态
import { TAU, clamp, lerp, io, wob, rng, mixc, rgba, LINE, lin, rad, smooth, ell, rrect, shape, curve, puffs, star, heart, cached, Path2D } from './engine.mjs';

const SK = { base: '#ffe6d4', lo: '#f7c4aa', line: '#a8654c' };
const C = {
  man: { hair: '#f8e4bd', hairHi: '#fff6e0', hairLo: '#e6c28c', hairLn: '#a97a4c', iris: ['#3f5c4e', '#5f9a7c', '#b9e6bf'] },
  che: { hair: '#96593a', hairHi: '#c4865a', hairLo: '#6f3e28', hairLn: '#52301f', iris: ['#4a2a1c', '#8a5230', '#e2a35e'] },
};
export const HIP = { stand: -165, sit: -62, half: -165 };
const NECK = -146, HC = -102;

export function torsoM(c) { // 躯干坐标 → 场景坐标
  const s = c.s, hy = (c.hip ?? HIP[c.pose || 'stand']) - (c.bob || 0), a = c.lean || 0, co = Math.cos(a), si = Math.sin(a);
  return { to: ([x, y]) => [c.x + s * (x * co - y * si), c.y + s * (hy + x * si + y * co)], inv: ([X, Y]) => { const x = (X - c.x) / s, y = (Y - c.y) / s - hy; return [x * co + y * si, -x * si + y * co]; }, hy, a };
}
export function headPt(c, p) { const a = c.tilt || 0; const q = [p[0] * Math.cos(a) - p[1] * Math.sin(a), NECK + p[0] * Math.sin(a) + p[1] * Math.cos(a)]; return torsoM(c).to(q); }
const inTorso = (ctx, c, f) => { const m = torsoM(c); ctx.save(); ctx.translate(c.x, c.y); ctx.scale(c.s, c.s); ctx.translate(0, m.hy); ctx.rotate(m.a); f(m); ctx.restore(); };
const breathe = c => Math.sin(c.t * TAU / 3.4 + (c.who === 'che' ? 1.3 : 0));

function limbPath(a, k, b) { const p = new Path2D(); p.moveTo(...a); p.quadraticCurveTo(...k, ...b); return p; }
function limb(ctx, a, k, b, w, col, line, lw = 4) { const p = limbPath(a, k, b); ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = line; ctx.lineWidth = w + lw * 2; ctx.stroke(p); ctx.strokeStyle = col; ctx.lineWidth = w; ctx.stroke(p); return p; }
function ik(a, b, l1, l2, bend) { let dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || .01; const m = (l1 + l2) * .985; if (d > m) { b = [a[0] + dx / d * m, a[1] + dy / d * m]; dx = b[0] - a[0]; dy = b[1] - a[1]; d = m; } const q = (l1 * l1 - l2 * l2 + d * d) / (2 * d), h = Math.sqrt(Math.max(0, l1 * l1 - q * q)); return { j: [a[0] + dx / d * q - dy / d * h * bend, a[1] + dy / d * q + dx / d * h * bend], b }; }

// ───────── 手臂 ─────────
export function arm(ctx, c, side) {
  const sg = side === 'L' ? -1 : 1, b = breathe(c), girl = c.who === 'man';
  inTorso(ctx, c, m => {
    const S = [sg * (girl ? 45 : 49), -121 - b * 1.6];
    let tgt = c.hands?.[side]; tgt = tgt ? m.inv(tgt) : [sg * (girl ? 72 : 70) + 2 * wob(c.t, .3, sg), (girl ? -10 : 0) + b * 1.2];
    if (c.walk != null && !c.hands?.[side]) tgt = [sg * 50 + Math.sin(c.walk) * -sg * 34, -20 - Math.abs(Math.sin(c.walk)) * 9];
    const L = (girl ? 58 : 63) * (c.reach?.[side] ?? 1), { j, b: h } = ik(S, tgt, L, L, (c.bend?.[side] ?? 1) * -sg);
    const k = [j[0] + (j[0] - (S[0] + h[0]) / 2) * .55, j[1] + (j[1] - (S[1] + h[1]) / 2) * .55];
    const col = girl ? '#ffd873' : '#fbf1de', lo = girl ? '#efb64c' : '#e3cfae', w = girl ? 32 : 34;
    const dx = h[0] - k[0], dy = h[1] - k[1], d = Math.hypot(dx, dy) || 1, ux = dx / d, uy = dy / d, an = Math.atan2(uy, ux);
    const cuff = [h[0] - ux * 13, h[1] - uy * 13];
    // 手
    const hand = () => { ctx.save(); ctx.translate(h[0], h[1]); ctx.rotate(an); const f = c.handFlip?.[side] ? -1 : 1; ctx.scale(1, f);
      shape(ctx, ell(4, -11, 8, 5.6, -.7), SK.base, { line: SK.line, lw: 3 });
      shape(ctx, smooth([[-8, -11], [6, -13], [17, -8], [20, 1], [15, 10], [2, 13], [-8, 11]]), SK.base, { line: SK.line, lw: 3.2, shade: q => { q.fillStyle = rgba(SK.lo, .6); q.fill(ell(4, 14, 17, 8)); } });
      ctx.strokeStyle = rgba(SK.line, .65); ctx.lineWidth = 1.8; for (const y of [-3.5, 3]) { ctx.beginPath(); ctx.moveTo(12, y); ctx.lineTo(18.5, y + .4); ctx.stroke(); }
      ctx.fillStyle = rgba(SK.base, 1); ctx.fill(ell(2, -8, 5, 3.4, -.7)); ctx.restore(); };
    hand();
    const p = limb(ctx, S, k, cuff, w, col, LINE, 3.6);
    ctx.save(); ctx.translate(-3 * sg * 0, 5); ctx.strokeStyle = rgba(lo, .55); ctx.lineWidth = w * .42; ctx.lineCap = 'round'; ctx.stroke(limbPath([S[0], S[1] + 6], [k[0], k[1] + 3], [cuff[0] - ux * 6, cuff[1] - uy * 6])); ctx.restore();
    // 编织纹 / 袖褶
    ctx.strokeStyle = rgba(girl ? '#e0a02f' : '#cdb48a', .75); ctx.lineWidth = 2;
    for (let i = 1; i < 6; i++) { const u = i / 6.5, q = 1 - u, x = q * q * S[0] + 2 * q * u * k[0] + u * u * cuff[0], y = q * q * S[1] + 2 * q * u * k[1] + u * u * cuff[1]; const tx = 2 * q * (k[0] - S[0]) + 2 * u * (cuff[0] - k[0]), ty = 2 * q * (k[1] - S[1]) + 2 * u * (cuff[1] - k[1]), tl = Math.hypot(tx, ty) || 1, nx = -ty / tl, ny = tx / tl; ctx.beginPath(); if (girl) { ctx.moveTo(x + nx * 11, y + ny * 11); ctx.quadraticCurveTo(x + tx / tl * 3, y + ty / tl * 3, x + nx * 2, y + ny * 2); } else { ctx.moveTo(x + nx * 9 - tx / tl * 5, y + ny * 9 - ty / tl * 5); ctx.lineTo(x, y); ctx.lineTo(x - nx * 9 - tx / tl * 5, y - ny * 9 - ty / tl * 5); } ctx.stroke(); }
    // 罗纹袖口
    ctx.save(); ctx.translate(...cuff); ctx.rotate(an); shape(ctx, rrect(-9, -w / 2 - 1, 16, w + 2, 6), girl ? '#ffe6a0' : '#fffaf0', { lw: 3.2 }); ctx.strokeStyle = rgba(lo, .9); ctx.lineWidth = 1.6; for (let y = -w / 2 + 6; y < w / 2; y += 6) { ctx.beginPath(); ctx.moveTo(-6, y); ctx.lineTo(4, y); ctx.stroke(); } ctx.restore();
  });
}

// ───────── 腿与鞋 ─────────
function legs(ctx, c) {
  const girl = c.who === 'man', w = girl ? 25 : 35, pose = c.pose || 'stand'; if (pose === 'half') return;
  const col = girl ? '#fff8ee' : '#d2b48a', lo = girl ? '#e9d6c8' : '#b39165';
  const one = (sg, foot, front, rot = 0) => {
    const H = [sg * (girl ? 19 : 21), 6];
    if (pose === 'sit') { // 坐姿：腿向前伸，鞋底微微朝外摆
      const f = [sg * (girl ? 40 : 48) + 3 * wob(c.t, .35, sg), 52]; limb(ctx, [sg * 26, 18], [sg * 36, 30], f, w + 3, col, LINE, 3.6);
      ctx.save(); ctx.translate(f[0], f[1] + 4); ctx.rotate(sg * (.24 + .05 * wob(c.t, .35, sg))); shoeFront(ctx, girl); ctx.restore(); return;
    }
    const d = Math.hypot(foot[0] - H[0], foot[1] - H[1]), kn = [(H[0] + foot[0]) / 2 + (c.walk != null ? clamp(158 - d, 0, 60) * .55 : sg * 1.5), (H[1] + foot[1]) / 2];
    limb(ctx, H, kn, [foot[0], foot[1] - 12], w, col, LINE, 3.6);
    ctx.strokeStyle = rgba(lo, .6); ctx.lineWidth = w * .3; ctx.stroke(limbPath([H[0] + w * .27, H[1]], [kn[0] + w * .27, kn[1]], [foot[0] + w * .27, foot[1] - 16]));
    if (girl) { ctx.strokeStyle = '#8fd3ba'; ctx.lineWidth = 3; for (const o of [30, 36]) { ctx.beginPath(); ctx.moveTo(foot[0] - 11, foot[1] - o); ctx.lineTo(foot[0] + 11, foot[1] - o); ctx.stroke(); } }
    else { ctx.save(); ctx.translate(foot[0], foot[1] - 24); shape(ctx, rrect(-21, -7, 42, 13, 5), '#e2c9a2', { lw: 3 }); curve(ctx, [[-15, 1], [15, 1]], '#a9875c', 1.6, [4, 4]); ctx.restore(); curve(ctx, [[H[0], H[1] + 24], [kn[0], kn[1]], [foot[0], foot[1] - 34]], rgba('#a9875c', .55), 1.8, [7, 5]); }
    ctx.save(); ctx.translate(foot[0], foot[1]); ctx.rotate(rot); shoeSide(ctx, girl, c.walk != null ? 1 : sg); ctx.restore();
  };
  if (c.walk != null) { const f = (ph, sg) => { const x = Math.cos(ph) * 40 + sg * 5, u = Math.max(0, -Math.sin(ph)); return [[x, 160 - u * 24 + (c.bob || 0)], u * .32 * (Math.cos(ph) > 0 ? -1 : 1) + (Math.cos(ph) < -.5 ? .18 : 0)]; }; const A = f(c.walk, -1), B = f(c.walk + Math.PI, 1); one(-1, A[0], 0, A[1]); one(1, B[0], 0, B[1]); }
  else { one(-1, [-22, 160]); one(1, [22, 160]); }
}
function shoeSide(ctx, girl, d) {
  ctx.save(); ctx.scale(d, 1);
  if (girl) { shape(ctx, smooth([[-17, -14], [-4, -19], [10, -13], [27, -8], [31, 2], [22, 6], [-14, 6], [-20, -2]]), '#b5694a', { lw: 3.6, shade: q => { q.fillStyle = 'rgba(90,40,25,.35)'; q.fillRect(-30, 0, 70, 12); }, light: q => { q.fillStyle = 'rgba(255,225,200,.6)'; q.fill(ell(17, -7, 7, 3, .3)); } }); curve(ctx, [[-12, -15], [-2, -11], [9, -14]], '#fbe3b0', 4); ctx.fillStyle = '#ffd66b'; ctx.fill(ell(8, -13, 3.2)); }
  else { shape(ctx, smooth([[-20, -18], [2, -20], [12, -11], [30, -7], [35, 1], [30, 6], [-18, 6], [-22, -4]]), '#7fb5b0', { lw: 3.6, shade: q => { q.fillStyle = '#fffaf0'; q.fillRect(-30, 0, 80, 12); q.fill(ell(33, 0, 13, 10)); } }); curve(ctx, [[-21, 0], [20, 0]], LINE, 2); ctx.strokeStyle = '#fffaf0'; ctx.lineWidth = 2.6; for (const x of [1, 8, 15]) { ctx.beginPath(); ctx.moveTo(x - 3, -13 + x * .2); ctx.lineTo(x + 4, -9 + x * .2); ctx.stroke(); } }
  ctx.restore();
}
function shoeFront(ctx, girl) {
  if (girl) { shape(ctx, smooth([[-17, -4], [0, -18], [17, -4], [16, 14], [0, 21], [-16, 14]]), '#b5694a', { lw: 3.6, light: q => { q.fillStyle = 'rgba(255,225,200,.55)'; q.fill(ell(-5, 4, 6, 8, .3)); } }); curve(ctx, [[-15, -4], [0, 1], [15, -4]], '#fbe3b0', 4); ctx.fillStyle = '#ffd66b'; ctx.fill(ell(11, -2, 3.2)); }
  else { shape(ctx, smooth([[-20, -6], [0, -21], [20, -6], [19, 16], [0, 24], [-19, 16]]), '#7fb5b0', { lw: 3.6, shade: q => { q.fillStyle = '#fffaf0'; q.fill(ell(0, 22, 24, 15)); } }); ctx.strokeStyle = '#fffaf0'; ctx.lineWidth = 2.6; for (const y of [-11, -5]) { ctx.beginPath(); ctx.moveTo(-7, y); ctx.lineTo(7, y + 2); ctx.moveTo(7, y); ctx.lineTo(-7, y + 2); ctx.stroke(); } }
}

// ───────── 躯干 ─────────
function torso(ctx, c) {
  const girl = c.who === 'man', b = breathe(c), sw = (c.walk != null ? Math.sin(c.walk) * 6 : 0) + wob(c.t, .28, 2) * (2 + 5 * (c.wind || 0)), sit = c.pose === 'sit';
  ctx.save(); ctx.scale(1 + b * .006, 1 + b * .008);
  if (girl) {
    const st = smooth([[-28, -148], [0, -153], [28, -148], [52, -132], [55, -92], [50, -48], [0, -40], [-50, -48], [-55, -92], [-52, -132]]);
    shape(ctx, st, lin(ctx, -50, -140, 50, -40, [[0, '#ffe08a'], [1, '#f9c95e']]), { lw: 4, shade: q => { q.fillStyle = 'rgba(214,140,40,.28)'; q.fill(ell(52, -70, 26, 60)); q.strokeStyle = 'rgba(214,150,50,.5)'; q.lineWidth = 2; for (let i = -5; i < 6; i++) { q.beginPath(); q.moveTo(i * 10, -140); q.quadraticCurveTo(i * 10.8, -90, i * 10, -40); q.stroke(); } } });
    const hem = sit ? 28 : 36, hw = sit ? 96 : 86;
    const sk = smooth([[-46, -84], [0, -86], [46, -84], [60, -40], [74 + sw * .3, -4], [hw + sw * .6, hem - 8], [hw - 8 + sw, hem + 2], [44 + sw * .8, hem + 7], [0 + sw * .6, hem + 10], [-44 + sw * .7, hem + 7], [-hw + 8 + sw * .8, hem + 2], [-hw + sw * .4, hem - 8], [-74, -4], [-60, -40]]);
    shape(ctx, sk, lin(ctx, 0, -90, 0, hem, [[0, '#86aed6'], [1, '#6a93c4']]), { lw: 4, shade: q => {
      q.fillStyle = 'rgba(50,80,130,.2)'; q.fill(ell(72 + sw, 0, 32, 90)); q.lineCap = 'round';
      for (const [x, w] of [[-50, 6], [-18, 8], [20, 7], [54, 6]]) { q.fillStyle = 'rgba(48,80,132,.23)'; q.beginPath(); q.moveTo(x * .55, -44); q.quadraticCurveTo(x * .9 + sw * .4, 0, x * 1.15 + sw * .8 + w, hem + 14); q.lineTo(x * 1.15 + sw * .8 - w, hem + 14); q.quadraticCurveTo(x * .85, 0, x * .55, -44); q.fill(); }
      q.fillStyle = 'rgba(255,255,255,.16)'; q.fill(ell(-40, -10, 14, 50, .25));
      curve(q, [[-hw + sw * .4, hem - 14], [-44 + sw * .7, hem - 2], [sw * .6, hem], [44 + sw * .8, hem - 2], [hw + sw * .6, hem - 14]], '#fdebc4', 2.2, [7, 5]);
    } });
    // 背带 + 胸兜
    for (const s of [-1, 1]) { const p = smooth([[s * 24, -100], [s * 27, -128], [s * 31, -147]], false); ctx.lineCap = 'butt'; ctx.strokeStyle = LINE; ctx.lineWidth = 19; ctx.stroke(p); ctx.strokeStyle = '#7ba3cf'; ctx.lineWidth = 12.5; ctx.stroke(p); }
    shape(ctx, rrect(-35, -112, 70, 46, 9), '#80a9d3', { lw: 3.8 }); curve(ctx, [[-29, -72], [-29, -105], [29, -105], [29, -72]].map(p => p), 'rgba(253,235,196,0)', 1);
    ctx.setLineDash([6, 4]); ctx.strokeStyle = '#fdebc4'; ctx.lineWidth = 2; ctx.stroke(rrect(-30, -107, 60, 38, 6)); ctx.setLineDash([]);
    shape(ctx, rrect(-15, -97, 30, 25, 7), '#95bbe0', { lw: 2.8 }); ctx.fillStyle = '#fff3cf'; ctx.fill(heart(0, -86, 6));
    shape(ctx, rrect(-48, -69, 96, 12, 5), '#6f98c8', { lw: 3 });
    for (const s of [-1, 1]) { shape(ctx, ell(s * 25, -104, 6), '#ffd56a', { lw: 2.6 }); ctx.fillStyle = '#fff4cf'; ctx.fill(ell(s * 25 - 1.6, -106, 1.9)); 
      const px = s * 38; ctx.save(); ctx.translate(px, -24); ctx.rotate(-s * .18); shape(ctx, smooth([[-15, -14], [15, -14], [15, 6], [0, 15], [-15, 6]], true, .1), '#7ca5d0', { lw: 2.8 }); curve(ctx, [[-11, -8], [11, -8]], '#fdebc4', 2, [5, 4]); ctx.restore(); }
    shape(ctx, smooth([[-27, -147], [0, -139], [27, -147], [24, -157], [0, -152], [-24, -157]]), '#ffe9ad', { lw: 3.2 }); // 罗纹领
    ctx.strokeStyle = 'rgba(214,150,50,.7)'; ctx.lineWidth = 1.7; for (let i = -4; i < 5; i++) { ctx.beginPath(); ctx.moveTo(i * 5.4, -153 + (16 - i * i) * .3); ctx.lineTo(i * 5.6, -146 + (16 - i * i) * .3); ctx.stroke(); }
  } else {
    if (!sit) shape(ctx, smooth([[-46, -20], [46, -20], [46, 14], [30, 30], [0, 22], [-30, 30], [-46, 14]]), '#cfb086', { lw: 4 }); else shape(ctx, smooth([[-54, -14], [54, -14], [66, 20], [40, 40], [0, 30], [-40, 40], [-66, 20]]), '#cfb086', { lw: 4 });
    const bd = smooth([[-30, -150], [0, -154], [30, -150], [56, -134], [60, -92], [59, -40], [57, 6], [0, 13], [-57, 6], [-59, -40], [-60, -92], [-56, -134]]);
    shape(ctx, bd, lin(ctx, -55, -140, 55, 0, [[0, '#fffaf0'], [1, '#f1e2c6']]), { lw: 4, shade: q => {
      q.fillStyle = 'rgba(180,140,90,.2)'; q.fill(ell(62, -60, 28, 84)); q.strokeStyle = 'rgba(196,164,116,.62)'; q.lineWidth = 2; q.lineJoin = 'round';
      for (const cx of [-33, 33]) { for (let y = -134; y < 0; y += 13) { q.beginPath(); q.moveTo(cx - 11, y); q.quadraticCurveTo(cx - 2, y + 4, cx, y + 10); q.quadraticCurveTo(cx + 2, y + 4, cx + 11, y); q.stroke(); } for (const o of [-16, 16]) { q.beginPath(); q.moveTo(cx + o, -140); q.lineTo(cx + o, 0); q.stroke(); } }
      q.fillStyle = 'rgba(232,212,178,.9)'; q.fillRect(-70, -7, 140, 26); for (let x = -58; x < 60; x += 7) { q.beginPath(); q.moveTo(x, -5); q.lineTo(x, 10); q.stroke(); }
    } });
    shape(ctx, smooth([[-9, -132], [9, -132], [9.5, -60], [9, 9], [-9, 9], [-9.5, -60]], true, .08), '#fff7e6', { lw: 2.8 });
    for (const y of [-112, -80, -48, -17]) { shape(ctx, ell(0, y, 6), '#c08a58', { lw: 2.4 }); ctx.fillStyle = '#6d4536'; for (const d of [-1.7, 1.7]) ctx.fill(ell(d, y, 1.1)); }
    for (const s of [-1, 1]) { shape(ctx, rrect(s * 33 - 15, -38, 30, 26, 6), '#f8ecd6', { lw: 2.6 }); curve(ctx, [[s * 33 - 11, -32], [s * 33 + 11, -32]], '#cdb48a', 2, [5, 4]); }
    shape(ctx, smooth([[-28, -149], [-12, -138], [0, -130], [12, -138], [28, -149], [22, -159], [0, -152], [-22, -159]]), '#bfe0d6', { lw: 3.2 }); // 薄荷衬衫领
  }
  ctx.restore();
}

// ───────── 头 ─────────
const facePath = tr => smooth([[-60, -196], [0, -206], [60, -196], [101, -150], [107 + tr * 3, -98], [98 + tr * 2, -52], [64, -18], [tr * 8, -6], [-64, -18], [-98 + tr * 2, -52], [-107 + tr * 3, -98], [-101, -150]]);
function eye(ctx, c, x, y, sx, sg) {
  const girl = c.who === 'man', e = { open: 1, happy: 0, gx: 0, gy: 0, wide: 0, ...c.eye }, I = C[c.who].iris, ln = girl ? '#5b3a36' : '#3f2820';
  const o = clamp(e.open * (1 - e.happy)) * (1 + .1 * e.wide);
  ctx.save(); ctx.translate(x, y); ctx.scale(sx, 1);
  if (o < .13) { // 闭眼弧：happy 向上弯，睡着向下弯
    const u = lerp(9, -13, e.happy); curve(ctx, [[-20, 3], [-11, 3 + u * .75], [0, 3 + u], [11, 3 + u * .75], [20, 3]], ln, 5);
    if (girl) for (const [a, dx, dy] of [[18, 8, 1], [12, 7, 6]]) curve(ctx, [[sg * a, 3 + u * (a > 15 ? .25 : .7)], [sg * (a + dx), 3 + u * .4 + dy * (e.happy > .5 ? -.2 : 1)]], ln, 3.4);
    ctx.restore(); return;
  }
  const hgt = 30 * o, wd = 21.5 + e.wide; const ball = smooth([[-wd, 2], [-wd * .82, -hgt * .74], [0, -hgt], [wd * .82, -hgt * .74], [wd, 2], [wd * .72, 22 * Math.min(1, o + .25)], [0, 27 * Math.min(1, o + .2)], [-wd * .72, 22 * Math.min(1, o + .25)]]);
  ctx.save(); ctx.fillStyle = '#fffdf8'; ctx.fill(ball); ctx.clip(ball);
  const gx = clamp(e.gx, -1, 1) * 5.5, gy = clamp(e.gy, -1, 1) * 5; ctx.translate(gx, gy);
  ctx.fillStyle = lin(ctx, 0, -28, 0, 26, [[0, I[0]], [.45, I[1]], [1, I[2]]]); ctx.fill(ell(0, 0, 18.5 - e.wide, 26 - e.wide)); ctx.strokeStyle = rgba(I[0], .8); ctx.lineWidth = 2.4; ctx.stroke(ell(0, 0, 18 - e.wide, 25.4 - e.wide));
  ctx.fillStyle = mixc(I[0], '#20100c', .55); ctx.fill(ell(0, 1, 8.8, 12.5));
  ctx.fillStyle = rgba(I[2], .9); ctx.fill(ell(3, 16, 9, 5));
  ctx.fillStyle = '#fff'; const tw = .5 * Math.sin(c.t * 2.1); ctx.fill(ell(-6.5, -11 + tw * .5, 6.6, 7.8, .3)); ctx.fill(ell(7.5, 9.5, 3.4 + tw * .3)); ctx.globalAlpha = .75; ctx.fill(ell(7, -4, 2));
  ctx.translate(-gx, -gy); ctx.globalAlpha = 1; ctx.fillStyle = 'rgba(80,40,40,.2)'; ctx.fill(ell(0, -hgt - 4, 26, 13)); ctx.restore();
  curve(ctx, [[-wd - 1.5, 1], [-wd * .82, -hgt * .74], [0, -hgt - .5], [wd * .82, -hgt * .74], [wd + 1.5, 1]], ln, girl ? 5.6 : 5.2); // 上眼线
  if (girl) for (const [a, by, dx, dy] of [[21, -4, 10, -3], [18.5, -14, 9, -9], [12.5, -22, 6, -11]]) curve(ctx, [[sg * a, by * o - (1 - o) * -4], [sg * (a + dx), by * o + dy * o + (1 - o) * 4]], ln, 3.6);
  else curve(ctx, [[sg * 20, -7 * o], [sg * 27, -10 * o]], ln, 3.6);
  curve(ctx, [[-11, 25.5 * Math.min(1, o + .2)], [0, 27.4 * Math.min(1, o + .2)], [11, 25.5 * Math.min(1, o + .2)]], rgba(ln, .55), 2.4);
  ctx.restore();
}
function mouth(ctx, c, x, y) {
  const m = { open: 0, smile: .7, o: 0, chew: 0, ...c.mouth }, boy = c.who === 'che', ln = '#8a3f38';
  ctx.save(); ctx.translate(x, y + m.chew * 2);
  if (m.o > .3) { shape(ctx, ell(0, 4, 7 + 2 * m.o, 8 + 4 * m.o), '#a5453f', { line: ln, lw: 3.2 }); ctx.fillStyle = '#f39a8c'; ctx.fill(ell(0, 9 + 2 * m.o, 5, 3.4)); ctx.restore(); return; }
  const w = 15 + 7 * m.smile - 3 * m.open;
  if (m.open < .08) {
    if (m.chew > .01) { curve(ctx, [[-w * .6, 1], [-w * .25, 5], [0, 2], [w * .25, 5], [w * .6, 1]], ln, 3.8); }
    else curve(ctx, [[-w, -1], [-w * .5, 5 * m.smile + 1], [0, 8 * m.smile], [w * .5, 5 * m.smile + 1], [w, -1]], ln, 4);
    if (boy && m.smile > .4) { ctx.fillStyle = '#fff'; ctx.strokeStyle = ln; ctx.lineWidth = 1.8; ctx.beginPath(); ctx.moveTo(w * .38, 6 * m.smile); ctx.lineTo(w * .56, 6 * m.smile + 8); ctx.lineTo(w * .78, 3 * m.smile + 1.5); ctx.closePath(); ctx.fill(); ctx.stroke(); }
  } else {
    const d = 6 + 21 * m.open, p = smooth([[-w, -2], [-w * .5, 1], [0, 2], [w * .5, 1], [w, -2], [w * .72, d * .62], [0, d], [-w * .72, d * .62]]);
    shape(ctx, p, '#a5403c', { line: ln, lw: 3.4, shade: q => { q.fillStyle = '#f59a8e'; q.fill(ell(0, d + 1, w * .62, d * .42)); q.fillStyle = '#fff'; if (boy) { for (const s of [-1, 1]) { q.beginPath(); q.moveTo(s * w * .42, 0); q.lineTo(s * w * .56, 8.5); q.lineTo(s * w * .76, -2); q.fill(); } } else q.fill(ell(0, 0, w * .5, 3.2)); } });
  }
  ctx.restore();
}
function curl(ctx, x, y, r, dir, c, lw = 2.6) { ctx.strokeStyle = c; ctx.lineWidth = lw; ctx.lineCap = 'round'; ctx.beginPath(); for (let i = 0; i <= 18; i++) { const a = i / 18 * 4.6 * dir - 1.2, R = r * (1 - i / 24); const X = x + Math.cos(a) * R, Y = y + Math.sin(a) * R; i ? ctx.lineTo(X, Y) : ctx.moveTo(X, Y); } ctx.stroke(); }

function headBack(ctx, c) {
  const P = C[c.who], w = .8 + 2.6 * (c.wind || 0), t = c.t;
  ctx.save(); ctx.translate(0, NECK); ctx.rotate(c.tilt || 0);
  if (c.who === 'man') {
    const cs = [], r = rng(5); for (let i = 0; i < 17; i++) { const a = lerp(-3.5, .36, i / 16), low = clamp(Math.sin(a) * .8 + .5), sw = w * low * wob(t, .33, i * .55) * 3; cs.push([Math.cos(a) * 112 - (c.turn || 0) * 9 + sw, -94 + Math.sin(a) * 108 + low * 14, 27 + r() * 7]); }
    for (let i = 0; i < 7; i++) { const u = i / 6 * 2 - 1; cs.push([u * 94 - (c.turn || 0) * 9 + w * 3.4 * wob(t, .33, i), -2 + 11 * (1 - u * u) + 2 * wob(t, .4, i), 27 + 4 * (i % 2)]); }
    cs.push([0, -90, 118]); puffs(ctx, cs, lin(ctx, 0, -210, 0, 50, [[0, P.hair], [.65, mixc(P.hair, P.hairLo, .45)], [1, P.hairLo]]), { line: P.hairLn, lw: 3.8 });
    for (const [i, [x, y, q]] of cs.slice(0, 24).entries()) if (i > 1 && i < 16 || i > 16) curl(ctx, x, y, q * .56, x < 0 ? 1 : -1, rgba(P.hairLn, .34));
  } else {
    const cs = []; for (let i = 0; i < 13; i++) { const a = lerp(-3.35, .2, i / 12), low = clamp(Math.sin(a) + .6); cs.push([Math.cos(a) * 100 - (c.turn || 0) * 8 + w * low * wob(t, .4, i) * 1.4, -106 + Math.sin(a) * 100, 24 + 5 * (i % 3)]); }
    cs.push([0, -106, 106], [-58, -30, 26], [58, -30, 26]); puffs(ctx, cs, lin(ctx, 0, -230, 0, 0, [[0, P.hair], [1, P.hairLo]]), { line: P.hairLn, lw: 3.8 });
  }
  ctx.restore();
}
export function head(ctx, c) {
  inTorso(ctx, c, () => {
    const P = C[c.who], girl = c.who === 'man', tr = clamp(c.turn || 0, -1, 1), nod = (c.nod || 0) * 12, w = .8 + 2.6 * (c.wind || 0), t = c.t, bl = c.blush ?? (girl ? .75 : .45);
    ctx.translate(0, NECK - breathe(c) * 1.4); ctx.rotate(c.tilt || 0);
    if (!girl) for (const s of [-1, 1]) { const ex = s * 107 - tr * 9; shape(ctx, ell(ex, -88, 16, 21, s * .15), SK.base, { line: SK.line, lw: 3.4 }); ctx.fillStyle = rgba(SK.lo, .8); ctx.fill(ell(ex - s * 1.5, -87, 8, 12, s * .15)); }
    const fp = facePath(tr);
    shape(ctx, fp, rad(ctx, tr * 20, -110, 150, [[0, '#fff0e2'], [.7, SK.base], [1, '#f9d0b8']]), { line: SK.line, lw: 3.8, shade: q => {
      q.fillStyle = 'rgba(226,140,110,.28)'; q.beginPath(); q.ellipse(0, -188, 116, 44, 0, 0, TAU); q.fill();  // 刘海投影
      const fx = tr * 33, by = -52 + nod;
      for (const s of [-1, 1]) { const x = fx + s * 71, near = 1 - .16 * s * tr; q.save(); q.translate(x, by); q.scale(near, .68); q.fillStyle = rad(q, 0, 0, 33, [[0, `rgba(255,128,118,${.62 * bl})`], [.55, `rgba(255,140,128,${.34 * bl})`], [1, 'rgba(255,150,140,0)']]); q.fillRect(-40, -40, 80, 80); q.restore(); if (bl > .5) { q.strokeStyle = `rgba(232,96,90,${.55 * (bl - .3)})`; q.lineWidth = 2.4; q.lineCap = 'round'; for (const d of [-8, 0, 8]) { q.beginPath(); q.moveTo(x + d + 3, by - 4); q.lineTo(x + d - 3, by + 5); q.stroke(); } } }
    } });
    const fx = tr * 33, ey = -88 + nod;
    for (const s of [-1, 1]) eye(ctx, c, fx + s * 47 - s * tr * s * 3, ey, 1 - .13 * Math.max(0, s * tr), s);
    // 眉
    const br = c.brow || 0; for (const s of [-1, 1]) { const x = fx + s * 47, y = ey - 41 - br * 8 - (c.eye?.wide || 0) * 2; curve(ctx, [[x - s * 13, y + 1 - br * 3], [x, y - 4], [x + s * 13, y + 1 + br * 2]], girl ? '#b98a5c' : '#6f3e28', girl ? 3.8 : 5); }
    // 鼻 + 面粉
    curve(ctx, [[fx * 1.28 - 3, -57 + nod], [fx * 1.28 + 1, -54 + nod], [fx * 1.28 + 4, -57 + nod]], '#d98a72', 3.2);
    mouth(ctx, c, fx * 1.16, -37 + nod);
    if (c.flour > .01) { ctx.save(); ctx.globalAlpha *= clamp(c.flour); const nx = fx * 1.28, ny = -60 + nod; for (const [dx, dy, r, a] of [[0, 0, 12, .95], [-8, 5, 7, .8], [9, 3, 8, .85], [3, -8, 7, .8], [17, 10, 3, .9], [-18, 1, 3, .9], [-13, -9, 2.4, .8], [22, -2, 2, .8]]) { ctx.fillStyle = `rgba(255,255,255,${a})`; ctx.fill(ell(nx + dx, ny + dy, r, r * .8)); } ctx.strokeStyle = 'rgba(214,190,180,.8)'; ctx.lineWidth = 1.6; ctx.stroke(ell(nx + .5, ny + .5, 14, 10.5)); ctx.restore(); }
    // ── 前发 ──
    if (girl) {
      const sway = i => w * wob(t, .36, i * .8) * 2.4, sd = [];
      for (const s of [-1, 1]) sd.push([s * 104 - tr * 9, -138, 27], [s * 112 - tr * 10 + sway(s) * .4, -98, 25], [s * 114 - tr * 10 + sway(s + 1) * .8, -58, 25], [s * 108 - tr * 9 + sway(s + 2) * 1.3, -20, 23]);
      puffs(ctx, sd, lin(ctx, 0, -160, 0, 10, [[0, P.hair], [1, mixc(P.hair, P.hairLo, .4)]]), { line: P.hairLn, lw: 3.6 });
      sd.forEach(([x, y, r]) => { curl(ctx, x, y, r * .6, x < 0 ? 1 : -1, rgba(P.hairLn, .55)); ctx.fillStyle = rgba(P.hairHi, .7); ctx.fill(ell(x - 6, y - r * .5, r * .32, r * .18, -.4)); });
      const fr = tr * 14, bangs = [[-92, -152, 25], [-66, -166, 28], [-34, -170, 27], [-4, -172, 26], [27, -171, 27], [59, -166, 28], [89, -152, 25]].map(([x, y, r], i) => [x + fr * (1 - Math.abs(x) / 130) + sway(i) * .35, y + Math.sin(i * 2.1) * 3, r]);
      const cap = []; for (let i = 0; i < 9; i++) { const a = lerp(-2.95, -.19, i / 8); cap.push([Math.cos(a) * 92, -138 + Math.sin(a) * 76, 33]); }
      puffs(ctx, [...bangs, ...cap, [-45, -190, 44], [45, -190, 44], [0, -196, 46]], lin(ctx, 0, -245, 0, -140, [[0, P.hairHi], [.5, P.hair], [1, mixc(P.hair, P.hairLo, .25)]]), { line: P.hairLn, lw: 3.8 });
      bangs.forEach(([x, y, r], i) => curl(ctx, x, y + 1, r * .58, i < 4 ? 1 : -1, rgba(P.hairLn, .38)));
      cap.forEach(([x, y, r], i) => { if (i > 0 && i < 8) curl(ctx, x * .86, y + 12, r * .5, i < 4 ? 1 : -1, rgba(P.hairLn, .3), 2.2); });
      ctx.strokeStyle = 'rgba(255,255,255,.75)'; ctx.lineWidth = 7; ctx.lineCap = 'round'; for (const [a, b] of [[-2.5, -2.25], [-2.12, -1.72], [-1.6, -1.5]]) { ctx.beginPath(); ctx.ellipse(fr * .5, -140, 84, 70, 0, a, b); ctx.stroke(); }
      // 星星发夹
      ctx.save(); ctx.translate(-66 + fr * .7, -152); ctx.rotate(-.25); shape(ctx, star(0, 0, 17, 0, .55), '#ffd454', { line: '#b3792a', lw: 3.2 }); ctx.fillStyle = '#fff6cf'; ctx.fill(ell(-4, -5, 3.4, 2.4, -.5)); shape(ctx, star(22, 9, 9, .4, .55), '#ffe48c', { line: '#b3792a', lw: 2.6 }); ctx.restore();
      // 薄荷蝴蝶结（带飘带物理感）
      ctx.save(); ctx.translate(66 + fr * .4, -212); ctx.rotate(.3 + .03 * w * wob(t, .5));
      const f = w * wob(t, .55, 1) * 4; for (const s of [-1, 1]) shape(ctx, smooth([[0, 0], [s * 12 + f * .3, 14], [s * 22 + f, 38], [s * 34 + f * 1.4, 34], [s * 22 + f * .5, 10]]), '#86d6b8', { line: '#3f8a72', lw: 3.2 });
      for (const s of [-1, 1]) { const q = 1 + .05 * wob(t, .5, s) * w; shape(ctx, smooth([[0, 0], [s * 20 * q, -23], [s * 45 * q, -24], [s * 51 * q, 0], [s * 43 * q, 21], [s * 19 * q, 15]]), lin(ctx, 0, -24, 0, 22, [[0, '#c4f2dd'], [1, '#8bdabd']]), { line: '#3f8a72', lw: 3.6, shade: z => { z.strokeStyle = 'rgba(63,138,114,.55)'; z.lineWidth = 2.4; for (const d of [-5, 5]) { z.beginPath(); z.moveTo(s * 9, d * .4); z.quadraticCurveTo(s * 20, d, s * 29, d * 1.7); z.stroke(); } z.fillStyle = 'rgba(255,255,255,.55)'; z.fill(ell(s * 32, -14, 9, 4, s * .2)); } }); }
      shape(ctx, rrect(-10, -11, 20, 22, 8), '#a6e8cd', { line: '#3f8a72', lw: 3.4 }); ctx.restore();
    } else {
      const sw = i => w * wob(t, .45, i * .9) * 2, fr = tr * 13;
      const top = smooth([[-111, -92], [-116, -140], [-98, -186], [-58, -218], [-10, -230], [44, -222], [90, -194], [113, -146], [111, -92], [101 + sw(1), -84], [94, -118], [84 + fr * .4, -139], [70 + fr + sw(2), -113], [50 + fr, -143], [30 + fr + sw(3), -118], [10 + fr, -148], [-14 + fr + sw(4), -115], [-34 + fr, -146], [-56 + fr + sw(5), -113], [-78 + fr * .5, -138], [-93, -116], [-101 + sw(6), -84]], true, .15);
      const tufts = [[[-30, -212], [-34 + sw(1), -240], [-14 + sw(1), -252], [2 + sw(1), -246], [14, -236], [10, -210]], [[4, -212], [12 + sw(2), -240], [34 + sw(2), -250], [48 + sw(2), -238], [44, -210]], [[-78, -190], [-86 + sw(3), -214], [-72 + sw(3), -230], [-50, -226], [-40, -200]], [[52, -200], [72 + sw(4), -224], [92 + sw(4), -218], [94, -200], [86, -180]]];
      for (const q of tufts) shape(ctx, smooth(q, true, .17), lin(ctx, 0, -250, 0, -190, [[0, '#b27249'], [1, '#a1623e']]), { line: P.hairLn, lw: 3.8 });
      shape(ctx, top, lin(ctx, 0, -232, 0, -90, [[0, '#a96a45'], [.55, P.hair], [1, P.hairLo]]), { line: P.hairLn, lw: 4, light: q => { q.strokeStyle = rgba(P.hairHi, .8); q.lineCap = 'round'; q.lineWidth = 8; for (const [a, b] of [[-2.6, -2.3], [-2.15, -1.6], [-1.45, -1.3]]) { q.beginPath(); q.ellipse(fr * .5, -120, 84, 74, 0, a, b); q.stroke(); } q.strokeStyle = rgba(P.hairLn, .55); q.lineWidth = 2.8; for (const [x0, x1] of [[-62, -72], [-28, -30], [14, 18], [48, 60], [80, 92]]) { q.beginPath(); q.moveTo(x0 * .8 + fr * .5, -200); q.quadraticCurveTo(x0 + fr * .8, -170, x1 + fr, -140); q.stroke(); } } });
      curl(ctx, 76 + fr * .5, -168, 13, -1, rgba(P.hairLn, .6)); curl(ctx, -84, -160, 11, 1, rgba(P.hairLn, .6)); curl(ctx, 30 + sw(2), -238, 6, -1, rgba(P.hairLn, .6));
    }
    if (c.muffs) { // 雪地耳罩
      const col = girl ? '#ffb7a1' : '#7fb79a', cl = girl ? '#c06a54' : '#3f7058'; ctx.strokeStyle = cl; ctx.lineWidth = 15; ctx.lineCap = 'round'; ctx.beginPath(); ctx.ellipse(0, -110, 122, 128, 0, -2.95, -.19); ctx.stroke(); ctx.strokeStyle = col; ctx.lineWidth = 8.5; ctx.stroke();
      for (const s of [-1, 1]) { const x = s * 118 - tr * 8, cs = []; for (let i = 0; i < 9; i++) { const a = i / 9 * TAU; cs.push([x + Math.cos(a) * 15, -88 + Math.sin(a) * 19, 13]); } cs.push([x, -88, 20]); puffs(ctx, cs, rad(ctx, x - 6, -98, 40, [[0, mixc(col, '#ffffff', .55)], [1, col]]), { line: cl, lw: 3.4 }); }
    }
    if (c.snow > .02) { const r = rng(girl ? 3 : 8); ctx.fillStyle = 'rgba(255,255,255,.96)'; for (let i = 0; i < 26; i++) { const a = lerp(-2.75, -.4, r()), R = .72 + .3 * r(), q = clamp(c.snow * 26 - i, 0, 1); if (q) ctx.fill(ell(Math.cos(a) * 118 * R, -110 + Math.sin(a) * 120 * R, (3 + 5 * r()) * q)); } }
  });
}
export function body(ctx, c) { inTorso(ctx, c, () => { headBack(ctx, c); legs(ctx, c); torso(ctx, c); }); }
// 完整人物；over 指定需要之后单独画（盖在头/对方之前）的手臂
export function person(ctx, c, over = []) { if (c.backArm) c.backArm.forEach(s => arm(ctx, c, s)); body(ctx, c); for (const s of ['L', 'R']) if (!over.includes(s) && !c.backArm?.includes(s)) arm(ctx, c, s); head(ctx, c); }
export function shadow(ctx, x, y, rx, a = .22, col = '#5a3a40') { ctx.save(); ctx.translate(x, y); ctx.scale(1, .2); ctx.fillStyle = rad(ctx, 0, 0, rx, [[0, rgba(col, a)], [.6, rgba(col, a * .7)], [1, rgba(col, 0)]]); ctx.fillRect(-rx, -rx, rx * 2, rx * 2); ctx.restore(); }

// ───────── 团团 ─────────
export function cat(ctx, c) { // {x,y,s,dir,pose:'sit'|'run',ph,t,look,open,crouch,snow}
  const F = '#fff1d6', LO = '#ecd0a2', LN = '#8a5f42', t = c.t; ctx.save(); ctx.translate(c.x, c.y); ctx.scale(c.s * (c.dir || 1), c.s); ctx.rotate(c.rot || 0);
  const tail = (x, y, a, len) => { const w1 = wob(t, .7, 0) * 16, w2 = wob(t, .7, -1) * 26; const p = smooth([[x, y], [x - len * .45, y - 8 + w1 * .3], [x - len * .8, y - len * a * .55 + w1 * .6], [x - len * .72 + w2 * .5, y - len * a + 0]], false); ctx.lineCap = 'round'; ctx.strokeStyle = LN; ctx.lineWidth = 24; ctx.stroke(p); ctx.strokeStyle = F; ctx.lineWidth = 17; ctx.stroke(p); ctx.save(); ctx.setLineDash([12, 400]); ctx.lineDashOffset = 0; ctx.restore(); ctx.fillStyle = LO; ctx.fill(ell(x - len * .72 + w2 * .5, y - len * a, 8.4)); };
  const leg = (x, y, fx, fy) => { ctx.lineCap = 'round'; const p = smooth([[x, y], [(x + fx) / 2 + 2, (y + fy) / 2], [fx, fy]], false); ctx.strokeStyle = LN; ctx.lineWidth = 25; ctx.stroke(p); ctx.strokeStyle = F; ctx.lineWidth = 18; ctx.stroke(p); curve(ctx, [[fx + 1, fy + 3], [fx + 2, fy + 8]], rgba(LN, .7), 2); curve(ctx, [[fx + 6, fy + 2], [fx + 7, fy + 7]], rgba(LN, .7), 2); };
  const headAt = (x, y, tilt) => {
    ctx.save(); ctx.translate(x, y); ctx.rotate(tilt); const lk = (c.look || 0) * 7, ea = .06 * wob(t, .9, 2);
    for (const s of [-1, 1]) { ctx.save(); ctx.translate(s * 30, -27); ctx.rotate(s * (.42 + ea * s)); shape(ctx, smooth([[-17, 8], [-10, -20], [0, -33], [10, -20], [17, 8]], true, .13), F, { line: LN, lw: 3.4 }); ctx.fillStyle = '#ffb3ad'; ctx.fill(smooth([[-9, 4], [-5, -14], [0, -22], [5, -14], [9, 4]], true, .13)); ctx.restore(); }
    shape(ctx, smooth([[-48, -4], [-40, -32], [0, -42], [40, -32], [48, -4], [38, 24], [0, 35], [-38, 24]]), rad(ctx, -8, -16, 62, [[0, '#fffaf0'], [.7, F], [1, '#f3dcb2']]), { line: LN, lw: 3.6, shade: q => { q.fillStyle = rgba('#e8b878', .55); for (const d of [-12, 0, 12]) { q.beginPath(); q.ellipse(d + lk * .4, -40, 3.4, 13, 0, 0, TAU); q.fill(); } q.fillStyle = 'rgba(255,140,130,.42)'; for (const s of [-1, 1]) q.fill(ell(s * 30 + lk, 11, 9, 6)); } });
    const o = c.open ?? 1, hp = c.happy || 0;
    for (const s of [-1, 1]) { const x2 = s * 19 + lk; if (o < .15 || hp > .5) curve(ctx, [[x2 - 7, -1], [x2, hp > .5 ? -7 : 4], [x2 + 7, -1]], '#4a2f28', 3.6); else { ctx.fillStyle = '#4a2f28'; ctx.fill(ell(x2, -2, 7.4, 9.4 * o)); ctx.fillStyle = '#c9873f'; ctx.fill(ell(x2, 2.5, 5, 4 * o)); ctx.fillStyle = '#fff'; ctx.fill(ell(x2 - 2.4, -5.4 * o, 2.9)); ctx.fill(ell(x2 + 2.6, 2, 1.4)); } }
    ctx.fillStyle = '#f08d86'; ctx.fill(ell(lk * 1.2, 7.5, 4.2, 3)); curve(ctx, [[lk * 1.2 - 9, 12], [lk * 1.2 - 4.5, 15.5], [lk * 1.2, 11.5], [lk * 1.2 + 4.5, 15.5], [lk * 1.2 + 9, 12]], '#8a4f42', 2.6);
    if (c.meow > .1) { ctx.fillStyle = '#a5403c'; ctx.fill(ell(lk * 1.2, 18, 5, 5 * c.meow)); }
    ctx.strokeStyle = rgba(LN, .55); ctx.lineWidth = 1.8; for (const s of [-1, 1]) for (const d of [-1, 0, 1]) { ctx.beginPath(); ctx.moveTo(s * 33 + lk, 9 + d * 4); ctx.lineTo(s * 58 + lk * .6, 6 + d * 8); ctx.stroke(); }
    if (c.snow > 0) { ctx.fillStyle = '#fff'; ctx.fill(smooth([[-22, -37], [-12, -50], [2, -53], [16, -48], [23, -36], [0, -33]])); }
    ctx.restore();
  };
  const bell = (x, y) => { const g = .3 * wob(t, 1.6); curve(ctx, [[x - 25, y - 8], [x, y + 1], [x + 25, y - 8]], '#6fc6a8', 7.5); ctx.save(); ctx.translate(x, y + 1); ctx.rotate(g); shape(ctx, ell(0, 9, 9), '#ffd058', { line: '#a8721f', lw: 2.8 }); curve(ctx, [[-6, 10], [6, 10]], '#a8721f', 2.2); ctx.fillStyle = '#a8721f'; ctx.fill(ell(0, 14, 2)); ctx.fillStyle = '#fff5cf'; ctx.fill(ell(-3, 5, 2.4)); ctx.restore(); };
  if (c.pose === 'run') {
    const p = c.ph || 0, b = Math.sin(p * 2) * 4; tail(-52, -52 + b, .95, 62);
    const L = (o, x) => { const a = p + o; leg(x, -34 + b, x + Math.cos(a) * 20, -9 - Math.max(0, Math.sin(a)) * 16); }; L(Math.PI, -34); L(0, 34);
    shape(ctx, smooth([[-60, -52 + b], [-40, -76 + b], [0, -80 + b], [44, -76 + b], [58, -50 + b], [36, -26 + b], [-38, -24 + b]]), lin(ctx, 0, -80, 0, -22, [[0, '#fff8e8'], [1, '#f0d6aa']]), { line: LN, lw: 3.6, shade: q => { q.fillStyle = rgba('#e8b878', .5); for (const x of [-34, -18, -2]) { q.beginPath(); q.ellipse(x, -78 + b, 4, 13, .15, 0, TAU); q.fill(); } } }); L(Math.PI * .8, -24); L(Math.PI * 1.8, 40);
    bell(50, -62 + b); headAt(56, -98 + b * 1.4, .04 * wob(t, .8));
  } else {
    const b = Math.sin(t * TAU / 2.6); tail(-30, -14, .85 + .1 * wob(t, .5), 66);
    shape(ctx, smooth([[-38, -10], [-42, -40], [-28, -78], [0, -90 - b], [28, -78], [42, -40], [38, -10], [0, 0]]), lin(ctx, 0, -90, 0, 0, [[0, '#fff8e8'], [1, '#f0d6aa']]), { line: LN, lw: 3.6, shade: q => { q.fillStyle = 'rgba(255,255,255,.75)'; q.fill(ell(4, -46, 19, 30)); } });
    const pw = c.paw || 0; leg(-13, -26, -15, -8); leg(15, -28, 17 + pw * 22, -8 - pw * 46); bell(3, -76); headAt(4, -114 - b * 1.6, (c.htilt || 0) + .05 * wob(t, .45));
  }
  ctx.restore();
}
