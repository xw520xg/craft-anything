// 第 1 幕 清晨云朵面包房 —— 镜头：慢推
import { W, H, TAU, clamp, lerp, io, seg, hold, back, mix2, rng, wob, LINE, lin, rad, glow, smooth, ell, rrect, shape, curve, star, heart, cloud, wash, layer, cached, cam, lit, Path2D } from './engine.mjs';
import { body, head, arm, cat, headPt } from './characters.mjs';
import { talk, blink, act, nodT } from './common.mjs';
import * as P from './props.mjs';

function wall(g) {
  g.translate(100, 100);
  g.fillStyle = lin(g, 0, 0, 0, H, [[0, '#fbe6b9'], [1, '#f3c98f']]); g.fillRect(-100, -100, W + 200, H + 200);
  wash(g, 2, 130, -100, -100, W + 200, H, ['#fff3d0', '#f6d39a', '#ffe0b0', '#eebb80'], 60, 240, .1);
  g.strokeStyle = 'rgba(200,140,80,.22)'; g.lineWidth = 3;
  for (let j = 0, y = 560; y < H; y += 62, j++) for (let x = -120 + (j % 2 ? 60 : 0); x < W + 100; x += 124) g.stroke(rrect(x + 4, y + 4, 116, 54, 10));
  // 拱窗
  const win = new Path2D(); win.moveTo(560, 720); win.lineTo(560, 340); win.bezierCurveTo(560, 70, 1360, 70, 1360, 340); win.lineTo(1360, 720); win.closePath();
  g.save(); g.globalCompositeOperation = 'destination-out'; g.fillStyle = '#000'; g.fill(win); g.restore();
  g.lineJoin = 'round'; for (const [c, w] of [['#7b4a30', 44], ['#d99a5e', 34], ['#eeb97e', 9]]) { g.strokeStyle = c; g.lineWidth = w; g.stroke(win); }
  for (const [a, b, d, e] of [[826, 150, 826, 720], [1094, 150, 1094, 720], [560, 400, 1360, 400]]) for (const [c, w] of [['#7b4a30', 20], ['#e3a669', 12]]) { g.strokeStyle = c; g.lineWidth = w; g.beginPath(); g.moveTo(a, b); g.lineTo(d, e); g.stroke(); }
  // 面包架
  for (const y of [250, 440, 630]) { shape(g, rrect(20, y, 440, 26, 8), '#c98a55', { lw: 5 }); g.fillStyle = 'rgba(120,70,40,.2)'; g.fillRect(30, y + 28, 420, 14); }
  const loaf = (x, y, w, h, c1, c2) => {
    shape(g, smooth([[x - w, y], [x - w * .9, y - h * .8], [x, y - h], [x + w * .9, y - h * .8], [x + w, y]], true, .14), lin(g, 0, y - h, 0, y, [[0, c1], [1, c2]]), { lw: 4 });
    for (const u of [-.45, 0, .45]) curve(g, [[x + w * u - 8, y - h * .8], [x + w * u + 8, y - h * .45]], '#fff0cf', 5);
  };
  loaf(110, 248, 62, 62, '#f3bd72', '#c97f3b'); loaf(255, 248, 66, 74, '#ffd595', '#d9914a'); loaf(390, 248, 48, 56, '#eeb066', '#bf7435');
  for (const [x, h, c] of [[80, 84, '#bfe3d2'], [168, 100, '#ffe19c'], [256, 78, '#ffc6b4']]) {
    shape(g, rrect(x - 34, 440 - h, 68, h, 14), c, { lw: 4 }); shape(g, rrect(x - 28, 428 - h, 56, 18, 6), '#b9774a', { lw: 4 });
    g.fillStyle = 'rgba(255,255,255,.5)'; g.fill(rrect(x - 24, 452 - h, 9, h - 30, 4));
  }
  loaf(385, 438, 58, 66, '#f7c57d', '#cf873f');
  for (const x of [90, 190, 290, 390]) for (const [c, w] of [[LINE, 20], ['#e8a657', 13]]) { g.lineWidth = w; g.strokeStyle = c; g.stroke(ell(x, 604, 30, 21)); }
  // 圆顶烤炉
  shape(g, smooth([[1440, 830], [1430, 520], [1490, 360], [1650, 280], [1810, 340], [1890, 480], [1900, 830]], true, .15), lin(g, 1430, 300, 1900, 800, [[0, '#f8d9b6'], [1, '#d59a70']]), { lw: 6, shade: z => {
    z.strokeStyle = 'rgba(150,90,60,.35)'; z.lineWidth = 4;
    for (let j = 0, y = 330; y < 840; y += 54, j++) { z.beginPath(); z.moveTo(1400, y); z.quadraticCurveTo(1660, y - 26, 1920, y); z.stroke(); for (let x = 1420 + (j % 2) * 44; x < 1920; x += 88) { z.beginPath(); z.moveTo(x, y - 14); z.lineTo(x, y + 38); z.stroke(); } }
  } });
  shape(g, smooth([[1540, 740], [1540, 590], [1590, 510], [1665, 484], [1740, 510], [1790, 590], [1790, 740]], true, .12), '#5a2f26', { lw: 6 });
  shape(g, rrect(1610, -120, 104, 410, 12), '#d9a179', { lw: 6 });
}

function foreground(g) {
  g.filter = 'blur(5px)';
  for (const [x, h, a] of [[70, 420, -.12], [120, 470, .02], [175, 400, .16], [30, 360, -.25]]) {
    curve(g, [[110, 1100], [x + 10, 900], [x + a * 160, 1080 - h]], '#c59a4a', 8);
    for (let i = 0; i < 9; i++) for (const s of [-1, 1]) { g.fillStyle = '#eec063'; g.fill(ell(x + a * 160 * (1 - i * .06) + s * 12, 1080 - h + i * 20, 8, 15, s * .5)); }
  }
  shape(g, smooth([[30, 1230], [40, 900], [110, 880], [180, 900], [190, 1230]]), '#8cc9b4', { lw: 6 });
  shape(g, smooth([[1700, 1230], [1712, 930], [1760, 905], [1860, 905], [1900, 940], [1920, 1230]]), '#fff1d6', { lw: 6 });
  g.fillStyle = '#e9b765'; g.fill(heart(1815, 1000, 30));
}

export function s1(ctx, t, T) {
  const c = { z: lerp(1, 1.13, io(t / 13.6)), x: 0, y: 30 };
  cam(ctx, c, .25, q => { // 远景：窗外天空
    q.fillStyle = lin(q, 0, 60, 0, 760, [[0, '#8fc7e8'], [.45, '#cfe7ee'], [.75, '#ffe3bd'], [1, '#ffc9a0']]); q.fillRect(-40, -40, W + 80, H);
    glow(q, 1010, 560, 460, '#fff0b8', .95); q.fillStyle = '#fff8dc'; q.fill(ell(1010, 560, 58));
    for (const [x, y, s, v, sd] of [[620, 300, 1.25, 7, 3], [1190, 210, 1, 5, 5], [900, 430, .8, 9, 7], [1330, 470, 1.05, 8, 11], [560, 560, 1.4, 11, 13], [1150, 660, 1.7, 9, 17]]) cloud(q, x + v * t, y, s, { seed: sd, bot: '#f7d9d2' });
  });
  cam(ctx, c, .55, q => { // 中景：墙、面包架、烤炉
    q.drawImage(cached('s1wall', () => layer(W + 200, H + 200, wall)), -100, -100);
    glow(q, 1665, 660, 260 * (1 + .08 * wob(t, 2.2)), '#ff9a3d', .85);
    for (let i = 0; i < 5; i++) { const h = 74 + 26 * wob(t, 2.2, i * 2); q.fillStyle = ['#ff8a3a', '#ffb14a', '#ffd76a'][i % 3]; q.fill(smooth([[1590 + i * 32, 728], [1580 + i * 34, 700], [1596 + i * 33 + 6 * wob(t, 3, i), 728 - h], [1618 + i * 33, 698], [1622 + i * 32, 728]])); }
    q.save(); q.globalCompositeOperation = 'soft-light'; q.fillStyle = lin(q, 960, 160, 560, 1080, [[0, 'rgba(255,250,210,0)'], [.12, 'rgba(255,250,210,.6)'], [1, 'rgba(255,240,190,0)']]); q.beginPath(); q.moveTo(560, 160); q.lineTo(1360, 160); q.lineTo(1080, 1080); q.lineTo(60, 1080); q.fill(); q.restore();
    P.steamStar(q, 1660, 480, t, { n: 7, h: 420, w: 60, seed: 4, a: .7 });
  });
  // 表演时间轴
  const wipe = seg(t, 8.3, 9.1) * (1 - seg(t, 11.0, 11.8)), knead = 1 - seg(t, 6.3, 6.9), bake = seg(t, 6.7, 7.8);
  const k = t * TAU / 1.25, sq = knead * .55 * Math.max(0, Math.sin(k * 2)) - .5 * hold(t, 6.75, 7.5, .16, .5), dx = 940, dy = 838, L = Math.sin(k) * knead;
  const surprise = hold(t, 6.95, 8.2, .12, .35), shy = seg(t, 8.8, 9.6), sml = hold(t, 5.9, 6.95, .35, .12), look = hold(t, 1.0, 6.2, .5, .5);
  const man = { who: 'man', x: 676 + 8 * wob(t, .2), y: 1106 - 6 * Math.abs(L), s: 1.6, pose: 'half', t: T, wind: .15, lean: .05 + .02 * L + .03 * wipe,
    turn: lerp(.3, .72, Math.max(look, surprise * .3, shy)), tilt: .05 + .05 * look - .06 * surprise + .07 * shy, nod: lerp(.55, 0, Math.max(look, surprise, shy)) + nodT('man', T),
    eye: { open: blink('man', T), gx: .5, gy: lerp(.6, -.1, Math.max(look, shy)), wide: surprise * 3, happy: Math.max(sml, hold(t, 9.7, 12.0, .2, .3)) > .5 ? 1 : 0 },
    brow: surprise * 1.1, blush: .7 + .4 * shy, flour: seg(t, 6.85, 7.05) * (1 - seg(t, 9.2, 10.7)),
    mouth: act('man', T, { o: surprise > .4 ? surprise : 0, smile: lerp(.7, 1, Math.max(sml, shy)), open: sml * .45 }) };
  const shyH = seg(t, 9.0, 9.8);
  man.hands = { L: mix2([dx - 118 + 10 * L, dy - 92 + 30 * Math.max(0, L) + 14 * sq], [640, 830], shyH), R: mix2([dx - 42 + 8 * L, dy - 104 + 30 * Math.max(0, -L) + 10 * sq], [742, 822], shyH) };
  man.bend = { L: -1, R: 1 }; man.reach = { L: 1.12, R: 1 };
  const che = { who: 'che', x: 1186 - 6 * wipe - 8 * wob(t, .2, 2), y: 1112 - 6 * Math.abs(L), s: 1.6, pose: 'half', t: T, lean: -.05 - .03 * wipe + .02 * L,
    turn: lerp(-.3, -.72, Math.max(look, wipe, surprise)), tilt: -.03 - .05 * look - .03 * wipe, nod: lerp(.5, .1, Math.max(look, wipe)) + nodT('che', T),
    eye: { open: blink('che', T), gx: -.6, gy: lerp(.55, .05, look), happy: hold(t, 7.6, 8.5, .15, .2) > .5 || hold(t, 10.3, 11.4, .1, .2) > .5 ? 1 : 0 },
    blush: .45 + .2 * wipe, mouth: act('che', T, { smile: 1, open: .55 * hold(t, 7.5, 8.7, .2, .3) * (.7 + .3 * Math.sin(t * 16)) }) };
  che.hands = { L: [dx + 44 - 8 * L, dy - 104 + 30 * Math.max(0, L) + 10 * sq], R: [dx + 122 - 10 * L, dy - 90 + 30 * Math.max(0, -L) + 14 * sq] };
  che.bend = { L: -1, R: 1 }; che.reach = { L: 1 + .42 * wipe, R: 1.05 };
  cam(ctx, c, 1, q => {
    lit(q, g => { body(g, che); head(g, che); body(g, man); head(g, man); }, [[.10, '#ffb265'], [.28, z => lin(z, 0, 0, W, 0, [[0, 'rgba(255,245,210,0)'], [.5, 'rgba(255,244,200,.55)'], [1, 'rgba(255,150,70,.5)']])]]);
    // 案台
    shape(q, smooth([[-200, 846], [960, 836], [2120, 846], [2120, 1300], [-200, 1300]], true, .02), lin(q, 0, 836, 0, 1080, [[0, '#f5cf9b'], [.18, '#e2a869'], [1, '#c5824c']]), { lw: 6, shade: z => { for (const y of [906, 966, 1036]) curve(z, [[-100, y], [500, y + 8], [1200, y - 6], [2000, y + 4]], 'rgba(150,90,50,.28)', 4); z.fillStyle = 'rgba(255,240,205,.55)'; z.fillRect(-200, 838, 2400, 13); } });
    q.fillStyle = 'rgba(255,255,255,.8)'; q.fill(ell(dx, dy + 14, 250, 17)); q.fillStyle = 'rgba(255,255,255,.6)'; for (const [x, y, r] of [[600, 868, 34], [1290, 866, 40], [700, 884, 16], [1180, 888, 20]]) q.fill(ell(x, y, r, r * .26));
    glow(q, dx, dy - 70, 380, '#ffd36a', .55 * bake * (1 - .3 * seg(t, 9, 12)));
    P.dough(q, dx, dy + 6, 1.02 + (t > 6.75 ? .3 * back(clamp((t - 6.75) / .55)) : 0), bake, sq, t);
    arm(q, man, 'L'); arm(q, man, 'R'); arm(q, che, 'R');
    if (wipe > .001) { const n = headPt(man, [man.turn * 33 * 1.28, -58]), on = seg(t, 9.1, 9.3) * (1 - seg(t, 10.7, 10.9)); che.hands.L = mix2(che.hands.L, [n[0] + 26 + 12 * Math.sin(t * 9) * on, n[1] + 12 + 6 * Math.cos(t * 9) * on], wipe); }
    arm(q, che, 'L');
    const u = (t - 6.75) / 1.5; if (u > 0 && u < 1) { // 面粉“噗”
      const r = rng(12), e = 1 - (1 - u) ** 3, e2 = 1 - (1 - u) ** 2;
      for (let i = 0; i < 34; i++) { const a = -Math.PI * r(), v = 130 + 250 * r(), x = dx + Math.cos(a) * v * e, y = dy - 90 + Math.sin(a) * v * e + 70 * u * u, R = (16 + 34 * r()) * (.5 + u); q.fillStyle = rad(q, x, y, R, [[0, `rgba(255,255,255,${.8 * (1 - u)})`], [1, 'rgba(255,255,255,0)']]); q.fill(ell(x, y, R)); }
      for (let i = 0; i < 14; i++) { const a = -Math.PI * (i + .5) / 14, v = 200 + 80 * (i % 3); q.save(); q.globalAlpha = 1 - u; shape(q, star(dx + Math.cos(a) * v * e2, dy - 100 + Math.sin(a) * v * e2, 13 + 5 * (i % 2), u * 3 + i), '#ffe28a', { line: '#e0a33c', lw: 2.4 }); q.restore(); }
    }
    P.steamStar(q, dx, dy - 130, t, { n: 12, h: 560, w: 170, life: 4.2, seed: 21, a: .55 + .45 * bake });
    cat(q, { x: 1500, y: 852, s: 1.12, dir: -1, pose: 'sit', t: T, look: 1, open: blink('che', T + 2), happy: hold(t, 9.5, 11.5), htilt: -.08 * hold(t, 6.9, 9, .2, .6), paw: hold(t, 7.4, 8.8, .3, .3) * (.6 + .4 * Math.sin(t * 9)), meow: hold(t, 7.0, 7.7, .1, .2) });
  });
  cam(ctx, c, 1.7, q => q.drawImage(cached('s1fg', () => layer(W, H + 120, foreground)), 0, 0));
}
