"""Finalize pipeline for 情侣头像-第一队-Q版金发 assets.

- Emoji: AI output (1024px) -> 4x super-resolution -> optional caption -> exact 4096x4096 PNG
- Chat background: raw 9:20 art -> resize -> exact 1728x3840 PNG

Caption style follows the round-5 reference (01-一起做饭.png):
warm brown rounded text with a thick white outer stroke, bottom centre.
"""
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_EMOJI = os.path.join(ROOT, "models", "ESPCN_x4.pb")
FONT_BOLD = os.path.join(ROOT, "assets", "fonts", "caption-subset.ttf")

BROWN = (108, 74, 56, 255)
WHITE = (255, 253, 250, 255)

_sr = None


def _superres(img_bgr, model=MODEL_EMOJI, scale=4):
    global _sr
    if _sr is None:
        _sr = cv2.dnn_superres.DnnSuperResImpl_create()
        _sr.readModel(model)
        _sr.setModel("espcn", scale)
    return _sr.upsample(img_bgr)


def upscale_bgr(img_bgr, target):
    """Super-resolve 4x, then high-quality resize to the exact target."""
    out = _superres(img_bgr)
    h, w = out.shape[:2]
    if (w, h) != target:
        out = cv2.resize(out, target, interpolation=cv2.INTER_AREA)
    return out


def add_caption(img: Image.Image, text: str, size_ratio=0.075) -> Image.Image:
    """Draw the caption near the bottom with a thick white halo (reference style)."""
    W, H = img.size
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    font_size = int(W * size_ratio)
    font = ImageFont.truetype(FONT_BOLD, font_size)
    # shrink to fit 84% width
    while True:
        bbox = font.getbbox(text)
        tw = bbox[2] - bbox[0]
        if tw <= W * 0.84 or font_size < 60:
            break
        font_size = int(font_size * 0.94)
        font = ImageFont.truetype(FONT_BOLD, font_size)
    bbox = font.getbbox(text)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (W - tw) / 2 - bbox[0]
    y = H * 0.905 - th - bbox[1]
    stroke = max(10, int(font_size * 0.135))
    ImageDraw.Draw(layer).text(
        (x, y), text, font=font, fill=BROWN,
        stroke_width=stroke, stroke_fill=WHITE,
    )
    # soft drop shadow under the halo for readability
    shadow = layer.split()[3].filter(__import__("PIL.ImageFilter", fromlist=["ImageFilter"]).GaussianBlur(6))
    shadow_img = Image.new("RGBA", (W, H), (90, 60, 45, 0))
    shadow_img.putalpha(shadow.point(lambda v: int(v * 0.35)))
    base = img.convert("RGBA")
    base.alpha_composite(shadow_img, (0, 8))
    base.alpha_composite(layer)
    return base.convert("RGB")


def finalize_emoji(src, dst, caption=None):
    img = cv2.imread(src, cv2.IMREAD_COLOR)
    out = upscale_bgr(img, (4096, 4096))
    # gentle edge-preserving polish so 4x upscale keeps crisp linework
    pil = Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB))
    if caption:
        pil = add_caption(pil, caption)
    pil.save(dst, format="PNG", optimize=True)
    return pil.size


def finalize_background(src, dst):
    img = cv2.imread(src, cv2.IMREAD_COLOR)
    h, w = img.shape[:2]
    target = (1728, 3840)
    new_w = int(round(h * target[0] / target[1]))
    x0 = max(0, (w - new_w) // 2)
    img = img[:, x0:x0 + new_w]
    out = upscale_bgr(img, target)
    Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB)).save(dst, format="PNG", optimize=True)
    return target


if __name__ == "__main__":
    import sys
    print(finalize_emoji(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None))
