"""The plate below Puddle. Run with NumPy, SciPy and Pillow to expose both prints."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

OUT = Path(__file__).parent
rng = np.random.default_rng(3321)
Y, X = np.mgrid[-30:470:0.5, -32:680].astype(float)
clip = lambda x: np.clip(x, 0, 1)


def noise(w, h, u=X, v=Y):
    field = rng.normal(size=(int(np.ptp(v) / h) + 9, int(np.ptp(u) / w) + 9))
    return map_coordinates(field, (v / h, u / w), mode="grid-wrap")


def folds(w, h, u=X, v=Y, n=5):
    return sum(0.52**k * noise(w / 2**k, h / 2**k, u, v) for k in range(n))


def wash(x, y, w, h):
    return np.exp(-(((X - x) / w) ** 2 + ((Y - y) / h) ** 2))


def outline(points):
    p = np.array(points + points[:1])
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T) ** 0.6)]
    edge = CubicSpline(t, p, bc_type="periodic")(np.linspace(0, t[-1], 2400))
    mask = Image.new("L", X.shape[::-1])
    ImageDraw.Draw(mask).polygon([tuple(q) for q in (edge + (32, 30)) * (1, 2)], 1)
    inside = np.asarray(mask, bool)
    return distance_transform_edt(~inside, (0.5, 1)) - distance_transform_edt(inside, (0.5, 1))


def relief():
    # Wind has cut down into the western escarpment in three places.
    west = outline(
        [
            (-90, -50),
            (103, -60),
            (135, -9),
            (122, 25),
            (127, 54),
            (156, 55),
            (161, 70),
            (202, 94),
            (183, 119),
            (206, 144),
            (170, 191),
            (135, 180),
            (122, 209),
            (146, 221),
            (105, 246),
            (51, 259),
            (75, 212),
            (57, 179),
            (70, 144),
            (31, 134),
            (-22, 144),
            (10, 93),
            (-60, 106),
        ]
    )
    east = np.minimum(
        outline(
            [
                (429, 69),
                (457, 73),
                (480, 57),
                (488, 76),
                (531, 79),
                (503, 118),
                (449, 134),
                (480, 108),
                (461, 88),
            ]
        ),
        outline(
            [
                (548, 206),
                (521, 213),
                (526, 207),
                (510, 241),
                (535, 269),
                (528, 299),
                (492, 338),
                (470, 288),
                (464, 216),
                (468, 213),
                (483, 205),
                (513, 202),
            ]
        ),
    )
    bowl = outline(
        [
            (212, 184),
            (262, 177),
            (287, 151),
            (256, 132),
            (277, 123),
            (320, 127),
            (343, 120),
            (367, 128),
            (379, 134),
            (398, 148),
            (421, 144),
            (406, 163),
            (378, 179),
            (387, 192),
            (416, 177),
            (400, 213),
            (378, 239),
            (335, 247),
            (332, 265),
            (319, 279),
            (311, 303),
            (285, 299),
            (274, 284),
            (241, 310),
            (193, 309),
            (217, 292),
            (176, 281),
            (222, 259),
            (208, 226),
            (192, 233),
            (196, 212),
            (256, 200),
        ]
    )
    u = X + 2.6 * folds(31, 21, n=4)
    v = Y + 2 * folds(34, 14, n=4)
    fault = folds(43, 17, u, v + 0.44 * u)
    chips = folds(12, 6, u, v + 0.34 * u, 3)
    grain = noise(3, 2)
    cracks = folds(6, 19, u, v, 3)
    bowl += 3.7 * fault + 1.1 * chips
    cut = np.minimum(west, east) + 4 * fault + 1.25 * chips
    d = np.minimum(bowl, cut)
    # Ironstone shelves. Offsetting successive beds leaves overhangs
    # and bypasses the soft shapes of contour lines on a height map.
    stone = 0.63 * fault + 0.28 * chips + 0.12 * grain
    shelf = 4 * clip((d + 1) / 6) + 7 * clip((d - 3 + stone) / 2) + 9 * clip((d - 9 + 2 * stone) / 3)
    ribs = abs(fault + 0.24 * chips + 0.1 * grain)
    hills = 4 + 3 * stone + (1 - np.minimum(1, ribs)) ** 2 * 4 + 0.7 * abs(chips)
    shelf += clip(d / 16) * hills
    shelf += (2 + 0.9 * stone + 0.9 * abs(chips)) * (cut < bowl)
    shelf = np.maximum(shelf, 0)
    # Individual horns and flat-topped plugs above the tilted beds.
    high = np.zeros_like(X)
    ice = np.zeros_like(X)
    for x, y, w, h, z, cap in [
        (59, 76, 38, 25, 19, 0.37),
        (155, 85, 29, 19, 13, 0.36),
        (31, 200, 106, 42, 38, 0.42),
        (16, 235, 71, 52, 23, 0.29),
        (219, 103, 54, 37, 32, 0.18),
        (261, 67, 76, 39, 43, 0.05),
        (303, 62, 63, 34, 37, 0.07),
        (358, 60, 59, 32, 22, 0.28),
        (316, 115, 67, 23, 18, 0.55),
        (360, 121, 36, 27, 24, 0.44),
        (495, 45, 46, 29, 16, 0.47),
        (417, 114, 75, 56, 44, 0.02),
        (446, 89, 50, 34, 34, 0.09),
        (563, 93, 71, 35, 27, 0.46),
        (609, 61, 76, 52, 47, 0.08),
        (552, 171, 63, 53, 39, 0.25),
        (573, 245, 45, 50, 28, 0.49),
        (223, 177, 42, 29, 22, 0.37),
        (187, 234, 39, 24, 21, 0.45),
        (431, 237, 34, 29, 28, 0.48),
        (386, 306, 68, 38, 36, 0.32),
        (147, 286, 74, 57, 51, 0.03),
        (86, 333, 76, 42, 42, 0.04),
        (33, 339, 103, 47, 37, 0.32),
        (147, 383, 97, 60, 34, 0.32),
        (296, 398, 130, 52, 28, 0.49),
        (353, 365, 64, 48, 36, 0.12),
        (448, 407, 103, 51, 55, 0.03),
        (497, 396, 52, 34, 41, 0.06),
        (570, 343, 87, 39, 31, 0.31),
    ]:
        dx = (u - x) / w
        dy = (v - y + 0.33 * (u - x)) / h
        r = np.hypot(dx, dy)
        edge = r + 0.04 * stone + 0.018 * cracks
        if cap < 0.15:
            angle = np.arctan2(dy, dx)
            edge += r * (0.15 * np.sin(5 * angle + x) + 0.06 * np.cos(9 * angle + y))
            peak = z * clip(1 - edge) ** 1.24
            ice = np.maximum(ice, peak)
        else:
            peak = z * (0.41 * clip(1 - edge) + 0.59 * clip((cap + 0.16 - edge) / 0.16))
        high = np.maximum(high, peak)
    # A blade of sandstone splits the western gorge. Below it,
    # smaller remnants catch the afterglow on the floor.
    spine = np.maximum.reduce(
        [
            wash(55, 79, 28, 13),
            wash(81, 67, 22, 16),
            wash(14, 53, 21, 11),
            wash(31, 12, 36, 15),
            wash(151, 130, 36, 12),
            wash(489, 254, 14, 10),
            wash(508, 256, 23, 7),
            wash(104, 183, 24, 10),
            wash(93, 125, 15, 17),
        ]
    )
    pillar = 15 * clip((spine + 0.05 * stone - 0.21) * 1.6) + 0.74 * high * clip(spine * 2)
    height = shelf + high * clip((d + 4) / 15) + pillar
    height += (0.4 * chips + 0.17 * grain) * clip(d)
    return height, bowl, ice, stone, chips, cracks


def cast(height, slope):
    shadow = height.copy()
    for i in range(X.shape[1] - 2, -1, -1):
        shadow[1:, i] = np.maximum(height[1:, i], shadow[:-1, i + 1] - slope)
    return shadow - height


def project(z):
    # Follow each line of sight back from the foreground to its first
    # intersection with the relief. Interpolate steep faces between samples.
    edge = np.minimum.accumulate((Y - z)[::-1], axis=0)[::-1]
    y, x = np.mgrid[:360, :600]
    rows = np.stack([np.searchsorted(col, y[:, 0], side="right") for col in edge[:, 32:632].T], 1)
    x += 32
    a = edge[rows - 1, x]
    b = edge[rows, x]
    return rows - 1 + (y - a) / (b - a), x


def ramp(value, colors, steps=0):
    table = np.array([list(bytes.fromhex(c)) for c in colors.split()])
    if steps:
        value = np.rint(value * steps + ink) / steps
    return np.stack([np.interp(value, np.linspace(0, 1, len(table)), c) for c in table.T], -1)


def mix(a, b, t):
    return a + (b - a) * clip(t)[..., None]


def print_plate(night):
    shade = clip(sample(cast(z, 0.19 if night else 0.45)) * 0.46)
    sy, sx = np.gradient(gaussian_filter(z, (2.4, 1.1)), 0.5, 1)
    sx, sy = sample(sx), sample(sy)
    exposure = (0.52 - sx + sy * 0.46) / np.sqrt(1 + sx**2 + 0.32 * sy**2)
    sun = clip(0.25 + 0.86 * exposure) * (1 - shade)
    facing = clip(0.53 + 0.52 * exposure)
    lip = np.tanh((h - sample(gaussian_filter(z, (7, 4)))) / 4)
    distant = sample(wash(527, -56, 375, 201))
    depth = clip((h - 6) / 23)
    layer = h + 0.035 * x + 2 * ore + 0.8 * fissure
    bed = (layer % 7.4 < 1.3) * 0.073 - (layer % 7.4 > 6.4) * 0.047 + 0.035 * np.sin(layer * 1.59)
    value = (
        0.012
        + 0.30 * depth
        + 0.07 * facing
        + 0.34 * sun
        + 0.086 * lip
        + 0.083 * distant
        + 0.077 * clip((h - 28) / 28)
        + 0.028 * ore
        + 0.022 * shard
        + (0.048 * fissure + bed) * clip(abs(sy))
        - 0.074 * shade
        - 0.285 * (1 - depth) * sun
    )
    # The sun has slipped behind the far crest of the range.
    # Scattered light still pools in the hanging valleys above the cliffs.
    air = clip((h - 8) / 14) * (0.72 + 0.28 * clip((405 - y) / 270))
    value += 0.12 * air * (1 - clip((value - 0.2) / 0.3)) - 0.097 * clip((y - 225) / 130)
    value += 0.158 * clip((0.56 - value) * 2.0) * clip((h - 13) / 8)
    color = ramp(
        value,
        "0b0b25 151135 1b1845 302158 4d3179 774597 ab6cc2 f3a2d6 ffedeb"
        if night
        else "100e2a 20143e 311c50 582359 9f3258 e95742 ff9c38 ffdf62 fffaba",
        21,
    )
    frost = clip((snow - 34 + 2 * shard + 2 * ore) * 0.32) * clip((h - 37) / 9)
    cold = ramp(
        0.2 + 0.29 * facing + 0.47 * sun + 0.09 * lip + 0.05 * shard,
        "302066 4f529e 8389d2 86dff2 fffbff" if night else "51225b 844476 cf82a5 ffd4ae fffde2",
        13,
    )
    color = mix(color, cold, frost)
    # Below the rim there are only broad bands of violet and blue.
    halo = sample(wash(335, 144, 129, 92))
    dark = ramp(
        0.19
        + 0.35 * halo
        + 0.0209 * ore
        + 0.18 * clip(-coast / 35)
        - 0.19 * shade
        + 0.16 * np.exp(-abs(coast) / 5),
        "060920 0c0f2d 141840 212459 52306a" if night else "0a0d28 101233 121d4b 233064 493165",
        28,
    )
    color = mix(color, dark, coast < 0)
    # Violet dust hangs below the north wall. A glancing ray from the
    # right catches the rim above it and the scree at the foot of the cliffs.
    glow = sample(wash(356, 119, 103, 64))
    dust = glow * clip((28 - h) / 27) * clip((coast + 13) / 20)
    color = mix(color, np.array([85, 68, 188] if night else [180, 81, 140]), 0.36 * dust)
    light = sample(wash(400, 60, 137, 123))
    color = mix(color, np.array([173, 144, 238] if night else [255, 173, 61]), 0.23 * light * sun)
    color = mix(color, np.array([112, 81, 192] if night else [255, 141, 61]), 0.18 * distant)
    # Cut the relief into a handful of inks. The coast still follows the
    # measured surface, so the rehearsal and the map share all 54 samples.
    inks = (
        "101831 152846 164061 315578 457890 92b2ab f3c477"
        if night
        else "101b31 17334c 20546a 99414a cf5540 f19d4a ffe5a7"
    )
    palette = np.array([list(bytes.fromhex(i)) for i in inks.split()])
    tone = gaussian_filter(color.mean(axis=2), 2.2)
    cut = np.digitize(tone, [31, 49, 72, 102, 137, 189] if not night else [24, 36, 51, 70, 93, 136])
    cut = np.where(coast < 0, np.minimum(1, cut), np.maximum(2, cut))
    edge = gaussian_filter(h, 3) + x * 0.027
    cut[(edge % 9 < 0.75) & (cut > 2)] -= 1
    cut[(coast > 0) & (coast < 2.6)] = 5
    color = palette[cut]
    color[(cut == 3) & ((x + 2 * y) % 9 < 2)] = palette[2]
    image = Image.fromarray(color.astype("uint8")).resize((1200, 720), Image.Resampling.NEAREST)
    name = "night" if night else "ground"
    press.print_ink(image, 0.71).convert("RGB").save(OUT / f"terrain-{name}.webp", quality=88, method=6)


def mist():
    # High streamers drift independently of the dust in the gorges.
    v = y + 0.21 * x + 3 * folds(62, 15, x, y, 4)
    ribbon = folds(65, 9, x, v, 5)
    small = noise(22, 2, x, v)
    density = np.zeros_like(v)
    for cx, cy, w, thickness in [
        (-7, 39, 105, 33),
        (106, 12, 95, 13),
        (76, 65, 108, 10),
        (-27, 125, 86, 21),
        (23, 279, 110, 19),
        (89, 346, 136, 23),
        (139, 363, 125, 13),
        (580, 51, 150, 21),
        (538, 66, 73, 9),
        (620, 210, 86, 22),
        (571, 278, 75, 10),
        (615, 316, 112, 26),
        (477, 373, 145, 16),
    ]:
        density += np.exp(-(((x - cx) / w) ** 2) - ((v - cy - 0.21 * cx) / thickness) ** 2)
    body = density + 0.25 * ribbon + 0.063 * small
    alpha = clip((body - 0.43) * 1.28) * clip(density * 1.9)
    light = -np.gradient(gaussian_filter(body, 1.5), axis=0)
    color = ramp(
        0.35 + light * 2.7 + 0.09 * ribbon + 0.035 * small + 0.25 * x / 600 - 0.2 * y / 360,
        "452054 813969 c95669 f78968 ffcc86 fffac1",
        16,
    )
    im = Image.fromarray(color.astype("uint8"))
    im.putalpha(Image.fromarray((alpha * 205).astype("uint8")))
    im.save(OUT / "terrain-mist.webp", lossless=True)


if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(OUT.resolve().parents[1] / "toy"))
    from ink import Press

    press = Press(6834)
    z, bowl, ice, stone, chips, cracks = relief()
    screen = project(z)
    sample = lambda a: map_coordinates(a, screen, order=1)
    y, x = np.mgrid[:360, :600]
    ink = ((x + y) % 2 - 0.5) * 0.62 + rng.uniform(-0.25, 0.25, x.shape)
    h, coast, snow, ore, shard, fissure = map(sample, (z, bowl, ice, stone, chips, cracks))
    print_plate(False)
    print_plate(True)
    mist()
