#!/usr/bin/env python3
"""Build the 4096x2160 总预览图 (contact sheet) from render/*.png.

Layout
  left  : large "hero" (replica 01) cropped to fill a 1536x2160 column
  right : grid of the remaining 9 thumbnails, 3 columns x 3 rows,
          each cell 853x720 - 1 px gutters drawn in a deep ink tone.

No text is drawn on the sheet: the sandbox has no CJK typeface, so labels live
in the accompanying markdown instead of baked pixels.
"""
from PIL import Image

import glob
import os

W, H = 4096, 2160
BG = (18, 20, 24)
GUTTER = 8
HERO_W = 1536


def cover(im, w, h):
    sw, sh = im.size
    scale = max(w / sw, h / sh)
    im = im.resize((round(sw * scale), round(sh * scale)), Image.LANCZOS)
    nw, nh = im.size
    left, top = (nw - w) // 2, (nh - h) // 2
    return im.crop((left, top, left + w, top + h))


def main():
    files = sorted(glob.glob("render/*_1728x3840.png"))
    if not files:
        raise SystemExit("no rendered replicas found - run render_replica.py first")

    hero = cover(Image.open(files[0]).convert("RGB"), HERO_W, H)

    rest = files[1:10]
    cols, rows = 3, 3
    area_w = W - HERO_W
    cell_w = (area_w - GUTTER * (cols + 1)) // cols
    cell_h = (H - GUTTER * (rows + 1)) // rows

    sheet = Image.new("RGB", (W, H), BG)
    sheet.paste(hero, (0, 0))

    idx = 0
    for r in range(rows):
        for c in range(cols):
            x = HERO_W + GUTTER + c * (cell_w + GUTTER)
            y = GUTTER + r * (cell_h + GUTTER)
            if idx < len(rest):
                tile = cover(Image.open(rest[idx]).convert("RGB"), cell_w, cell_h)
                sheet.paste(tile, (x, y))
            idx += 1

    os.makedirs("render", exist_ok=True)
    out = "render/总预览图_4096x2160.png"
    sheet.save(out, "PNG", optimize=True, compress_level=6)
    print("%s %dx%d %.2f MB" % (out, *sheet.size, os.path.getsize(out) / 1e6))


if __name__ == "__main__":
    main()
