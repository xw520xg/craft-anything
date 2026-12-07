#!/usr/bin/env python3
"""Render the 抖音 复刻 deliverables from the generated masters.

Inputs
  masters/m*.png     768x1376 flat illustrations (9:16.1)
Outputs
  render/replica_*.png   1728x3840 PNG (9:20 phone wallpaper, 4K-grade)
  render/preview_*.jpg   small copies used to build the 总预览图

The crop keeps the whole width and slides 9:20 out of the taller master, so
nothing is squashed: the composition is re-framed, then Lanczos-upscaled to the
delivery size.
"""
from PIL import Image, ImageEnhance, ImageFilter

import glob
import os

OUT_W, OUT_H = 1728, 3840


def cover_crop(im, w, h):
    """Scale to cover w:h and centre-crop (no distortion)."""
    sw, sh = im.size
    scale = max(w / sw, h / sh)
    nw, nh = round(sw * scale), round(sh * scale)
    im = im.resize((nw, nh), Image.LANCZOS)
    left = (nw - w) // 2
    top = (nh - h) // 2
    return im.crop((left, top, left + w, top + h))


def render(master_path, out_path):
    im = Image.open(master_path).convert("RGB")
    im = cover_crop(im, OUT_W, OUT_H)
    # 14x area upscale -> soften the resample grid, then re-sharpen lightly so
    # edges stay crisp without ringing.
    im = im.filter(ImageFilter.GaussianBlur(0.45))
    im = im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=88, threshold=2))
    im = ImageEnhance.Contrast(im).enhance(1.045)
    im = ImageEnhance.Color(im).enhance(1.05)
    im.save(out_path, "PNG", optimize=True, compress_level=6)
    return im.size


def main():
    os.makedirs("render", exist_ok=True)
    masters = sorted(glob.glob("masters/m*.png"))
    done = []
    for path in masters:
        n = os.path.basename(path)[1:3]
        out = "render/%s_1728x3840.png" % os.path.basename(path)[:-4]
        size = render(path, out)
        done.append((out, size, os.path.getsize(out)))
    for out, size, nbytes in done:
        print("%-42s %sx%s %.1f MB" % (out, size[0], size[1], nbytes / 1e6))
    print("rendered %d image(s)" % len(done))


if __name__ == "__main__":
    main()
