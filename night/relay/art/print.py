"""Print Chapter 3. Run with rsvg-convert, numpy, scipy, Pillow. Optional plate names."""

import runpy
import subprocess
import sys
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
NIGHT = HERE.parents[1]
sys.path.insert(0, str(NIGHT / "toy"))
from ink import Press


def save(name, img, q=90):
    img.save(HERE / f"relay-{name}.webp", quality=q, method=6)


def atlas():
    press = Press(44912)
    rng, tooth = press.rng, press.tooth
    h, w = 1080, 1920
    y, x = np.indices((h, w), dtype="f")
    # Indigo dyed cotton. The seam of the Milky Way follows the bias.
    v = y + 0.61 * x + 65 * np.sin(x / 340)
    soft = tooth(x, v, 103, 63) + 0.55 * tooth(x, v, 86, 16) + 0.37 * tooth(x, v, 56, 5)
    dust = np.exp(-(((v + 34 * soft - 1140) / 159) ** 2))
    low = np.exp(-(((v + 23 * soft - 1470) / 205) ** 2))
    patches = tooth(x, y, 130, 200) + 0.4 * tooth(x, y, 50, 23)
    u = np.clip(0.86 + 0.55 * np.cos(0.0027 * x + 1.9), 0.3, 1)
    side = np.clip((x + 0.6 * y) / 1750, 0.1, 1)
    intensity = dust * side * (1 + 0.14 * soft)
    cloth = (np.sin((x + 0.06 * y) * 1.54) + np.sin((y - 0.06 * x) * 1.54)) * 2.2
    rgb = np.array([13, 19, 49]) + (low * side)[..., None] * [29, 13, 29]
    rgb += intensity[..., None] * [16, 55, 65]
    rgb += ((1 - u) * side)[..., None] * [9, 26, 34]
    rgb += (patches + 0.36 * soft)[..., None] * [1.9, 3.1, 4.3] + cloth[..., None]
    img = Image.fromarray(rgb.clip(0, 255).astype("uint8"))
    d = ImageDraw.Draw(img)
    for j in range(12000):
        a, b = rng.integers([0, 0], [w, h])
        if rng.random() > 0.12 + dust[b, a] * 0.82:
            continue
        f = rng.uniform(0.08, 0.92) * side[b, a] ** 0.55
        base = [255, 222, 150] if j % 3 else [162, 240, 238]
        col = tuple(int(i + f * (k - i)) for i, k in zip(img.getpixel((a, b)), base))
        r = rng.random() ** 16 * 5.2 + 0.69
        if r > 3.5:
            d.polygon(
                [
                    (a, b - r * 1.52),
                    (a + 1, b - 1),
                    (a + r, b),
                    (a + 1, b + 1),
                    (a, b + r * 1.52),
                    (a - 1, b + 1),
                    (a - r, b),
                    (a - 1, b - 1),
                ],
                fill=col,
            )
        else:
            d.ellipse((a - r * 0.54, b - r * 0.54, a + r * 0.54, b + r * 0.54), fill=col)
    # Broken backstitch on the chart's concentric scales. The outer ring
    # has a different thread weight every fifth division.
    for cx, cy, rad, steps in [(1360, 454, 542, 520), (1704, 196, 226, 232), (375, 1097, 305, 300)]:
        for radius in [rad - 29, rad, rad + 10, rad * 1.48]:
            for j in range(steps):
                p = j * 2 * np.pi / steps

                def pt(r, phase=0, cx=cx, cy=cy, p=p):
                    return cx + r * np.cos(p + phase), cy + r * np.sin(p + phase)

                x1, y1 = pt(radius)
                if not (0 <= x1 < w and 0 <= y1 < h):
                    continue
                f = (0.43 if radius == rad else 0.18) * rng.uniform(0.68, 1)
                base = (241, 191, 99) if radius == rad else (142, 218, 199)
                col = tuple(int(i + (k - i) * f) for i, k in zip(img.getpixel((int(x1), int(y1))), base))
                d.line([pt(radius), pt(radius, 4.7 / steps)], col, 2)
                if radius == rad:
                    d.line([pt(radius - 3), pt(radius - (17 if j % 5 == 0 else 8))], col, 2)
    save("atlas", press.print_ink(img, 0.58).convert("RGB"), 85)


def case():
    # Reprint just the lid and badge, without the Chapter 2 cables or sky.
    flight = NIGHT / "flight" / "art"
    doc = ET.parse(flight / "return-send.svg").getroot()
    lid = doc.find(".//*[@id='case']/{*}g")
    lid.attrib.pop("transform")
    for part in list(doc)[1:]:
        doc.remove(part)
    doc.append(lid)
    doc.attrib.update(viewBox="-30 -20 510 410", width="510", height="410")
    raw = subprocess.check_output(["rsvg-convert"], input=ET.tostring(doc))
    plate = Image.open(BytesIO(raw)).convert("RGBA")
    thumb = runpy.run_path(str(flight / "return.py"))["thumbprint"]()
    thumb = thumb.resize((235, 272), Image.Resampling.LANCZOS)
    thumb.putalpha(thumb.getchannel("A").point(lambda x: min(255, x * 1.48)))
    plate.alpha_composite(thumb, (174, 40))
    save("case", Press(852).print_ink(plate, 0.74), 94)


def print_svg(file, name, box, seed):
    plate = Press(seed).plate(HERE / file, name, box, 2, 0.79)
    if name == "tap":
        stone = Image.open(NIGHT / "art" / "dawn-stone.webp")
        stone = stone.resize((124, 56), Image.Resampling.LANCZOS)
        plate.alpha_composite(stone, ((405 - box[0]) * 2, (210 - box[1]) * 2))
        thumb = Press(seed + 1).plate(HERE / file, "thumb", box, 2, 0.79)
        plate.alpha_composite(thumb)
        shadow = Image.new("RGBA", plate.size, (24, 15, 46, 0))
        shadow.putalpha(plate.getchannel("A").filter(ImageFilter.GaussianBlur(2.9)))
        save("shadow", shadow)
    save(name, plate, 92)


selected = set(sys.argv[1:])
if not selected or "atlas" in selected:
    atlas()
if not selected or "case" in selected:
    case()

for file, parts in [
    (
        "sails.svg",
        {
            "foil": (-4, -4, 232, 178),
            "moon": (-109, -109, 218, 218),
            "spool": (-61, -83, 122, 166),
            "shuttle": (-74, -19, 148, 38),
        },
    ),
    (
        "room.svg",
        {
            "coat": (-8, 137, 337, 314),
            "zavier": (32, 20, 239, 234),
            "tap": (237, 204, 236, 201),
            "noor": (713, 34, 266, 259),
            "shawl": (686, 209, 292, 245),
            "child": (562, 190, 218, 207),
            "jumper": (563, 318, 219, 154),
            "projector": (-9, -5, 194, 108),
        },
    ),
]:
    for index, (name, box) in enumerate(parts.items()):
        if not selected or name in selected:
            print_svg(file, name, box, 9237 + index)
