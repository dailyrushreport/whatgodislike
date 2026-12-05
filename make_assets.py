#!/usr/bin/env python3
"""One-time brand assets: favicon, apple-touch icon, default social image (navy + gold)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).parent
F = Path("/usr/share/fonts/truetype/sand-box/google")
NAVY, NAVY2, GOLD, CREAM = (13, 22, 45), (24, 40, 76), (196, 172, 122), (243, 230, 200)

def grad(w, h):
    im = Image.new("RGB", (w, h))
    px = im.load()
    for y in range(h):
        t = y / (h - 1)
        c = tuple(int(NAVY[i] + (NAVY2[i] - NAVY[i]) * t) for i in range(3))
        for x in range(w):
            px[x, y] = c
    return im

def font(path, size, wght):
    f = ImageFont.truetype(str(path), size)
    f.set_variation_by_axes([wght])
    return f

def center(d, text, f, y, w, fill):
    b = d.textbbox((0, 0), text, font=f)
    d.text(((w - (b[2] - b[0])) / 2 - b[0], y), text, font=f, fill=fill)

def icon(size):
    im = grad(size, size)
    d = ImageDraw.Draw(im)
    cx = size / 2
    r = size * 0.36
    d.ellipse([cx - r, cx - r, cx + r, cx + r], outline=GOLD, width=max(2, size // 32))
    a = size * 0.19
    w = max(2, size // 22)
    d.line([cx, cx - a * 1.25, cx, cx + a * 1.25], fill=CREAM, width=w)
    d.line([cx - a * .8, cx - a * .35, cx + a * .8, cx - a * .35], fill=CREAM, width=w)
    return im

(ROOT / "assets").mkdir(exist_ok=True)
icon(512).resize((32, 32), Image.LANCZOS).save(ROOT / "favicon.ico", sizes=[(32, 32)])
icon(512).resize((180, 180), Image.LANCZOS).save(ROOT / "apple-touch-icon.png")
icon(512).save(ROOT / "assets" / "icon-512.png")

og = grad(1200, 630)
d = ImageDraw.Draw(og)
pf = F / "Playfair Display" / "PlayfairDisplay-VariableFont_wght.ttf"
lo = F / "Lora" / "Lora-Italic-VariableFont_wght.ttf"
sc = F / "Cormorant SC" / "CormorantSC-Regular.ttf"
center(d, "A  D A I L Y  I N V I T A T I O N", ImageFont.truetype(str(sc), 26), 128, 1200, GOLD)
center(d, "What God Is Like", font(pf, 110, 600), 190, 1200, CREAM)
d.line([560, 340, 640, 340], fill=GOLD, width=2)
center(d, "Look at Jesus, and you see the heart of God.", font(lo, 38, 400), 372, 1200, (222, 212, 188))
center(d, "@WhatGodIsLike", ImageFont.truetype(str(F / "Inter" / "Inter-VariableFont_opsz,wght.ttf"), 26), 520, 1200, GOLD)
og.save(ROOT / "assets" / "og-default.png", optimize=True)
print("assets done")
