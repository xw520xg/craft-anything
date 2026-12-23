// 逐帧渲染：
//   node render.mjs still <秒,秒,..> <输出前缀>      抽查静帧
//   node render.mjs range <起始帧> <结束帧>          RGBA 原始帧写到 stdout，交给 ffmpeg 编码
import { createCanvas, W, H, FPS, lin, rad, cloud, clamp, io, rng, glow, rgba, ell, rrect, layer, cached, star } from './engine.mjs';
import { GlobalFonts } from '@napi-rs/canvas'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
import { setData } from './common.mjs';
import { s1 } from './scene1.mjs'; import { s2 } from './scene2.mjs'; import { s3 } from './scene3.mjs'; import { s4 } from './scene4.mjs'; import { s5 } from './scene5.mjs'; import { s6 } from './scene6.mjs';
const here = path.dirname(fileURLToPath(import.meta.url)), WORK = process.env.CB_WORK || path.join(here, '../work');
GlobalFonts.registerFromPath(path.join(WORK, 'fonts/ZCOOLKuaiLe-Regular.ttf'), 'KuaiLe'); GlobalFonts.registerFromPath(path.join(WORK, 'fonts/LXGWWenKai-Medium.ttf'), 'WenKai');
const TL = JSON.parse(fs.readFileSync(path.join(here, '../timeline.json'))), LINES = JSON.parse(fs.readFileSync(path.join(WORK, 'out/voice/lines.json')));
for (const l of LINES) { const n = TL.lines.find(k => k.id === l.id); l.end += n.at - l.start; l.start = n.at; } setData(LINES, TL);
const S = [s1, s2, s3, s4, s5, s6], cv = createCanvas(W, H), ctx = cv.getContext('2d');
const HALF = .7, TR = [{ B: 13, k: 'cloud', top: '#ffffff', bot: '#d4e2f0' }, { B: 25, k: 'glow', c: '#fff3c0' }, { B: 37, k: 'cloud', top: '#ffe3cf', bot: '#8f8fc4' }, { B: 49, k: 'glow', c: '#f4f2ff' }, { B: 61, k: 'cloud', top: '#ffffff', bot: '#ffd3de' }];

function transition(T) {
  for (const [i, x] of TR.entries()) {
    const u = (T - x.B + HALF) / (2 * HALF); if (u <= 0 || u >= 1) continue; const r = rng(i + 40);
    if (x.k === 'cloud') { // 云墙自下而上漫过，切换点全遮
      const e = .5 * u + .5 * io(u), h = H + 560, y0 = H + 160 - e * (H + 160 + h + 160); ctx.fillStyle = lin(ctx, 0, y0, 0, y0 + h, [[0, x.top], [1, x.bot]]); ctx.fillRect(0, y0 + 60, W, h - 120);
      for (let j = 0; j < 7; j++) for (let k = 0; k < 6; k++) cloud(ctx, (k + .5 * (j % 2)) * 380 + 30 * Math.sin(T * 1.5 + k + j), y0 + 60 + j / 6 * (h - 60), 2.1 + r() * .5, { seed: j * 7 + k + 1, top: x.top, bot: x.bot });
      for (let k = 0; k < 14; k++) { const X = r() * W, Y = y0 - 60 + r() * (h + 160); glow(ctx, X, Y, 50, '#ffe79c', .7); ctx.fillStyle = '#fff3c2'; ctx.fill(star(X, Y, 14 + 8 * r(), T * 2 + k)); }
    } else { // 光晕漫开
      const a = Math.sin(Math.PI * u), b = clamp(1.25 * (1 - Math.abs(u * 2 - 1) ** 1.7)); ctx.fillStyle = rgba(x.c, b); ctx.fillRect(0, 0, W, H);
      for (let k = 0; k < 26; k++) { const R = 60 + 190 * r(), X = r() * W, Y = r() * H - 90 * u; glow(ctx, X, Y, R * (.6 + u), k % 2 ? '#ffffff' : '#ffe1a6', .55 * a); }
    }
  }
}
function subtitle(T) {
  for (const l of LINES) {
    const e = io(clamp((T - l.start + .12) / .28) * clamp((l.end + .35 - T) / .3)); if (e <= 0) continue; const girl = l.who === '小满', y = 1014 + 8 * (1 - e);
    ctx.save(); ctx.globalAlpha = e; ctx.textBaseline = 'middle'; ctx.textAlign = 'left'; ctx.lineJoin = 'round';
    ctx.font = '50px WenKai'; const w = ctx.measureText(l.text).width; ctx.font = '32px WenKai'; const nw = ctx.measureText(l.who).width + 34, x0 = 960 - (w + nw + 18) / 2;
    ctx.filter = 'blur(14px)'; ctx.fillStyle = 'rgba(70,42,38,.3)'; ctx.fill(rrect(x0 - 26, y - 34, w + nw + 70, 68, 34)); ctx.filter = 'none';
    ctx.fillStyle = girl ? '#a6e8cd' : '#f0c08c'; ctx.fill(rrect(x0, y - 22, nw, 44, 22)); ctx.strokeStyle = 'rgba(255,255,255,.9)'; ctx.lineWidth = 3; ctx.stroke(rrect(x0, y - 22, nw, 44, 22)); ctx.fillStyle = girl ? '#2f6b57' : '#6d3f22'; ctx.fillText(l.who, x0 + 17, y + 1);
    ctx.font = '50px WenKai'; ctx.strokeStyle = 'rgba(92,54,44,.92)'; ctx.lineWidth = 9; ctx.strokeText(l.text, x0 + nw + 18, y); ctx.fillStyle = '#fffdf5'; ctx.fillText(l.text, x0 + nw + 18, y); ctx.restore();
  }
}
// 水彩纸纹理
const paper = () => cached('paper', () => layer(W, H, g => {
  const im = g.createImageData(W, H), r = rng(99), d = im.data;
  for (let i = 0; i < W * H; i++) { const x = i % W, y = (i / W) | 0, v = r() * 26 + 9 * Math.sin(x * .35 + 3 * Math.sin(y * .11)) * Math.sin(y * .31 + 2 * Math.sin(x * .07)) - 13; d[i * 4] = d[i * 4 + 1] = d[i * 4 + 2] = v > 0 ? 255 : 90; d[i * 4 + 3] = Math.abs(v) * .85; }
  g.putImageData(im, 0, 0);
}));
export function frame(f) {
  const T = f / FPS, i = TL.scenes.findIndex(s => T < s.end), sc = TL.scenes[i];
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over'; ctx.filter = 'none'; ctx.fillStyle = '#fff6e6'; ctx.fillRect(0, 0, W, H);
  ctx.save(); S[i](ctx, T - sc.start, T); ctx.restore(); transition(T);
  ctx.fillStyle = rad(ctx, W / 2, H / 2, 1180, [[0, 'rgba(90,50,40,0)'], [.62, 'rgba(90,50,40,0)'], [1, 'rgba(80,44,44,.24)']]); ctx.fillRect(0, 0, W, H); ctx.drawImage(paper(), 0, 0);
  subtitle(T);
  const a = Math.max(1 - io((T + .5) / 1.4), io((T - 74.35) / .6)); if (a > 0) { ctx.fillStyle = rgba('#fff6e6', a); ctx.fillRect(0, 0, W, H); }
}
const [, , mode, a, b] = process.argv;
if (mode === 'still') for (const t of a.split(',')) { frame(Math.round(+t * FPS)); fs.writeFileSync(`${b}_${(+t).toFixed(2).padStart(5, '0')}.jpg`, cv.toBuffer('image/jpeg', 88)); }
else if (mode === 'range') for (let f = +a; f < +b; f++) { frame(f); if (!process.stdout.write(Buffer.from(cv.data()))) await new Promise(r => process.stdout.once('drain', r)); }
