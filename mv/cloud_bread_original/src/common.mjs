// 对白驱动的嘴型、眨眼与表情叠加
import { clamp, lerp } from './engine.mjs';
let LINES = []; export let TL = null;
export function setData(lines, tl) { LINES = lines; TL = tl; }
const NAME = { man: '小满', che: '阿澈' };
// 返回 0..1：当前帧该角色语音包络（嘴型开合）
export function talk(who, T) {
  for (const l of LINES) if (l.who === NAME[who] && T >= l.start && T < l.end) {
    const f = (T - l.start) * 30, i = Math.floor(f), m = l.mouth;
    return lerp(m[i] || 0, m[i + 1] || 0, f - i);
  }
  return 0;
}
const BL = { man: [.9, 3.7, 6.1, 9.4, 12.2, 12.55, 15.8, 19.1, 22.4], che: [1.7, 4.6, 7.9, 8.25, 11.3, 14.6, 17.9, 21.1, 24.3] };
export function blink(who, T) { const t = T % 25; let o = 1; for (const b of BL[who]) { const d = Math.abs(t - b); if (d < .13) o = Math.min(o, d / .13); } return o; }
export function act(who, T, m = {}) { const k = talk(who, T), o = clamp(k * .85); return { open: 0, smile: .75, ...m, ...(k > .02 ? { open: o, o: 0, chew: 0 } : {}) }; }
export const nodT = (who, T) => talk(who, T) * .28;
