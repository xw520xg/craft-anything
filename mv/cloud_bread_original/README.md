# 把云朵烤成面包

原创治愈恋爱短片（工作名）。1920×1080、30 fps、75 秒、2250 帧。所有画面由代码逐帧绘制，没有使用 AI 图像或图生视频。

| 文件 | 内容 |
|---|---|
| [剧本.md](剧本.md) | 完整剧本 |
| [分镜表.md](分镜表.md) | 分镜、镜头、视差层、粒子、转场 |
| [对白表.md](对白表.md) | 逐句文本、起止时间、声音设定 |
| [自检报告.md](自检报告.md) | 成片实测数据、原创性清单、已知瑕疵 |
| [contact_sheet.jpg](contact_sheet.jpg) | 每 2 秒一张关键帧 |
| `timeline.json` | 幕、对白、片尾字幕的唯一时间源 |
| `src/` | 绘图工具、角色骨架、道具、六幕场景、渲染器 |
| `audio/` | 对白合成（`tts.py`）、配乐与混音（`music.py`） |
| `verify.py` / `verify.json` | 成片解码自检脚本与结果 |

## 重新生成

需要 Node 22、Python 3.11、ffmpeg，以及一个工作目录 `$CB_WORK`：

- `$CB_WORK/fonts/`：`ZCOOLKuaiLe-Regular.ttf`、`LXGWWenKai-Medium.ttf`（均为 OFL 许可）
- `$CB_WORK/models/`：Kokoro-82M 的 fp32 ONNX、中文音色向量、faster-whisper small（用于回听检查）

```bash
npm install
pip install numpy scipy soundfile pillow imageio-ffmpeg onnxruntime "misaki[zh]" faster-whisper
python audio/tts.py   $CB_WORK/models    $CB_WORK/out/voice   # 12 句对白 + 嘴型包络
python audio/music.py $CB_WORK/out/voice $CB_WORK/out/audio   # 配乐、闪避、混音
CB_WORK=$CB_WORK FFMPEG=ffmpeg bash src/build.sh              # 渲染并封装
python verify.py $CB_WORK/out/cloud_bread.mp4 $CB_WORK/out/voice/lines.json $CB_WORK/out $CB_WORK/models/whisper
```

模型、字体和成片不放进仓库。
