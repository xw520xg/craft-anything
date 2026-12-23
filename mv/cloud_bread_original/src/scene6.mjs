// 第 6 幕 春日樱花野餐 → 片名 —— 镜头：大幅拉远
import { W, H, TAU, clamp, lerp, io, seg, hold, back, mix2, rng, wob, LINE, lin, rad, glow, smooth, ell, shape, curve, puffs, star, heart, cloud, wash, layer, cached, cam, lit } from './engine.mjs';
import { body, head, arm, cat, shadow, headPt } from './characters.mjs';
import { talk, blink, act, nodT, TL } from './common.mjs';
import * as P from './props.mjs';

const flower = (g, x, y, s, c) => { g.fillStyle = c; for (let k = 0; k < 5; k++) g.fill(ell(x + Math.cos(k * 1.256) * s, y + Math.sin(k * 1.256) * s, s * .74)); };
function far(g) {
  const hill = (a, c1, c2) => shape(g, smooth([[-50, 640], ...a, [W + 450, 640]], true, .16), lin(g, 0, 60, 0, 600, [[0, c1], [1, c2]]), { lw: 0 });
  hill([[-50, 210], [350, 100], [820, 220], [1300, 90], [1800, 200], [2370, 110]], '#b9dcc9', '#dcefcf'); hill([[-50, 300], [600, 220], [1200, 310], [1750, 230], [2370, 300]], '#a9d59c', '#d6eab2');
  const r = rng(5); for (let i = 0; i < 46; i++) { const x = r() * 2300, y = 270 + r() * 90, s = .5 + .5 * r(); g.fillStyle = '#9a7468'; g.fillRect(x - 4 * s, y, 8 * s, 44 * s); puffs(g, [[x - 26 * s, y - 12 * s, 28 * s], [x + 24 * s, y - 14 * s, 27 * s], [x, y - 42 * s, 34 * s]], ['#ffd0dc', '#ffc0d0', '#ffe2e8'][i % 3], { line: '#eaa3b6', lw: 2 }); }
  g.fillStyle = lin(g, 0, 380, 0, 470, [[0, '#c9ecf2'], [1, '#93d0e4']]); g.fill(smooth([[-60, 404], [600, 384], [1300, 384], [1800, 410], [2370, 396], [2370, 480], [1700, 470], [1200, 450], [500, 466], [-60, 470]]));
}
function trunk(g) {
  shape(g, smooth([[330, 960], [420, 900], [440, 700], [400, 520], [290, 400], [330, 380], [450, 470], [500, 330], [545, 330], [540, 500], [660, 400], [690, 425], [580, 570], [560, 720], [590, 890], [690, 960]], true, .15), lin(g, 380, 0, 640, 0, [[0, '#a8786a'], [1, '#7a5048']]), { line: '#5e3b38', lw: 6, shade: z => { for (let i = 0; i < 12; i++) curve(z, [[430 + i * 13, 960], [450 + i * 9, 760], [430 + i * 11, 560]], 'rgba(80,45,40,.22)', 5); } });
}
const blossom = (R, gi) => g => {
  const cs = [], k = rng(gi + 3); for (let i = 0; i < 15; i++) { const a = i / 15 * TAU, d = R * .68; cs.push([R * 1.5 + Math.cos(a) * d, R * 1.5 + Math.sin(a) * d * .74, R * (.3 + .1 * k())]); } cs.push([R * 1.5, R * 1.5, R * .86, .82]);
  puffs(g, cs, lin(g, 0, R * .5, 0, R * 2.4, [[0, '#fff0f4'], [.5, '#ffd0de'], [1, '#f5a9c0']]), { line: '#dd8aa6', lw: 4.5 });
  for (let i = 0; i < 46; i++) { const a = k() * TAU, d = Math.sqrt(k()) * R * .86, x = R * 1.5 + Math.cos(a) * d, y = R * 1.5 + Math.sin(a) * d * .76, s = 6 + 6 * k(); flower(g, x, y, s, ['#fff7fa', '#ffc2d4', '#ffb0c6'][i % 3]); g.fillStyle = '#ee7f9f'; g.fill(ell(x, y, s * .34)); }
};
function tree(q, t) {
  q.drawImage(cached('s6trunk', () => layer(1100, 1100, trunk)), 0, 0, 1100, 1100, 1010, -40, 1100, 924);
  const gr = rng(12); for (let i = 0; i < 60; i++) { const x = 1390 + gr() * 370, h = 16 + gr() * 26, b = (gr() - .5) * 16; curve(q, [[x, 790], [x + b, 782 - h]], ['#8fc878', '#a7d983', '#7dbb70'][i % 3], 6); }
  [[1240, 260, 190], [1420, 130, 220], [1640, 170, 230], [1790, 320, 180], [1560, 330, 200], [1090, 360, 130], [1330, 380, 130]].forEach(([x, y, R], i) => q.drawImage(cached('s6bl' + i, () => layer(R * 3, R * 3, blossom(R, i))), x - R * 1.5 + 5 * wob(t, .25, i), y - R * 1.5 + 3 * wob(t, .3, i * 2)));
}
function meadow(g) {
  shape(g, smooth([[-50, 460], [-50, 60], [700, 30], [1360, 20], [2000, 36], [2770, 60], [2770, 460]], true, .16), lin(g, 0, 20, 0, 420, [[0, '#a8d97f'], [1, '#7dbb70']]), { lw: 0 }); wash(g, 8, 90, 0, 170, 2700, 250, ['#d3efa0', '#8fcb7c', '#eef6b4'], 40, 120, .12);
  const r = rng(6); for (let i = 0; i < 380; i++) { const x = r() * 2700, y = 80 + r() * 330, b = (r() - .5) * 14; curve(g, [[x, y], [x + b, y - 14 - r() * 14]], ['#6fae62', '#93cc74', '#c5e48c'][i % 3], 3.4); if (i % 9 === 0) flower(g, x, y - 18, 5, i % 2 ? '#fff' : '#ffe59a'); else if (i % 5 === 0) { g.fillStyle = '#ffc3d3'; g.fill(ell(x, y, 6, 3.4, r() * 3)); } }
}
function branch(g) { g.filter = 'blur(5px)'; curve(g, [[-40, 60], [240, 110], [470, 60]], '#7a5048', 16); const r = rng(2); for (let i = 0; i < 26; i++) flower(g, r() * 520 - 40, 40 + r() * 110, 15, ['#ffd4e0', '#ffbccd', '#fff0f4'][i % 3]); }
function basket(q, x, y) {
  for (const [c, w] of [[LINE, 15], ['#d6a06a', 8]]) { q.strokeStyle = c; q.lineWidth = w; q.beginPath(); q.ellipse(x, y - 60, 62, 62, 0, Math.PI, 0); q.stroke(); }
  P.dough(q, x - 26, y - 56, .28, 1); P.dough(q, x + 28, y - 58, .3, 1);
  shape(q, smooth([[x - 78, y - 62], [x + 78, y - 62], [x + 62, y], [x - 62, y]], true, .06), '#dba56d', { lw: 4.5, shade: g => { g.strokeStyle = 'rgba(130,80,45,.5)'; g.lineWidth = 3; for (let i = 0; i < 7; i++) for (let j = 0; j < 3; j++) g.strokeRect(x - 80 + i * 24 + (j % 2) * 12, y - 60 + j * 20, 24, 20); } });
}

export function s6(ctx, t, T) {
  const e = io((t - 1.2) / 8.4), c = { z: lerp(1.62, 1, e), x: 0, y: lerp(118, 0, e) };
  cam(ctx, c, .12, q => { q.fillStyle = lin(q, 0, 0, 0, 760, [[0, '#9fd4ea'], [.5, '#d9eff0'], [.85, '#fff0da'], [1, '#ffe3d6']]); q.fillRect(-80, -80, W + 160, H + 160); glow(q, 1500, 240, 520, '#fff6cf', .95); for (const [x, y, s, v, sd] of [[260, 210, 1.3, 7, 2], [860, 120, 1.1, 5, 4], [1620, 260, 1.5, 6, 7], [1180, 330, .8, 8, 9]]) cloud(q, x + v * t, y, s, { seed: sd, bot: '#f6dbe2' }); });
  cam(ctx, c, .35, q => { q.drawImage(cached('s6far', () => layer(W + 400, 620, far)), -180, 330); for (let i = 0; i < 24; i++) { q.fillStyle = `rgba(255,255,255,${Math.max(0, .3 + .4 * Math.sin(t * 2 + i * 1.6))})`; q.fill(ell(40 + i * 82, 754 + 12 * Math.sin(i * 2), 24, 2.6)); } });
  cam(ctx, c, .7, q => { q.fillStyle = lin(q, 0, 740, 0, 1100, [[0, '#b9dd8f'], [1, '#8cc47c']]); q.fill(smooth([[-400, 1300], [-400, 800], [300, 770], [1000, 790], [1700, 765], [2350, 800], [2350, 1300]])); tree(q, t); });
  const feedA = hold(t, .9, 3.7, .7, .6), chewC = hold(t, 2.5, 4.4, .2, .3), feedB = hold(t, 5.0, 8.2, .7, .6), chewM = hold(t, 7.0, 9.0, .2, .3), snug = seg(t, 8.3, 9.3);
  cam(ctx, c, 1, q => {
    q.drawImage(cached('s6grass', () => layer(W + 800, 420, meadow)), -400, 760);
    shape(q, smooth([[470, 892], [560, 842], [940, 832], [1320, 842], [1420, 892], [1330, 960], [945, 974], [550, 958]], true, .13), '#fff6e4', { lw: 5, shade: g => { g.fillStyle = 'rgba(134,205,180,.55)'; for (let i = 0; i < 12; i++) { g.beginPath(); g.moveTo(620 + i * 64, 820); g.lineTo(652 + i * 64, 820); g.lineTo(500 + i * 84, 990); g.lineTo(458 + i * 84, 990); g.fill(); } g.fillStyle = 'rgba(255,190,150,.42)'; for (const y of [852, 890, 930]) g.fillRect(400, y, 1100, 15); } });
    basket(q, 1330, 884);
    const che = { who: 'che', x: lerp(1090, 1062, snug), y: 910, s: 1.08, pose: 'sit', t: T, wind: .35, turn: lerp(-.62, -.45, snug), tilt: lerp(-.04, -.14, snug) - .04 * feedA + .01 * wob(t, .5), lean: -.05 * feedA - .06 * feedB - .03 * snug, nod: .1 * feedA + nodT('che', T),
      eye: { open: blink('che', T), gx: -.6, gy: .1, happy: Math.max(chewC, hold(t, 8.6, 12, .2, .2)) > .6 && talk('che', T) < .02 ? 1 : 0 }, blush: .55 + .3 * chewC + .2 * snug, mouth: act('che', T, { smile: .95, open: .75 * hold(t, 1.5, 2.6, .3, .15), chew: t > 2.65 ? chewC * Math.abs(Math.sin(t * 9)) : 0 }) };
    const man = { who: 'man', x: lerp(800, 836, snug), y: 912, s: 1.08, pose: 'sit', t: T, wind: .4, turn: lerp(.6, .42, snug), tilt: lerp(.04, .2, snug) + .04 * feedB + .01 * wob(t, .5, 1), lean: .07 * feedA + .04 * feedB + .05 * snug, nod: .1 * feedB + nodT('man', T),
      eye: { open: blink('man', T), gx: .6, gy: -.1, happy: Math.max(chewM, hold(t, 8.6, 12, .2, .2), hold(t, 3.0, 4.2, .2, .2)) > .6 ? 1 : 0 }, blush: .8 + .3 * feedB + .1 * snug, mouth: act('man', T, { smile: 1, open: .75 * hold(t, 6.0, 7.1, .3, .15), chew: t > 7.15 ? chewM * Math.abs(Math.sin(t * 9)) : 0 }) };
    const mC = headPt(che, [che.turn * 38, -36]), mM = headPt(man, [man.turn * 38, -36]), A = mix2([866, 850], [mC[0] - 44, mC[1] + 14], feedA), B = mix2([1024, 850], [mM[0] + 46, mM[1] + 14], feedB);
    man.hands = { R: mix2(A, [935, 868], snug), L: [man.x - 66, 878] }; man.bend = { R: 1, L: 1 }; man.reach = { R: 1 + .3 * feedA, L: 1 }; che.hands = { L: mix2(B, [951, 868], snug), R: [che.x + 70, 878] }; che.bend = { L: 1, R: 1 }; che.reach = { L: 1 + .3 * feedB, R: 1 };
    shadow(q, man.x, 926, 150, .25); shadow(q, che.x, 926, 150, .25);
    lit(q, g => { body(g, che); arm(g, che, 'R'); head(g, che); body(g, man); arm(g, man, 'L'); head(g, man); }, [[.05, '#ffc2cf'], [.35, z => lin(z, 0, 0, 0, H, [[0, 'rgba(255,226,235,.6)'], [.6, 'rgba(255,245,215,0)'], [1, 'rgba(180,220,140,.25)']])]]);
    shape(q, ell(945, 944, 86, 15), '#fffdf6', { lw: 4 }); P.dough(q, 945, 942, .4, 1);
    if (t < 4) P.bite(q, A[0] + 26, A[1] - 12, 1.05 * (1 - .6 * seg(t, 2.55, 2.75)) * (1 - seg(t, 3.2, 3.6)), .1); arm(q, man, 'R');
    if (t > 4.4 && t < 8.6) P.bite(q, B[0] - 26, B[1] - 12, 1.05 * seg(t, 4.4, 4.9) * (1 - .6 * seg(t, 7.05, 7.25)) * (1 - seg(t, 7.8, 8.3)), -.1); arm(q, che, 'L');
    for (const [t0, x, y] of [[2.7, mC[0], mC[1]], [7.2, mM[0], mM[1]]]) { const u = (t - t0) / 1.9; if (u > 0 && u < 1) for (let i = 0; i < 5; i++) { const s = i % 2, X = x + (i - 2) * 46; q.save(); q.globalAlpha = Math.sin(Math.PI * u); shape(q, s ? star(X, y - 200 - 80 * u - 14 * (i % 3), 10, u * 3) : heart(X, y - 200 - 80 * u, 10), s ? '#ffe28a' : '#ff9fae', { line: s ? '#dba23c' : '#d8677c', lw: 2.4 }); q.restore(); } }
    shadow(q, 600, 936, 80, .22); cat(q, { x: 598, y: 938, s: .92, dir: 1, pose: 'sit', t: T, look: .8, open: blink('man', T + 5), happy: hold(t, 3, 5) + hold(t, 8.5, 12), paw: hold(t, 5, 8) * (.5 + .5 * Math.sin(t * 5)) });
  });
  P.petals(ctx, t, { n: 36, seed: 3, s: .75, vx: -46, vy: 52, a: .85 }); P.petals(ctx, t, { n: 34, seed: 7, s: 1.25, vx: -70, vy: 86, ln: '#eb9db3' }); P.petals(ctx, t, { n: 9, seed: 11, s: 3, vx: -130, vy: 150, a: .5 });
  cam(ctx, c, 1.5, q => q.drawImage(cached('s6fg', () => layer(W + 200, 420, branch)), -150, -70));
  const f = seg(t, 9.1, 10.2); if (f > 0) title(ctx, t, f);
}
function title(ctx, t, f) {
  ctx.save(); ctx.globalAlpha = f; ctx.fillStyle = lin(ctx, 0, 0, 0, H, [[0, '#cfe9f1'], [.5, '#fff3df'], [1, '#ffdfe0']]); ctx.fillRect(0, 0, W, H); glow(ctx, 960, 430, 760, '#fffbe8', .9);
  for (const [x, y, s, v, sd] of [[170, 900, 2.3, 9, 2], [700, 1010, 2.6, 6, 4], [1290, 1000, 2.5, 7, 7], [1790, 880, 2.3, 8, 9], [250, 210, 1.1, 10, 11], [1640, 180, 1.2, 8, 13]]) cloud(ctx, x + v * (t - 9), y + 8 * wob(t, .2, sd), s, { seed: sd, bot: '#ffd9d6', a: .95 });
  const g = seg(t, 9.4, 10.7); glow(ctx, 960, 300, 330, '#ffdf94', .6 * g); P.dough(ctx, 960, 372 - 8 * wob(t, .35), .98 * back(clamp((t - 9.4) / .9)), g, .06 * wob(t, .8), t); P.steamStar(ctx, 960, 250, t, { n: 9, h: 230, w: 150, seed: 5 });
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.font = '142px KuaiLe'; ctx.lineJoin = 'round';
  [...TL.title].forEach((ch, i) => { const s = t - 9.6 - i * .09, u = back(clamp(s / .6)); if (s <= 0) return; ctx.save(); ctx.globalAlpha = f * clamp(s / .3); ctx.translate(960 + (i - 3) * 156, 530 + 6 * wob(t, .4, i) + 40 * (1 - u)); ctx.rotate(.03 * Math.sin(i * 2.3)); for (const [c, w] of [['#fffdf6', 26], ['#8f5a3c', 11]]) { ctx.strokeStyle = c; ctx.lineWidth = w; ctx.strokeText(ch, 0, 0); } ctx.fillStyle = lin(ctx, 0, -70, 0, 70, [[0, '#fff2c4'], [.55, '#ffc873'], [1, '#f09a4e']]); ctx.fillText(ch, 0, 0); ctx.restore(); });
  const c0 = TL.closing.at - 61, u = hold(t, c0, 14.2, .7, .3), cy = 700 + 14 * (1 - seg(t, c0, c0 + .8)); ctx.globalAlpha = f * u; ctx.font = '54px WenKai'; ctx.strokeStyle = 'rgba(255,253,246,.9)'; ctx.lineWidth = 12; ctx.strokeText(TL.closing.text, 960, cy); ctx.fillStyle = '#8a5340'; ctx.fillText(TL.closing.text, 960, cy); ctx.fillStyle = '#ff9aa6'; for (const s of [-1, 1]) ctx.fill(heart(960 + s * 500, cy, 13));
  ctx.restore(); P.petals(ctx, t, { n: 26, seed: 21, s: 1.2, vx: -50, vy: 66, a: f, ln: '#eb9db3' });
}
