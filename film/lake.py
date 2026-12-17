"""The Far Lake. Run `python film/lake.py` with Pillow, SciPy and NumPy.

The painting is built at 960 x 540 and saved at 2x using nearest neighbours.
It uses two fixed random streams, one for the clouds and one for the rest
of the landscape. No source images or external assets.
"""

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates, gaussian_filter, distance_transform_edt
from scipy.interpolate import CubicSpline

# Each mark is two screen pixels. Heights and distances below are in marks.
w, h = 960, 540
rng = np.random.default_rng(3913)
Y, X = np.mgrid[:h, :w].astype(float)
clip = lambda a: np.clip(a, 0, 1)


def col(c):
    return np.array(list(bytes.fromhex(c)), float)


def mix(a, b, t):
    return a + (b - a) * clip(t)[..., None]


def ramp(t, cs, stops=None):
    colors = np.stack([col(c) for c in cs.split()])
    if stops is None:
        stops = np.linspace(0, 1, len(colors))
    return np.stack([np.interp(t, stops, c) for c in colors.T], -1)


def n(a, b, x=X, y=Y):
    v = rng.normal(size=(min(620, int(h / b) + 16), min(1020, int(w / a) + 16)))
    return map_coordinates(v, [y / b, x / a], mode="grid-wrap", order=3)


def field(a, b, k=5, x=X, y=Y, g=0.51):
    return sum(g**i * n(a / 2**i, b / 2**i, x, y) for i in range(k))


def haze(x, y, a, b):
    return np.exp(-((x / a) ** 2) - (y / b) ** 2)


ink = (
    ((X + Y) % 2 - 0.5) * 0.53
    + (X % 2 - 0.5) * 0.18
    + ((X // 2 + Y // 2) % 2 - 0.5) * 0.21
    + rng.uniform(-0.24, 0.24, X.shape)
)


def grade(x, N):
    return np.floor(x * N + ink + 0.5) / N


sx, sy = 565, 105
sun = np.hypot(X - sx, Y - sy)
# Indigo into vermilion, trailing the upper winds.
sky = ramp(
    grade((Y + 5 * n(85, 19) + 3 * n(42, 3) + 8 * np.cos(X / 97)) / 136, 23),
    "292653 6c3f78 ba5076 f77360 ffaa61 ffdb83",
)
sky = mix(sky, col("ffbb65"), haze(X - sx, Y - sy, 177, 103) * 0.86)
for i in range(520):
    x = int(rng.uniform(0, w))
    y = int(rng.uniform(0, 1) ** 2 * 92)
    sky[y, x] = mix(sky[y, x], col("fff7d4"), rng.uniform(0.18, 1) * (1 - y / 93))

# The same gas giant, now just above the parapet of the caldera.
px, py, rad = 309, 49, 40
u = ((X - px) * 0.94 - (Y - py) * 0.342) / rad
v = ((X - px) * 0.342 + (Y - py) * 0.94) / rad
r = np.hypot(u, v)
z = np.sqrt(clip(1 - r * r))
lat = v - 0.21 * z + 0.015 * field(0.4, 0.12, 4, u, v)
latitude = lat + 0.014 * np.sin(22 * lat + 3 * u)
stripe = (
    0.05 * np.sin(latitude * 21) + 0.04 * np.cos(latitude * 43) + 0.065 * n(1, 0.043, u * 0, latitude)
)
light = u * 0.63 + v * 0.76 - z * 0.26
planet = ramp(
    grade(0.38 + 0.52 * light + stripe + 0.14 * np.exp(-abs(r - 1) * 17), 15),
    "362457 65326c 9b4476 d3657e fe906c ffd189",
)
planet = mix(planet, col("fff0a0"), np.exp(-abs(r - 1) * 41) * clip(light + 0.28))
sky = mix(sky, col("ff8670"), 0.65 * np.exp(-abs(r - 1) * 9))
sky = mix(sky, planet, (r <= 1) * 0.96)
ring = np.hypot(u, v / 0.213)
for a, b, opacity in [
    (1.31, 1.52, 0.4),
    (1.56, 1.95, 0.88),
    (1.99, 2.21, 0.63),
    (2.27, 2.30, 0.85),
    (2.4, 2.42, 0.6),
]:
    mask = (ring > a) & (ring < b) & ((r > 1) | (v > 0))
    f = (
        0.43
        + 0.36 * u
        + 0.05 * np.cos(159 * ring)
        + 0.16 * np.cos(6.28 * (ring - a) / (b - a))
        + 0.1 * ink
    )
    sky = mix(sky, ramp(f, "873766 db6a80 ffa67b ffd99b fff7c4"), mask * opacity)
for x, y, l in [(424, 34, 4), (435, 29, 1.5), (197, 86, 3)]:
    sky = mix(
        sky, ramp((X - x + Y - y) / l, "6b3466 c9566b ffd589"), (np.hypot(X - x, Y - y) < l) * 0.95
    )
sky = mix(sky, col("ff955f"), clip(Y / 138) ** 2 * 0.61)

# Streams of cloud at two altitudes. Low clouds are edged in fire below.
for i in range(2):
    ny = Y + np.abs(X - sx) * 0.071 + field(110, 27) * 3
    m = field(59, 5 + i * 4, 5, X, ny) + 0.19 * n(54, 1)
    m += 0.85 * np.cos(ny * 0.14 + i * 4) - 1.22
    m -= 2.1 * haze(X - 322, Y - 34, 104, 46) - 0.86 * haze(X - 855, Y - 45, 114, 43)
    value = Y / 175 + 0.22 * np.exp(-sun / 180) + 0.12 * m - 0.26 * np.gradient(m)[0] - 0.08 * i
    cloud = ramp(grade(value, 11), "512959 953464 dd5064 ff8355 ffc55d fff1a0")
    sky = mix(sky, cloud, clip(m * 3) * (0.54 + 0.36 * i))
# Low billows break away from the two shoulders of the pass.
cr = np.random.default_rng(720)
heads = np.full_like(Y, -100)
wx = X + field(21, 13) * 2.1
wy = Y + field(17, 7) * 1.5
for cx, cy, l, m in [
    (31, 36, 139, 25),
    (157, 52, 76, 9),
    (262, 80, 77, 5),
    (382, 75, 49, 6),
    (430, 78, 69, 4),
    (494, 84, 28, 3),
    (725, 54, 89, 13),
    (862, 45, 109, 41),
    (959, 23, 129, 33),
    (671, 68, 59, 6),
]:
    for _ in range(30):
        t = cr.uniform(-1, 1)
        a = cx + t * l
        f = (1 - t * t) ** 0.68
        b = cy - m * f * cr.uniform(0.05, 0.57)
        rx = m * cr.uniform(0.21, 0.71) * f + l * 0.095
        ry = m * cr.uniform(0.23, 0.64) * f + 0.3
        s = np.s_[max(0, int(b - ry) - 9) : int(b + ry) + 9, max(0, int(a - rx) - 10) : int(a + rx) + 10]
        heads[s] = np.maximum(heads[s], ry * (1 - np.hypot((wx[s] - a) / rx, (wy[s] - b) / ry)))
edge_y, edge_x = np.gradient(gaussian_filter(heads, 1.3))
fire = clip((X - sx) * edge_x / (sun + 0.1) - 0.83 * edge_y + 0.24)
bank = (
    0.14
    + 0.11 * field(23, 9)
    + 0.16 * fire
    + 0.49 * fire * np.exp(-abs(heads) / 2.3)
    + 0.42 * Y / 100
    + 0.24 * np.exp(-sun / 122)
)
sky = mix(
    sky, ramp(grade(bank, 13), "542650 812d57 b5395b e45356 ff7e4e ffd571"), clip(heads + 0.5) * 0.93
)
sky = mix(sky, col("ffcf58"), np.exp(-sun / 56) * 1.1)
sky = mix(sky, col("fff4a2"), np.exp(-np.maximum(sun - 20, 0) / 13) * 0.85)
sky[sun < 20.7] = col("fffdd1")
sky = mix(sky, col("ffefa0"), haze(X - sx, Y - 112, 144, 1.2) * 0.55)

# Receding walls. Wind erodes fine vertical fins on the summits, fans
# of talus lower down. Let the atmospheric glow pool between ranges.
scene = sky.copy()


def wall(points, base, rough, palette, flare, air):
    global scene
    outline = np.interp(X, *zip(*points))
    d = clip((Y - outline) / (base - outline + 1e-4))
    warp = X + rough * (0.66 * field(27, 59) + 0.12 * n(4, 7)) + (Y - base) * 0.17 * np.sign(X - sx) * d
    top = np.interp(warp, *zip(*points)) + rough * (field(17, 39, 5, warp, Y) + 0.26 * n(2, 19, warp, Y))
    k = Y - top
    side = np.sign(sx - X)
    slope = gaussian_filter(top, (1, 2), order=(0, 1)) * side
    v = (
        0.21
        + 0.065 * field(21, 44, 4, warp, Y)
        + 0.043 * n(3, 34, warp, Y)
        + 0.23 * clip(slope * 1.1)
        + 0.27 * clip(slope * 0.36)
    )
    v += 0.18 * np.exp(-abs(k) / 2) + 0.19 * clip((Y - base + 29) / 27)
    c = ramp(grade(v, 9), palette)
    c = mix(c, col("ff8844"), flare * np.exp(-abs(X - sx) / 105))
    c = mix(c, col("ffbb61"), flare * haze(X - sx, Y - 128, 62, 48))
    c = mix(c, col(air), 0.66 * clip((Y - base + 24) / 26) ** 1.7)
    scene = mix(scene, c, clip(k + 0.5))


wall(
    [
        (0, 84),
        (154, 98),
        (295, 103),
        (352, 93),
        (374, 112),
        (402, 96),
        (441, 102),
        (461, 95),
        (512, 122),
        (548, 134),
        (575, 132),
        (604, 118),
        (641, 102),
        (659, 108),
        (680, 88),
        (702, 98),
        (740, 74),
        (781, 78),
        (960, 95),
    ],
    148,
    3.0,
    "b94164 cd4c60 e6675b fd8d54 ffc35d",
    0.95,
    "ff9856",
)
wall(
    [
        (0, 93),
        (132, 67),
        (181, 92),
        (202, 84),
        (226, 114),
        (257, 117),
        (284, 104),
        (320, 125),
        (374, 115),
        (397, 130),
        (429, 119),
        (462, 123),
        (496, 138),
        (550, 146),
        (613, 139),
        (651, 132),
        (671, 117),
        (685, 117),
        (715, 92),
        (731, 100),
        (760, 70),
        (814, 84),
        (960, 44),
    ],
    160,
    3.4,
    "8d365e ab3961 ca515c e97655 ffad55",
    0.87,
    "f47857",
)
wall(
    [
        (0, 64),
        (81, 44),
        (98, 50),
        (111, 93),
        (135, 111),
        (143, 69),
        (151, 65),
        (162, 119),
        (191, 127),
        (196, 91),
        (207, 86),
        (210, 104),
        (215, 95),
        (223, 123),
        (251, 139),
        (270, 115),
        (283, 114),
        (288, 130),
        (305, 142),
        (329, 135),
        (364, 150),
        (396, 148),
        (431, 158),
        (465, 161),
        (528, 155),
        (571, 158),
        (622, 154),
        (670, 142),
        (693, 128),
        (708, 134),
        (745, 117),
        (750, 80),
        (765, 71),
        (773, 111),
        (784, 121),
        (795, 55),
        (804, 51),
        (816, 44),
        (828, 83),
        (875, 72),
        (960, 20),
    ],
    178,
    2.7,
    "542951 792956 9e3558 d45154 ff8650",
    0.77,
    "eb6060",
)


# Draw the plan of the basin. Coordinates represent the ground where
# it would meet the water, before projecting the relief above it.
def curve(points, loop=False):
    p = np.asarray(points, float)
    if loop:
        p = np.vstack([p, p[:1]])
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T) ** 0.60)]
    return CubicSpline(t, p, bc_type="periodic" if loop else "natural")(
        np.linspace(0, t[-1], int(t[-1] * 7))
    )


def patch(points):
    im = Image.new("L", (w, h))
    ImageDraw.Draw(im).polygon([tuple(p) for p in curve(points, True)], 1)
    return np.array(im, dtype=bool)


def dist(mask):
    return distance_transform_edt(~mask) - distance_transform_edt(mask)


outline = [
    (216, 287),
    (272, 273),
    (241, 259),
    (309, 244),
    (379, 246),
    (399, 237),
    (363, 223),
    (416, 218),
    (463, 221),
    (492, 215),
    (457, 201),
    (514, 196),
    (571, 207),
    (597, 202),
    (623, 207),
    (609, 216),
    (643, 224),
    (702, 221),
    (751, 234),
    (711, 248),
    (679, 250),
    (699, 263),
    (761, 276),
    (823, 268),
    (853, 277),
    (799, 295),
    (785, 316),
    (728, 331),
    (725, 345),
    (752, 353),
    (790, 362),
    (768, 373),
    (684, 379),
    (634, 400),
    (585, 402),
    (593, 415),
    (654, 416),
    (678, 431),
    (626, 445),
    (565, 438),
    (501, 452),
    (425, 448),
    (393, 434),
    (334, 430),
    (275, 407),
    (305, 390),
    (335, 379),
    (293, 363),
    (216, 358),
    (156, 340),
    (149, 320),
    (195, 316),
    (259, 309),
    (279, 299),
]
warp = field(35, 14) * 5 + field(8, 4) * 1.3
shore = dist(patch(outline)) + warp * clip((Y - 155) / 138 + 0.18)

# Gold braids down the far valley and the near rills of the delta.
river = Image.new("L", (w, h))
pen = ImageDraw.Draw(river)


def thread(points, widths):
    line = curve(points)
    for (x, y), a in zip(
        line, np.interp(np.linspace(0, 1, len(line)), np.linspace(0, 1, len(widths)), widths)
    ):
        pen.ellipse((x - a, y - a * 0.36, x + a, y + a * 0.36), 255)


thread(
    [
        (575, 147),
        (534, 151),
        (567, 154),
        (592, 153),
        (624, 157),
        (606, 161),
        (536, 160),
        (487, 164),
        (530, 168),
        (580, 169),
        (556, 175),
        (516, 177),
        (503, 181),
        (549, 187),
        (568, 197),
        (541, 211),
    ],
    [0.4, 0.7, 1.2, 1.7, 2.4, 3.5, 5],
)
thread([(540, 160), (592, 165), (619, 173), (588, 179), (548, 187)], [0.4, 0.5, 1.8, 1.4])
thread([(525, 168), (440, 173), (406, 181), (463, 188), (479, 201)], [0.8, 1, 1.1, 3.4])
thread([(862, 218), (809, 215), (786, 225), (726, 232)], [1, 2, 2, 5])
thread([(602, 210), (645, 194), (733, 192), (750, 181), (783, 178)], [6, 2, 2, 1])
thread([(153, 244), (212, 250), (280, 243)], [0.5, 2, 4])
thread(
    [(634, 423), (717, 438), (826, 426), (852, 417), (811, 403), (828, 388), (937, 378), (983, 346)],
    [10, 9, 7, 4, 3, 2],
)
thread([(753, 365), (790, 380), (833, 387)], [4, 3, 2])
thread(
    [
        (352, 406),
        (226, 416),
        (176, 434),
        (247, 449),
        (321, 451),
        (339, 471),
        (300, 483),
        (155, 473),
        (126, 495),
    ],
    [7, 6, 7, 9, 13, 9, 1],
)
thread([(166, 433), (146, 453), (97, 458), (38, 433), (-20, 441)], [5, 5, 4, 2])
thread([(192, 438), (250, 444), (288, 452)], [2, 2, 6])
channels = (
    map_coordinates(
        np.asarray(river, dtype=float),
        [Y + 0.32 * warp * clip((Y - 140) / 230), X + 0.82 * warp],
        order=1,
    )
    > 105
)
coast = np.minimum(shore, dist(channels))

# Oblique relief map. Build isolated fins on spreading aprons, like
# stacks of organ pipes with their feet buried in broken violet rock.
rock = field(58, 22)
flake = field(17, 6)
rasp = field(5, 3, 3)
relief = np.zeros((h, w))


def spine(points, depth, steep):
    a, b, c = np.array(points).T
    pad = int(depth * 1.8 + 6)
    s = np.s_[max(int(min(b) - pad), 0) : int(max(b) + pad), max(0, int(min(a) - 8)) : int(max(a) + 9)]
    x = X[s]
    y = Y[s]
    bend = rock[s] * depth * 0.10 + flake[s] * depth * 0.033
    dy = y - np.interp(x, a, b) + bend
    xx = x + 0.19 * dy * np.sign(x - sx) + 0.08 * depth * flake[s] + 0.42 * rasp[s]
    dy = y - np.interp(xx, a, b) + bend
    tall = np.interp(xx, a, c, left=0, right=0)
    t = abs(dy) / depth
    bank = clip(1 - t * 0.62) ** 2
    tube = clip(1 - t**2 * 4) ** 0.45
    mountain = tall * (steep * tube + (1 - steep) * bank)
    relief[s] = np.maximum(
        relief[s], mountain * (1 + rock[s] * 0.13 + flake[s] * 0.065 + rasp[s] * 0.033)
    )


spine(
    [
        (-20, 204, 110),
        (29, 189, 82),
        (43, 192, 106),
        (62, 200, 64),
        (91, 193, 53),
        (122, 199, 46),
        (137, 207, 20),
        (190, 198, 24),
        (235, 188, 9),
        (267, 191, 18),
        (319, 186, 5),
        (410, 185, 0),
    ],
    25,
    0.24,
)
spine(
    [
        (606, 177, 0),
        (660, 185, 11),
        (700, 194, 4),
        (738, 205, 29),
        (766, 202, 38),
        (783, 205, 25),
        (814, 193, 47),
        (852, 185, 63),
        (863, 194, 82),
        (873, 194, 74),
        (889, 203, 69),
        (909, 188, 119),
        (917, 188, 112),
        (924, 204, 76),
        (937, 204, 62),
        (948, 204, 71),
        (965, 213, 87),
        (980, 213, 134),
    ],
    22,
    0.46,
)
spine(
    [
        (-20, 254, 126),
        (13, 242, 104),
        (35, 237, 93),
        (42, 239, 127),
        (47, 240, 132),
        (58, 234, 57),
        (80, 225, 42),
        (119, 238, 21),
        (137, 224, 55),
        (150, 225, 60),
        (158, 227, 18),
        (188, 221, 19),
        (246, 220, 6),
        (278, 219, 0),
    ],
    23,
    0.52,
)
spine(
    [(146, 255, 0), (189, 267, 17), (209, 264, 27), (222, 265, 22), (246, 261, 6), (266, 269, 0)],
    11,
    0.45,
)
spine(
    [
        (284, 228, 0),
        (314, 221, 12),
        (323, 218, 34),
        (328, 218, 37),
        (334, 216, 12),
        (345, 216, 18),
        (353, 214, 5),
        (391, 211, 0),
    ],
    10,
    0.57,
)
spine(
    [
        (629, 253, 0),
        (704, 254, 8),
        (752, 253, 15),
        (766, 252, 34),
        (776, 255, 18),
        (804, 257, 39),
        (815, 252, 32),
        (837, 249, 23),
        (859, 239, 32),
        (907, 248, 9),
        (967, 246, 22),
    ],
    16,
    0.28,
)
spine(
    [
        (-10, 300, 101),
        (30, 305, 72),
        (54, 306, 30),
        (78, 288, 27),
        (92, 292, 43),
        (111, 299, 20),
        (133, 297, 27),
        (178, 294, 5),
        (213, 301, 1),
        (262, 298, 0),
    ],
    25,
    0.32,
)
spine(
    [
        (702, 339, 0),
        (768, 337, 9),
        (805, 329, 20),
        (819, 327, 40),
        (832, 323, 54),
        (843, 321, 39),
        (852, 317, 59),
        (877, 316, 22),
        (895, 312, 55),
        (922, 303, 80),
        (940, 302, 70),
        (966, 298, 115),
    ],
    27,
    0.42,
)
spine(
    [
        (-12, 410, 74),
        (24, 382, 64),
        (51, 353, 42),
        (98, 363, 20),
        (130, 366, 15),
        (186, 384, 24),
        (223, 392, 11),
        (240, 388, 17),
        (274, 385, 9),
        (317, 377, 0),
    ],
    22,
    0.21,
)
spine(
    [
        (628, 483, 0),
        (706, 468, 26),
        (758, 460, 12),
        (821, 461, 11),
        (865, 461, 37),
        (920, 440, 42),
        (968, 422, 89),
    ],
    26,
    0.21,
)
spine(
    [
        (-10, 472, 145),
        (23, 451, 109),
        (56, 455, 76),
        (70, 449, 87),
        (89, 435, 53),
        (109, 420, 56),
        (127, 428, 20),
        (158, 408, 0),
    ],
    32,
    0.45,
)
spine(
    [
        (-10, 555, 98),
        (58, 550, 71),
        (113, 515, 52),
        (162, 511, 27),
        (204, 510, 31),
        (241, 524, 14),
        (295, 540, 28),
        (397, 546, 23),
        (417, 552, 43),
        (465, 528, 21),
        (483, 531, 37),
        (573, 519, 52),
        (636, 521, 74),
        (666, 518, 47),
        (702, 521, 61),
        (761, 514, 31),
        (843, 515, 77),
        (876, 513, 107),
        (938, 502, 72),
        (980, 512, 119),
    ],
    38,
    0.26,
)
spine(
    [
        (170, 166, 0),
        (206, 163, 19),
        (227, 165, 24),
        (250, 170, 12),
        (272, 166, 16),
        (305, 164, 9),
        (318, 170, 3),
        (350, 169, 13),
        (363, 169, 11),
        (385, 170, 7),
        (428, 162, 5),
        (449, 164, 8),
        (488, 161, 0),
    ],
    10,
    0.36,
)
spine([(315, 187, 0), (351, 185, 8), (372, 180, 11), (427, 182, 0)], 9, 0.25)
spine(
    [
        (569, 164, 0),
        (630, 160, 3),
        (651, 164, 7),
        (690, 166, 10),
        (693, 167, 14),
        (720, 169, 17),
        (731, 173, 11),
        (748, 172, 18),
        (769, 169, 25),
        (816, 169, 18),
        (869, 163, 14),
        (899, 162, 0),
    ],
    12,
    0.32,
)
relief += clip(coast / 31) * clip((Y - 139) / 210) * (7 + 3 * rock + 1.1 * flake + 0.44 * rasp).clip(0)
relief += (
    clip(coast / 6)
    * clip((220 - Y) / 37)
    * clip((Y - 149) / 20)
    * np.maximum(0, 1.1 + 0.91 * field(59, 6))
)
relief *= clip((coast + 1) / 9)


# The needles and their little procession of outlying skerries.
def isle(x, y, a, b, t):
    s = np.s_[int(y - b * 2 - 4) : int(y + b * 2 + 4), int(x - a * 2 - 6) : int(x + a * 2 + 6)]
    dy = (Y[s] - y) / b
    dx = (X[s] - x) / a
    r = np.hypot(dx + 0.18 * dy, dy) + 0.14 * flake[s] + 0.062 * rasp[s]
    coast[s] = np.where(r <= 1, (1 - r) * b, coast[s])
    relief[s] = np.maximum(relief[s], t * clip(1 - r) ** 1.6)


for p in [
    (389, 301, 53, 13, 19),
    (362, 308, 34, 9, 6),
    (416, 297, 21, 8, 7),
    (450, 290, 14, 4, 4),
    (468, 291, 7, 2, 2),
    (326, 311, 9, 3, 2),
    (309, 318, 14, 3, 4),
    (506, 274, 9, 3, 3),
    (627, 339, 39, 9, 10),
    (662, 335, 18, 6, 7),
    (689, 328, 10, 3, 3),
    (584, 349, 15, 4, 4),
    (579, 351, 7, 2, 2),
    (516, 386, 9, 3, 3),
    (696, 291, 8, 3, 3),
    (419, 243, 17, 3, 4),
    (438, 244, 7, 2, 2),
]:
    isle(*p)
spine(
    [
        (352, 303, 0),
        (370, 300, 9),
        (379, 300, 36),
        (383, 300, 40),
        (388, 301, 13),
        (395, 299, 54),
        (400, 299, 56),
        (404, 301, 20),
        (409, 301, 28),
        (414, 301, 11),
        (431, 299, 0),
    ],
    7,
    0.63,
)
spine(
    [(602, 339, 0), (622, 338, 13), (631, 337, 25), (638, 338, 8), (644, 338, 16), (656, 338, 0)],
    5,
    0.47,
)

# Side light, cast shadows and warm dust. Work in ground coordinates.
water = coast < 0
coast = dist(water)
relief *= clip((h - 1 - Y) / 13)
relief[water] = 0
shadow = np.zeros_like(X)
for j in range(1, h):
    row = np.interp(X[j] + (sx - X[j]) * 0.0015, X[j], shadow[j - 1])
    shadow[j] = np.maximum(relief[j], row - 0.45)
shade = clip((shadow - relief) * 0.53)
slope_y, slope_x = np.gradient(gaussian_filter(relief, 0.64))
face = clip(0.12 + 0.58 * slope_x * np.sign(X - sx) + 0.72 * slope_y)
val = 0.27 + 0.082 * rock + 0.061 * flake + 0.029 * rasp + 0.34 * face - 0.15 * shade
val -= 0.16 * clip(relief / 40)
val += 0.11 * np.cos(0.67 * coast + rock) * np.exp(-abs(coast) / 12)
val += 0.11 * np.exp(-abs(coast) / 4)
ground = ramp(grade(val, 11), "12142e 211840 312051 512451 913157 d14a51 fc8151 ffd46b")
air = clip((328 - Y) / 181) ** 1.65
mist = ramp(clip((270 - Y) / 114), "753a70 b4476e e75b5f ff9252")
ground = mix(ground, mist, clip(air * 0.84 + 0.12 + 0.045 * rock) * clip((460 - Y) / 165))
ground = mix(ground, col("ffb551"), 0.87 * haze(X - sx, Y - 145, 118, 63))
ground = mix(ground, col("ff7642"), 0.4 * haze(X - sx, Y - 191, 94, 74))
ground = mix(ground, col("10152f"), 0.97 * clip((Y - 420) / 104))

# Polished water. The sky reflected in it extends far past the zenith
# of the picture. Break the disc into thin strokes of molten light.
ripple = n(9, 0.86) + 0.67 * n(36, 1.6) + 0.47 * n(2, 1)
dx = X - sx
yy = Y + 3 * field(70, 12) + 1.7 * ripple
ref = ramp(grade((yy - 176) / 238, 37), "ff9b53 e85d60 a94370 63356c 352963 242455 192047 142049")
ref = mix(ref, col("142047"), clip(abs(dx) / 291) * 0.79)
ref = mix(ref, col("18618a"), 0.54 * haze(X - 293, Y - 392, 207, 74))
# The underside of the rings in the mirror.
mirror = sky[
    np.clip((306 - Y + 0.94 * ripple).astype(int), 0, h - 1),
    np.clip((X + 1.25 * ripple).astype(int), 0, w - 1),
]
ref = mix(ref, mirror, 0.84 * haze(X - 312, Y - 264, 109, 59) * clip((312 - Y) / 15))
ref = mix(ref, col("ff663d"), 0.86 * haze(dx, yy - 218, 116, 95))
ref = mix(ref, col("ffca58"), 0.95 * haze(dx, yy - 213, 56, 95))
spec = 1 - abs(dx + 6 * ripple) / (26 + 0.12 * (Y - 200)) - (Y - 219) / 127 + 0.22 * ripple
ref = mix(ref, ramp(spec, "ff6938 ffac47 ffe675 fffcc2 fffdd5"), clip(spec * 4))
ref = mix(ref, col("ffe986"), clip(1.8 * ripple - 3.3) * haze(dx, Y - 247, 64, 123))
# Shallow water over a shelf of pale minerals.
shelf = clip(1 + coast / 18) * clip((Y - 226) / 118) * clip(abs(dx) / 155)
ref = mix(ref, col("2aa1b2"), 0.5 * shelf**1.5 * clip((546 - Y) / 127))
ref = mix(ref, col("ffba51"), channels * clip(shore / 6 + 0.5) * clip(1 - (Y - 242) / 192))
ref = mix(ref, col("ffe476"), clip(1 - (Y - 207) / 25) * 0.6)
ref = mix(ref, col("251943"), 0.5 * gaussian_filter(shade, 1.35) * clip((Y - 200) / 61))

# Project the ground and its reflection in opposite directions. Scan
# from the back, keeping the last rock to cross each line of sight.
projected = Y - relief
source = np.minimum.accumulate(projected[::-1], axis=0)[::-1]
index = np.zeros((h, w), int)
idx = np.arange(w)
for x in idx:
    index[:, x] = (np.searchsorted(source[:, x], Y[:, x], side="right") - 1).clip(0, h - 1)
back = np.maximum.accumulate(Y + relief, axis=0)
rev = np.zeros_like(index)
for x in idx:
    rev[:, x] = np.searchsorted(back[:, x], Y[:, x] + ripple[:, x] * 0.85).clip(0, h - 1)
# Walls facing sunset are in shadow on their lake side.
ref = mix(ref, ground[rev, idx] * 0.62, (relief[rev, idx] > 0) * 0.8 * clip((Y - 187) / 31))
# The mouths of rivers catch the last gold. Horizontal knife cuts across the shallows.
ref = mix(
    ref, col("ffd791"), clip(1 + coast / 4) * clip(0.6 + 0.44 * n(26, 1)) * 0.56 * clip((385 - Y) / 120)
)
ref = mix(
    ref, col("91f5da"), clip(1 + coast / 2) * clip(0.3 + 0.59 * n(12, 1)) * 0.54 * clip((Y - 270) / 80)
)
# Traces of pale fire in the shoals. Thin wavelets catch the light
# intermittently. Scatter small points of reflected sky between them.
shoal = clip((Y - 284) / 72) * clip((500 - Y) / 78)
foam = gaussian_filter(coast, (2.2, 3.8)) + 0.26 * ripple
shoal *= clip(1.39 + foam / 23) * clip(0.95 - haze(X - 479, Y - 332, 124, 103) * 0.78)
striae = 0.68 * clip(0.63 + 0.34 * n(13, 1)) + 0.32 * clip(0.6 + 0.56 * n(39, 6))
seams = (
    np.exp(-abs(foam + 4) * 1.48)
    + 0.64 * np.exp(-abs(foam + 7.5) * 1.3)
    + 0.28 * np.exp(-abs(foam + 14) * 1.1)
)
ref = mix(ref, col("70fada"), seams * striae * shoal * 0.82)
shine = clip((rng.random(X.shape) - 0.949) * 24) ** 2 * shoal * clip(striae * 2 - 0.55)
ref = mix(ref, col("bffff3"), shine * 0.85)
ref = mix(ref, col("49ffed"), gaussian_filter(shine, 2.1) * 2.5)
for cx, cy, width in [
    (448, 377, 29),
    (474, 380, 9),
    (209, 336, 17),
    (685, 316, 14),
    (281, 348, 6),
    (418, 406, 10),
]:
    rho = np.hypot(X - cx, (Y - cy + 0.11 * ripple) * 3.55) / width
    ringlets = (
        0.71 * np.exp(-abs(rho - 0.6) * width)
        + 0.46 * np.exp(-abs(rho - 1) * width)
        + 0.3 * np.exp(-abs(rho - 1.26) * width)
    )
    ref = mix(ref, col("60e6eb"), ringlets * striae * 0.69)
ref = mix(ref, col("f6ffd9"), clip(rng.random(X.shape) - 0.9982) * 212 * clip((Y - 291) / 77))
# Hand-cut flanks. Reading the ground depth back from each visible
# facet gives fine lighting even on faces seen almost edge-on.
depth = index + field(15, 46) * 0.81 + n(3, 17) * 0.57
slope = np.gradient(gaussian_filter(depth, 0.97), axis=1) * np.sign(sx - X)
crest = np.maximum(0, index - Y)
flank = clip(0.46 * slope) * clip((crest - 1) / 6)
shine = clip((slope - 0.77) * 0.73) * clip((crest - 3) / 4)
colour = ground[index, idx]
chisel = clip(0.6 + 0.24 * field(9, 30) + 0.13 * n(2, 11) + 0.17 * ink)
colour = mix(colour, col("ee5250"), flank * 0.61 * chisel)
colour = mix(colour, col("ff9651"), shine**2 * 0.61 * chisel * clip((410 - index) / 113 + 0.17))
colour = mix(colour, col("2b1946"), clip(-slope) * clip(crest / 17) * 0.33)
colour = mix(colour, col("ff854e"), 0.17 * clip((260 - index) / 79) * clip(crest / 12))
# Cool shadows on the back faces of the highest pillars.
colour = mix(colour, col("492150"), 0.71 * clip((crest - 18) / 82) * (1 - 0.73 * flank))
colour = mix(
    colour, col("932751"), clip(crest / 13) * clip((217 - index) / 54) * 0.43 * clip(abs(dx) / 174)
)
colour = mix(colour, col("13132e"), 0.89 * clip((index - 403) / 139))
transition = clip((Y - 151 + 1.4 * field(75, 4)) / 18)
scene = mix(scene, ref, clip((Y - 144) / 12) * water)
scene = mix(scene, colour, (~water[index, idx]) * np.maximum(transition, clip((crest - 0.3) * 0.94)))

# Ribbons of mist winding between the spires and sweeping along the lake.
wind = field(72, 4) + 0.28 * n(38, 1)
rays = np.zeros_like(X)
for cx, cy, a, b, angle in [
    (266, 154, 92, 9, 0),
    (647, 144, 81, 6, -0.02),
    (716, 177, 114, 8, -0.03),
    (347, 183, 124, 5, 0.02),
    (62, 164, 94, 13, 0.12),
    (137, 208, 128, 7, 0.033),
    (934, 207, 164, 10, -0.053),
    (742, 260, 90, 3, -0.01),
    (407, 219, 60, 3, 0.04),
]:
    rays += haze(X - cx, Y - cy + (X - cx) * angle, a, b)
scene = mix(
    scene,
    ramp(grade((Y - 133) / 135, 9), "ffdc74 ff875f f57f71 d96c85"),
    clip(wind * 0.41 + 0.64) * rays * 0.47,
)
scene = mix(scene, col("ffce69"), 0.21 * haze(X - sx, Y - 135, 80, 41))
scene = mix(scene, col("ffad65"), 0.31 * clip((wind + 0.55) * 0.45) * haze(X - sx, Y - 193, 157, 8))
# Warm bloom on the sun, a deep blue cast at the corners of the print.
scene += gaussian_filter(clip((scene[..., 1] - 115) / 108), 5)[..., None] * np.array([20, 7, 0])
scene = mix(scene, col("0f1236"), clip(np.hypot((X - 488) / 575, (Y - 212) / 406) - 0.69) * 0.58)
# A faint pattern in the print, not a film grain overlay.
scene += ink[..., None] * 3
im = Image.fromarray(np.uint8(np.clip(scene, 0, 255)))
im.resize((1920, 1080), Image.Resampling.NEAREST).save(
    Path(__file__).with_suffix(".webp"), lossless=True, method=4
)
