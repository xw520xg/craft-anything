"""Generic contact sheet builder for the 情侣头像 batches.

Usage:
    python3 tools/make_preview.py --round 1

Every round must ship a 4096x2160 contact sheet named
`总预览图-第<N>轮-4096x2160.png` in that round's own folder on Drive.
"""
import argparse
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # couple-avatars-batch1
FONT = os.path.join(BASE, "assets", "fonts", "sarasa-gothic-sc-bold.ttf")

W, H = 4096, 2160
BG_TOP, BG_BOT = (255, 249, 244), (255, 240, 233)
BROWN, SOFT, LINE, FOOT = (94, 64, 50), (154, 122, 108), (240, 216, 204), (182, 150, 136)

CN_NUM = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六", 7: "七", 8: "八", 9: "九", 10: "十"}

# round -> (dir, background file, (bg label lines), [(emoji file, caption), ...], header note)
ROUNDS = {
    1: dict(
        folder=".",
        out="总预览图-第一轮-4096x2160.png",
        bg=("deliverables/聊天背景-共用-1728x3840.png", ["共用背景", "1728×3840 · 9:20"]),
        items=[
            ("01-一起喝奶茶", "一起喝奶茶"), ("02-雨天共伞", "雨天共伞"),
            ("03-一起打游戏", "一起打游戏"), ("04-一起做饭", "一起做饭"),
            ("05-一起看电影", "一起看电影"), ("06-公园野餐", "公园野餐"),
            ("07-晚安抱抱", "晚安抱抱"), ("08-贴贴", "贴贴"),
        ],
        note="全套 9 张（背景 1 + 表情包 8）",
    ),
    3: dict(
        folder="round3",
        out="总预览图-第三轮-4096x2160.png",
        bg=("deliverables/01-聊天背景-深情对视-1728x3840.png", ["深情对视", "1728×3840 · 9:20"]),
        items=[
            ("01-一起听歌", "一起听歌"), ("02-深夜便利店", "深夜便利店"),
            ("03-一起逛超市", "一起逛超市"), ("04-海边看日落", "海边日落"),
            ("05-一起打雪仗", "一起打雪仗"), ("06-生日许愿", "生日许愿"),
            ("07-生气嘟嘴", "生气嘟嘴"), ("08-早晨拥抱", "早晨抱抱"),
            ("09-一起看烟花", "一起看烟花"),
        ],
        note="全套 10 张（背景 1 + 表情包 9）",
    ),
}


def build(round_no: int):
    cfg = ROUNDS[round_no]
    root = os.path.join(BASE, cfg["folder"])
    n = len(cfg["items"])
    cols = 5 if n == 9 else 4
    rows = (n + cols - 1) // cols

    canvas = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(canvas)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)],
               fill=tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t) for i in range(3)))

    f_title = ImageFont.truetype(FONT, 104)
    f_sub = ImageFont.truetype(FONT, 54)
    f_cap = ImageFont.truetype(FONT, 64 if cols == 5 else 72)
    f_pill = ImageFont.truetype(FONT, 44 if cols == 5 else 48)
    f_side = ImageFont.truetype(FONT, 56)
    f_foot = ImageFont.truetype(FONT, 42)

    def centered(cx, y, text, font, fill):
        bb = font.getbbox(text)
        d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], y), text, font=font, fill=fill)

    def card(im, x, y, w, h, radius=44, border_w=14):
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

    # header
    d.text((128, 84), f"情侣头像 · 第一队 Q版金发 · 第{CN_NUM[round_no]}轮", font=f_title, fill=BROWN)
    d.text((130, 208), f"Round {round_no}   {cfg['note']}   +   总预览图   |   "
                       f"聊天背景 1728×3840    表情包 4096×4096", font=f_sub, fill=SOFT)
    d.line([(128, 286), (W - 128, 286)], fill=LINE, width=4)

    TOP = 350
    bw = 430
    bh = int(bw * 3840 / 1728)
    bx, by = 128, TOP + 26
    card(Image.open(os.path.join(root, cfg["bg"][0])), bx, by, bw, bh, radius=48, border_w=15)
    cx = bx + (bw + 30) // 2
    centered(cx, by + bh + 58, "01 聊天背景", f_side, BROWN)
    centered(cx, by + bh + 134, cfg["bg"][1][0], f_side, BROWN)
    centered(cx, by + bh + 212, cfg["bg"][1][1], f_pill, SOFT)

    GAP = 52
    grid_x0 = bx + bw + 128
    avail_w = W - grid_x0 - 132
    col_w = (avail_w - (cols - 1) * GAP) // cols
    SQ = 600 if cols == 5 else 620
    row_gap = 196 if cols == 5 else 178
    total_h = rows * SQ + (rows - 1) * row_gap
    top = TOP + 26 + max(0, (1480 - total_h) // 2)

    for i, (fname, cap) in enumerate(cfg["items"]):
        r, c = divmod(i, cols)
        x = grid_x0 + c * (col_w + GAP) + (col_w - SQ) // 2
        y = top + r * (SQ + row_gap)
        card(Image.open(os.path.join(root, "deliverables", fname + ".png")), x, y, SQ, SQ,
             radius=40, border_w=13)
        centered(x + SQ // 2 + 7, y + SQ + 30, f"{i + 2:02d} {cap}", f_cap, BROWN)
        centered(x + SQ // 2 + 7, y + SQ + 106, "4096×4096", f_pill, SOFT)

    d.text((128, H - 74),
           f"情侣头像-第一队-Q版金发-第{CN_NUM[round_no]}轮   ·   {cfg['note']} + 总预览图   ·   角色 IP 与原片一致",
           font=f_foot, fill=FOOT)

    out = os.path.join(root, cfg["out"])
    canvas.save(out, optimize=True)
    return out, canvas.size, os.path.getsize(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, required=True, choices=sorted(ROUNDS))
    a = ap.parse_args()
    path, size, nbytes = build(a.round)
    print(path, size, round(nbytes / 1e6, 1), "MB")
    thumb = "/tmp/preview_r%d.png" % a.round
    Image.open(path).resize((1400, 738), Image.LANCZOS).save(thumb)
    print("thumb", thumb)
