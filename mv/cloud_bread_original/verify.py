"""成片自检：python verify.py <mp4> <lines.json> <out_dir> [whisper_model_dir]
完整解码每一帧、测响度与电平、逐句回听识别，并生成每 2 秒一张关键帧的缩略图总览。"""
import sys, json, re, subprocess, os
import numpy as np, imageio_ffmpeg
from PIL import Image, ImageDraw
mp4, lj, out = sys.argv[1:4]; FF = imageio_ffmpeg.get_ffmpeg_exe(); R = {}
run = lambda *a: subprocess.run([FF, '-hide_banner', *a], capture_output=True)
info = run('-i', mp4).stderr.decode(); R['streams'] = [l.strip() for l in info.splitlines() if 'Stream #' in l or 'Duration' in l]
w, h, n, prev, still, dark, diffs, sheet = 320, 180, 0, None, 0, 0, [], []
p = subprocess.Popen([FF, '-v', 'error', '-i', mp4, '-an', '-fps_mode', 'passthrough', '-vf', f'scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
while True:
    b = p.stdout.read(w * h * 3)
    if len(b) < w * h * 3: break
    f = np.frombuffer(b, np.uint8).reshape(h, w, 3)
    if f.mean() < 12: dark += 1
    if prev is not None:
        d = float(np.abs(f.astype(int) - prev).mean()); diffs.append(d); still += d < .02
    if n % 60 == 0: sheet.append(f)
    prev = f.astype(int); n += 1
R['decode_errors'] = p.stderr.read().decode()[:500]; d = np.array(diffs)
R['video'] = dict(frames=n, black_frames=dark, frozen_frames=int(still), max_frame_diff=round(float(d.max()), 2), max_diff_at=round(float(d.argmax() + 1) / 30, 2), big_jumps_at=[round((i + 1) / 30, 2) for i in np.where(d > 14)[0]])
a = np.frombuffer(run('-v', 'error', '-i', mp4, '-vn', '-af', 'pan=mono|c0=.5*c0+.5*c1', '-ar', '16000', '-f', 'f32le', '-').stdout, np.float32); db = lambda x: round(float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)), 1)
e = run('-i', mp4, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-').stderr.decode(); s = e[e.rfind('Summary'):]
R['audio'] = dict(seconds=round(len(a) / 16000, 3), rms_db=db(a), peak=round(float(np.abs(a).max()), 3), silent_100ms_windows_before_fade=int(sum(np.sqrt(np.mean(a[i:i + 1600] ** 2)) < 1e-3 for i in range(16000, 71 * 16000, 1600))), rms_by_5s=[db(a[i:i + 80000]) for i in range(0, len(a) - 1000, 80000)], tail_100ms_db=db(a[-1600:]), integrated_LUFS=re.findall(r'I:\s+(-?[\d.]+)', s), true_peak=re.findall(r'Peak:\s+(-?[\d.]+)', s))
lines = json.load(open(lj)); R['lines'] = []
W = None
if len(sys.argv) > 4:
    from faster_whisper import WhisperModel; W = WhisperModel(sys.argv[4], device='cpu', compute_type='int8')
for l in lines:
    x = a[max(0, int((l['start'] - .25) * 16000)):int((l['end'] + .3) * 16000)]; r = dict(id=l['id'], who=l['who'], start=l['start'], end=round(l['end'], 3), text=l['text'], rms_db=db(x))
    if W: r['heard_in_final_mix'] = ''.join(q.text for q in W.transcribe(np.pad(x, 8000), language='zh', beam_size=5)[0])
    R['lines'].append(r)
c, tw, th = 5, 480, 270; rows = -(-len(sheet) // c); S = Image.new('RGB', (c * tw + 6 * (c + 1), rows * (th + 34) + 6), '#fff6e6'); dr = ImageDraw.Draw(S)
for i in range(len(sheet)):
    j = run('-v', 'error', '-ss', str(i * 2), '-i', mp4, '-frames:v', '1', '-vf', f'scale={tw}:{th}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-').stdout
    x, y = 6 + i % c * (tw + 6), 6 + i // c * (th + 34); S.paste(Image.frombytes('RGB', (tw, th), j), (x, y)); dr.text((x + 6, y + th + 6), f'{i * 2:02d}s   frame {i * 60}', fill='#8a5340', font_size=18)
S.save(f'{out}/contact_sheet.jpg', quality=92); json.dump(R, open(f'{out}/verify.json', 'w'), ensure_ascii=False, indent=1); print(json.dumps(R, ensure_ascii=False, indent=1))
