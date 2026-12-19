"""Print the two spreads and their movable pieces with librsvg, Pillow, NumPy and SciPy."""

from pathlib import Path
from io import BytesIO
import subprocess
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates

HERE = Path(__file__).parent
rng = np.random.default_rng(719)
W, H = 1920, 1080


def svg(name, part, width=W, height=H):
    doc = ET.parse(HERE / ("return" + name + ".svg")).getroot()
    for g in list(doc):
        if g.tag.endswith("}g") and g.get("id") != part:
            doc.remove(g)
    if part == "caldera":
        edge = doc.find(".//*[@id='lake']").get("d")
        doc.find(".//*[@id='shore']").set("d", "M-10-10H970V550H-10Z" + edge)
    raw = subprocess.check_output(
        ["rsvg-convert", "-w", str(width), "-h", str(height)], input=ET.tostring(doc)
    )
    return Image.open(BytesIO(raw)).convert("RGBA")


def noise(x, y, w, h):
    a = rng.standard_normal((271, 269), dtype="f")
    return map_coordinates(a, (y / h, x / w), order=1, mode="grid-wrap")


def print_plate(img, name, ink=0.72, quality=87):
    # Colour and coverage move together at the ragged edge of each cut.
    c = np.array(img.convert("RGBa"), dtype="f")
    y, x = np.indices(c.shape[:2], dtype="f")
    tooth = noise(x, y, 2.6, 1.85)
    fibre = noise(x, y, 21, 1.33)
    grain = rng.standard_normal(x.shape, dtype="f")
    dx = 0.6 * tooth + 0.89 * noise(x, y, 13, 12) + 0.29 * grain
    dy = 0.55 * fibre + 0.85 * noise(x, y, 14, 19) + 0.44 * noise(x, y, 2, 3)
    for i in range(4):
        c[:, :, i] = map_coordinates(c[:, :, i], (y + dy, x + dx), order=1, mode="nearest")
    wash = 9 * grain + 9 * tooth + 6 * fibre + 5 * noise(x, y, 57, 44)
    wash += 81 * np.maximum(0, grain + 1.13 * tooth + 0.68 * fibre - 2.57)
    c[:, :, :3] += (ink * wash * c[:, :, 3] / 255)[:, :, None]
    out = Image.frombytes("RGBa", img.size, c.clip(0, 255).astype("uint8").tobytes()).convert("RGBA")
    out.save(HERE / f"return-{name}.webp", quality=quality, method=5)


def wash(f, stops):
    p, colors = zip(*stops)
    rgb = np.array([list(bytes.fromhex(c)) for c in colors])
    return Image.fromarray(np.stack([np.interp(f, p, a) for a in rgb.T], -1).astype("uint8")).convert("RGBA")


def stars(img, count, limit):
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(count):
        u, v = rng.integers([0, 0], [W, limit])
        r = 0.4 + 2.7 * rng.random() ** 6
        k = rng.uniform(0.18, 0.96)
        col = tuple(int(a + (b - a) * k) for a, b in zip(img.getpixel((u, v)), (255, 242, 183)))
        d.ellipse((u - r, v - r, u + r, v + r), fill=col)
        if r > 2.8:
            d.line((u - 6, v, u + 6, v), col, 1)
            d.line((u, v - 8, u, v + 8), col, 1)


def lake():
    y, x = np.indices((H, W), dtype="f") / 2
    light = x + 0.56 * y + 10 * noise(x, y, 37, 3) + 4 * noise(x, y, 16, 1)
    water = wash(
        light,
        [
            (180, "1a5472"),
            (366, "112846"),
            (502, "16365e"),
            (566, "755064"),
            (640, "ff833a"),
            (711, "ffca42"),
            (757, "fff2a5"),
            (822, "ffba3d"),
            (938, "e45232"),
            (1080, "642e52"),
        ],
    )
    stars(water, 1520, 822)
    water.alpha_composite(svg("", "reflection"))
    pen = ImageDraw.Draw(water)
    for i in range(1230):
        v = rng.uniform(83, 661)
        u = rng.normal(1450 - 0.55 * v, 117)
        r = rng.random() ** 3 * 57 + 1
        pen.polygon(
            [(u - r, v), (u, v - r * 0.074), (u + r, v - 1), (u, v + 2)],
            fill=["#fff6ac", "#ff9d2f", "#fff0a2", "#fffcca"][i % 4],
        )
    # Quiet water, with just enough horizontal shear to break the reflected edges.
    source = np.asarray(water)
    shift = 1.6 * noise(x, y, 108, 1.8) + 0.93 * noise(x, y, 145, 0.64)
    mirror = Image.fromarray(source[(2 * y).astype(int), (2 * x + shift).clip(0, W - 1).astype(int)])
    mirror.alpha_composite(svg("", "caldera"))
    print_plate(mirror, "lake", 0.78, 89)
    print_plate(svg("-cloud", "cloud", 1170, 1230), "cloud", 0.81, 87)


def thumbprint():
    # Open loops, each with two tails. At the delta a second fan of ridges
    # runs across the heel. Uneven pressure breaks them up at the edges.
    from scipy.interpolate import CubicSpline

    pad = Image.new("L", (1200, 1200))
    pen = ImageDraw.Draw(pad)

    def ridges(a, b, count):
        for i, f in enumerate(np.linspace(0, 1, count)):
            points = (1 - f) * np.array(a) + f * np.array(b)
            arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
            curve = CubicSpline(arc, points)(np.arange(0, arc[-1], 0.48))
            if i % 5 == 3:
                j = int(len(curve) * rng.uniform(0.2, 0.7))
                sections = curve[:j], curve[j + 24 :]
            else:
                sections = [curve]
            for section in sections:
                pen.line([tuple(p) for p in (section * 3 + 600).astype(int)], 255, width=7)

    ridges(
        [
            (44, 154),
            (43, 100),
            (19, 54),
            (-8, 9),
            (-11, -23),
            (-4, -30),
            (0, -24),
            (1, -3),
            (25, 47),
            (50, 96),
            (53, 148),
        ],
        [
            (-31, 152),
            (-39, 99),
            (-63, 60),
            (-74, 6),
            (-41, -76),
            (4, -91),
            (47, -56),
            (59, -6),
            (102, 40),
            (134, 95),
            (144, 151),
        ],
        14,
    )
    ridges(
        [
            (-146, 128),
            (-100, 80),
            (-83, 41),
            (-80, 0),
            (-46, -80),
            (7, -97),
            (53, -58),
            (66, -8),
            (110, 38),
            (143, 94),
            (150, 157),
        ],
        [
            (-204, 59),
            (-166, 20),
            (-144, -16),
            (-131, -71),
            (-94, -125),
            (-10, -162),
            (110, -106),
            (142, -40),
            (192, 10),
            (215, 43),
            (250, 90),
        ],
        12,
    )
    ridges(
        [(-144, 136), (-95, 85), (-77, 57), (-58, 78), (-45, 124), (-42, 163)],
        [(-154, 207), (-111, 169), (-92, 161), (-86, 176), (-82, 198), (-80, 226)],
        13,
    )
    v, u = np.indices((600, 512), dtype="f") / 2
    x = 0.93 * (u - 128) + 0.37 * (v - 150)
    y = 0.93 * (v - 150) - 0.37 * (u - 128)
    x += noise(x, y, 23, 28) * 2 + noise(x, y, 4, 4) * 0.34 + 6 * np.tanh(y / 32)
    y += noise(x, y, 18, 26) * 1.3 + noise(x, y, 5, 5) * 0.32
    pressure = np.clip((1.06 - np.hypot(x / 97, y / 127) + 0.047 * noise(x, y, 10, 12)) * 4, 0, 1)
    pattern = map_coordinates(np.asarray(pad, dtype="f"), (600 + 3 * y, 600 + 3 * x), order=1)
    for a, b, k in [(-47, -34, 0.24), (58, 32, -0.6), (-2, 92, 0.08)]:
        pattern *= 1 - 0.97 * np.exp(-(((x - a) / 42) ** 2) - ((y - b - k * (x - a)) / 1.3) ** 2)
    pattern *= pressure * np.clip(1.06 + 0.25 * noise(x, y, 4, 3) + 0.26 * noise(x, y, 1, 1), 0, 1)
    hue = np.hypot(x / 100, (y + 0.43 * x + 8) / 100) + noise(x, y, 13, 15) * 0.1
    print_img = wash(hue, [(0, "ffffcc"), (0.41, "ffec7e"), (0.85, "ffb731"), (1.35, "f14e25")])
    print_img.putalpha(Image.fromarray(pattern.astype("uint8")))
    return print_img


def recorder():
    y, x = np.indices((H, W), dtype="f") / 2
    dust = y + 0.38 * x + noise(x, y, 39, 14) * 11 + noise(x, y, 17, 2) * 4
    space = wash(dust, [(180, "0b142e"), (316, "142846"), (413, "235671"), (514, "101c35"), (709, "0d1027")])
    stars(space, 3050, 840)
    space.alpha_composite(svg("-send", "skyline"))
    body = svg("-send", "case")
    space.alpha_composite(body)
    print_plate(space, "recorder", 0.65, 85)
    # Print the sunlight on a clear overlay in register with the lid.
    warm = wash(
        y + 0.53 * x + noise(x, y, 60, 2) * 4,
        [(108, "ffde78"), (222, "ff7025"), (313, "c23b2c"), (457, "791f39"), (600, "251a32")],
    )
    alpha = np.asarray(body)[:, :, 3] * 0.72
    warm.putalpha(Image.fromarray(alpha.astype("uint8")))
    warm.alpha_composite(thumbprint(), (378, 80))
    print_plate(warm.crop((0, 0, 1210, 900)), "light", 0.68, 87)
    print_plate(svg("-send", "silk").crop((0, 0, 368, 284)), "sail", 1, 91)


if __name__ == "__main__":
    lake()
    recorder()
    print_plate(svg("", "shadow").crop((0, 0, 160, 248)), "shadow", 0.68, 91)
