// 第 4 幕 星星灯塔夜晚 —— 镜头：缓缓升起（草地 → 夜空）
import { W, H, TAU, clamp, lerp, io, seg, hold, mix2, rng, wob, mixc, lin, rad, glow, smooth, ell, rrect, shape, curve, star, cloud, wash, layer, cached, cam, lit } from './engine.mjs';
import { body, head, arm, cat, shadow } from './characters.mjs';
import { talk, blink, act, nodT } from './common.mjs';
import * as P from './props.mjs';

const INK = '#3a3560', _ = 0;
function sky(g) { g.fillStyle = lin(g, 0, 0, 0, 700, [[0, '#1f2a5a'], [.5, '#3d4f8c'], [.85, '#7f7fb8'], [1, '#d9a5b8']]); g.fillRect(0, 0, W + 300, H); wash(g, 6, 60, 0, 0, W + 300, 560, ['#4a5fa8', '#6a5aa0', '#35457f', '#8a78bd'], 90, 280, .1); }
function cliff(g) {
  shape(g, smooth([[-60, 470], [-60, 70], [300, 44], [800, 26], [1250, 40], [1560, 74], [1800, 130], [1980, 240], [2100, 470]], true, .16), lin(g, 0, 20, 0, 400, [[0, '#5d7f86'], [.4, '#3f5f77'], [1, '#2a3f60']]), { line: '#25335a', lw: 6 });
  wash(g, 3, 60, 0, 130, 1700, 260, ['#6f9a8c', '#3a5674', '#547a86'], 40, 90, .12);
  const r = rng(4); for (let i = 0; i < 260; i++) {
    const x = r() * 1780, y = 84 + r() * 300, b = (r() - .5) * 26, h = 20 + r() * 26; if (x > 1500 && y < 190) continue;
    curve(g, [[x, y], [x + b * .4, y - h * .6], [x + b, y - h]], ['#7fae95', '#5c8a88', '#9cc7a0'][i % 3], 4);
    if (i % 11 === 0) { g.fillStyle = '#e9dcff'; for (let k = 0; k < 5; k++) g.fill(ell(x + b + Math.cos(k * 1.256) * 7, y - h + Math.sin(k * 1.256) * 7, 5.5)); g.fillStyle = '#ffe08a'; g.fill(ell(x + b, y - h, 4)); }
  }
}
function grass(g) { g.filter = 'blur(5px)'; const r = rng(9); for (let i = 0; i < 70; i++) { const x = r() * 2300, h = 90 + r() * 200, b = (r() - .5) * 90; if (x > 560 && x < 1600) continue; curve(g, [[x, 470], [x + b * .4, 420 - h * .6], [x + b, 380 - h]], ['#22325c', '#2c4468', '#1c284e'][i % 3], 12); } }

export function s4(ctx, t, T) {
  const c = { z: 1, x: 22, y: lerp(66, -2, io(t / 12.6)) };
  const on = seg(t, 1.5, 2.5), look = seg(t, 9.6, 10.5), hand = seg(t, 5.8, 7.0), beam = seg(t, 2.4, 3.8), ph = (t - 2.6) * TAU / 7.2, ang = Math.sin(ph);
  cam(ctx, c, .08, q => {
    q.drawImage(cached('s4sky', () => layer(W + 300, H, sky)), -100, 0);
    const r = rng(17); for (let i = 0; i < 150; i++) { const x = r() * 2100 - 60, y = r() * 560, s = .8 + r() * 2.2, b = .5 + .5 * Math.sin(t * (1 + r() * 2) + i); q.fillStyle = `rgba(255,248,220,${.35 + .6 * b})`; q.fill(ell(x, y, s)); if (i % 13 === 0) { glow(q, x, y, 22, '#fff3c4', .5 * b); q.fillStyle = '#fff6d6'; q.fill(star(x, y, 7 + 2 * b, .2, .42)); } }
    glow(q, 330, 200, 330, '#fff2c8', .55); q.fillStyle = '#fff6d8'; q.fill(ell(330, 200, 70)); q.fillStyle = 'rgba(240,215,170,.45)'; for (const [a, b, d] of [[310, 185, 15], [352, 222, 10], [345, 170, 7]]) q.fill(ell(a, b, d));
    for (const [x, y, s, v, sd] of [[260, 320, 1.1, 6, 2], [1050, 150, .9, 4, 5], [1750, 420, 1.2, 5, 7]]) cloud(q, x + v * t, y, s, { seed: sd, top: '#8e93cc', bot: '#5c66a6', a: .6 });
    const u = (t % 6) - 3.2; if (u > 0 && u < 1) { const x = 1250 - 420 * u, y = 90 + 170 * u; curve(q, [[x, y], [x + 60, y - 24], [x + 130, y - 53]], `rgba(255,250,220,${Math.sin(u * Math.PI) * .8})`, 3.5); }
  });
  cam(ctx, c, .28, q => { // 海面：月光 + 被灯塔照亮的一段随光束移动
    q.fillStyle = lin(q, 0, 640, 0, 960, [[0, '#6c74b4'], [.35, '#3f5595'], [1, '#26386f']]); q.fillRect(-200, 640, W + 400, 460); q.fillStyle = 'rgba(255,235,200,.35)'; q.fillRect(-200, 638, W + 400, 5);
    const bx = 700 + ang * 560, r = rng(23); if (beam > 0) { q.save(); q.globalCompositeOperation = 'lighter'; q.translate(bx, 740); q.scale(1, .3); q.fillStyle = rad(q, 0, 0, 380, [[0, `rgba(255,232,160,${.45 * beam})`], [1, 'rgba(255,232,160,0)']]); q.fillRect(-400, -330, 800, 730); q.restore(); }
    for (let i = 0; i < 170; i++) { const y = 650 + r() * r() * 300, x = r() * 2200 - 140, l = 16 + (y - 640) * .28 * (1 + r()), w = Math.sin(t * 1.6 + i * 1.7), nm = Math.exp(-(((x - 330) / 130) ** 2)), nb = beam * Math.exp(-(((x - bx) / 230) ** 2)), k = Math.min(1, nm + nb); curve(q, [[x - l, y], [x, y - 3 * w], [x + l, y]], `rgba(${lerp(190, 255, k) | 0},${lerp(205, 240, k) | 0},${lerp(245, 190, k) | 0},${clamp(.12 + .14 * w + .55 * nm + .8 * nb)})`, 2.5 + (y - 640) * .012); }
    q.save(); q.translate(500 + 9 * t, 664 + 3 * Math.sin(t * 1.4)); q.rotate(.04 * Math.sin(t * 1.4)); shape(q, smooth([[-34, 0], [34, 0], [22, 18], [-22, 18]], true, .08), '#8a6a7a', { line: '#2c2f58', lw: 3 }); shape(q, smooth([[0, -58], [30, -8], [0, -8]], true, .05), '#ffe9c8', { line: '#2c2f58', lw: 3 }); q.restore();
  });
  const LX = 1500, LY = 306; cam(ctx, c, .55, q => { // 灯塔与光束
    q.fillStyle = lin(q, 0, 640, 0, 900, [[0, '#4a4f86'], [1, '#2c3566']]); q.fill(smooth([[1160, 1000], [1240, 760], [1380, 700], [1620, 690], [1840, 730], [2200, 760], [2200, 1000]]));
    if (beam > 0) { const a = Math.PI - .16 - .2 * ang, len = 2000, sp = .07 + .04 * Math.abs(Math.cos(ph)); q.save(); q.globalCompositeOperation = 'lighter'; const g = q.createLinearGradient(LX, LY, LX + Math.cos(a) * len, LY + Math.sin(a) * len); g.addColorStop(0, `rgba(255,226,150,${.5 * beam})`); g.addColorStop(.35, `rgba(255,220,150,${.24 * beam})`); g.addColorStop(1, 'rgba(255,232,165,0)'); q.fillStyle = g; q.globalAlpha = .5; for (const w of [1.7, 1, .5]) { q.beginPath(); q.moveTo(LX, LY - 16); q.lineTo(LX + Math.cos(a + sp * w) * len, LY + Math.sin(a + sp * w) * len); q.lineTo(LX + Math.cos(a - sp * w) * len, LY + Math.sin(a - sp * w) * len); q.lineTo(LX, LY + 16); q.fill(); } q.restore(); }
    shape(q, smooth([[LX - 82, 720], [LX - 58, 390], [LX + 58, 390], [LX + 82, 720]], true, .03), lin(q, LX - 80, 0, LX + 80, 0, [[0, '#fbeedd'], [.5, '#e2d5e0'], [1, '#a9a3cc']]), { line: INK, lw: 5, shade: z => { z.fillStyle = '#7fb9b4'; for (const y of [440, 550, 660]) { z.beginPath(); z.moveTo(LX - 100, y); z.quadraticCurveTo(LX, y + 18, LX + 100, y); z.lineTo(LX + 100, y + 44); z.quadraticCurveTo(LX, y + 62, LX - 100, y + 44); z.fill(); } z.fillStyle = 'rgba(50,45,100,.3)'; z.fillRect(LX + 22, 380, 90, 360); } });
    for (const y of [516, 628]) shape(q, star(LX - 6, y, 17, 0, .55), '#ffe08a', { line: INK, lw: 3.4 });
    shape(q, rrect(LX - 46, 262, 92, 114, 12), lin(q, 0, 262, 0, 374, [[0, mixc('#8fa0cc', '#fff3bd', beam)], [1, mixc('#7787b8', '#ffc95e', beam)]]), { line: INK, lw: 5 }); shape(q, rrect(LX - 74, 372, 148, 22, 8), '#8d86b8', { line: INK, lw: 5 });
    shape(q, smooth([[LX - 64, 268], [LX, 196], [LX + 64, 268]], true, .09), '#e08d86', { line: INK, lw: 5 }); glow(q, LX, 178, 150, '#ffe38a', .4 + .4 * beam); shape(q, star(LX, 178, 34, .06 * wob(t, .4), .54), '#ffe27a', { line: '#a0722a', lw: 4.5 }); glow(q, LX, LY + 14, 240, '#fff0b8', .8 * beam); q.fillStyle = '#fffdf0'; q.globalAlpha = beam; q.fill(star(LX, LY + 14, 26, t * .8, .5)); q.globalAlpha = 1;
  });
  cam(ctx, c, 1, q => {
    q.drawImage(cached('s4cliff', () => layer(2400, 420, cliff)), -200, 800);
    const lx = lerp(676, 516, hand), ly = lerp(600, 706, hand), mt = hold(t, .7, 2.5, .6, .7), wave = hold(t, 3.2, 5.6, .4, .4);
    const che = { who: 'che', x: 902, y: 936, s: 1.3, t: T, wind: .4, turn: lerp(-.55, .45, look), tilt: lerp(-.06, .04, look) - .05 * hold(t, 6.6, 9.4), lean: lerp(-.035 * (1 - hand), 0, look), nod: lerp(.45 * (1 - hand), -.15, look) + nodT('che', T),
      eye: { open: blink('che', T), gx: lerp(-.6, .8, look), gy: lerp(.4 * (1 - hand), -.4, look), happy: hold(t, 3.4, 4.6, .15, .2) > .5 || (hold(t, 6.4, 6.95, .1, .1) > .5) ? 1 : 0 }, blush: .45 + .3 * hand, mouth: act('che', T, { smile: .9 }) };
    const up = seg(t, 2.6, 3.2); const man = { who: 'man', x: 584, y: 938, s: 1.3, t: T, wind: .5, turn: lerp(.5, .55, look), tilt: lerp(.05, .12, hand), lean: .03 * hand, nod: lerp(.5, -.05, Math.max(up, look)) + nodT('man', T),
      eye: { open: blink('man', T), gx: .55, gy: lerp(.55, -.35, up), wide: 2.4 * hold(t, 2.2, 3.4, .3, .4), happy: hold(t, 6.8, 8.8, .2, .3) > .5 ? 1 : 0 }, brow: hold(t, 2.2, 3.6), blush: .7 + .35 * hand, mouth: act('man', T, { smile: .9, open: .35 * hold(t, 2.3, 3.0, .2, .3) }) };
    // 先一起捧灯点亮，再牵手
    man.hands = { L: mix2([lx - 40, ly + 76], [lx + 2, ly - 16], hand), R: mix2([lx + 16, ly + 104], [750, 754], hand) }; man.bend = { L: lerp(-1, 1, hand) || .1, R: 1 };
    che.hands = { L: mix2(mix2([806, 924], [lx + 74, ly + 40], mt), [738, 754], hand) }; che.bend = { L: 1, R: 1 }; che.reach = { L: 1 + .12 * mt + .16 * hand }; man.reach = { L: 1, R: 1 + .14 * hand };
    if (wave > .01) { che.hands.R = mix2([981, 934], [1062 + 24 * Math.sin(t * 8) * wave, 590], wave); che.bend.R = lerp(1, -1, wave) || .1; }
    glow(q, lx, ly + 50, 520, '#ffc766', .5 * on); shadow(q, che.x, 938, 130, .4, '#141c40'); shadow(q, man.x, 940, 130, .4, '#141c40');
    if (on > 0) { q.save(); q.globalAlpha = on; q.translate(lx, 930); q.scale(1, .22); q.fillStyle = rad(q, 0, 0, 460, [[0, 'rgba(255,205,110,.55)'], [1, 'rgba(255,205,110,0)']]); q.fillRect(-460, -460, 920, 920); q.restore(); }
    const lamp = (z, R) => rad(z, lx - c.x, ly + 50, R, [[0, 'rgba(255,214,130,.95)'], [.4, 'rgba(255,180,95,.45)'], [1, 'rgba(255,180,100,0)']]);
    lit(q, g => { body(g, che); arm(g, che, 'R'); head(g, che); body(g, man); head(g, man); }, [[.8, '#c3c3f0', 'multiply'], [.95 * on, z => lamp(z, 640), 'soft-light'], [.07 * on, z => lamp(z, 420), 'screen'], [.7 * beam * (.4 + .6 * Math.max(0, ang)), z => lin(z, 400, 0, 1100, 0, [[0, 'rgba(255,240,190,0)'], [1, 'rgba(255,240,190,.9)']]), 'soft-light']]);
    const hands = () => lit(q, g => { arm(g, man, 'R'); arm(g, che, 'L'); arm(g, man, 'L'); }, [[.8, '#c3c3f0', 'multiply'], [.95 * on, z => lamp(z, 640), 'soft-light'], [.07 * on, z => lamp(z, 420), 'screen']]);
    hands(); P.lantern(q, lx, ly, lerp(1.45, 1.2, hand), on, t, .05 * wob(t, .5), .3);
    if (mt > .3 && t < 3) { const h = che.hands.L, a = clamp((mt - .3) * 2); glow(q, h[0] - 32, h[1] - 16, 70, '#fff0b0', .8 * a); q.save(); q.globalAlpha = a; shape(q, star(h[0] - 32, h[1] - 16, 13, t * 2), '#ffe98f', { line: '#d9a13c', lw: 2.4 }); q.restore(); }
    const r = rng(31); for (let i = 0; i < 24; i++) { // 萤火虫循着光回来
      const sx = r() * 2000 - 100, sy = 80 + r() * 640, rr = 90 + 200 * r(), k = seg(t, 2.4 + r() * 1.4, 5 + r() * 2), a = t * (.5 + .5 * r()) * (i % 2 ? 1 : -1) + i, o = [lx + 60 + Math.cos(a) * rr * 1.5, ly - 10 + Math.sin(a * 1.3) * rr * .85 - 60 * hand], p = mix2([sx + 60 * wob(t, .15, i), sy + 40 * wob(t, .2, i * 2)], o, k); P.firefly(q, p[0], p[1], .8 + .5 * (i % 3) / 2, t, i);
    }
    // 团团追光点
    const spot = u => 1290 + 150 * wob(u, .23) + 40 * Math.sin(u * 1.9), sx = spot(t) + 60, cx = spot(t - .35) - 60, pounce = Math.max(0, Math.sin(t * 3.1)) ** 3; q.save(); q.globalCompositeOperation = 'lighter'; q.globalAlpha = on; q.translate(sx, 962); q.scale(1, .3); q.fillStyle = rad(q, 0, 0, 78, [[0, 'rgba(255,240,170,.95)'], [.6, 'rgba(255,225,140,.5)'], [1, 'rgba(255,225,140,0)']]); q.fillRect(-80, -80, 160, 160); q.restore();
    shadow(q, cx, 966, 90, .35, '#141c40'); lit(q, g => cat(g, { x: cx, y: 962 - 40 * pounce, s: 1.08, dir: 1, pose: 'run', ph: t * 9, t: T, look: .8, rot: .1 - .22 * pounce }), [[.75, '#93a1e4', 'multiply'], [.5 * on, '#ffd782', 'soft-light']]);
  });
  cam(ctx, c, 1.6, q => q.drawImage(cached('s4fg', () => layer(2300, 460, grass)), -200, 740));
  for (let i = 0; i < 6; i++) P.firefly(ctx, 200 + i * 320 + 90 * wob(t, .12, i), 800 + 110 * wob(t, .17, i * 3), 1.7, t, i + 40);
}
