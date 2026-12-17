"""Weave the layers of Seven Threads Home. Run with Pillow, NumPy and SciPy."""

from pathlib import Path
from math import pi, tau, cos, sin, atan2, hypot
import random
import numpy as np
from scipy.ndimage import map_coordinates, distance_transform_edt
from PIL import Image, ImageDraw

OUT = Path(__file__).parent
P = np.array
rng = np.random.default_rng(121)
random.seed(121)
U, pick = random.uniform, random.choice
# Dyed wool, silk and metallic couching thread. The brighter tones leave room for shade.
(
    ink,
    aub,
    plum,
    wine,
    rose,
    red,
    orange,
    ochre,
    gold,
    butter,
    white,
    teal,
    jade,
    mint,
    ice,
    blue,
    sea,
    sky,
    smoke,
    mauve,
    brass,
    rust,
) = range(22)
colors = [
    "160e26",
    "3a1734",
    "582046",
    "882243",
    "c41e48",
    "fc3d43",
    "ff7536",
    "df6425",
    "ffb421",
    "ffdc74",
    "fff6d3",
    "0b4866",
    "008f99",
    "1ad9c3",
    "aeffe2",
    "183a70",
    "216c9c",
    "56c6dc",
    "534066",
    "8e5e76",
    "b77840",
    "963533",
    "463055",
    "372747",
    "392240",
    "582e48",
    "285064",
    "7673a1",
    "84688f",
    "b78e8a",
    "498997",
    "ffac70",
]
palette = P([[int(h[i : i + 2], 16) for i in [0, 2, 4]] for h in colors] + [[0, 0, 0]], "f")


def radial(x, y):
    return lambda a, r: (x + r * cos(a), y + r * sin(a))


def sweep(f, n=32):
    return [f(i / n) for i in range(n + 1)]


def bez(a, b, c, d):
    return sweep(
        lambda u: tuple(
            (1 - u) ** 3 * p + 3 * u * (1 - u) ** 2 * q + 3 * u * u * (1 - u) * r + u**3 * s
            for p, q, r, s in zip(a, b, c, d)
        )
    )


def noise(w, h, l=1):
    if l == 1:
        return rng.standard_normal((h, w), dtype="f")
    a = rng.standard_normal((round(h / l) + 1, round(w / l) + 1), dtype="f")
    return np.asarray(Image.fromarray(a).resize((w, h), Image.Resampling.BICUBIC))


def save(img, stem, q=94):
    img.save(OUT / f"fleet-{stem}.webp", quality=q, method=5)


class Loom:
    # Each pixel in the pattern records both a dye and the direction of the needle.
    def __init__(self, w, h, s=3):
        self.wh = (w, h)
        self.s = s
        self.pattern = Image.new("I", (w * s, h * s), -1)
        self.d = ImageDraw.Draw(self.pattern)

    def dye(self, c, a):
        return c + 64 * round(a % pi * 80 / pi)

    def poly(self, pts, c, a=0):
        self.d.polygon([(x * self.s, y * self.s) for x, y in pts], self.dye(c, a))

    def dot(self, p, r, c, a=0.85):
        x, y = p
        s = self.s
        self.d.ellipse(((x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s), self.dye(c, a))

    def cord(self, pts, c, w=2, closed=False):
        pts = list(pts)
        if closed:
            pts.append(pts[0])
        for (x, y), (u, v) in zip(pts, pts[1:]):
            a = atan2(v - y, u - x) + 1.17
            s = self.s
            self.d.line((x * s, y * s, u * s, v * s), self.dye(c, a), max(1, round(w * s)))
            if w >= 1.4:
                self.dot((x, y), w * 0.45, c, a)
        if w >= 1.4:
            self.dot(pts[-1], w * 0.45, c, a)

    def ring(self, p, r, c, w=2):
        self.cord(sweep(lambda u: radial(*p)(u * tau, r), max(24, round(r * 1.3))), c, w)

    def bead(self, p, r, c, light=white):
        x, y = p
        self.dot(p, r + 1.1, aub)
        self.dot(p, r, c)
        self.dot((x - 0.19 * r, y - 0.32 * r), 0.44 * r, light)

    def star(self, p, r, c):
        R = radial(*p)
        for i in range(8):
            a = i * pi / 4
            k = r * (0.48 if i % 2 else 1)
            self.poly([p, R(a - 0.44, r * 0.22), R(a, k), R(a + 0.44, r * 0.22)], c, a + 0.25)
            self.poly([p, R(a + 0.44, r * 0.22), R(a, 0.9 * k)], gold if c == white else orange, a + 1.2)
        self.dot(p, r * 0.125, white)

    def render(self, stem, q=95):
        s = self.s
        w, h = self.pattern.size
        z = np.asarray(self.pattern)
        idx = z % 64
        # Sink the needle at the edge of each region; twist highlights around the yarn.
        rim = (idx != np.roll(idx, 1, 0)) | (idx != np.roll(idx, 1, 1))
        D = distance_transform_edt(~rim).astype("f") / s
        y, x = np.mgrid[:h, :w].astype("f") / s
        X = x + 0.32 * noise(w, h, 6 * s) + 0.13 * noise(w, h, 1.6 * s)
        Y = y + 0.32 * noise(w, h, 6 * s) + 0.13 * noise(w, h, 1.6 * s)
        a = (z // 64).astype("f") * (pi / 80)
        u = X * np.cos(a) + Y * np.sin(a)
        v = Y * np.cos(a) - X * np.sin(a)
        ridge = 2.86 * v + 0.18 * np.sin(2.2 * u)
        end = np.maximum(0, np.cos(0.42 * u + np.sin(np.floor(v / 2.2) * 13) * 2.9)) ** 8
        lum = (
            1.04
            + 0.218 * np.cos(ridge)
            + 0.13 * np.sin(ridge * 2 - 2 * u)
            + 0.095 * np.cos(4.7 * v + 1.4 * u)
            - 0.22 * end
        )
        lum += 0.065 * noise(w, h, s) + 0.057 * noise(w, h, 4 * s) + 0.11 * noise(w, h)
        lum *= 1 - 0.27 * np.exp(-1.45 * D)
        lum += 0.23 * (np.roll(D, 1, 0) - np.roll(D, -1, 0)) * (-s * 0.5)
        tex = palette[np.where(z < 0, -1, idx)] * lum[:, :, None]
        A = (z >= 0).astype("f")
        dy = 0.23 * noise(w, h, 2.4 * s) + 0.15 * noise(w, h, s) + 0.15 * noise(w, h)
        dx = 0.23 * noise(w, h, 2.4 * s) + 0.15 * noise(w, h, s) + 0.15 * noise(w, h)
        m = [(y + dy) * s, (x + dx) * s]
        rgba = np.stack(
            [map_coordinates(channel, m, order=1) for channel in [*tex.transpose(2, 0, 1), 255 * A]], 2
        )
        img = Image.fromarray(np.clip(rgba, 0, 255).astype("uint8"))
        img = img.resize(self.wh, Image.Resampling.LANCZOS)
        if stem:
            save(img, stem, q)
        return img


def skycloth():
    # Woven twill with separate warp and weft. A diagonal river of violets recedes behind it.
    s = 2
    w, h = 1200 * s, 960 * s
    y, x = np.mgrid[:h, :w].astype("f") / s
    N = lambda l: noise(w, h, l * s)
    X = x + 0.19 * N(2) + 0.51 * N(12) + 2.3 * N(75) + 7 * np.sin(y * 0.006 + x * 0.002)
    Y = y + 0.19 * N(2) + 0.51 * N(12) + 2.3 * N(75) + 6 * np.cos(x * 0.008 + y * 0.005)
    galaxy = (x + 0.96 * y - 991) + 80 * np.sin(0.009 * y) + N(100) * 36 + N(34) * 12
    band = np.exp(-(((galaxy + 55) / 197) ** 2))
    band *= np.clip(0.54 + 0.22 * N(86) + 0.13 * N(31) + 0.067 * N(9) + 0.05 * N(3), 0.07, 1.25)
    shade = 1 - 0.19 * ((x - 600) ** 2 + (y - 480) ** 2) / 550000 + 0.067 * N(38) + 0.048 * N(7)
    warp = np.cos(2.11 * X)
    weft = np.cos(2.03 * Y)
    cloth = 0.22 * (warp + weft) + 0.154 * np.sin(1.055 * X + 1.015 * Y) + 0.076 * N(1)
    base = P([19, 13, 34], "f") + band[:, :, None] * P([34, 16, 44], "f")
    base += np.exp(-((x - 1170) ** 2 + (y - 423) ** 2) / 96000)[:, :, None] * P([27, 4, 1], "f")
    base += np.exp(-((x - 10) ** 2 + (y - 592) ** 2) / 72000)[:, :, None] * P([0, 15, 19], "f")
    a = base * (shade + cloth)[:, :, None] + (noise(w, h) * 6)[:, :, None]
    img = Image.fromarray(np.clip(a, 0, 255).astype("uint8")).resize(
        (1200, 960), Image.Resampling.LANCZOS
    )
    l = Loom(1200, 960, s=2)
    # Running stitches along circles of declination.
    for cx, cy, r, lo, hi in [
        (-86, 576, 312, -1.59, 1.58),
        (1238, 423, 365, 1.5, 4.7),
        (788, 2090, 1326, 3.52, 5.34),
        (423, -952, 1155, 0.53, 2.1),
        (423, -952, 1161, 0.53, 2.1),
    ]:
        R = radial(cx, cy)
        for a in np.arange(lo, hi, 12 / r):
            if random.random() > 0.12:
                l.cord([R(a, r), R(a + U(4, 9) / r, r)], pick([23, 22, 24]), 1)
    for i in range(2800):
        x = U(0, 1200)
        y = U(0, 960)
        if i < 2200:
            x = 991 - 0.96 * y - 80 * sin(0.009 * y) + random.gauss(0, 113)
        l.dot((x, y), U(0.28, 1.17), pick([22, 23, 24, 25, 26, 27, 28, 29]))
    for i in range(295):
        x, y = U(0, 1200), U(0, 960)
        r = U(0.85, 3.36)
        l.dot((x, y), r, pick([red, 27, 26, 29, brass, wine, sky, blue, gold, mauve, white]))

    # Two tiny animals charted in knots, the bird and the fox.
    def constellation(x, y, paths, thread, beads):
        for path in paths:
            p = [(x + a, y + b) for a, b in path]
            for A, B in zip(p, p[1:]):
                n = max(1, int(hypot(B[0] - A[0], B[1] - A[1]) / 7))
                for j in range(n):
                    l.cord(
                        [
                            tuple((1 - t) * a + t * b for a, b in zip(A, B))
                            for t in (j / n, (j + 0.76) / n)
                        ],
                        thread,
                        1.65,
                    )
            for A in p:
                l.dot(A, U(1.8, 3.35), pick(beads))

    constellation(
        44,
        128,
        [
            [
                (0, 91),
                (67, 40),
                (33, 13),
                (2, -61),
                (38, -38),
                (81, -2),
                (88, 25),
                (120, 7),
                (135, 11),
                (208, -25),
            ],
            [(135, 11), (119, 32), (95, 60), (61, 66), (15, 119), (26, 92), (0, 91)],
            [(2, -61), (58, 18), (79, 33)],
            [(88, 25), (124, -43), (143, -69), (129, -7)],
            [(61, 66), (67, 40), (88, 25)],
        ],
        26,
        [30, 29, brass, 28],
    )
    constellation(
        871,
        799,
        [
            [
                (0, 12),
                (41, 4),
                (56, -28),
                (73, -10),
                (92, -36),
                (97, 12),
                (146, 38),
                (176, 30),
                (211, -10),
                (260, -39),
                (230, 12),
                (196, 60),
                (151, 68),
                (167, 103),
                (146, 96),
                (119, 70),
                (73, 61),
                (40, 92),
                (17, 87),
                (55, 52),
                (30, 25),
                (0, 12),
            ],
            [(30, 25), (53, 15), (73, -10)],
            [(55, 52), (74, 35), (97, 12)],
            [(119, 70), (146, 38), (151, 68)],
        ],
        25,
        [mauve, brass, rust, 29],
    )
    for x, y, r, c in [
        (97, 143, 12, white),
        (235, 310, 19, orange),
        (297, 65, 13, gold),
        (576, 93, 27, white),
        (475, 292, 9, sky),
        (688, 232, 10, gold),
        (1054, 96, 23, gold),
        (1110, 737, 15, orange),
        (249, 834, 22, gold),
        (486, 878, 15, white),
        (924, 814, 12, orange),
        (654, 615, 14, sky),
        (74, 911, 11, sky),
        (315, 530, 12, white),
        (742, 478, 8, white),
    ]:
        l.star((x, y), r, c)
    embroidery = l.render(None)
    img.paste(embroidery, mask=embroidery.getchannel("A"))
    save(img, "night", 94)


def earth():
    l = Loom(226, 484)
    cx, cy = -75, 238
    C = cx, cy
    R = radial(*C)
    for r, c in [
        (220, teal),
        (216, sea),
        (209, jade),
        (204, teal),
        (198, ice),
        (193, jade),
        (186, blue),
        (173, sea),
        (163, blue),
    ]:
        l.dot(C, r, c, r * 0.32)
    for r, c, w in [(216, mint, 2), (203, blue, 3), (199, white, 3.6), (184, sky, 2), (176, mint, 1.5)]:
        l.ring(C, r, c, w)
    for j in range(-22, 23):
        a = j * 0.057
        l.cord([R(a, 181), R(a + 0.006, 191)], ice if j % 3 else gold, 2.1)
        if j % 2:
            l.dot(R(a, 210), 2.7, mint)
        if j % 4 == 0:
            l.cord([R(a, 218), R(a, 227)], mint, 1.5)
            l.dot(R(a, 230), 2, white)
    for j in range(22):
        y = cy - 170 + j * 16
        path = []
        for i in range(121):
            pt = (i, y + 3.5 * sin(0.105 * i + j * 0.62) + 3 * sin(j + i / 13))
            if hypot(pt[0] - cx, pt[1] - cy) < 171:
                path.append(pt)
        if len(path) > 1:
            l.cord(path, sea if j % 3 else teal, 7)
            l.cord([(x, y - 2) for x, y in path], sky if j % 4 == 0 else sea, 1.5)
    # Europe, North Africa and the Rift on the sunlit side.
    continents = [
        [
            (-20, 142),
            (6, 133),
            (9, 125),
            (20, 124),
            (19, 114),
            (28, 111),
            (29, 101),
            (45, 125),
            (48, 142),
            (56, 154),
            (51, 168),
            (43, 158),
            (30, 154),
            (24, 169),
            (32, 172),
            (36, 183),
            (20, 170),
            (12, 169),
            (0, 162),
            (-8, 174),
        ],
        [
            (-12, 192),
            (10, 185),
            (20, 188),
            (24, 196),
            (35, 198),
            (40, 205),
            (51, 202),
            (69, 231),
            (80, 232),
            (73, 247),
            (60, 260),
            (58, 273),
            (63, 279),
            (56, 285),
            (53, 303),
            (38, 316),
            (28, 315),
            (26, 302),
            (19, 289),
            (18, 273),
            (7, 254),
            (-11, 257),
        ],
        [(50, 184), (67, 192), (84, 198), (89, 213), (71, 224), (65, 213)],
        [(69, 281), (78, 273), (75, 291), (68, 296)],
        [(9, 116), (15, 106), (17, 114), (13, 118)],
    ]
    for p in continents:
        l.poly(p, jade, 0.53)
        l.cord(p, mint, 4, True)
    for p in [
        [(-7, 203), (12, 192), (19, 199), (39, 205), (55, 218), (23, 213), (13, 221), (-6, 216)],
        [(13, 246), (27, 253), (50, 242), (40, 255), (49, 267), (35, 275)],
        [(34, 122), (45, 145), (37, 144), (27, 133)],
    ]:
        l.poly(p, mint, 2)
    for x, y in [(6, 226), (15, 229), (43, 281), (36, 292), (39, 164), (5, 176), (7, 137), (64, 202)]:
        l.dot((x, y), 2, gold)
    for x, y, r in [
        (10, 181, 12),
        (34, 235, 13),
        (14, 324, 18),
        (65, 166, 6),
        (75, 262, 8),
        (-4, 282, 8),
    ]:
        l.cord(sweep(lambda u: (x + r * u * cos(u * 15), y + 0.61 * r * u * sin(u * 15)), 72), white, 4)
        l.cord([(x - r * 0.8, y + 2), (x - 2 * r, y + 2 + U(-4, 4))], ice, 2.8)
    l.render("earth")


def dish():
    l = Loom(160, 160)
    # The rim and struts foreshorten differently. Tip at (125,80).
    mount = [(10, 46), (59, 65), (62, 101), (17, 116), (36, 81)]
    l.poly(mount, ochre, 1.7)
    l.cord(mount, white, 5, True)
    l.poly([(28, 58), (51, 75), (43, 87)], blue)
    l.poly([(28, 108), (53, 95), (42, 89)], aub)
    l.bead((47, 81), 15, red)
    l.bead((47, 81), 9, gold)
    for y in (19, 141):
        l.cord([(93, y), (125, 80)], aub, 6)
        l.cord([(93, y), (125, 80)], butter, 3)
    curve = sweep(lambda u: (49 + 44 * (2 * u - 1) ** 2, 19 + 122 * u))
    l.poly(curve, orange, 0.15)
    l.cord(curve, white, 6)
    for i in range(1, 7):
        l.cord(sweep(lambda u: (49 + 44 * (2 * u - 1) ** 2, 19 + 122 * u))[i::6][:2], butter, 2)
    l.dot((93, 80), 1, gold)
    for w, c in [(17, white), (14, gold), (10, ochre)]:
        l.poly(sweep(lambda u: (93 + w * cos(tau * u), 80 + 61 * sin(tau * u)), 80), c, 1.54)
    for i in range(10):
        y = 29 + i * 11
        d = 10 * (1 - ((y - 80) / 61) ** 2) ** 0.5
        l.cord([(93 - d, y), (93 + d, y + 1)], gold, 2)
    l.cord([(85, 80), (125, 80)], aub, 8)
    l.cord([(85, 80), (125, 80)], red, 5)
    l.bead((125, 80), 13, rose)
    l.bead((125, 80), 8, gold)
    l.render("dish")


def sun():
    l = Loom(424, 424)
    C = (212, 212)
    R = radial(*C)
    for r, c in [
        (203, rose),
        (198, orange),
        (193, gold),
        (189, wine),
        (183, red),
        (178, orange),
        (151, rose),
        (142, gold),
        (139, rust),
        (135, red),
        (121, butter),
        (116, ochre),
        (100, gold),
        (94, white),
    ]:
        l.dot(C, r, c, r * 0.28)
    for j in range(44):
        a = j * tau / 44
        b = a + pi / 44
        tooth = [R(a - 0.07, 178), R(a + 0.07, 178), R(a, 149)]
        l.poly(tooth, red, a - 0.8)
        l.cord(tooth, gold, 2.4, True)
        l.dot(R(a, 169), 3, butter)
        l.dot(R(a, 169), 1.4, rose)
        l.dot(R(b, 157), 3, rose)
        l.cord([R(b - 0.008, 187), R(b + 0.033, 196)], orange, 3)
    for r, c, w in [
        (201, red, 4.5),
        (196, gold, 4),
        (190, rose, 3),
        (181, ochre, 3),
        (149, rose, 4),
        (144, butter, 2),
        (139, rust, 2),
        (119, butter, 4),
        (104, orange, 5),
    ]:
        l.ring(C, r, c, w)
    for j in range(132):
        a = j * tau / 132
        l.cord([R(a - 0.016, 120), R(a + 0.05, 136)], orange if j % 2 else gold, 4.8)
        if j % 3 == 0:
            l.dot(R(a, 190), 2.5, butter)
    l.render("sun")
    l = Loom(244, 244)
    C = (122, 122)
    R = radial(*C)
    for r, c in [(116, orange), (114, gold), (109, orange), (95, gold), (74, butter), (61, white)]:
        l.dot(C, r, c, r * 0.51)
    for j in range(20):
        a = j * tau / 20
        for d, c, w in [(0, red, 5), (0.04, gold, 4)]:
            h = radial(*R(a + d, 96))
            l.cord(sweep(lambda u: h(a + 0.4 - u * 8, 1 + u * 13), 40), c, w)
        l.cord([R(a - 0.065, 89), R(a, 73), R(a + 0.04, 79)], orange, 2.5)
    for i in range(4):
        l.cord(sweep(lambda u: R(i * pi / 2 + u * 5, 4 + u * 59), 90), butter, 4)
    l.ring(C, 111, butter, 2.5)
    l.ring(C, 82, butter, 4)
    l.ring(C, 61, gold, 4)
    l.render("heart")
    # Each flame can move on its own pivot behind the braided rim.
    l = Loom(192, 6 * 90)
    for j in range(6):
        Y = 45 + j * 90
        c, b, g = [
            (rose, orange, gold),
            (red, gold, butter),
            (rust, red, orange),
            (gold, orange, butter),
            (rose, red, gold),
            (orange, red, gold),
        ][j]

        def ray(t, side=0):
            amp = [9, 4, 17, -7, -10, 9][j]
            wave = sin(t * 6.34) * amp + sin(t * 3.4) * 7
            width = (1 - t) ** 1.6 * 20 + sin(t * 3.14) ** 1.9 * (4 if j % 2 else -1)
            return (6 + t * 149, Y + wave + side * width)

        l.poly(sweep(lambda t: ray(t, -1)) + sweep(lambda t: ray(1 - t, 1)), c, j + 0.5)
        l.poly(sweep(lambda t: ray(t, -0.8)) + sweep(lambda t: ray(1 - t, 0.16)), b, -0.65)
        l.cord(sweep(lambda t: ray(t)), g, 3.1)
        l.cord(sweep(lambda t: ray(t, 0.89)), b, 2.1)
        for i in range(7):
            u = i * 0.07
            l.cord([ray(u, 0.68), ray(u + 0.04, 0.28)], g, 1.9)
        if j % 2:
            l.cord(sweep(lambda t: ray(t, -1.34)), b, 1.5)
            l.bead((164, Y), 4, g)
        else:
            l.cord(sweep(lambda t: (6 + t * 112, Y + 27 + t * 7 + sin(t * 6) * 5)), c, 2)
            l.dot((119, Y + 33), 3, g)
            l.dot((168, Y), 3.2, b)
            l.dot((180, Y), 1.5, butter)
    l.render("rays")


def wings():
    # A separate panel for each half lets the spars flex around the spindle.
    l = Loom(6 * 152, 128)
    for j in range(6):
        x = j * 152 + 70
        y = 119
        silk, mid, deep, border, bead = [
            (ice, jade, teal, white, gold),
            (butter, red, rose, gold, white),
            (white, orange, rose, white, mint),
            (gold, rose, wine, orange, white),
            (white, gold, ochre, butter, mint),
            (mint, jade, blue, ice, gold),
        ][j]

        def p(u, v):
            return x + u, y - v

        def patch(pts, c, a):
            l.poly([p(*z) for z in pts], c, a)

        def hem(pts, c, w):
            l.cord([p(*z) for z in pts], c, w)

        # Shallow double curves along the leading and trailing edges.
        tips = [7, 15, 12, 8, 9, 18]
        T = tips[j]
        shoulder = [64, 54, 62, 68, 63, 54][j]
        outline = (
            bez(p(-18, 6), p(-10, 47), p(7, 68), p(T, 106))
            + bez(p(T, 106), p(29, 65), p(44, 48), p(shoulder, 14))
            + [p(23, -1), p(-12, -3)]
        )
        l.poly(outline, mid, 0.57)
        l.cord(outline, aub, 6, True)
        patch([(-13, 11), (-3, 51), (T, 101), (23, 46), (18, 25)], silk, 2.1)
        patch([(T, 99), (22, 35), (34, 54)], border, 0.54)
        patch([(26, 56), (53, 15), (24, 12)], deep, 2.73)
        patch([(-11, 14), (18, 24), (49, 13), (13, 4)], deep, 0.8)
        hem([(T, 99), (19, 40), (11, 19)], gold, 2.1)
        for k in range(5):
            v = 16 + k * 6.7
            hem([(26, v), (47 - 4.6 * k, v + 2)], silk if j != 1 else gold, 2.4)
        hem([(-14, 7), (9, 17), (37, 12), (56, 15)], gold, 3.1)
        hem([(-9, 29), (6, 57), (12, 92)], border, 2)
        l.cord(outline, border, 4.1, True)
        hem([(T, 105), (-2, 57), (-17, 9)], silk, 2)
        l.bead(p(T, 106), 4.3, gold)
        if j in [1, 5]:
            patch([(-7, 35), (9, 58), (18, 35), (6, 20)], deep, 2)
            patch([(-3, 35), (8, 52), (15, 35), (6, 24)], mid, 1)
            l.star(p(6, 35), 10, bead)
            hem([(5, 58), (11, 70), (17, 58)], mid, 2)
        elif j in [0, 3]:
            l.dot(p(6, 37), 11, deep)
            l.ring(p(6, 37), 8.1, mid, 2.6)
            l.dot(p(6, 37), 5.6, bead)
            l.dot(p(7, 37), 2.1, deep)
            for v in [53, 61, 69]:
                l.dot(p(10, v), 1.8, mid)
        else:
            l.dot(p(6, 37), 10, deep)
            for i in range(10):
                l.dot(radial(*p(6, 37))(i * tau / 10, 9), 2.7, mid)
            l.dot(p(6, 37), 6.7, bead)
            l.dot(p(6, 37), 3.2, deep)
            for v in [56, 67, 78]:
                hem([(5, v - 4), (11, v + 1), (16, v - 4)], mid, 2.4)
        hem([(14, 4), (43, 6), (65, 15)], border, 3)
        l.bead(p(65, 15), 4.6, bead)
        hem([(-58, 0), (-14, 13), (-6, 21)], border, 2.2)
    l.render("sails", 97)
    l = Loom(6 * 152, 76)
    for j in range(6):
        x = j * 152 + 70
        y = 38
        edge, core, eye = [
            (gold, teal, ice),
            (orange, wine, gold),
            (white, rose, ice),
            (gold, wine, white),
            (orange, rose, white),
            (ice, teal, white),
        ][j]
        l.cord([(x - 62, y), (x + 60, y)], gold, 4)
        for a, b, c in [(43, 14, aub), (39, 12, gold), (30, 8, edge)]:
            l.poly([(x - a, y), (x - 4, y - b), (x + a, y), (x - 4, y + b)], c, 1.4)
        l.cord([(x - 49, y), (x + 53, y)], white, 2.1)
        for k in range(3):
            l.dot((x + 20 + k * 7, y), 2.7, core if (j + 1) & (1 << k) else white)
        l.bead((x - 59, y), 5, gold)
        l.dot((x, y), 16, core)
        l.ring((x, y), 13, edge, 3.6)
        l.dot((x, y), 9, eye)
        l.dot((x, y), 6, blue)
        l.dot((x - 1, y - 1), 3, white)
    l.render("keels", 97)
    # A goldwork brooch that catches each packet as it leaves the star.
    l = Loom(112, 112)
    C = (56, 56)
    R = radial(*C)
    for j in range(8):
        a = j * pi / 4
        pts = [R(a - 0.37, 15), R(a, 48 if j % 2 == 0 else 36), R(a + 0.37, 15)]
        l.poly(pts, gold, a + 1)
        l.cord(pts, white, 2.5, True)
    for r, c in [(26, rose), (21, gold), (17, wine), (13, orange), (8, white)]:
        l.dot(C, r, c)
    for j in range(12):
        l.dot(R(j * pi / 6, 20), 2, white)
    l.render("source")
    l = Loom(128, 64)
    for j in range(2):
        cy = 32 + j * 64
        C = cy, 32
        R = radial(*C)
        back, join, silk = (teal, jade, ice) if j == 0 else (wine, rose, gold)
        l.dot(C, 14, back)
        l.ring(C, 11, join, 4)
        l.ring(C, 14, silk, 2.3)
        for k in range(8):
            a = k * pi / 4
            l.dot(R(a, 12), 1.55, white)
            l.poly([R(a - 0.46, 6), R(a, 26 if k % 2 == 0 else 13), R(a + 0.46, 6)], silk, a + 1)
        l.dot(C, 8, white)
        l.star(C, 10, white)
    l.render("packet")


if __name__ == "__main__":
    skycloth()
    earth()
    dish()
    sun()
    wings()
