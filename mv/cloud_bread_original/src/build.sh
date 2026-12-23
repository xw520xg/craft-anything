#!/usr/bin/env bash
# 一键出片：两路并行逐帧渲染 → H.264 → 拼接 → 混入音轨
# 用法: CB_WORK=<含 fonts/ 与 out/ 的工作目录> FFMPEG=<ffmpeg> bash src/build.sh
set -euo pipefail
cd "$(dirname "$0")/.."; : "${CB_WORK:?}" "${FFMPEG:=ffmpeg}"; O="$CB_WORK/out"; mkdir -p "$O"
part() { node src/render.mjs range "$1" "$2" | "$FFMPEG" -y -v error -f rawvideo -pix_fmt rgba -s 1920x1080 -r 30 -i - -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709" -c:v libx264 -preset medium -crf 19 -threads 2 -g 60 -colorspace bt709 -color_primaries bt709 -color_trc bt709 "$O/$3.mp4"; }
part 0 1110 p0 & A=$!; part 1110 2250 p1 & B=$!; wait $A; wait $B   # 分段点选在第 37 秒的云墙全遮处
printf "file '%s'\nfile '%s'\n" "$O/p0.mp4" "$O/p1.mp4" > "$O/parts.txt"
"$FFMPEG" -y -v error -f concat -safe 0 -i "$O/parts.txt" -i "$O/audio/mix.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -t 75 -movflags +faststart "$O/cloud_bread.mp4"
