// 第 2 幕 雨后彩虹桥 —— 镜头：向右横移跟拍
import { W, H, TAU, clamp, lerp, seg, hold, mix2, rng, wob, lin, glow, smooth, ell, shape, curve, puffs, heart, cloud, wash, layer, cached, cam, lit, Path2D } from './engine.mjs';
import { body, head, arm, cat, shadow } from './characters.mjs';
import { blink, act, nodT } from './common.mjs';
import * as P from './props.mjs';

const RB = ['#ff9f98', '#ffc48a', '#ffe795', '#b2e3a0', '#9fd6ee', '#c4b8f0'];
const deckY = x => 838 - 74 * Math.cos((x - 1250) / 1500 * Math.PI * .8);

function hills(g) {
  const hill = (y, h, c1, c2, sd) => { const r = rng(sd), a = [[-50, 700]]; for (let x = -50; x <= 2750; x += 280) a.push([x, y - h * r()]); a.push([2750, 700]); shape(g, smooth(a, true, .16), lin(g, 0, y - h, 0, 700, [[0, c1], [1, c2]]), { lw: 0 }); };
  hill(230, 170, '#a9d3c4', '#c9e6cf', 3); hill(330, 130, '#93c9a3', '#bfe2b0', 5);
  wash(g, 4, 120, 0, 340, 2700, 320, ['#d8f0b8', '#8cc59a', '#f4f6c4'], 40, 130, .1);
  const r = rng(8); for (let i = 0; i < 34; i++) { const x = r() * 2700, y = 330 + r() * 90, s = .5 + r() * .5; g.fillStyle = '#8a7058'; g.fillRect(x - 4 * s, y, 8 * s, 46 * s); puffs(g, [[x - 24 * s, y - 14 * s, 26 * s], [x + 22 * s, y - 12 * s, 25 * s], [x, y - 40 * s, 32 * s]], ['#6fb487', '#86c48c', '#a3d48e'][i % 3], { line: '#5c9a78', lw: 2 }); }
}
function bank(g) {
  g.filter = 'blur(4px)'; const r = rng(3);
  for (let i = 0; i < 80; i++) {
    const x = r() * 3800, h = 120 + r() * 200, b = (r() - .5) * 90; if ((x % 1500) > 560) continue;
    curve(g, [[x, 430], [x + b * .4, 430 - h * .6], [x + b, 430 - h]], ['#5f9f66', '#79b56a', '#4f8d63'][i % 3], 13);
    if (i % 5 === 0) { g.fillStyle = '#ffe9a8'; for (let k = 0; k < 5; k++) g.fill(ell(x + b + Math.cos(k * 1.256) * 15, 430 - h + Math.sin(k * 1.256) * 15, 12)); g.fillStyle = '#f5a95e'; g.fill(ell(x + b, 430 - h, 9)); }
  }
}

export function s2(ctx, t, T) {
  const wx = 560 + 105 * t, c = { z: 1, x: 105 * t - 60, y: 0 };
  cam(ctx, c, .1, q => { // 远景：天空 + 彩虹
    q.fillStyle = lin(q, 0, 0, 0, 860, [[0, '#8dbfe0'], [.5, '#c3e2ec'], [.85, '#fdeed6'], [1, '#ffe6c8']]); q.fillRect(-60, 0, W + 500, H);
    glow(q, 1500, 180, 520, '#fff5c8', .9);
    q.save(); q.globalAlpha = .55 + .35 * seg(t, 0, 3); RB.forEach((k, i) => { q.strokeStyle = k; q.lineWidth = 25; q.beginPath(); q.arc(980, 900, 760 - i * 24, Math.PI, 0); q.stroke(); }); q.restore();
    for (const [x, y, s, v, sd] of [[260, 220, 1.3, 6, 2], [1000, 130, .9, 4, 4], [1640, 330, 1.5, 7, 6], [640, 420, .9, 8, 8], [2050, 180, 1.1, 5, 9]]) cloud(q, x + v * t, y, s, { seed: sd, bot: '#cfd9ea', a: .95 });
  });
  cam(ctx, c, .3, q => q.drawImage(cached('s2hill', () => layer(2700, 700, hills)), -60, 345));
  cam(ctx, c, .8, q => { // 小溪 + 彩虹倒影
    q.fillStyle = lin(q, 0, 800, 0, 1080, [[0, '#bfe6ea'], [.5, '#8fcfe0'], [1, '#6db6d3']]); q.fillRect(-100, 800, 3300, 320);
    const refl = cached('s2ref', () => layer(1800, 320, g => { g.globalAlpha = .75; RB.forEach((k, i) => { g.strokeStyle = k; g.lineWidth = 25; g.beginPath(); g.ellipse(900, -60, 820 - i * 24, 370 - i * 24, 0, 0, Math.PI); g.stroke(); }); })), ox = c.x * .68;
    q.globalAlpha = .85; for (let y = 0; y < 280; y += 5) { const a = 3 + y * .05; q.drawImage(refl, 0, y, 1800, 5, 70 + ox + Math.sin(y * .12 + t * 2.6) * a + Math.sin(y * .05 - t * 1.4) * a, 800 + y, 1800, 5.5); } q.globalAlpha = 1;
    const r = rng(5); for (let i = 0; i < 60; i++) { const y = 830 + r() * 240, x = ((r() * 3400 + t * (30 + 40 * r())) % 3400) - 100, l = 30 + r() * 90; curve(q, [[x, y], [x + l * .5, y + 4 * Math.sin(t * 2 + i)], [x + l, y]], `rgba(255,255,255,${.25 + .35 * r()})`, 3 + 2 * r()); }
    for (let i = 0; i < 9; i++) { const x = 160 + i * 360; shape(q, smooth([[x - 70, 836], [x - 50, 806], [x, 798], [x + 60, 808], [x + 84, 836], [x, 848]]), ['#c8c3cf', '#d6cdc6', '#b8c4c9'][i % 3], { line: '#7c7f8c', lw: 4, light: z => { z.fillStyle = 'rgba(255,255,255,.4)'; z.fill(ell(x - 14, 806, 40, 9)); } }); for (let k = 0; k < 5; k++) curve(q, [[x + 80 + k * 13, 842], [x + 82 + k * 14 + 5 * wob(t, .5, k + i), 806 - k % 2 * 14], [x + 78 + k * 17 + 9 * wob(t, .5, k + i), 782 - (k % 3) * 14]], ['#6fae6b', '#8cc474'][k % 2], 6); }
  });
  const near = seg(t, 5.2, 7.0), wk = t * TAU / 1.24, bob = Math.abs(Math.sin(wk)) * 5;
  const che = { who: 'che', x: wx + 222, s: 1.13, t: T, wind: .35, walk: wk, bob, turn: lerp(.45, .62, near), tilt: .02 + .05 * near + .012 * Math.sin(wk), lean: .02 + .015 * near, nod: .1 * near + nodT('che', T),
    eye: { open: blink('che', T), gx: .6, gy: .1, happy: hold(t, 8.2, 9.8, .15, .2) > .5 ? 1 : 0 }, blush: .45 + .35 * near, mouth: act('che', T, { smile: .95 }) };
  const man = { who: 'man', x: wx + lerp(540, 462, near), s: 1.13, t: T, wind: .45, walk: wk + .25, bob: Math.abs(Math.sin(wk + .25)) * 5, turn: lerp(-.35, -.6, hold(t, .8, 11.8, .6, .4)), tilt: lerp(-.02, -.15, near) + .012 * Math.sin(wk), lean: lerp(0, -.075, near), nod: .1 + nodT('man', T),
    eye: { open: blink('man', T), gx: -.6, gy: -.35, happy: hold(t, 7.9, 10.6, .2, .3) > .5 ? 1 : 0, wide: 1.6 * hold(t, 6.6, 7.7, .2, .3) }, blush: .7 + .4 * near, brow: .5 * hold(t, 1.2, 4), mouth: act('man', T, { smile: lerp(.7, 1, near) }) };
  che.y = deckY(che.x) + 6; man.y = deckY(man.x) + 6;
  const grip = [wx + lerp(352, 338, near), Math.min(che.y, man.y) - 240 - bob]; che.hands = { R: grip }; che.bend = { R: -1 }; che.reach = { R: 1 };
  man.hands = { L: mix2([man.x - 68, man.y - 168 + 8 * Math.sin(wk)], [wx + 330, che.y - 190 - bob], near) }; man.bend = { L: 1 };
  cam(ctx, c, 1, q => {
    const rail = (o, h, bk) => { const a = []; for (let x = -100; x <= 3400; x += 100) a.push([x, deckY(x) + o - h]); for (let x = 0; x < 3400; x += 150) { const y = deckY(x) + o; curve(q, [[x, y], [x, y - h]], bk ? '#a87a58' : '#7a4e38', 17); curve(q, [[x, y - 2], [x, y - h]], bk ? '#dcae80' : '#e0ab78', 10); shape(q, ell(x, y - h - 6, 13), bk ? '#ffe2a8' : '#ffd98e', { lw: 3.5 }); } curve(q, a, bk ? '#a87a58' : '#7a4e38', 17); curve(q, a, bk ? '#dcae80' : '#e8b884', 10); };
    rail(-22, 118, true);
    for (let x = -100, i = 0; x < 3400; x += 44, i++) { const y = deckY(x), y2 = deckY(x + 44), p = new Path2D(); p.moveTo(x, y - 24); p.lineTo(x + 42, y2 - 24); p.lineTo(x + 30, y2 + 26); p.lineTo(x - 14, y + 26); p.closePath(); shape(q, p, RB[i % 6], { lw: 3, line: '#8d6350', light: z => { z.fillStyle = 'rgba(255,255,255,.35)'; z.fillRect(x - 20, y - 26, 70, 13); } }); }
    const e = [], e2 = []; for (let x = -100; x <= 3400; x += 100) { e.push([x, deckY(x) + 26]); e2.push([x, deckY(x) + 62]); } shape(q, smooth([...e, ...e2.reverse()], true, .15), '#d49a68', { lw: 4, line: '#7a4e38' });
    for (let i = 0; i < 12; i++) { const x = 300 + i * 240; q.fillStyle = 'rgba(255,255,255,.55)'; q.fill(ell(x, deckY(x) + 5, 52, 7)); }
    shadow(q, che.x + 8, che.y + 2, 100, .3); shadow(q, man.x + 4, man.y + 2, 96, .3);
    const tint = [[.05, '#9fd0f0'], [.3, z => lin(z, 0, 100, 0, 900, [[0, 'rgba(180,235,150,.35)'], [.5, 'rgba(255,255,255,0)'], [1, 'rgba(150,205,240,.35)']])]];
    lit(q, g => { body(g, che); arm(g, che, 'L'); body(g, man); arm(g, man, 'R'); }, tint);
    // 伞柄在两人身体前、头后
    const rot = .035 * wob(t, .4) + .03 * near + .012 * Math.sin(wk); P.leafBrella(q, grip[0] + 4, grip[1] - 314, 1.36, rot, t);
    lit(q, g => { head(g, che); head(g, man); }, tint); arm(q, che, 'R'); arm(q, man, 'L');
    const u = (t - 7) / 3.4; if (u > 0 && u < 1) for (let i = 0; i < 4; i++) { const v = clamp(u * 1.5 - i * .16); if (v > 0 && v < 1) { q.save(); q.globalAlpha = Math.sin(v * Math.PI); shape(q, heart(wx + 720 + 24 * Math.sin(v * 5 + i * 2) + i * 24, che.y - 430 - v * 120, 13 + 4 * (i % 2)), '#ff9aa2', { line: '#d8636f', lw: 2.6 }); q.restore(); } }
    for (let i = 0; i < 9; i++) { const w = (t * .62 + i * .37) % 1.35, x0 = grip[0] - 370 + i * 94, y0 = grip[1] - 270 + (i % 2) * 14; if (w < .92) { const y = y0 + 720 * w * w; if (y < deckY(x0) + 4) { q.fillStyle = 'rgba(225,248,255,.95)'; q.fill(smooth([[x0, y - 13], [x0 + 5.5, y + 2], [x0, y + 7], [x0 - 5.5, y + 2]])); } } else P.splash(q, x0, deckY(x0), (w - .92) * 2.4, .22, i); }
    rail(24, 84, false);
  });
  // 团团在浅溪踩水花
  const cx = 1530 + 40 * wob(t, .16), hop = (t * 1.05) % 1, air = clamp(hop / .62), jy = Math.sin(Math.PI * air) * 74, n = Math.floor(t * 1.05);
  ctx.fillStyle = 'rgba(60,120,150,.22)'; ctx.fill(ell(cx, 1034, 84, 11)); P.splash(ctx, cx - 8, 1030, (hop - .6) / .4, 1.15, 3 + n); P.splash(ctx, cx + 40, 1032, hop / .5, .9, 9 + n);
  cat(ctx, { x: cx, y: 1034 - jy, s: 1.05, dir: 1, pose: 'run', ph: hop < .62 ? .8 + hop * 2 : .8 + 1.24 + (hop - .62) * 13.3, t: T, rot: -.16 * Math.cos(Math.PI * air), happy: 1, look: -.4 });
  cam(ctx, c, 1.55, q => q.drawImage(cached('s2fg', () => layer(3800, 420, bank)), 0, 690)); // 前景草叶
  const r = rng(14); ctx.strokeStyle = 'rgba(235,250,255,.55)'; ctx.lineCap = 'round'; // 残雨
  for (let i = 0; i < 46; i++) { const v = 500 + 400 * r(), x = r() * 2000, y = ((r() * 1200 + t * v) % 1250) - 90, a = (1 - seg(t, 1, 6)) * (.5 + .5 * r()); ctx.lineWidth = 2 + 2 * r(); if (a < .03) continue; ctx.globalAlpha = a; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - 4, y + 34); ctx.stroke(); }
  ctx.globalAlpha = 1;
}
