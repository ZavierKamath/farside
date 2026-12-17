"""Print a coronagraph plate, the lunar ridge, and the planet through the lens."""

from pathlib import Path
import math as m
from random import choice, seed, uniform as u, randint
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as blur, map_coordinates

out = Path(__file__).resolve().parent
rng = np.random.default_rng(149)
seed(142)


def grid(w, h):
    global x, y, W, H
    W, H = w, h
    y, x = np.mgrid[:h, :w].astype("f")


def grain(k, j=None):
    z = rng.standard_normal((H // (j or k) + 1, W // k + 1), dtype="f")
    return np.asarray(Image.fromarray(z).resize((W, H), Image.Resampling.BICUBIC))


def fb():
    return sum(grain(2**k) * 0.79 ** (8 - k) for k in range(9))


def rgb(s):
    return np.array(list(bytes.fromhex(s)), dtype="f")


def col(a):
    return a[..., None]


def mix(a, b, r):
    return a + (b - a) * col(np.clip(r, 0, 1))


def save(a, name, q=90):
    Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(
        out / ("moon-" + name + ".webp"), quality=q, method=6
    )


def corona():
    grid(1800, 1440)
    dx = x + 68
    dy = y - 796
    r = np.hypot(dx, dy)
    a = np.arctan2(dy, dx)
    limb = r - 665
    v, w, z = fb(), fb(), fb()
    plasma = Image.new("F", (W, H))
    d = ImageDraw.Draw(plasma)
    # Thousands of short cuts along the magnetic field, in bundles.
    t = np.linspace(0, 1, 181)
    for angle, h, width, tilt in [
        (-1.1, 131, 0.13, -0.09),
        (-0.79, 61, 0.11, 0.07),
        (-0.52, 242, 0.20, -0.11),
        (-0.49, 163, 0.14, -0.08),
        (-0.24, 46, 0.053, 0.03),
        (0.034, 88, 0.13, -0.1),
        (0.21, 135, 0.17, 0.05),
        (0.43, 66, 0.07, -0.05),
        (0.67, 251, 0.15, -0.07),
        (0.935, 125, 0.14, 0.1),
    ]:
        for i in range(410):
            s = u(0.2, 1.18)
            f = abs(np.sin(m.pi * t)) ** u(0.54, 1.55) * s
            phi = (
                angle
                + width * np.cos(m.pi * t) * (0.34 + 0.68 * s)
                + f * tilt
                + u(-0.02, 0.02)
                + 0.014 * np.sin(t * 12 + s * 9)
            )
            xx = (665 + h * f) * np.cos(phi) - 68
            yy = (665 + h * f) * np.sin(phi) + 796
            j = randint(0, 127)
            k = j + randint(15, 105)
            d.line(list(zip(xx[j:k], yy[j:k])), u(0.15, 0.84), choice([1, 1, 1, 2]))
    cuts = map_coordinates(np.array(plasma), [y + 6 * z, x + 5 * w], order=1)
    brush = 0
    for k in (30, 60, 218, 702, 1700, 4250):
        brush += (
            np.interp(
                a + 0.0024 * v + 0.07 * np.sin(a * 3) * limb / 600,
                np.linspace(-m.pi, m.pi, k),
                rng.standard_normal(k),
            )
            * 0.175
        )
    field = np.maximum(0.06, 1 + brush + 0.16 * z + 0.18 * v)
    h = np.maximum(0, limb - 2.5 * w - 2 * v)
    l = (1.63 * np.exp(-h / 15) + 0.74 * np.exp(-h / 174) + 0.18 * np.exp(-h / 605)) * field
    l += cuts * 0.95 + blur(cuts, 6) * 0.72 + blur(cuts, 17) * 0.56
    l *= np.clip(limb / 2, 0, 1)
    fog = blur(l.astype("f"), 12) + blur(l.astype("f"), 43) * 0.5
    base = (
        rgb("100d21")
        + col(w + z) * rgb("040208")
        + col((v + 0.4) * np.exp(-(abs(a + 0.18) ** 2) * 4)) * rgb("07070c")
    )
    base += (
        col(l.clip(0, 1.08)) * rgb("e72d10")
        + col(l**2) * rgb("091900")
        + col(fog) * rgb("3e1808")
        + col(np.maximum(0, l - 1.53)) * rgb("0b1966")
    )
    base = mix(base, rgb("080813") + col(v) * 2, np.clip(1 - limb, 0, 1))
    base += col(np.exp(-abs(limb) / 8) * field) * rgb("b84611") + col(
        blur(np.exp(-abs(limb) / 3) * field, 9)
    ) * rgb("ffa787")
    base += col(np.exp(-(((y - 1243) / 140) ** 2))) * rgb("4d1e25")
    stars = np.zeros((H, W), dtype="f")
    for _ in range(6100):
        i, j = randint(1, W - 2), randint(1, H - 2)
        if limb[j, i] > 60:
            stars[j, i] = u(0.05, 0.94) ** 4
    dust = blur(stars, 1.13) * 4 + blur(stars, 2.5) * 9 + blur(stars, 8) * 34
    base += col(dust) * rgb("ffe0c8") + col(grain(1) * 6.3 + grain(3) * 2.4 + grain(17, 2) * 0.94)
    save(base, "flare", 93)


def town():
    grid(1800, 1440)
    plate = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(plate)
    ink = "#090819"
    light = "#ffbf75"
    ice = "#97b2cf"
    scarlet = "#ff6640"
    glow = "#ffdf89"

    def line(points, color, s=2):
        d.line(points, color, s, joint="curve")

    def poly(points, color):
        d.polygon(points, color)

    def box(x, y, w, h, c):
        d.rectangle((x, y, x + w, y + h), c)

    def dot(x, y, r, c):
        d.ellipse((x - r, y - r, x + r, y + r), c)

    def ridge(anchors, palette):
        a = np.interp(np.arange(W), *zip(*anchors))
        z = a + sum(
            np.interp(np.arange(W), np.linspace(0, W, k), rng.normal(0, 122 / k**0.6, k))
            for k in [41, 80, 193, 573, 1356]
        )
        for i, b in enumerate(z):
            line([(i, b), (i, H)], palette[0], 1)
        for _ in range(1800):
            i = randint(0, W - 2)
            j = min(i + randint(4, 70), W - 1)
            k = (i + j) // 2
            b = tuple((q, z[q]) for q in range(i, j, 2))
            v = u(2, 86)
            e = (j + u(-85, 55), z[k] + v)
            poly(
                [*b, e, (i + v * 0.09, z[i] + v * 0.66)],
                choice(palette[1:] if z[i] < z[j] else palette[:2]),
            )
            if randint(0, 2) == 0:
                line([(i, z[i]), e], palette[1], 1)

    ridge(
        [
            (0, 1010),
            (148, 1070),
            (267, 975),
            (385, 1112),
            (756, 1204),
            (991, 1158),
            (1136, 1179),
            (1270, 1108),
            (1355, 1152),
            (1574, 1094),
            (1702, 1010),
            (1800, 954),
        ],
        ["#302342", "#704052", "#df7962", "#ffb372"],
    )
    ridge(
        [(0, 1160), (630, 1225), (1182, 1289), (1367, 1172), (1450, 1204), (1630, 1131), (1800, 1094)],
        ["#161631", "#392c50", "#825167", "#d77157"],
    )

    def truss(x, y, w, h):
        box(x, y, w, h, ink)
        line([(x + w, y), (x + w, y + h)], "#51455d", 2)
        for j in range(int(h // w)):
            v = y + j * w
            line([(x, v), (x + w, v + w), (x, v + w), (x + w, v)], "#45405c")

    for xx in (72, 87, 706, 792, 1289, 1412):
        yy = randint(980, 1170)
        truss(xx, yy, randint(6, 12), 1330 - yy)
        line([(xx + 5, yy), (xx + 5, yy - 48)], ink, 3)
        dot(xx + 5, yy - 48, 4, scarlet)
    for i in range(79):
        xx = randint(0, 1490)
        yy = 1209 + randint(0, 128) + int(41 * m.sin(xx / 110))
        w = randint(34, 99)
        box(xx, yy, w, 173, ink)
        box(xx + 4, yy + 3, w - 5, 10, "#352c41")
        line([(xx, yy), (xx + w, yy)], choice([light, "#ac5346"]), 2)
        for j in range(xx + 5, xx + w - 6, 9):
            box(j, yy + randint(18, 21), 5, 4, choice([ink, light, ink, ice, glow]))
        if i % 4 == 0:
            truss(xx, yy - 24, 6, 28)
    # Open dome. Thin ribs catch the last orange light.
    for xx, yy, r in [(1160, 1226, 65), (240, 1181, 95), (491, 1122, 157)]:
        box(xx - r, yy, 2 * r, 190, ink)
        dot(xx, yy, r, ink)
        for a in np.linspace(0, 1, 14):
            theta = np.linspace(-m.pi / 2, 0, 74)
            pts = [(xx + r * m.cos(t) * a, yy + r * m.sin(t)) for t in theta]
            line(pts, "#564459" if a < 0.91 else light, 2)
        for z in [0, 8, 39, 63]:
            line([(xx - r - 4, yy + z), (xx + r + 4, yy + z)], "#554056" if z else light, 4)
        for k in range(xx - r + 7, xx + r - 9, 15):
            box(k, yy + 19, 8, 8, choice([light, ink, glow, ice]))
        for y1 in range(yy + 75, yy + 125, 13):
            box(xx + r - 6, y1, 5, 6, light)
        for a in [0, 0.03, 0.05, 0.58]:
            theta = np.linspace(-m.pi / 2, 0, 74)
            line(
                [
                    (xx + int(r * 0.33) + r * m.cos(t) * a * 0.47, yy + r * m.sin(t) * 0.953)
                    for t in theta
                ],
                ink,
                9,
            )
        if r == 157:
            line([(xx + 11, yy - 50), (xx + 165, yy - 235)], ink, 73)
            for angle in [0, 1]:
                x0 = xx + (-10 if angle else 30)
                y0 = yy - 70
                line([(x0, y0), (x0 + 131, y0 - 176)], "#412f45", 6)
            for k in range(5):
                u1 = xx + 119 + 9 * k
                v1 = yy - 190 - 11 * k
                line([(u1 - 39, v1 - 27), (u1 + 36, v1 + 31)], ink, 11)
                line([(u1 - 39, v1 - 32), (u1 + 36, v1 + 26)], light if k == 4 else "#705163", 3)
            line([(xx + 206, yy - 202), (xx + 65, yy - 52)], scarlet, 3)
            for k in range(20):
                line([(xx - r + k * 16, yy - 18), (xx - r + k * 16, yy)], ink, 3)
            line([(xx - r, yy - 16), (xx + r, yy - 16)], ink, 4)
    ridge(
        [
            (0, 1197),
            (150, 1287),
            (476, 1258),
            (760, 1320),
            (916, 1357),
            (1273, 1283),
            (1398, 1331),
            (1588, 1240),
            (1800, 1194),
        ],
        [ink, "#111124", "#221d35", "#41334c"],
    )
    p = np.asarray(plate).astype("f")
    p[..., :3] += col(grain(1) * 5 + grain(3) * 1.7)
    save(p[780:], "ridge", 92)


def planet():
    grid(840, 840)
    a = (x - 420) / 398
    b = (y - 420) / 398
    r = np.hypot(a, b)
    z = np.sqrt(np.maximum(0, 1 - r * r))
    noise = fb()
    f = fb()
    w = b + 0.14 * a - 0.12 * z + 0.02 * noise + 0.014 * f
    base = mix(
        rgb("351836"),
        rgb("f78340"),
        0.54 + np.sin(w * 16) * 0.22 + np.sin(w * 32 + f * 0.32) * 0.21 + noise * 0.07,
    )
    base = mix(base, rgb("ffe7a0"), np.maximum(0, noise + f * 0.12 + np.sin(w * 5)) * 0.31)
    base = mix(base, rgb("0c0b21"), 0.44 + 0.98 * a + 0.3 * b + 0.21 * z + f * 0.013)
    base += (
        col(np.exp(-abs(1 - r) / 0.025) * np.clip(-a + 0.24, 0.08, 1)) * rgb("ffc187")
        + col(grain(1)) * 5
    )
    save(np.dstack([base, np.clip((1 - r) * 398, 0, 1) * 255]), "puddle")


if __name__ == "__main__":
    corona()
    town()
    planet()
