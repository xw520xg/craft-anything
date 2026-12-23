"""原创双声线神经 TTS：Kokoro-82M（Apache-2.0）+ 音色向量混合。
小满 / 阿澈的音色 = 多个预设风格向量的加权平均，不对应任何单一预设或真人。
用法: python tts.py <models_dir> <out_dir>
  models_dir 需含 kokoro-fp32.onnx、kokoro-config.json、voices/*.bin、whisper/（可选，听写核对）
输出: 每句 wav(48k)、lines.json（精确起止时间 + 逐帧嘴型开合包络）"""
import json, sys, re, pathlib
import numpy as np, onnxruntime as ort, soundfile as sf
from scipy.signal import resample_poly, butter, sosfilt, sosfiltfilt
from misaki import zh

HERE = pathlib.Path(__file__).resolve().parent.parent
MODELS, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
TL = json.load(open(HERE / 'timeline.json'))
MIX = {'小满': {'zf_xiaoyi': .55, 'zf_xiaoxiao': .25, 'zf_xiaobei': .20},
       '阿澈': {'zm_yunxi': .70, 'zm_yunyang': .20, 'zm_yunxia': .10}}
# 变调/多音修正（三声连读、“一”变调、可可=kékě）
SANDHI = [('kʰɤ↓kʰɤ↓', 'kʰɤ↗kʰɤ↓'), ('kei↓ ni↓', 'kei↗ ni↓'), ('i→kʰou↓', 'i↘kʰou↓'),
          ('pʰə↓ŋ xau↓', 'pʰə↗ŋ xau↓'), ('i→ɕja↘', 'i↗ɕja↘')]
vocab = json.load(open(MODELS / 'kokoro-config.json'))['vocab']
sess = ort.InferenceSession(str(MODELS / 'kokoro-fp32.onnx'))
g2p = zh.ZHG2P()
vec = lambda n: np.fromfile(MODELS / 'voices' / f'{n}.bin', dtype=np.float32).reshape(-1, 1, 256)
STYLE = {w: sum(vec(k) * a for k, a in m.items()) for w, m in MIX.items()}

def synth(text, who, speed):
    ph, _ = g2p(text)
    for a, b in SANDHI: ph = ph.replace(a, b)
    ids = [vocab[c] for c in ph if c in vocab]
    w = sess.run(None, {'input_ids': np.array([[0] + ids + [0]], dtype=np.int64),
                        'style': STYLE[who][len(ids)], 'speed': np.array([speed], np.float32)})[0][0]
    assert not np.isnan(w).any()
    return w

def polish(w, who):
    """去静音边、去低频、少许空气感、轻压缩、统一响度"""
    env = np.convolve(np.abs(w), np.ones(480) / 480, 'same')
    on = np.where(env > .012)[0]
    w = w[max(0, on[0] - 960): min(len(w), on[-1] + 2400)]
    w = resample_poly(w, 2, 1).astype(np.float64)
    w = sosfilt(butter(2, 130 if who == '小满' else 75, 'high', fs=48000, output='sos'), w)
    air = sosfilt(butter(1, 5000, 'high', fs=48000, output='sos'), w)
    w = w + .22 * air
    e = np.sqrt(np.maximum(sosfiltfilt(butter(1, 12, fs=48000, output='sos'), w ** 2), 1e-9))
    w = w * (np.maximum(e, .03) / .1) ** -.28
    f = 480; w[:f] *= np.linspace(0, 1, f); w[-4800:] *= np.linspace(1, 0, 4800) ** 1.5
    act = w[e > .02]
    return w * (.115 / np.sqrt((act ** 2).mean()))

lines = []
for L in TL['lines']:
    w = polish(synth(L['text'], L['who'], L['speed']), L['who'])
    sf.write(OUT / f"{L['id']}.wav", w, 48000)
    n = 1600  # 每视频帧样本数
    env = np.array([np.sqrt((w[i:i + n] ** 2).mean()) for i in range(0, len(w), n)])
    env = np.clip(env / np.percentile(env, 92), 0, 1) ** .8
    env[env < .16] = 0
    lines.append({**L, 'start': L['at'], 'end': round(L['at'] + len(w) / 48000, 3), 'mouth': [round(float(x), 3) for x in env]})
json.dump(lines, open(OUT / 'lines.json', 'w'), ensure_ascii=False)
asr = None
if (MODELS / 'whisper').exists():
    from faster_whisper import WhisperModel
    asr = WhisperModel(str(MODELS / 'whisper'), compute_type='int8')
for L in lines:
    t = ''
    if asr:
        x = sf.read(OUT / f"{L['id']}.wav")[0]
        t = ''.join(s.text for s in asr.transcribe(resample_poly(x, 1, 3).astype('float32'), language='zh')[0])
    print(L['id'], L['who'], L['start'], '->', L['end'], L['text'], '| ASR:', t)
