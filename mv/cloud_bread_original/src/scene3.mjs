// 第 3 幕 向日葵小火车 —— 镜头：向左缓摇（车头 → 车厢）
import { W, H, TAU, lerp, io, seg, hold, rng, wob, lin, rad, glow, smooth, ell, rrect, shape, curve, star, cloud, layer, cached, cam, lit, Path2D } from './engine.mjs';
import { body, head, arm, cat } from './characters.mjs';
import { blink, act, nodT } from './common.mjs';
import * as P from './props.mjs';

const VINE = '#4c7a3c', LEAF = '#8dbb57';
function pumpkin(q, x, y, rx, ry) {
  const cols = ['#f0913f', '#f0913f', '#f7a54e', '#f7a54e', '#ffb964'];
  [[-.62, .5], [.62, .5], [-.33, .55], [.33, .55], [0, .5]].forEach(([u, w], i) => shape(q, ell(x + u * rx, y, rx * w * .86, ry * (1 - Math.abs(u) * .16)), lin(q, 0, y - ry, 0, y + ry, [[0, cols[i]], [1, '#d9742c']]), { lw: 5, light: z => { z.fillStyle = 'rgba(255,240,200,.4)'; z.fill(ell(x + u * rx - 12, y - ry * .5, rx * .13, ry * .32, .1)); } }));
}
function carriageBack(q, x, y, rx, ry, view) { // 南瓜车厢后壁 + 大窗
  const rib = z => { z.strokeStyle = 'rgba(190,95,30,.45)'; z.lineWidth = 6; for (const u of [-.7, -.36, 0, .36, .7]) { z.beginPath(); z.moveTo(x + u * rx * .3, y - ry * 1.85); z.quadraticCurveTo(x + u * rx * 1.25, y - ry, x + u * rx * 1.1, y + 20); z.stroke(); } };
  shape(q, smooth([[x - rx, y + 60], [x - rx * .93, y - ry * .86], [x - rx * .5, y - ry * 1.62], [x, y - ry * 1.78], [x + rx * .5, y - ry * 1.62], [x + rx * .93, y - ry * .86], [x + rx, y + 60]], true, .15), lin(q, 0, y - ry * 1.8, 0, y, [[0, '#ffbd6c'], [1, '#e98b3a']]), { lw: 6, shade: rib });
  const win = smooth([[x - rx * .84, y + 80], [x - rx * .82, y - ry * .72], [x - rx * .44, y - ry * 1.4], [x, y - ry * 1.52], [x + rx * .44, y - ry * 1.4], [x + rx * .82, y - ry * .72], [x + rx * .84, y + 80]], true, .15);
  shape(q, win, lin(q, 0, y - ry * 1.5, 0, y, [[0, '#a7dbe0'], [.5, '#e6f2cf'], [1, '#ffe9a8']]), { lw: 0 }); q.save(); q.clip(win); view(); q.fillStyle = lin(q, 0, y - ry * 1.5, 0, y + 40, [[0, 'rgba(255,248,215,.1)'], [1, 'rgba(255,240,190,.5)']]); q.fillRect(x - rx, y - ry * 2, rx * 2, ry * 3); q.restore(); shape(q, win, 'rgba(0,0,0,0)', { lw: 6 });
  const st = [[x - 6, y - ry * 1.76], [x - 14, y - ry * 1.9], [x + 16, y - ry * 2.0]]; curve(q, st, VINE, 26); curve(q, st, LEAF, 17);
}
function carriageFront(q, x, y, rx, ry) {
  const top = [[x - rx, y + 50], [x - rx * .5, y + 68], [x, y + 74], [x + rx * .5, y + 68], [x + rx, y + 50]];
  shape(q, smooth([[x - rx, y + 50], [x - rx * .985, y + 122], [x - rx * .9, y + ry * .74], [x - rx * .4, y + ry * .86], [x + rx * .4, y + ry * .86], [x + rx * .9, y + ry * .74], [x + rx * .985, y + 122], ...top.slice().reverse()], true, .16), lin(q, 0, y + 60, 0, y + ry, [[0, '#ffb45c'], [1, '#dd7a2f']]), { lw: 6, shade: z => {
    z.strokeStyle = 'rgba(180,85,28,.5)'; z.lineWidth = 6; for (const u of [-.72, -.4, -.12, .12, .4, .72]) { z.beginPath(); z.moveTo(x + u * rx * 1.05, y + 40); z.quadraticCurveTo(x + u * rx * 1.12, y + 180, x + u * rx * .92, y + ry); z.stroke(); }
    z.fillStyle = 'rgba(255,240,205,.4)'; for (const u of [-.56, -.26, 0, .26, .56]) z.fill(ell(x + u * rx, y + 150, 16, 34, u * .3)); } });
  curve(q, top, VINE, 20); curve(q, top, LEAF, 12);
  for (const u of [-.82, -.3, .36, .84]) { const X = x + u * rx, Y = y + 72 - 24 * u * u; shape(q, smooth([[X, Y], [X - 26, Y + 10], [X - 20, Y + 34], [X, Y + 26], [X + 20, Y + 36], [X + 27, Y + 10]]), '#9ccb63', { line: VINE, lw: 3.6 }); curve(q, [[X, Y + 4], [X, Y + 22]], VINE, 2.6); }
}
function wheel(q, x, y, r, a) { shape(q, ell(x, y, r), '#a9683d', { lw: 6 }); shape(q, ell(x, y, r * .74), '#ffe0a6', { lw: 4.5 }); q.save(); q.translate(x, y); q.rotate(a); for (let i = 0; i < 6; i++) { q.rotate(TAU / 6); shape(q, ell(0, -r * .4, r * .13, r * .32), '#ffbe4d', { lw: 3 }); } shape(q, ell(0, 0, r * .24), '#a9683d', { lw: 4 }); q.restore(); }

export function s3(ctx, t, T) {
  const c = { z: 1.09, x: lerp(170, -52, io(t / 11)), y: -8 };
  cam(ctx, c, .1, q => {
    q.fillStyle = lin(q, 0, 0, 0, 760, [[0, '#7fc0dd'], [.45, '#c9e7dc'], [.8, '#ffeab4'], [1, '#ffd58c']]); q.fillRect(-80, -80, W + 160, H + 160); glow(q, 380, 250, 560, '#fff3b0', 1); q.fillStyle = '#fffbe2'; q.fill(ell(380, 250, 66));
    for (const [x, y, s, sd] of [[300, 200, 1.1, 3], [900, 130, 1.5, 5], [1500, 240, 1.2, 8], [2100, 160, 1, 9], [650, 360, .8, 11]]) cloud(q, ((x - 14 * t + 2500) % 2500) - 220, y, s, { seed: sd, bot: '#ffe0bd' });
  });
  const strip = (key, w, h, fn, y, v, p, dx = 0) => cam(ctx, c, p, q => { const im = cached(key, () => layer(w, h, fn)), o = ((v * t + dx) % w + w) % w; for (let x = -o - (o < 0 ? 0 : 0); x < W + 700; x += w) { q.drawImage(im, x - 200, y); } });
  strip('s3hill', 2400, 520, g => {
    for (const [y, h, a, b, f, ph] of [[150, 60, '#9fd0a8', '#cfe6a8', 2, 0], [220, 50, '#b8d77e', '#f0dd7a', 3, 1]]) { const p = new Path2D(); p.moveTo(0, 520); for (let x = 0; x <= 2400; x += 20) p.lineTo(x, y - h * Math.sin(x / 2400 * TAU * f + ph)); p.lineTo(2400, 520); p.closePath(); g.fillStyle = lin(g, 0, y - h, 0, 520, [[0, a], [1, b]]); g.fill(p); }
    const r = rng(3); for (let i = 0; i < 900; i++) { const x = r() * 2400, y = 280 + r() * r() * 220, s = 2 + (y - 270) * .035; g.fillStyle = r() > .3 ? '#ffc93c' : '#7fae4c'; g.fill(ell(x, y, s * 1.4, s)); if (y > 340) { g.fillStyle = '#8a5528'; g.fill(ell(x, y, s * .5, s * .4)); } }
  }, 390, 60, .3);
  strip('s3mid', 2002, 560, g => { const r = rng(7); for (let j = 0; j < 3; j++) for (let i = 0; i < 26; i++) { const x = (i + .5 * (j % 2) + r() * .3) * 77, h = 560 - j * 120 + r() * 60; for (const o of [0, -2002, 2002]) if (x + o > -90 && x + o < 2092) P.sunflower(g, x + o, 600, .55 + j * .12, 0, i * 1.3 + j, h, .8); } g.fillStyle = lin(g, 0, 300, 0, 560, [[0, 'rgba(120,160,70,0)'], [1, 'rgba(90,140,60,.8)']]); g.fillRect(0, 300, 2002, 260); }, 420, 190, .6);
  const jx = 2.4 * wob(t, 1.5), jy = 3 * Math.abs(Math.sin(t * 5.2)) + 1.6 * wob(t, 2), drowsy = seg(t, 3.4, 6.2), asleep = seg(t, 4.6, 6.4);
  cam(ctx, c, 1, q => {
    q.fillStyle = lin(q, 0, 930, 0, 1120, [[0, '#9cbf58'], [1, '#7aa54c']]); q.fillRect(-300, 940, W + 600, 300);
    for (let x = -((t * 430) % 90) - 200; x < W + 200; x += 90) shape(q, rrect(x, 1002, 52, 22, 6), '#b98658', { lw: 3.4 }); curve(q, [[-300, 1000], [2200, 1000]], '#70606a', 13); curve(q, [[-300, 997], [2200, 997]], '#c7bcc4', 5);
    q.save(); q.translate(jx, -jy);
    const E = 1640, lk = [[1370, 880], [1430, 896], [1500, 870]]; curve(q, lk, VINE, 16); curve(q, lk, LEAF, 9); // 车头
    for (let i = 0; i < 8; i++) { const u = (t / 2.6 + i / 8) % 1; cloud(q, E + 88 - u * 620, 490 - u * 210 + 10 * wob(t, .4, i), .16 + .42 * u, { seed: i + 2, a: Math.sin(Math.PI * u) ** .6 * .95, bot: '#ffe6d6' }); }
    shape(q, rrect(E + 60, 520, 56, 130, 14), '#6e9f59', { lw: 5 }); shape(q, rrect(E + 48, 508, 80, 28, 12), LEAF, { lw: 5 }); pumpkin(q, E, 800, 210, 176); glow(q, E + 210, 780, 150, '#fff0b0', .6); shape(q, ell(E + 178, 780, 24, 32), rad(q, E + 178, 780, 34, [[0, '#fffbe0'], [1, '#ffd36a']]), { lw: 5 });
    cat(q, { x: E - 74, y: 646, s: 1.02, dir: 1, pose: 'sit', t: T * 1.15, look: .5, open: blink('che', T + 4), happy: hold(t, 7, 10) });
    carriageBack(q, 830, 740, 560, 300, () => { const im = cached('s3mid', () => null), o = (190 * t) % 2002; for (let x = -o - 300; x < 1600; x += 2002) q.drawImage(im, x, 400); }); // 窗外掠过的花田
    const yy = 1024, che = { who: 'che', x: lerp(1016, 1066, asleep), y: yy, s: 1.5, pose: 'half', t: T, wind: .55, turn: lerp(-.45, -.62, asleep), tilt: lerp(.02, -.1, asleep) + .008 * wob(t, .7), nod: .15 + .3 * asleep + nodT('che', T), lean: -.02 * asleep,
      eye: { open: blink('che', T) * (1 - .15 * asleep), gx: -.6, gy: .5 * asleep, happy: hold(t, 9.4, 12.9, .3, .1) > .5 ? 1 : 0 }, blush: .5 + .25 * asleep, mouth: act('che', T, { smile: .85 }) };
    const man = { who: 'man', x: lerp(640, 690, asleep), y: yy + 4, s: 1.5, pose: 'half', t: T, wind: .6, turn: lerp(.45, .3, asleep), tilt: lerp(.03, .26, asleep) + .06 * hold(t, 3.9, 4.6, .4, .3) + .012 * wob(t, .7, 1), lean: lerp(.01, .1, asleep), nod: lerp(0, .5, asleep) + nodT('man', T),
      eye: { open: Math.min(blink('man', T), 1 - drowsy), gx: .4, gy: .1 }, blush: .75 + .2 * asleep, mouth: act('man', T, { smile: lerp(.7, .55, asleep) }) };
    man.hands = { L: [man.x - 72, 806], R: [lerp(752, 846, asleep), 810] }; man.bend = { L: 1, R: 1 };
    che.hands = { L: [lerp(912, 878, asleep), 812], R: [1140, 806] }; che.bend = { L: 1, R: 1 };
    const warmth = [[.08, '#ffb648'], [.35, z => lin(z, 200, 100, 1300, 900, [[0, 'rgba(255,246,190,.7)'], [.45, 'rgba(255,240,190,0)'], [1, 'rgba(222,130,70,.35)']])]];
    lit(q, g => { body(g, che); head(g, che); body(g, man); head(g, man); }, warmth); carriageFront(q, 830, 740, 560, 300); lit(q, g => { arm(g, che, 'R'); arm(g, man, 'L'); arm(g, man, 'R'); arm(g, che, 'L'); }, warmth);
    for (const [x, r] of [[560, 82], [1100, 82], [E - 100, 66], [E + 90, 66]]) wheel(q, x, 1000 - r + 12, r, t * 430 / r);
    q.restore();
    if (asleep > .9) for (let i = 0; i < 3; i++) { const u = (t / 3 + i / 3) % 1; q.save(); q.globalAlpha = Math.sin(Math.PI * u) * .9 * seg(t, 6.6, 7.4); shape(q, star(520 - 60 * u + 14 * Math.sin(u * 6 + i), 300 - 120 * u, 9 + 7 * u, u * 2), '#fff4c0', { line: '#e8b04c', lw: 2.4 }); q.restore(); }
  });
  P.petals(ctx, t, { n: 26, seed: 5, s: 1.25, vx: -210, vy: 60, col: ['#ffd24a', '#ffbd33', '#ffe48a'], ln: '#d18a22' });
  const r = rng(8); for (let i = 0; i < 22; i++) { const q = .8 + r() * .9, x = ((r() * 2100 - t * 150 * q) % 2100 + 2100) % 2100 - 80, y = 100 + r() * 760 + 40 * Math.sin(t * .8 + i); P.seedFluff(ctx, x, y, q * .95, .5 * wob(t, .3, i) - .3); }
  strip('s3fg', 3400, 700, g => { g.filter = 'blur(6px)'; for (const [x, s, h] of [[220, 1.7, 190], [460, 1.4, 120], [2050, 1.8, 170], [2310, 1.35, 100]]) P.sunflower(g, x, 760, s, 0, x, h, 0); }, 560, 640, 1.4, 1500);
}
