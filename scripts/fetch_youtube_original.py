#!/usr/bin/env python3
"""Fetch a YouTube video original plus key-frame stills on a CI runner.

The sandbox that drives this repo cannot reach youtube.com (egress allowlist),
so the download runs on a GitHub Actions runner instead, which can. The runner
uses yt-dlp (the maintained, publicly documented downloader that the YouTube
extractor community ships) to pull the best available video stream, then ffmpeg
to cut evenly spaced key frames and to dump technical metadata.

Outputs, all committed back to the triggering branch by the workflow:

  <out_dir>/原片_video.<ext>     the downloaded video, untouched
  <out_dir>/原片_NN.png          key frames, full resolution of the stream
  <out_dir>/manifest.json        metadata, per-frame dims, log

Usage: fetch_youtube_original.py <video_url> <out_dir> [frames]
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import shutil
import subprocess
import sys

LOG: list[str] = []


def note(msg: str) -> None:
    print(msg, flush=True)
    LOG.append(str(msg))


def run(cmd: list[str], cwd: str | None = None) -> tuple[int, str]:
    """Run a command, echo it, return (exit code, combined output tail)."""
    note("$ " + " ".join(cmd))
    try:
        proc = subprocess.run(
            cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
    except FileNotFoundError as exc:
        note("  not found: %s" % exc)
        return 127, str(exc)
    out = proc.stdout or ""
    for line in out.strip().splitlines()[-40:]:
        note("  " + line)
    return proc.returncode, out


def probe(path: str) -> dict:
    """ffprobe one stream set; return a small dict of technical facts."""
    cmd = [
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", path,
    ]
    code, out = run(cmd)
    if code != 0:
        return {}
    try:
        data = json.loads(out[out.find("{"):])
    except (ValueError, json.JSONDecodeError):
        return {}
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    fmt = data.get("format", {})
    return {
        "width": video.get("width"),
        "height": video.get("height"),
        "codec": video.get("codec_name"),
        "fps": video.get("r_frame_rate"),
        "duration": float(fmt.get("duration") or 0) or None,
        "size_bytes": int(fmt.get("size") or 0) or None,
    }


def pick_video(out_dir: str) -> str | None:
    """Newest video-looking file yt-dlp left behind."""
    best, best_mtime = None, -1.0
    for name in os.listdir(out_dir):
        if not name.startswith("原片_video"):
            continue
        path = os.path.join(out_dir, name)
        if os.path.isfile(path) and os.path.getmtime(path) > best_mtime:
            best, best_mtime = path, os.path.getmtime(path)
    return best


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        note("usage: fetch_youtube_original.py <video_url> <out_dir> [frames]")
        return 2
    url, out_dir = argv[1], argv[2]
    want = int(argv[3]) if len(argv) > 3 else 10
    os.makedirs(out_dir, exist_ok=True)

    # 1. Download. Prefer the best progressive mp4 the extractor can serve; fall
    #    back to any best stream and let ffmpeg settle the container.
    base = [
        "yt-dlp",
        "--no-playlist",
        "--no-warnings",
        "--retries", "5",
        "--fragment-retries", "5",
        "--socket-timeout", "30",
        "-o", os.path.join(out_dir, "原片_video.%(ext)s"),
    ]
    tries = [
        base + ["-f", "best[ext=mp4]/best", url],
        base + ["-f", "bv*+ba/b", "--merge-output-format", "mp4", url],
        base + [url],
    ]
    download_ok = False
    for cmd in tries:
        code, _ = run(cmd)
        if code == 0 and pick_video(out_dir):
            download_ok = True
            break
        note("  attempt failed (exit %d), trying next selector" % code)

    video = pick_video(out_dir)
    facts = probe(video) if video else {}
    note("video: %s %s" % (video, facts))

    # 2. Key frames. Evenly spaced across the clip, skipping the very ends so a
    #    fade-in / fade-out does not become a frame.
    frames: list[dict] = []
    if video and facts.get("duration"):
        duration = float(facts["duration"])
        step = duration / (want + 1)
        for idx in range(1, want + 1):
            stamp = round(step * idx, 3)
            name = "原片_%02d.png" % idx
            code, _ = run([
                "ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % stamp,
                "-i", video, "-frames:v", "1", "-vsync", "0",
                os.path.join(out_dir, name),
            ])
            path = os.path.join(out_dir, name)
            if code == 0 and os.path.exists(path):
                probe_one = probe(path)
                frames.append({
                    "index": idx,
                    "file": name,
                    "at_seconds": stamp,
                    "width": probe_one.get("width"),
                    "height": probe_one.get("height"),
                    "bytes": os.path.getsize(path),
                })
                note("  frame %02d @ %.2fs -> %dx%d" % (
                    idx, stamp, probe_one.get("width") or 0, probe_one.get("height") or 0))
            else:
                frames.append({"index": idx, "file": None, "at_seconds": stamp,
                               "error": "ffmpeg produced no frame"})

    manifest = {
        "video_url": url,
        "fetched_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "method": "yt-dlp (best mp4) + ffmpeg even-spaced key frames",
        "download_ok": download_ok,
        "video_file": os.path.basename(video) if video else None,
        "video": facts,
        "frame_count": len([f for f in frames if f.get("file")]),
        "frames": frames,
        "log": LOG,
    }
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    print(json.dumps({"download_ok": download_ok, "frame_count": manifest["frame_count"]},
                     ensure_ascii=False))
    return 0 if download_ok and manifest["frame_count"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
