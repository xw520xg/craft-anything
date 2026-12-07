"""Build the Round-3 contact sheet: 4096x2160 preview of all 10 images."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 4096, 2160
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(BASE, "assets", "fonts", "sarasa-gothic-sc-bold.ttf")
OUT = os.path.join(ROOT, "总预览图-第三轮-4096x2160.png")

BG_TOP, BG_BOT = (255, 249, 244), (255, 240, 233)
BROWN, SOFT, LINE, FOOT = (94, 64, 50), (154, 122, 108), (240, 216, 204), (182, 150, 136)

f_title = ImageFont.truetype(FONT, 104)
f_sub = ImageFont.truetype(FONT, 54)
f_cap = ImageFont.truetype(FONT, 64)
f_pill = ImageFont.truetype(FONT, 44)
f_side = ImageFont.truetype(FONT, 56)
f_side2 = ImageFont.truetype(FONT, 62)
f_foot = ImageFont.truetype(FONT, 42)


def centered(draw, cx, y, text, font, fill):
    bb = font.getbbox(text)
    draw.text((cx - (bb[2] - bb[0]) / 2 - bb[0], y), text, font=font, fill=fill)


def build():
    canvas = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(canvas)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t) for i in range(3)))

    def card(im, x, y, w, h, radius=44, border_w=14):
        # drop shadow
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle(
            [x - 6, y - 2, x + w + 2 * border_w + 6, y + h + 2 * border_w + 12],
            radius=radius + border_w + 10, fill=(150, 105, 90, 52))
        sh = sh.filter(ImageFilter.GaussianBlur(16))
        canvas.paste(Image.alpha_composite(canvas.convert("RGBA"), sh).convert("RGB"), (0, 0))
        tile = im.resize((w, h), Image.LANCZOS).convert("RGB")
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
        frame = Image.new("RGB", (w + 2 * border_w, h + 2 * border_w), (255, 255, 255))
        frame.paste(tile, (border_w, border_w), mask)
        canvas.paste(frame, (x, y))

    # ---------- header ----------
    d.text((128, 84), "情侣头像 · 第一队 Q版金发 · 第三轮", font=f_title, fill=BROWN)
    d.text((130, 208), "Round 3   全套 10 张  +  总预览图   |   聊天背景 1728×3840    表情包 4096×4096",
           font=f_sub, fill=SOFT)
    d.line([(128, 286), (W - 128, 286)], fill=LINE, width=4)

    TOP = 350
    # ---------- left column: chat background ----------
    bw, bh = 430, int(430 * 3840 / 1728)
    bx, by = 128, TOP + 26
    card(Image.open(os.path.join(ROOT, "deliverables", "01-聊天背景-深情对视-1728x3840.png")),
         bx, by, bw, bh, radius=48, border_w=15)
    cx = bx + (bw + 30) // 2
    centered(d, cx, by + bh + 58, "01 聊天背景", f_side, BROWN)
    centered(d, cx, by + bh + 134, "深情对视", f_side, BROWN)
    centered(d, cx, by + bh + 212, "1728×3840 · 9:20", f_pill, SOFT)

    # ---------- right: 5 x 2 grid of nine emoji ----------
    names = [
        ("01-一起听歌", "一起听歌"), ("02-深夜便利店", "深夜便利店"), ("03-一起逛超市", "一起逛超市"),
        ("04-海边看日落", "海边日落"), ("05-一起打雪仗", "一起打雪仗"), ("06-生日许愿", "生日许愿"),
        ("07-生气嘟嘴", "生气嘟嘴"), ("08-早晨拥抱", "早晨抱抱"), ("09-一起看烟花", "一起看烟花"),
    ]
    GAP = 52
    grid_x0 = bx + bw + 128
    avail_w = W - grid_x0 - 132
    col_w = (avail_w - 4 * GAP) // 5
    SQ = 600
    rows_y = [TOP + 26, TOP + 26 + SQ + 196]
    for i, (fname, cap) in enumerate(names):
        r, c = divmod(i, 5)
        x = grid_x0 + c * (col_w + GAP) + (col_w - SQ) // 2
        y = rows_y[r]
        card(Image.open(os.path.join(ROOT, "deliverables", fname + ".png")), x, y, SQ, SQ,
             radius=40, border_w=13)
        centered(d, x + SQ // 2 + 7, y + SQ + 30, f"{i + 2:02d} {cap}", f_cap, BROWN)
        centered(d, x + SQ // 2 + 7, y + SQ + 106, "4096×4096", f_pill, SOFT)

    d.text((128, H - 74),
           "情侣头像-第一队-Q版金发-第三轮   ·   10 张图 + 总预览图   ·   角色 IP 与原片一致",
           font=f_foot, fill=FOOT)
    canvas.save(OUT, optimize=True)
    return canvas.size, os.path.getsize(OUT)


if __name__ == "__main__":
    from PIL import Image as I
    size, nbytes = build()
    print(size, round(nbytes / 1e6, 1), "MB")
    I.open(OUT).resize((1400, 738), I.LANCZOS).save("/tmp/preview_r3c.png")
