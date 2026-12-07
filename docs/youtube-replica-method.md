# 油管视频复刻：已验证的方法（第一队）

本文件记录**已经跑通**的那条路，后续所有油管复刻都照这个来，不要再自己发明下载方案。

## 结论：不要直接下载 YouTube

GitHub Actions 的 runner 是数据中心 IP，YouTube 会拦：

| 尝试 | 结果 |
| --- | --- |
| `yt-dlp` 直连 runner | `Sign in to confirm you're not a bot` |
| 换一个 runner 重试 | `Video unavailable. This content isn't available.`（出口地区受限） |

`--cookies`、PO token、换 client、换 VPN 都只是把问题往后推；公共 cobalt 实例已经对 YouTube 关停，
自建实例的签名机制几天就过期。**这条路整体放弃**，仓库里的
`.github/workflows/fetch-youtube-original.yml` 因此改成只能手动触发，不会再自动跑。

## 可用的方法：拿作者自己放在描述里的文件

大量 4K 壁纸类频道的描述里带一条网盘直链（本次就是 Google Drive）。视频本体既不是
私有的、也不需要过 YouTube 的播放器，所以完全绕开了机器人校验。

```
视频描述 → drive.google.com/uc?export=download&id=<FILE_ID>
        → gdown <FILE_ID>
        → ffmpeg 切帧
```

复现步骤：

```bash
python -m pip install -U gdown
gdown --id 12XNYs6y2MzD5ekyGxJzrZ9F2h7nGa6fd -O 原片_9OHzW1ZPZnM_视频_3840x2160_12.5s.mp4
```

本次取到的文件：`10.mp4`，3840×2160，12.5 s，h264，60 fps，21,495,736 B，
md5 `d6cc63705b7bec55195a388e4825235d`。文件在 Google Drive 里用文件名的
`size` / `videoMediaMetadata` / `md5Checksum` 就能核对，不需要下载两次。

## 抽帧

**从 0–9 秒每隔 1 秒取一张，共 10 张**（第一队采用的口径，比"均匀分布"更好复现）：

```bash
for i in $(seq 0 9); do
  ffmpeg -y -ss "$i" -i 原片.mp4 -frames:v 1 -vsync 0 "原片_$(printf '%02d' $((i+1)))_关键帧_3840x2160_t${i}s.png"
done
```

每张 3840×2160。沙箱里没有系统 ffmpeg 时，用 `pip install imageio-ffmpeg` 拿自带二进制：

```python
import imageio_ffmpeg, subprocess
exe = imageio_ffmpeg.get_ffmpeg_exe()
```

## 复刻与交付

- 复刻 10 张，统一 1728×3840（9:20，竖版）。
- 总预览图 4096×2160，把 10 张平铺。
- Drive 四个文件夹：`油管复刻-<主题>-原片 / -复刻结果 / -总预览图 / -合集`。
- 原片文件夹里放：视频原片 + 10 张关键帧 + manifest。
- 合集里放全套副本，外加一份交付说明。

## 与别队并行时的注意事项

同一任务可能有两队在跑。文件夹名必须带队伍标识（如 `-第二队-`），不要覆盖对方结果。
本次 第二队 的成果全部落在 `油管复刻-SamuraiWarrior-第二队-*` 四个文件夹下。
