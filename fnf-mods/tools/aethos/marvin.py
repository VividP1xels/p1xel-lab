"""Marvin, the player: a plain grey box until his real sprites arrive.
(Art 16, the red and white Marvin, is reserved for phase 3. Don't use it here.)"""
import os
from PIL import Image, ImageDraw, ImageFont
W, H = 300, 440
POSES = {"idle": "", "left": "LEFT", "down": "DOWN", "up": "UP", "right": "RIGHT", "miss": "MISS", "dead": "DEAD"}


def font(n):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", n)


def build(png, xml, icon):
    S = Image.new("RGBA", ((W + 2) * len(POSES), H))
    X = ['<?xml version="1.0" encoding="utf-8"?>', f'<TextureAtlas imagePath="{os.path.basename(png)}">']
    for i, (k, label) in enumerate(POSES.items()):
        c = Image.new("RGBA", (W, H))
        d = ImageDraw.Draw(c)
        d.rectangle((3, 3, W - 4, H - 4), fill="#5a5a5a" if k in ("miss", "dead") else "#8c8c8c", outline="#000", width=6)
        d.text((W / 2, 150), "MARVIN", font=font(50), fill="#fff", anchor="mm")
        d.text((W / 2, 260), label, font=font(58), fill="#fff", anchor="mm")
        S.paste(c, (i * (W + 2), 0))
        X.append(f'\t<SubTexture name="{k}0000" x="{i * (W + 2)}" y="0" width="{W}" height="{H}"/>')
    S.save(png, optimize=True)
    with open(xml, "w") as f:
        f.write("\n".join(X + ["</TextureAtlas>"]))
    ic = Image.new("RGBA", (300, 150))
    d = ImageDraw.Draw(ic)
    for i, col in enumerate(("#8c8c8c", "#5a5a5a")):
        d.rectangle((i * 150 + 20, 20, i * 150 + 130, 130), fill=col, outline="#000", width=5)
        d.text((i * 150 + 75, 75), "M", font=font(66), fill="#fff", anchor="mm")
    ic.save(icon)
