// 第 5 幕 雪地热可可 —— 镜头：从落雪的天空下降并推近捧杯的双手
import { W, H, clamp, lerp, io, seg, hold, mix2, rng, wob, lin, rad, glow, smooth, ell, shape, curve, star, heart, cloud, layer, cached, cam, lit } from './engine.mjs';
import { body, head, arm, cat, shadow } from './characters.mjs';
import { blink, act, nodT } from './common.mjs';
import * as P from './props.mjs';

function far(g) {
  const hill = (a, c1, c2) => shape(g, smooth([[-50, 720], ...a, [W + 350, 720]], true, .16), lin(g, 0, 100, 0, 700, [[0, c1], [1, c2]]), { lw: 0 });
  hill([[-50, 260], [320, 120], [760, 270], [1200, 130], [1700, 280], [2270, 150]], '#cfd6f1', '#eef0fb');
  const pine = (x, y, s, k) => { g.fillStyle = '#8a6f74'; g.fillRect(x - 6 * s, y - 14 * s, 12 * s, 26 * s);
    for (let i = 0; i < 4; i++) { const w = (66 - i * 13) * s, Y = y - (14 + i * 38) * s; shape(g, smooth([[x, Y - 66 * s], [x + w, Y], [x + w * .45, Y + 6 * s], [x, Y + 10 * s], [x - w * .45, Y + 6 * s], [x - w, Y]], true, .1), k, { line: '#5b7f8c', lw: 2.6 * s, light: z => { z.fillStyle = 'rgba(255,255,255,.92)'; z.fill(smooth([[x, Y - 70 * s], [x + w * .5, Y - 26 * s], [x + w * .2, Y - 30 * s], [x, Y - 20 * s], [x - w * .22, Y - 32 * s], [x - w * .5, Y - 26 * s]])); } }); } };
  const r = rng(4); for (let i = 0; i < 20; i++) pine(40 + i * 112 + r() * 40, 330 + 40 * r(), .55 + .4 * r(), ['#8fb8b6', '#9cc4bd', '#7fa9b0'][i % 3]);
  hill([[-50, 380], [500, 330], [1050, 395], [1600, 335], [2270, 390]], '#eef1fc', '#dfe3f6');
}
function mid(g) {
  const lamp = (x, y) => { curve(g, [[x, y], [x, y - 330]], '#5a5672', 17); curve(g, [[x, y], [x, y - 330]], '#8d89a8', 9); glow(g, x, y - 380, 210, '#ffd98e', .85);
    shape(g, smooth([[x - 32, y - 414], [x + 32, y - 414], [x + 24, y - 336], [x - 24, y - 336]], true, .08), '#fff0bd', { line: '#5a5672', lw: 5 }); shape(g, smooth([[x - 44, y - 412], [x, y - 456], [x + 44, y - 412]], true, .1), '#fff', { line: '#5a5672', lw: 5 }); };
  lamp(400, 500); lamp(1900, 490);
  shape(g, smooth([[-50, 660], [-50, 330], [400, 370], [1050, 320], [1700, 370], [2270, 330], [2270, 660]], true, .16), lin(g, 0, 320, 0, 640, [[0, '#ffffff'], [1, '#e4e6f7']]), { line: '#b8bfe0', lw: 4 });
}
function near(g) {
  g.filter = 'blur(6px)'; g.fillStyle = '#f7f8ff'; g.fill(smooth([[-50, 340], [-50, 120], [180, 150], [420, 250], [700, 340]])); g.fill(smooth([[1500, 340], [1750, 240], [1960, 130], [2200, 110], [2200, 340]]));
  for (const [x, y] of [[90, 110], [150, 80], [2000, 90], [2060, 60]]) { curve(g, [[x, 200], [x + 4, y + 40], [x + 14, y - 30]], '#8a6f74', 9); for (let i = 0; i < 4; i++) { g.fillStyle = '#ef8f86'; g.fill(ell(x + (i % 2) * 22, y - 30 + i * 20, 12)); } }
}

export function s5(ctx, t, T) {
  const c = { z: lerp(1, 1.16, io(t / 12.6)), x: 0, y: lerp(-95, 24, io(t / 6)) };
  cam(ctx, c, .1, q => { q.fillStyle = lin(q, 0, 0, 0, 760, [[0, '#a9b9e6'], [.5, '#d4d2ee'], [.85, '#ffdcd2'], [1, '#ffe9d2']]); q.fillRect(-80, -80, W + 160, H + 160); glow(q, 1420, 520, 480, '#ffe2b8', .9); for (const [x, y, s, v, sd] of [[300, 180, 1.4, 5, 2], [980, 120, 1, 4, 4], [1600, 230, 1.3, 6, 7]]) cloud(q, x + v * t, y, s, { seed: sd, top: '#f6f2fb', bot: '#c5c4e4', a: .85 }); });
  cam(ctx, c, .35, q => q.drawImage(cached('s5far', () => layer(W + 300, 700, far)), -140, 300));
  cam(ctx, c, .65, q => q.drawImage(cached('s5mid', () => layer(W + 300, 640, mid)), -150, 420));
  const come = seg(t, 3.1, 4.2), cup = seg(t, 3.6, 4.4), warm = seg(t, 4.6, 5.5), close = seg(t, 9.9, 11.0), build = 1 - seg(t, 3.0, 3.6), pat = build * Math.sin(t * 7), headOn = seg(t, .6, 1.6), fin = seg(t, 1.8, 2.5), pre = seg(t, 2.8, 3.4);
  const X = 950, SY = 930, HY = lerp(470, SY - 186, headOn);
  const che = { who: 'che', x: lerp(1236, 1160, come) - 16 * close, y: 938, s: 1.36, t: T, muffs: 1, snow: clamp(t / 9), wind: .2, turn: -.6, lean: -.05 * build - .03 * warm - .02 * close, tilt: lerp(-.03, -.11, close) + .02 * wob(t, .4), nod: .55 * build + .15 * warm + nodT('che', T),
    eye: { open: blink('che', T), gx: -.55, gy: lerp(.7, .15, 1 - build), happy: hold(t, 10.2, 12.9, .2, .1) > .5 || hold(t, 2.4, 3.1, .15, .2) > .5 ? 1 : 0 }, blush: .6 + .3 * warm, mouth: act('che', T, { smile: .95 }) };
  const man = { who: 'man', x: lerp(664, 740, come) + 16 * close, y: 940, s: 1.36, t: T, muffs: 1, snow: clamp(t / 8), wind: .25, turn: .6, lean: .05 * build + .02 * warm + .03 * close, tilt: lerp(.03, .13, close) + .02 * wob(t, .4, 2), nod: .55 * build + .35 * hold(t, 4.3, 5.6) + nodT('man', T),
    eye: { open: blink('man', T), gx: .55, gy: lerp(.7, -.05, 1 - build) + .5 * hold(t, 4.2, 5.4), wide: 2 * hold(t, 4.1, 5.0, .2, .4), happy: hold(t, 2.4, 3.1, .15, .2) > .5 || hold(t, 10.1, 12.9, .2, .1) > .5 ? 1 : 0 }, brow: .8 * hold(t, 4.1, 5.0, .2, .4), blush: .8 + .35 * warm, mouth: act('man', T, { smile: 1, o: hold(t, 4.1, 4.8, .15, .3) > .5 ? .7 : 0 }) };
  // 热可可：阿澈递来 → 小满捧住 → 他的手再拢在外面
  const cx = lerp(lerp(1090, X + 10, cup), X, warm), cy = lerp(700, 610, cup) - 6 * warm, sh = Math.sin(t * 14) * 3 * (1 - warm) * hold(t, 3.2, 4.6);
  man.hands = { L: mix2([X - 74, HY + 34 + 12 * pat], [cx - 46, cy + 34], cup), R: mix2([X - 52 + sh, HY - 26 - 10 * pat], [cx - 42, cy + 8], cup) }; man.bend = { L: -1, R: 1 }; man.reach = { L: 1.25, R: 1.06 };
  che.hands = { L: mix2(mix2([X + 52, HY - 26 + 12 * pat], [1078, 690], pre), [cx + lerp(56, 46, warm), cy + lerp(4, 0, warm)], cup), R: mix2(mix2([X + 78, HY + 34 - 10 * pat], [1120, 716], pre), [cx + lerp(50, 40, warm), cy + 40], cup) }; che.bend = { L: -1, R: 1 }; che.reach = { L: 1.06, R: 1.25 };
  cam(ctx, c, 1, q => {
    shape(q, smooth([[-300, 1300], [-300, 860], [300, 884], [960, 868], [1500, 888], [2250, 860], [2250, 1300]], true, .16), lin(q, 0, 860, 0, 1100, [[0, '#ffffff'], [1, '#dfe4f8']]), { line: '#b5bde0', lw: 5 });
    q.fillStyle = 'rgba(170,180,225,.35)'; for (let i = 0; i < 8; i++) { q.fill(ell(300 - i * 62, 950 + i * 12 + (i % 2) * 20, 20, 8)); q.fill(ell(1660 + i * 60, 954 + i * 10 + (i % 2) * 20, 20, 8)); }
    shadow(q, che.x, 940, 140, .26, '#6f78b4'); shadow(q, man.x, 942, 140, .26, '#6f78b4'); shadow(q, X, SY, 130, .28, '#6f78b4');
    lit(q, g => { body(g, che); head(g, che); body(g, man); head(g, man); }, [[.09, '#aebbf0'], [.4 * (.4 + .6 * warm), z => rad(z, X, 640, 460, [[0, 'rgba(255,214,150,.75)'], [1, 'rgba(255,214,150,0)']])]]);
    // 小雪人
    const ball = (x, y, r) => shape(q, ell(x, y, r, r * .92), rad(q, x - r * .3, y - r * .4, r * 1.6, [[0, '#fff'], [.6, '#f3f5fe'], [1, '#c3cbec']]), { line: '#9aa5d0', lw: 4.5 });
    ball(X, SY - 64, 92 + 2 * Math.abs(pat));
    q.save(); q.globalAlpha = fin; for (const s of [-1, 1]) { curve(q, [[X + s * 82, SY - 92], [X + s * 118, SY - 122], [X + s * 136, SY - 146]], '#7a5642', 8); curve(q, [[X + s * 118, SY - 122], [X + s * 140, SY - 118]], '#7a5642', 6); } for (const y of [-104, -74, -44]) shape(q, heart(X, SY + y, 9), '#ff9d92', { line: '#c55f58', lw: 2.6 }); q.restore();
    ball(X + 3 * pat, HY, 63);
    q.save(); q.translate(X + 3 * pat, HY); for (const s of [-1, 1]) { q.fillStyle = '#4a3b48'; q.fill(ell(s * 20, -6, 6, 7.5)); q.fillStyle = '#fff'; q.fill(ell(s * 20 - 2, -9, 2.2)); q.fillStyle = 'rgba(255,150,150,.45)'; q.fill(ell(s * 34, 9, 10, 6)); }
    shape(q, smooth([[-4, 2], [22, 9], [-2, 13]], true, .1), '#f59a4c', { line: '#b4622a', lw: 3 }); curve(q, [[-14, 20], [0, 26], [14, 20]], '#4a3b48', 3.4); q.globalAlpha = fin; shape(q, star(0, -58 - 40 * (1 - fin), 24, .1 * wob(t, .5), .55), '#ffe07a', { line: '#b98a2c', lw: 3.6 }); q.restore();
    lit(q, g => { arm(g, che, 'R'); arm(g, man, 'L'); }, [[.08, '#aebbf0']]);
    lit(q, g => { arm(g, man, 'R'); arm(g, che, 'L'); }, [[.06, '#ffd9a0']]);
    if (t > 2.9) { q.save(); q.globalAlpha = seg(t, 2.9, 3.3); P.mug(q, cx, cy, 1.5, t, .5 + .5 * warm); q.restore(); }
    glow(q, cx, cy, 240, '#ffd9a0', .4 * warm); 
    if (cup > .9) for (const [p, s] of [[man, 'R'], [che, 'L'], [man, 'L'], [che, 'R']]) { const h = p.hands[s]; q.save(); q.beginPath(); q.arc(h[0] - Math.sign(h[0] - cx) * 6, h[1], 25, 0, 7); q.clip(); arm(q, p, s); q.restore(); } // 手指搭在杯壁外
    if (close > .5) for (let i = 0; i < 5; i++) { const u = ((t - 9.6) / 2.6 + i / 5) % 1; q.save(); q.globalAlpha = Math.sin(Math.PI * u) * close; shape(q, heart(X + (i - 2) * 34 + 16 * Math.sin(u * 6 + i), 330 - 130 * u, 9 + 4 * (i % 2)), '#ff9d9d', { line: '#cf6470', lw: 2.4 }); q.restore(); }
    const kx = 1560 - 60 * io(t / 5) + 16 * wob(t, .3), bx = kx - 108 - 20 * Math.max(0, Math.sin(t * 4)); shadow(q, kx, 962, 90, .22, '#6f78b4'); // 团团推雪球
    cat(q, { x: kx, y: 962, s: 1.12, dir: -1, pose: 'sit', t: T, snow: 1, look: .8, open: blink('man', T + 3), paw: .5 + .5 * Math.sin(t * 4), happy: hold(t, 8, 11) }); shape(q, ell(bx, 938, 30), rad(q, bx - 8, 928, 46, [[0, '#fff'], [1, '#c9d0ee']]), { line: '#9aa5d0', lw: 4 });
  });
  P.snowfall(ctx, t, { n: 90, seed: 2, r0: 2, r1: 4, v: 55, a: .85 }); P.snowfall(ctx, t, { n: 50, seed: 5, r0: 4, r1: 7, v: 95, a: .92 }); P.snowfall(ctx, t, { n: 16, seed: 9, r0: 14, r1: 26, v: 170, a: .6, blur: 1 });
  cam(ctx, c, 1.6, q => q.drawImage(cached('s5fg', () => layer(W + 200, 300, near)), -100, 830));
}
