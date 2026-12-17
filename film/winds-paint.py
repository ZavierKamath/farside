"""Paint the Three Winds multiplane plates and sprites. Run with NumPy, SciPy and Pillow."""

from pathlib import Path
import math, random
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from PIL import Image, ImageDraw

OUT = Path(__file__).parent
rng = np.random.default_rng(52)
random.seed(175)
W, H = 840, 360
Y, X = np.mgrid[:H, :W]
X -= 120
clip = lambda v: np.clip(v, 0, 1)


def rgb(s):
    return np.array(list(bytes.fromhex(s)), float)


def ramp(v, stops, palette):
    colors = np.stack([rgb(s) for s in palette.split()])
    return np.stack([np.interp(v, stops, c) for c in colors.T], -1)


def mix(a, b, t):
    return a + (b - a) * clip(t)[..., None]


def noise(xsize, ysize=None, x=X, y=Y):
    if ysize is None:
        ysize = xsize
    # Wrapping the texture coordinates also lets us sample outside the image.
    f = rng.normal(size=(min(415, int(H / ysize) + 20), min(867, int(W / xsize) + 20)))
    return map_coordinates(f, [y / ysize, x / xsize], order=3, mode="grid-wrap")


def fbm(a, b, n=5, x=X, y=Y):
    return sum(noise(a / 2**i, b / 2**i, x, y) * 0.52**i for i in range(n))


# Ordered stipple. Reduce brightness levels more aggressively than hue.
checker = ((X + Y) % 2 - 0.5) * 0.63 + ((X % 2) - 0.5) * 0.23 + (((X // 2 + Y // 2) % 2) - 0.5) * 0.15
stitch = checker + rng.uniform(-0.18, 0.18, X.shape)


def plate(name, arr, mask=None):
    im = Image.fromarray(np.clip(arr, 0, 255).astype("uint8"))
    if mask is not None:
        im.putalpha(Image.fromarray((clip(mask) * 255).astype("uint8")))
    im.save(OUT / f"winds-{name}.webp", lossless=True, method=6)
    return im


def sky():
    v = Y + 11 * np.cos(X / 112) + 6 * noise(205, 64) + 1.7 * noise(55, 7)
    a = ramp(
        np.round(v / 12 + stitch) * 12,
        [0, 90, 162, 224, 280, 331, 362],
        "1e1d43 473368 93477a e26675 ff9456 ffcb65 ffe9a1",
    )
    sun = np.hypot(X - 409, Y - 321)
    a = mix(a, rgb("ffb552"), np.exp(-sun / 96) * 0.8)
    # Star field and small satellites
    for _ in range(680):
        y = int(random.random() ** 1.4 * 215)
        x = random.randrange(W)
        a[y, x] = mix(a[y, x], rgb("ffebcb"), random.uniform(0.17, 1) * (1 - y / 220))
    dx, dy = X - 218, Y - 122
    r = 149
    u = (dx * 0.94 - dy * 0.341) / r
    v = (dy * 0.94 + dx * 0.341) / r
    rho = np.hypot(u, v)
    z = np.sqrt(clip(1 - rho**2))
    a = mix(a, rgb("e3728b"), 0.55 * np.exp(-np.abs(rho - 1) * 15))
    # Curved latitude lines and fine wind shear. A warm westerly limb,
    # rain-shadow bands opposite the sun and a thin scattering atmosphere.
    lat = v - 0.213 * z
    storm = np.hypot((u - 0.395) * 2.6, (lat + 0.34) * 6.9)
    lat = lat - 0.054 * np.cos(storm * 4) * np.exp(-(storm**2)) * 1.8
    f = fbm(0.5, 0.09, 5, u, lat)
    bands = lat * 128 + f * 2.7 + 1.1 * np.sin(14 * u + lat * 9) * np.sin(5 * lat)
    gas = (
        0.25 * noise(1, 13, 0 * X, bands)
        + 0.11 * noise(1, 4, 0 * X, bands)
        + 0.048 * noise(2, 1, 0 * X, bands)
        + 0.048 * f
    )
    gas += 0.19 * np.sin(0.14 * bands) - 0.09 * np.sin(0.37 * bands) + 0.12 * np.sin(0.047 * bands)
    gas -= 0.33 * np.exp(-(storm**2))
    light = u * 0.45 + v * 0.88 - z * 0.04
    val = 0.44 + 0.46 * light + gas * (0.26 + 0.14 * light)
    val -= 0.125 * ((lat > 0.12) & (lat < 0.39))
    val += 0.076 * np.exp((rho - 1) * 21 * (rho <= 1))
    p = ramp(
        np.floor(val * 17 + stitch + 0.45) / 17,
        [-0.25, 0.13, 0.28, 0.47, 0.65, 0.85, 1, 1.16],
        "201d41 3d2958 664072 a2517a dc6f75 ffa16e ffce81 ffe8a0",
    )
    p = mix(p, rgb("ffd396"), clip(light + 0.25) * np.exp(-abs(rho - 1) * 72))
    a = np.where((rho < 1)[..., None], p, a)
    # Seen from under the plane: ring particles cross in front, then pass
    # into eclipse. Keep the Cassini gaps transparent, not inked outlines.
    radius = np.hypot(u, v / 0.213)
    shade = clip((u + 0.83) * 3 + 0.21)
    for lo, hi, k in [
        (1.23, 1.25, 0.34),
        (1.33, 1.54, 0.45),
        (1.57, 1.94, 0.93),
        (1.97, 2.20, 0.76),
        (2.24, 2.26, 0.84),
        (2.34, 2.35, 0.7),
    ]:
        sel = (radius >= lo) & (radius < hi) & ((rho >= 1) | (v > 0))
        d = (radius - lo) / (hi - lo)
        density = 0.68 + 0.18 * np.cos(5 * d) + 0.09 * np.sin(radius * 202) + 0.18 * stitch
        density += 0.5 * ((d < 0.06) | (d > 0.945))
        tone = ramp(
            density * 0.63 + shade * 0.55 + v * 0.19 - 0.18,
            [0, 0.24, 0.52, 0.82, 1.12],
            "432654 844574 c76b80 ffbc8c fff1bb",
        )
        a = mix(a, tone, sel * k * (density + 0.3))
    for x, y, r in [(458, 95, 10), (93, 265, 5), (485, 84, 3), (404, 41, 3)]:
        d = np.hypot(X - x, Y - y) / r
        a = mix(
            a,
            ramp((Y - y + 0.43 * (X - x)) / r, [-0.1, 0.58, 0.71, 1], "512958 9d4264 f89874 ffd984"),
            (d < 1) * 0.99,
        )
    veil = clip((Y - 122) / 195) ** 2
    a = mix(a, rgb("ff9953"), veil * 0.78)
    a = mix(a, rgb("ffea76"), clip(np.exp(-(sun - 26) / 27) * 0.76))
    a[sun < 28] = rgb("ffeb95")
    a[sun < 26.8] = rgb("fffbc8")
    a = mix(a, rgb("ffe4a0"), clip(1 - abs(Y - 318) / 3) * clip(1 - abs(X - 409) / 140) * 0.42)
    return plate("saturn", a)


def vapor(name, groups, palette, light, scale):
    # Build towers from overlapping cloud heads, warp each ridge with
    # progressively finer turbulence, then cut highlights into the ridges.
    d = np.full(X.shape, -500.0)
    crest = np.zeros(X.shape)
    wx = X + scale * fbm(56, 33) * 5.5
    wy = Y + scale * fbm(36, 25) * 4.4
    for x, y, w, h in groups:
        for i in range(28):
            t = random.uniform(-1, 1) if i else 0
            f = math.sqrt(1 - abs(t))
            a = x + w * t
            b = y - f * h * random.uniform(0.1, 0.62)
            rh = h * f * random.uniform(0.28, 0.74) + 0.75
            rw = rh * random.uniform(0.88, 1.7) + w * random.uniform(0, 0.10)
            if i == 0:
                rw, rh, b = 0.95 * w, 0.21 * h, y - 0.1 * h
            sl = np.s_[
                max(0, int(b - rh - 35)) : int(b + rh + 34), max(0, int(a - rw + 90)) : int(a + rw + 150)
            ]
            shape = (1 - np.hypot((wx[sl] - a) / rw, (wy[sl] - b) / rh)) * rh
            d[sl] = np.maximum(d[sl], shape)
            crest[sl] = np.maximum(
                crest[sl], np.exp(-abs(shape) / (1.1 + 0.07 * rh)) * clip((b - y + h * 0.85) / h)
            )
    sun = np.hypot(X - 410, Y - 345)
    gy, gx = np.gradient(gaussian_filter(d, 2.4))
    lit = clip((gx * (X - 410) + gy * (Y - 345)) / (sun + 1) * 0.87 + 0.18)
    embers = np.exp(-np.maximum(0, d) / (1.4 + 4 * scale))
    f = 0.6 * fbm(44, 18) + 0.28 * noise(64, 2)
    value = (
        light
        + 0.35 * lit
        + 0.5 * embers * (lit + 0.16)
        + 0.084 * f
        - 0.15 * clip(d / 18)
        + 0.28 * (Y - 180) / 180
    )
    value += 0.31 * np.exp(-sun / 112) + 0.21 * crest + 0.34 * lit * embers + 0.06 * noise(19, 8)
    value = np.floor(value * 8 + stitch) / 8
    col = ramp(value, [-0.35, 0.05, 0.31, 0.5, 0.75, 1.12, 1.4], palette)
    return plate(name, col, clip(d + stitch * 0.65 + 0.58))


def streamers():
    field = fbm(94, 6)
    field += 0.2 * noise(42, 1)
    field -= 1.24 + np.cos(Y * 0.061) * 0.53
    field -= clip((170 - Y) / 49) * 1.87
    k = np.gradient(gaussian_filter(field, 1.1))[0]
    return plate(
        "silk",
        ramp(
            Y - k * 130 + stitch * 13,
            [90, 165, 213, 250, 310, 360],
            "443060 7f3b69 c64c67 fa7860 ffc46c ffe698",
        ),
        clip(field * 2) * 0.78,
    )


def landscape(name, pts, palette, rough):
    # Wind-carved basalt. A displaced heightfield and staggered cracks
    # make narrow lit flanks and tall, uneven groups of vertical shafts.
    warp = X + fbm(42, 130) * 1.25 + noise(2, 6) * 0.35
    ridges = noise(4, 130, warp, Y) + noise(1.5, 45, warp, Y) * 0.7
    top = np.interp(warp, *zip(*pts)) + rough * (ridges * 0.62 + fbm(28, 86))
    h = Y - top
    val = 0.22 + np.clip((top - np.roll(top, 3, 1)) * 0.045, -0.22, 0.47) * np.sign(415 - X)
    val += 0.12 * ridges - 0.33 * clip(h / 50) + 0.18 * noise(24, 44) + 0.48 * np.exp(-abs(h) / 3)
    val += 0.34 * np.exp(-abs(X - 409) / 89)
    arr = ramp(np.floor(val * 4 + stitch * 0.63) * 0.25, [-0.23, 0.12, 0.44, 0.75, 1.3], palette)
    return plate(name, arr, (h > 0) * 1.0)


def envelope():
    # A panel is wide on the crown and gathers into pleats under the hem.
    im = Image.new("RGBA", (72, 76))
    dark = "#201736"
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((29, 1, 42, 6), 2, dark)
    d.line((31, 2, 40, 2), "#f67431")
    d.line((36, 2, 39, 2), "#fff09a")
    d.rectangle((29, 68, 42, 74), dark)
    d.rectangle((30, 69, 41, 72), "#a52c24")
    d.rectangle((34, 69, 40, 71), "#ffa921")
    d.point((38, 72), "#ffe859")
    bow = [0, 5, 13, 23, 32, 40, 52, 63, 70]
    widths = [0, 16, 25, 30, 31, 30, 24, 14, 6]
    from scipy.interpolate import PchipInterpolator

    w = PchipInterpolator(bow, widths)

    def stitch_color(colors, value):
        swatch = colors.split()
        return "#" + swatch[max(0, min(len(swatch) - 1, int(value * len(swatch))))]

    for y in range(71):
        for i in range(-34, 34):
            x = i + 0.5
            u = x / max(0.5, w(y))
            z = math.sqrt(max(0, 1 - u * u))
            phase = math.asin(max(-1, min(1, u))) * 3.37 - 0.29
            rib = abs((phase + 0.5) % 1 - 0.5) * 2
            if abs(x) > w(y) + 1.4 - rib * 0.93:
                continue
            p = (36 + i, y + 3)
            if abs(x) > w(y) - 0.01 - rib * 0.93 or not y:
                im.putpixel(p, (34, 21, 43, 255))
                continue
            f = (
                0.53
                + 0.31 * u
                + 0.11 * z
                + 0.13 * (1 - rib)
                - 0.16 * (rib > 0.89)
                - 0.21 * (rib > 0.98)
                - 0.006 * (y - 25)
            )
            f += 0.12 * math.sin(y * 0.11 + 1.19) + 0.12 * math.cos((phase % 1 - 0.14) * 6.28)
            f += 0.044 * ((x + y) % 2 - 1) + random.uniform(-0.017, 0.017)
            if x > w(y) - 2 and y < 57:
                f = 1.1
            if x < 2 - w(y):
                f = 0.38
            if y < 4:
                f = 0.55 + u * 0.53
            if y > 60 and rib > 0.65:
                f *= 0.57
            col = stitch_color(
                "802230 b43520 e35712 f98003 ffa800 ffc600 ffda00 ffeb43 fff981 fffcb7", f
            )
            if 0.07 < u < 0.72 and y < 16 and rib < 0.54:
                col = "#fffac8"
            # Two woven swallows and the concentric eye in the central panel.
            v = round(y - 34 - 5 * z)
            a = round(32 * math.asin(max(-1, min(1, u))))
            dist = abs((a + 10) % 20 - 10) + abs(v)
            if abs(v) == 10 or (abs(v) == 11 and (a % 4 in [1, 2])):
                col = stitch_color("6a2033 9b2324 e14919 ff7812", f)
            if abs(v) == 8:
                col = stitch_color("5e2140 9b2533 d0331e e24b0e", f)
            if abs(v) < 8:
                col = stitch_color("321833 461536 802436 b92c27 e5431b", f)
                if abs(v) > 5:
                    col = "#73203a" if f < 0.55 else "#fb6820"
                if dist > 10:
                    col = stitch_color("df4222 ff7e12 ffbd1b ffe444", f)
                if dist == 11:
                    col = "#8d2533"
                if dist <= 7:
                    col = stitch_color("cb651c ffac0f ffdb36 fff18c", f)
                if dist <= 5:
                    col = "#271733"
                if dist <= 3:
                    col = "#077583" if f < 0.5 else "#17bdac"
                if dist <= 1:
                    col = "#fff8ab"
            d.point(p, col)
    # Separate the gold from the sun behind it with a continuous ink edge.
    from PIL import ImageFilter

    ink = Image.new("RGBA", im.size, dark)
    ink.putalpha(im.getchannel("A").filter(ImageFilter.MaxFilter(3)))
    ink.alpha_composite(im)
    ink.save(OUT / "winds-saffron.webp", lossless=True)


def squall():
    y, x = np.mgrid[:46, :72]
    x -= 36
    y -= 26
    mask = np.zeros(x.shape) + 100
    field = fbm(8, 8, 3, x, y)
    tint = 0.0
    for a, b, r in [
        (-12, -6, 11),
        (2, -10, 13),
        (12, -5, 11),
        (19, -2, 9),
        (-22, 1, 8),
        (26, 3, 7),
        (-10, 1, 12),
        (6, 1, 13),
        (16, 4, 8),
        (-17, 5, 6),
    ]:
        h = np.hypot(x - a, y - b) - r - field * 1.05
        mask = np.minimum(mask, h)
        tint += np.exp(-abs(h) / 1.7) * clip((b - y) / r)
    val = (
        0.14
        + field * 0.11
        + clip(-y / 14) * 0.33
        + tint * 0.16
        + 0.43 * np.exp(-np.hypot(x * 0.5, y - 7) / 7)
    )
    val += 0.4 * np.exp(-abs(mask) * 0.66)
    cloud = ramp(
        np.floor(val * 7) / 7,
        [-0.2, 0.05, 0.3, 0.56, 0.72, 0.88, 1.2],
        "130f28 221335 312055 522d76 903f93 ed62b0 ffafad",
    )
    cloud[mask > 0] = rgb("281434")
    cloud[(mask > -0.7) & (mask < 0)] = rgb("fa78a4")
    plate("squall", cloud, (mask < 1.5) * 1.0)


def shores():
    # Near shoals, chunkier and darker than the distant fluted cliffs.
    im = Image.new("RGBA", (840, 120))
    d = ImageDraw.Draw(im)
    for x, y, w, h in [
        (65, 32, 214, 55),
        (15, 82, 293, 72),
        (246, 101, 75, 5),
        (367, 94, 17, 3),
        (354, 27, 36, 6),
        (320, 31, 21, 2),
        (832, 54, 101, 95),
        (506, 51, 37, 15),
        (741, 111, 91, 39),
    ]:
        for i in range(-w, w):
            if i == -w:
                rough = 0
            rough = rough * 0.83 + random.uniform(-1, 1)
            k = max(0, 1 - abs(i / w)) ** 2
            z = max(1, round(h * k * (0.97 + 0.09 * rough) + rough * 0.88))
            b = y + round(math.sqrt(k) * min(h * 0.25, 6) + 0.4 * rough)
            d.line((x + i, b - z, x + i, b), "#18132f")
            if random.random() < 0.63:
                d.line((x + i, b - z, x + i, b - z + int(z * 0.15)), "#362044")
            if random.random() < 0.26:
                d.point((x + i, b - z), "#98405c")
            if random.random() < 0.92:
                d.line((x + i, b + 1, x + i, b + round(z * 0.49)), "#251739ae")
        for j in range(max(5, w // 3)):
            a = random.randrange(x - w, x + w)
            b = y + random.randrange(1, 9)
            d.line(
                (a, b, a + random.randrange(4, 21), b), random.choice(["#251739", "#251739", "#602850"])
            )
    im.save(OUT / "winds-shores.webp", lossless=True)


if __name__ == "__main__":
    base = sky()
    layers = [
        streamers(),
        vapor(
            "cirrus",
            [
                (2, 216, 161, 67),
                (184, 223, 76, 15),
                (224, 247, 137, 19),
                (433, 162, 72, 14),
                (543, 145, 130, 56),
                (703, 116, 148, 81),
                (-20, 70, 152, 40),
                (121, 83, 73, 12),
                (351, 278, 135, 10),
            ],
            "4d2d5d 803760 b54368 e56061 fe8862 ffb05c ffde7d",
            0.06,
            0.5,
        ),
        vapor(
            "anvil",
            [
                (-14, 291, 192, 111),
                (132, 296, 108, 45),
                (204, 311, 86, 20),
                (303, 307, 42, 9),
                (511, 260, 97, 47),
                (644, 240, 126, 140),
                (622, 291, 143, 77),
                (674, 38, 144, 31),
                (-45, 116, 115, 34),
            ],
            "302044 562555 8a365e c64662 f97558 ffaf50 ffea8a",
            -0.13,
            0.88,
        ),
        landscape(
            "dusk",
            [
                (-120, 255),
                (37, 299),
                (79, 290),
                (100, 323),
                (162, 310),
                (231, 343),
                (259, 341),
                (294, 306),
                (305, 304),
                (305, 314),
                (312, 318),
                (316, 332),
                (327, 317),
                (332, 317),
                (340, 341),
                (366, 351),
                (389, 362),
                (430, 360),
                (485, 311),
                (515, 315),
                (575, 237),
                (688, 261),
            ],
            "ae455b cd5459 e96851 fa8250 ffbe62",
            3.9,
        ),
        landscape(
            "ridge",
            [
                (-120, 234),
                (-13, 217),
                (36, 259),
                (39, 242),
                (58, 245),
                (67, 300),
                (98, 306),
                (101, 280),
                (110, 272),
                (113, 306),
                (159, 334),
                (186, 351),
                (213, 355),
                (243, 342),
                (253, 329),
                (259, 331),
                (268, 346),
                (303, 353),
                (348, 357),
                (379, 356),
                (403, 361),
                (449, 355),
                (455, 342),
                (466, 337),
                (474, 350),
                (497, 331),
                (509, 280),
                (515, 278),
                (522, 304),
                (534, 305),
                (541, 257),
                (550, 230),
                (567, 223),
                (573, 254),
                (590, 241),
                (658, 199),
            ],
            "55224c 863151 a53a53 d3574e f88850",
            2.55,
        ),
        landscape(
            "cliff",
            [
                (-120, 169),
                (-12, 219),
                (6, 263),
                (20, 267),
                (29, 308),
                (45, 317),
                (50, 297),
                (61, 299),
                (64, 326),
                (72, 329),
                (73, 335),
                (96, 339),
                (115, 351),
                (156, 354),
                (176, 358),
                (203, 359),
                (212, 373),
                (382, 374),
                (481, 372),
                (516, 357),
                (546, 346),
                (558, 323),
                (565, 326),
                (569, 305),
                (579, 282),
                (582, 249),
                (599, 242),
                (601, 228),
                (645, 200),
            ],
            "201a3d 342047 4a2450 792c53 cd504e",
            2.2,
        ),
    ]
    for l in layers:
        base.paste(l, (0, 0), l)
    envelope()
    squall()
    shores()
    base.crop((120, 0, 720, 360)).resize((1200, 720), 0).save("/tmp/winds-sky.png")
