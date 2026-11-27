# -*- coding: utf-8 -*-
"""生成《港区行动》Lamps 上架图标(1024 与 512)。

画面:夜色港区的集装箱堆场 + 龙门吊剪影,信号橙轮廓光,底部金属感标题。
用法: python -I tools/gen_icon.py <输出前缀>
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_DIR = r"C:\Windows\Fonts"


def F(name, size):
    for cand in (rf"{FONT_DIR}\{name}", rf"{FONT_DIR}\msyhbd.ttc", rf"{FONT_DIR}\simhei.ttf"):
        try:
            return ImageFont.truetype(cand, size)
        except Exception:
            continue
    return ImageFont.load_default()


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - t * (a[i] - b[i])) if False else (a[i] + (b[i] - a[i]) * t)) for i in range(3))


S = 1024
SIGNAL = (255, 179, 71)     # 游戏信号橙 #ffb347
SIGNAL_HOT = (255, 201, 119)
INK = (11, 13, 15)          # 游戏底色 #0b0d0f
STEEL = (141, 154, 163)


def title_layer(text, size_px, color, spacing=0.01):
    """金属渐变标题字,返回 (RGBA图层, bbox)。"""
    f = F("msyhbd.ttc", int(size_px))
    sp = max(1, int(size_px * spacing))
    # 量宽
    dummy = Image.new("RGBA", (8, 8))
    dd = ImageDraw.Draw(dummy)
    widths = [dd.textbbox((0, 0), ch, font=f)[2] for ch in text]
    total = sum(widths) + sp * (len(text) - 1)
    h0 = int(size_px * 1.3)
    layer = Image.new("RGBA", (total + 40, h0 + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x = 20
    for ch, cw in zip(text, widths):
        d.text((x, 20), ch, font=f, fill=color + (255,))
        x += cw + sp
    bbox = layer.getbbox()
    # 竖向金属渐变(亮 -> 暗)裁进字里
    mask = layer.split()[3].copy()
    grad = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    top = (255, 244, 214)
    bot = tuple(int(c * 0.82) for c in color)
    for y in range(bbox[1], bbox[3]):
        t = (y - bbox[1]) / max(1, (bbox[3] - bbox[1]))
        gd.line([(0, y), (layer.size[0], y)], fill=lerp(top, bot, t) + (255,))
    out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    out.paste(grad, (0, 0), mask)
    return out.crop(bbox), bbox


def main():
    prefix = sys.argv[1] if len(sys.argv) > 1 else "../.lamps-work/port-action-icon"
    im = Image.new("RGB", (S, S), INK)

    # ── 夜空渐变 ──
    d = ImageDraw.Draw(im)
    top = (18, 23, 31)
    mid = (30, 36, 46)
    for y in range(int(S * 0.62)):
        d.line([(0, y), (S, y)], fill=lerp(top, mid, y / (S * 0.62)))

    # ── 黎明天光(吊机后的亮色天幕, 让剪影立起来) ──
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([S * 0.52, S * 0.26, S * 1.02, S * 0.62], fill=(255, 170, 80, 235))
    gd.ellipse([S * 0.60, S * 0.32, S * 0.94, S * 0.56], fill=(255, 214, 150, 235))
    glow = glow.filter(ImageFilter.GaussianBlur(28))
    im = Image.alpha_composite(im.convert("RGBA"), glow).convert("RGB")
    d = ImageDraw.Draw(im)

    # ── 海平线 ──
    HZ = int(S * 0.58)
    d.line([(0, HZ), (S, HZ)], fill=(52, 60, 70), width=3)

    # ── 集装箱堆(左, 上色) ──
    def container(x, y, w, h, base, rim=True):
        d.rectangle([x, y, x + w, y + h], fill=base)
        for i in range(1, 6):
            gx = x + w * i / 6
            d.line([(gx, y + 2), (gx, y + h - 2)], fill=tuple(int(c * 0.66) for c in base), width=2)
        d.rectangle([x, y, x + w, y + h], outline=tuple(int(c * 0.5) for c in base), width=2)
        if rim:
            d.line([(x, y), (x + w, y)], fill=SIGNAL, width=4)
            d.line([(x, y), (x, y + h)], fill=SIGNAL_HOT, width=3)

    container(int(S * 0.02), HZ - 84, 250, 84, (43, 88, 96))     # 青蓝箱
    container(int(S * 0.02), HZ - 168, 250, 80, (36, 70, 80))
    container(int(S * 0.08), HZ - 244, 200, 74, (30, 56, 66))
    container(int(S * 0.40), HZ - 70, 250, 70, (122, 62, 30))    # 锈橙箱
    container(int(S * 0.40), HZ - 136, 250, 62, (96, 50, 26))

    # ── 龙门吊(右, 近黑剪影压在天光上) ──
    crane = (10, 13, 17)
    leg_w = 34
    d.polygon([(S * 0.72, HZ + 44), (S * 0.72 + leg_w, HZ + 44), (S * 0.745 + leg_w, S * 0.14), (S * 0.745, S * 0.14)], fill=crane)
    d.polygon([(S * 0.985 - leg_w, HZ + 44), (S * 0.985, HZ + 44), (S * 0.975, S * 0.14), (S * 0.975 - leg_w, S * 0.14)], fill=crane)
    # 支腿横撑
    d.rectangle([S * 0.72, S * 0.46, S * 0.985, S * 0.472], fill=crane)
    d.rectangle([S * 0.725, S * 0.30, S * 0.98, S * 0.312], fill=crane)
    # 主梁(带斜角)
    d.polygon([(S * 0.655, S * 0.205), (S * 1.0, S * 0.205), (S * 1.0, S * 0.145), (S * 0.70, S * 0.145)], fill=crane)
    # 梁上警示灯
    d.ellipse([S * 0.955, S * 0.105, S * 0.98, S * 0.13], fill=SIGNAL_HOT)
    # 吊索与吊具
    cable_x = int(S * 0.865)
    d.line([(cable_x, S * 0.20), (cable_x, S * 0.36)], fill=(30, 36, 44), width=4)
    d.rectangle([cable_x - 40, S * 0.36, cable_x + 40, S * 0.382], fill=(16, 20, 26))
    d.line([(cable_x - 40, S * 0.382), (cable_x + 40, S * 0.382)], fill=SIGNAL, width=4)

    # ── 前景水面反光 ──
    for i in range(14):
        y = HZ + 8 + i * 9
        w2 = int(S * (0.10 + 0.16 * ((i * 37) % 5) / 5))
        x2 = int(S * (0.12 + 0.05 * ((i * 53) % 7) / 7))
        d.line([(x2, y), (x2 + w2, y)], fill=(44, 54, 66), width=2)
    # 天光在水面的橙色反光
    for i in range(8):
        y = HZ + 12 + i * 10
        d.line([(int(S * 0.72), y), (int(S * 0.94), y)], fill=(150, 104, 52), width=2)

    # ── 顶部渐晕压暗,聚焦中心 ──
    vg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vg)
    for y in range(int(S * 0.26)):
        a = int(160 * (1 - y / (S * 0.26)) ** 2)
        vd.line([(0, y), (S, y)], fill=(4, 5, 7, a))
    im = Image.alpha_composite(im.convert("RGBA"), vg)

    # ── 底部暗带 + 标题 ──
    base = im.convert("RGBA")
    band_h = int(S * 0.40)
    band = Image.new("RGBA", (S, band_h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    for y in range(band_h):
        a = int(225 * (y / band_h) ** 0.6)
        bd.line([(0, y), (S, y)], fill=(6, 7, 9, a))
    base.alpha_composite(band, (0, S - band_h))

    layer, _ = title_layer("港区行动", int(S * 0.185), SIGNAL, spacing=0.02)
    lw, lh = layer.size
    cx, cy = S / 2, S * 0.865
    x = int(cx - lw / 2)
    y = int(cy - lh / 2)
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 210), (x + 5, y + 10), layer.split()[3])
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    base.alpha_composite(layer, (x, y))

    out = base.convert("RGB")

    # ── 一句话标签(顶部胶囊) ──
    dd = ImageDraw.Draw(out)
    tag = "单指移动 · 双拇指射击"
    f_tag = F("msyhbd.ttc", 52)
    tw = dd.textlength(tag, font=f_tag)
    ph = 84
    px, py = S / 2 - tw / 2 - 34, int(S * 0.075)
    dd.rounded_rectangle([px, py, px + tw + 68, py + ph], radius=ph / 2, fill=(255, 238, 200, 255))
    dd.rounded_rectangle([px, py, px + tw + 68, py + ph - ph * 0.18], radius=ph / 2, fill=(255, 248, 224, 255))
    dd.text((S / 2, py + ph / 2 + 2), tag, font=f_tag, fill=(140, 46, 8, 255), anchor="mm")

    p1024 = prefix + "-1024.png"
    out.save(p1024, optimize=True)
    out.resize((512, 512), Image.LANCZOS).save(prefix + "-512.png", optimize=True)
    print("saved", p1024, os.path.getsize(p1024) // 1024, "KB |", prefix + "-512.png", os.path.getsize(prefix + "-512.png") // 1024, "KB")

    import numpy as np
    sm = np.asarray(out.resize((62, 62), Image.LANCZOS).convert("L"), dtype="float32")
    print("62px std %.1f edge %.1f" % (sm.std(), np.abs(np.diff(sm, axis=0)).mean() + np.abs(np.diff(sm, axis=1)).mean()))


if __name__ == "__main__":
    main()
