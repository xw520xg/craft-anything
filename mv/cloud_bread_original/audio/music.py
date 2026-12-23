"""原创配乐《云朵出炉》：音乐盒 + 软钢琴 + 薄垫音，全部由代码合成；并完成对白闪避、混音。
用法: python music.py <voice_dir> <out_dir>
3/4 拍、90 BPM（每小节 2 秒）。1 秒弱起之后每 6 小节正好对应一幕，换幕与换和声重合。"""
import sys, json, os
import numpy as np, soundfile as sf
from scipy.signal import fftconvolve, butter, sosfilt, sosfiltfilt
SR, DUR = 48000, 75.0
N = int(SR * DUR); rs = np.random.default_rng(20251)
voice_dir, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def m(n):  # 'F#5' -> midi
    return 12 * (int(n[-1]) + 1) + NOTE[n[0]] + n.count('#') - n[1:].count('b')
hz = lambda k: 440 * 2 ** ((k - 69) / 12)

def box(k, v):      # 音乐盒：金属簧片的非谐泛音 + 拨齿声
    L = int(SR * 3.2); t = np.arange(L) / SR; f = hz(k); y = np.zeros(L)
    for r, a, d in ((1, 1, 1.05), (2.0, .16, .6), (3.01, .10, .32), (6.27, .13, .11), (9.4, .05, .05)):
        if f * r < 18000: y += a * np.sin(2 * np.pi * f * r * t + r) * np.exp(-t / (d * (880 / f) ** .35))
    y[:240] *= np.linspace(0, 1, 240); c = rs.normal(size=900) * np.exp(-np.arange(900) / 130) * .05; y[:900] += c
    return y * v * .30
def piano(k, v, dur):  # 软钢琴：带弦失谐与非谐性，低速度时更暗
    L = int(SR * (dur + 1.4)); t = np.arange(L) / SR; f = hz(k); y = np.zeros(L); B = 2.2e-4 * (f / 220) ** 1.2
    for n in range(1, 13):
        fn = f * n * np.sqrt(1 + B * n * n)
        if fn > 9000: break
        a = np.exp(-(n - 1) * (.62 - .12 * v)) * (.75 if n % 7 == 0 else 1); d = 2.6 * (220 / f) ** .45 / (1 + .35 * (n - 1))
        y += a * (.5 * np.sin(2 * np.pi * fn * .99975 * t) + .5 * np.sin(2 * np.pi * fn * 1.00025 * t + .4)) * (.7 * np.exp(-t / d) + .3 * np.exp(-t / (d * 2.6)))
    a = int(.007 * SR); y[:a] *= np.linspace(0, 1, a) ** 1.5; rel = np.clip((t - dur) / .5, 0, None); y *= np.exp(-rel * 2.2); y[-2000:] *= np.linspace(1, 0, 2000)
    return y * v * .30
def pad(ks, dur, v):
    L = int(SR * (dur + 1.2)); t = np.arange(L) / SR; y = np.zeros(L)
    for k in ks:
        for d in (-.004, 0, .0045): y += np.sin(2 * np.pi * hz(k) * (1 + d * .5) * t + rs.random() * 6) + .18 * np.sin(4 * np.pi * hz(k) * (1 + d * .4) * t)
    return y * np.clip(t / .9, 0, 1) ** 1.5 * np.clip((dur + 1.2 - t) / 1.2, 0, 1) ** 1.5 * v / len(ks) * .05

dry = np.zeros((N + SR * 6, 2))
def put(y, at, pan=0.):
    i = int(at * SR); j = min(len(dry), i + len(y)); y = y[:j - i]
    dry[i:j, 0] += y * np.cos((pan + 1) * np.pi / 4) * 1.414; dry[i:j, 1] += y * np.sin((pan + 1) * np.pi / 4) * 1.414

# 每小节：低音 | 钢琴分解三音 | 旋律 [(拍, 音)]
D, A7, Bm, G, Fs, Em = ['A3', 'D4', 'F#4'], ['G3', 'C#4', 'E4'], ['B3', 'D4', 'F#4'], ['G3', 'B3', 'D4'], ['A3', 'C#4', 'F#4'], ['G3', 'B3', 'E4']
Dadd, GM, Gm = ['A3', 'E4', 'F#4'], ['B3', 'D4', 'F#4'], ['G3', 'Bb3', 'D4']
BARS = [
 # 1 面包房：动机“上扬—轻落”
 ('D3', Dadd, [(0, 'F#5'), (1, 'A5'), (2, 'E5')]), ('C#3', A7, [(0, 'C#5'), (1.5, 'E5'), (2, 'A5')]), ('B2', Bm, [(0, 'F#5'), (2, 'D5')]),
 ('G2', GM, [(0, 'B4'), (1, 'D5'), (2, 'G5'), (2.5, 'F#5')]), ('E3', Em, [(0, 'G5'), (1, 'B5'), (1.5, 'A5'), (2, 'G5')]), ('A2', A7, [(0, 'E5'), (1, 'C#5'), (2, 'E5')]),
 # 2 彩虹桥：步行的八分音符
 ('D3', D, [(0, 'A5'), (.5, 'F#5'), (1, 'D5'), (2, 'F#5')]), ('F#2', Fs, [(0, 'E5'), (.5, 'F#5'), (1, 'A5'), (2, 'C#6')]), ('G2', G, [(0, 'B5'), (1, 'G5'), (1.5, 'A5'), (2, 'D5')]),
 ('G2', Gm, [(0, 'Bb5'), (1, 'G5'), (2, 'D5')]), ('F#2', D, [(0, 'A5'), (1, 'F#5'), (2, 'E5')]), ('A2', A7, [(0, 'E5'), (1, 'G5'), (2, 'F#5')]),
 # 3 小火车：摇晃、昏昏欲睡
 ('G2', GM, [(0, 'D5'), (1, 'B5'), (2, 'A5')]), ('F#2', D, [(0, 'F#5'), (1, 'A5'), (2, 'D5')]), ('E2', Em, [(0, 'E5'), (1, 'G5'), (2, 'F#5')]),
 ('A2', A7, [(0, 'C#5'), (2, 'E5')]), ('B2', Bm, [(0, 'D5'), (1, 'F#5')]), ('A2', D, [(0, 'A5'), (2, 'G5')]),
 # 4 灯塔：小调、留白，高音区像星星
 ('B2', Bm, [(0, 'F#6'), (1, 'D6')]), ('F#2', Fs, [(0, 'C#6'), (2, 'A5')]), ('G2', GM, [(0, 'B5'), (1, 'D6'), (2, 'F#6')]),
 ('D3', Dadd, [(0, 'E6'), (2, 'D6')]), ('E2', Em, [(0, 'B5'), (1, 'G5'), (2, 'E5')]), ('A2', A7, [(0, 'A5'), (1, 'C#6'), (2, 'E6')]),
 # 5 雪地：清脆跳音回到大调
 ('D3', D, [(0, 'F#6'), (.5, 'E6'), (1, 'D6'), (2, 'A5')]), ('C#3', A7, [(0, 'C#6'), (1, 'E6'), (2, 'A5')]), ('B2', Bm, [(0, 'D6'), (.5, 'C#6'), (1, 'B5'), (2, 'F#5')]),
 ('G2', G, [(0, 'G5'), (1, 'B5'), (2, 'D6')]), ('E2', Em, [(0, 'E6'), (1, 'D6'), (2, 'B5')]), ('A2', A7, [(0, 'C#6'), (1, 'B5'), (2, 'A5')]),
 # 6 樱花：动机高八度重现，终止
 ('D3', Dadd, [(0, 'F#5'), (1, 'A5'), (2, 'E5')]), ('F#2', Fs, [(0, 'A5'), (1, 'C#6'), (2, 'F#6')]), ('G2', GM, [(0, 'D6'), (1, 'B5'), (2, 'G5')]),
 ('G2', Gm, [(0, 'Bb5'), (1, 'D6'), (2, 'G5')]), ('F#2', D, [(0, 'F#6'), (1, 'E6'), (2, 'A5')]), ('A2', A7, [(0, 'G5'), (1, 'E5'), (2, 'C#5')]), ('D2', Dadd, [(0, 'D5'), (.75, 'A5'), (1.5, 'D6'), (2.25, 'F#6')]),
]
BT = 2 / 3
for i, n in enumerate(('A5', 'C#6', 'E6')): put(box(m(n), .5 + .1 * i), .33 * i + .02, .1 * i)
for i, (bass, ch, mel) in enumerate(BARS):
    t0 = 1 + 2 * i; sc = min(5, i // 6); full = [.75, .9, .8, .55, .85, 1][sc]; j = lambda: rs.normal() * .006
    put(piano(m(bass), .75 * full, 1.95), t0 + .008 + j(), -.25); put(pad([m(c) for c in ch] + [m(bass) + 12], 2.0, 1.0 + .5 * (sc in (3, 5))), t0 - .15 if i else t0)
    seq = [ch[0], ch[1], ch[2], ch[1], ch[2]] if sc != 3 else [ch[1], ch[2]]
    for k, n in enumerate(seq): put(piano(m(n), (.42 + .08 * (k % 2 == 0)) * full * (1 + .06 * rs.normal()), .9), t0 + (k + 1) * (BT / 2 if sc != 3 else BT) + j(), -.1 + .07 * k)
    for b, n in mel: put(box(m(n), (.95 if b == 0 else .72) * (1 + .05 * rs.normal())), t0 + b * BT + j(), .22 + .12 * np.sin(m(n)))
    if sc in (1, 4, 5) and i < 36: put(box(m(mel[0][1]) - 12, .3), t0 + BT * 2.5, -.3)
# 混响：指数衰减噪声脉冲
L = int(SR * 2.4); t = np.arange(L) / SR; ir = rs.normal(size=(L, 2)) * np.exp(-t / .55)[:, None]; ir = sosfilt(butter(2, [250, 5200], 'band', fs=SR, output='sos'), ir, axis=0); ir[:int(.018 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0))
wet = np.stack([fftconvolve(dry[:, c], ir[:, c])[:len(dry)] for c in (0, 1)], 1); music = (dry + .30 * wet)[:N]; music /= np.abs(music).max()

# 极轻的环境声（同为合成）
amb = np.zeros((N, 2)); T = np.arange(N) / SR
def noise(lo, hi): return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), rs.normal(size=(N, 2)), axis=0)
def win(a, b, f=.8): return np.clip(np.minimum((T - a) / f, (b - T) / f), 0, 1)[:, None]
amb += noise(500, 2600) * win(13, 25) * (.010 + .003 * np.sin(2 * np.pi * .7 * T))[:, None]                                            # 溪水
amb += noise(120, 700) * win(25, 37) * (.022 * np.maximum(0, np.sin(2 * np.pi * 1.65 * T)) ** 6)[:, None]                             # 小火车
amb += noise(150, 1100) * win(37, 49) * (.016 * (.35 + .65 * np.sin(np.pi * T / 4.2) ** 2))[:, None]                                    # 海浪
def ping(at, ks, v, gap=.07):
    for i, k in enumerate(ks):
        y = box(m(k), v); a = int((at + i * gap) * SR); y = y[:N - a]; amb[a:a + len(y)] += y[:, None] * .5
ping(6.75, ['D6', 'F#6', 'A6', 'D7'], .5); ping(39.2, ['B6', 'F#7'], .35, .12); ping(70.5, ['A6', 'D7', 'F#7', 'A7'], .3, .09)

# 对白总线 + 闪避
lines = json.load(open(f'{voice_dir}/lines.json')); vo = np.zeros(N); act = np.zeros(N)
for l in lines:
    y, sr = sf.read(f"{voice_dir}/{l['id']}.wav"); assert sr == SR; y = y if y.ndim == 1 else y.mean(1)
    a = int(l['start'] * SR); vo[a:a + len(y)] += y; act[max(0, a - int(.25 * SR)):a + len(y) + int(.12 * SR)] = 1
act = sosfiltfilt(butter(1, 1.6, fs=SR, output='sos'), act).clip(0, 1); duck = 10 ** (-10.5 * act / 20)
rms = lambda x: np.sqrt(np.mean(x ** 2)); talk = np.abs(vo) > .02
vo *= 10 ** (-19 / 20) / rms(vo[talk]); music *= 10 ** (-22 / 20) / rms(music[SR * 2:SR * 70])
fade = np.cos(np.clip((T - 71.6) / 3.3, 0, 1) * np.pi / 2) ** 2
bed = music * (duck * fade)[:, None] + amb * (duck ** .6 * fade)[:, None]; vw = np.stack([fftconvolve(vo, ir[:, c])[:N] for c in (0, 1)], 1)
mix = bed + vo[:, None] + .055 * vw
g = 10 ** (4 / 20); mix = np.tanh(mix * g * .9) / .9 * .92; pk = np.abs(mix).max(); mix *= min(1, .89 / pk); mix[-int(.05 * SR):] *= np.linspace(1, 0, int(.05 * SR))[:, None]
sf.write(f'{out}/music.wav', music * .9 / np.abs(music).max(), SR, subtype='PCM_16'); sf.write(f'{out}/mix.wav', mix, SR, subtype='PCM_24')
rep = []
for l in lines:
    a, b = int(l['start'] * SR), int(l['end'] * SR); rep.append(20 * np.log10(rms(vo[a:b]) / rms(bed[a:b])))
print('对白/配乐 电平差 dB:', [round(float(x), 1) for x in rep]); print('peak', pk, 'mix rms dB', 20 * np.log10(rms(mix)))
q = int(SR * 5); print('每 5 秒 RMS dB:', [round(float(20 * np.log10(rms(mix[i:i + q]) + 1e-9)), 1) for i in range(0, N, q)])
