"""Above the Lake. Repaint with NumPy, SciPy and Pillow. One mark is two screen pixels."""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

OUT = Path(__file__).parent
clip = lambda v: np.clip(v, 0, 1)


def paper(w, h, seed, left=0, top=0):
    global X, Y, ink, rng
    rng = np.random.default_rng(seed)
    Y, X = np.mgrid[:h, :w].astype(float)
    X -= left
    Y -= top
    ink = (
        ((X + Y) % 2 - 0.5) * 0.55
        + (Y % 2 - 0.5) * 0.16
        + ((X // 2 + Y // 2) % 2 - 0.5) * 0.21
        + rng.uniform(-0.22, 0.22, X.shape)
    )


def rgb(s):
    return np.array(list(bytes.fromhex(s)), float)


def mix(a, b, f):
    return a + (b - a) * clip(f)[..., None]


def ramp(v, colors, steps=0):
    table = np.stack([rgb(s) for s in colors.split()])
    if steps:
        v = np.floor(v * steps + 0.5 + ink) / steps
    return np.stack([np.interp(v, np.linspace(0, 1, len(table)), c) for c in table.T], -1)


def noise(a, b, x=None, y=None):
    x, y = (X if x is None else x), (Y if y is None else y)
    field = rng.normal(size=(min(882, int(np.ptp(y) / b) + 12), min(1400, int(np.ptp(x) / a) + 12)))
    return map_coordinates(field, [y / b, x / a], mode="grid-wrap", order=3)


def paint(a, b, x=None, y=None, octaves=5):
    return sum(0.52**k * noise(a / 2**k, b / 2**k, x, y) for k in range(octaves))


def wash(dx, dy, a, b):
    return np.exp(-((dx / a) ** 2 + (dy / b) ** 2))


def save(name, color, alpha=None):
    im = Image.fromarray(np.clip(color, 0, 255).astype("uint8"))
    if alpha is not None:
        im.putalpha(Image.fromarray((clip(alpha) * 255).astype("uint8")))
    im.save(OUT / f"cinema-{name}.webp", lossless=True, method=4)
    return im


def orrery(sky, x, y, radius, mirror=False):
    # Same obliquity, storm and divisions in the ice as the planet in Winds.
    dx, dy = (X - x) / radius, (Y - y) / radius * (-1 if mirror else 1)
    u, v = 0.94 * dx - 0.342 * dy, 0.342 * dx + 0.94 * dy
    r = np.hypot(u, v)
    z = np.sqrt(clip(1 - r * r))
    lat = v - 0.213 * z
    cyclone = np.hypot((u - 0.395) * 2.6, (lat + 0.34) * 6.9)
    lat -= 0.094 * np.cos(cyclone * 4) * np.exp(-(cyclone**2))
    jet = paint(0.37, 0.074, u, lat)
    belt = lat + 0.017 * jet + 0.009 * np.sin(u * 9 + lat * 12)
    albedo = (
        0.073 * noise(1, 0.105, u * 0, belt)
        + 0.039 * noise(1, 0.026, u * 0, belt)
        + 0.028 * noise(1, 0.007, u * 0, belt)
        + 0.026 * jet
        + 0.045 * np.cos(21 * belt)
        - 0.083 * np.exp(-(cyclone**2))
        + 0.045 * np.cos(10 * cyclone) * np.exp(-(cyclone**2))
    )
    light = u * 0.48 + v * 0.86 - 0.22 * z
    limb = np.exp(-abs(r - 1) * 34)
    planet = ramp(
        0.29 + 0.52 * light + albedo + limb * 0.13,
        "151536 272052 493069 723970 aa416d e45b65 ff8d57 ffc869 fff5a1",
        24,
    )
    planet = mix(planet, rgb("ffefd0"), clip(light + 0.53) * limb**3)
    sky = mix(sky, rgb("ff8366"), np.exp(-abs(r - 1) * 12) * (0.33 + 0.43 * light))
    sky = mix(sky, planet, (r < 1) * 0.988)
    ring = np.hypot(u, v / 0.213)
    for a, b, density in [
        (1.23, 1.25, 0.3),
        (1.33, 1.54, 0.5),
        (1.57, 1.94, 0.98),
        (1.97, 2.2, 0.8),
        (2.24, 2.26, 0.95),
        (2.34, 2.35, 0.78),
    ]:
        k = (ring - a) / (b - a)
        value = (
            0.6
            + 0.19 * u
            + 0.16 * np.sin(k * 6.28 + 0.9)
            + 0.075 * np.cos(ring * 247)
            + 0.075 * ink
            + 0.24 * ((k < 0.04) | (k > 0.96))
            - 0.24 * clip((-u - 0.55) * 2)
        )
        ring_color = ramp(value, "412453 984570 d26479 ff9b73 ffd28e fff5c2")
        sky = mix(sky, ring_color, ((k > 0) & (k < 1) & ((r > 1) | (v > 0))) * density)
    satellites = [(1.68, -0.11, 0.091), (1.88, -0.19, 0.023), (-0.83, 0.89, 0.039)]
    if mirror:
        satellites += [(-0.88, -0.71, 0.123), (-1.12, -0.62, 0.035)]
    for cx, cy, size in satellites:
        a, b = (dx - cx) / size, (dy - cy) / size
        d = np.hypot(a, b)
        sky = mix(sky, rgb("ff7e56"), np.exp(-abs(d - 1) * 1.4) * 0.22)
        moon = ramp(
            0.35 + a * 0.34 + b * 0.43 - 0.24 * np.sqrt(clip(1 - d * d)) + 0.15 * d**2,
            "201839 6b315f e36366 ffbb66 fff6b8",
            10,
        )
        sky = mix(sky, moon, d < 1)
    return sky


def firmament():
    paper(1000, 652, 331, 20)
    dx = X - 449
    # The globe falls away to the right, with a double line of airglow.
    dy = Y - 438 - (X - 318) ** 2 * 0.000205
    d = np.hypot(dx, Y - 418)
    v = (dy + 5 * paint(180, 63) + 1.1 * noise(41, 4) + 342) / 350
    sky = ramp(v, "090e27 121537 211c49 48295f 88396e d6516a fa7855 ffba55 fff497", 54)
    starcloud = paint(88, 29, X, Y + X * 0.43)
    sky = mix(sky, rgb("8170d6"), clip((starcloud - 0.3) * 0.16) * clip(-dy / 380))
    stars = rng.random(X.shape) < 0.0025 + 0.006 * clip(starcloud - 0.55)
    sky = mix(sky, rgb("fff3d8"), stars * clip(-dy / 260) * rng.uniform(0.12, 0.94, X.shape))
    sky = orrery(sky, 100, 188, 172)
    sky = mix(sky, rgb("ff775b"), clip((dy + 245) / 201) ** 2 * 0.69)
    sky = mix(sky, rgb("ffae54"), 0.87 * np.exp(-d / 160))
    sky = mix(sky, rgb("ffdf68"), 0.91 * np.exp(-d / 68))
    sky = mix(sky, rgb("fff7aa"), 0.88 * np.exp(-abs(d - 30) / 16))
    sky[d < 32] = rgb("fff7ae")
    sky[d < 30.9] = rgb("ffffdc")
    sky = mix(sky, rgb("ffe593"), 0.33 * wash(dx, Y - 420, 190, 2))
    sky = mix(sky, rgb("ffdb77"), 0.74 * np.exp(-abs(dy) / 10))
    sky = mix(sky, rgb("fff5ad"), 0.79 * np.exp(-abs(dy) / 1.6))
    save("orbit", sky)


def clouds(name, groups, seed, shape, origin, sun, palette, exposure=0, scale=1):
    paper(*shape, seed, *origin)
    # Lobes are lit individually before their contours merge. Curl the
    # smaller lobes over one another on the windward side.
    x = X + 5.9 * scale * paint(38, 36)
    y = Y + 4.1 * scale * paint(45, 22)
    d = np.full_like(X, -200.0)
    ridges = np.zeros_like(X)
    for a, b, w, h in groups:
        for i in range(39):
            f = rng.uniform(-1, 1)
            k = (1 - f * f) ** 0.69
            cx = a + f * w
            cy = b - rng.uniform(0.14, 0.6) * k * h
            ry = rng.uniform(0.17, 0.69) * k * h + 1
            rx = ry * rng.uniform(0.86, 1.39) + w * 0.049
            if not i:
                cx, cy, rx, ry = a, b, w, h * 0.24
            sx, sy = cx + origin[0], cy + origin[1]
            s = np.s_[
                max(0, int(sy - ry - 23)) : max(0, int(sy + ry + 24)),
                max(0, int(sx - rx - 23)) : max(0, int(sx + rx + 24)),
            ]
            z = (1 - np.hypot((x[s] - cx) / rx, (y[s] - cy) / ry)) * ry
            d[s] = np.maximum(d[s], z)
            ridges[s] = np.maximum(
                ridges[s], np.exp(-abs(z) / (1.4 + 0.075 * ry)) * clip((cy - y[s]) / ry)
            )
    dx, dy = X - sun[0], Y - sun[1]
    dist = np.hypot(dx, dy)
    sy, sx = np.gradient(gaussian_filter(d, 2.7 * scale))
    side = (sx * dx + sy * dy) / (dist + 1)
    edge = np.exp(-abs(d) / (3.8 * scale))
    scatter = np.exp(-dist / 189)
    val = (
        exposure
        + 0.19 * clip(0.23 + side)
        + 0.13 * ridges
        + 0.056 * paint(28, 15)
        + 0.032 * noise(12, 4)
        + 0.61 * scatter
        + edge * (0.12 + 0.57 * clip(0.2 + side))
        + 0.23 * np.exp(-abs(d) * 0.79)
        - 0.13 * clip(d / 39)
    )
    color = ramp(val, palette, 16)
    save(name, color, clip(d + ink * 0.48 + 0.63))


def weather():
    clouds(
        "anvils",
        [
            (-20, 311, 176, 106),
            (138, 332, 121, 45),
            (244, 368, 140, 21),
            (48, 399, 248, 58),
            (319, 396, 63, 12),
            (757, 417, 211, 58),
            (935, 416, 233, 155),
            (626, 421, 107, 21),
            (853, 473, 176, 72),
            (1030, 285, 125, 91),
            (32, 144, 129, 24),
            (167, 159, 72, 12),
        ],
        978,
        (1180, 437),
        (110, -90),
        (449, 418),
        "221944 402053 6c2859 a2375e dc4e55 ff814b ffb654 fff49b",
        0.13,
    )
    paper(1192, 384, 335, 116, -140)
    y = Y - (X - 318) ** 2 * 0.00025
    streak = paint(91, 7, X, y) + 0.25 * noise(42, 1, X, y) + 0.64 * np.sin(0.14 * y)
    streak -= 1.11 + clip((330 - y) / 115) * 1.85
    color = ramp(
        (y - 215) / 245 - 0.14 * np.gradient(streak)[0], "45245d 943363 e15160 ff9850 ffe481", 17
    )
    save("jets", color, clip(streak * 2.4) * 0.79 * (1 - 0.94 * wash(X - 450, Y - 417, 64, 41)))
    clouds(
        "trade",
        [
            (-40, 582, 254, 198),
            (114, 619, 134, 125),
            (251, 644, 121, 42),
            (1038, 604, 186, 168),
            (918, 653, 160, 97),
            (761, 674, 195, 77),
        ],
        132,
        (1320, 430),
        (180, -310),
        (418, 424),
        "121331 241945 48214e 77315c c23b5b fa6850 ffac58 fff8ac",
        0.09,
        1.52,
    )


def terrain():
    paper(1096, 314, 739, 68, -365)
    dx = X - 449
    h = Y - 438 - (X - 318) ** 2 * 0.000205
    # Fold a branching river into the foreshortened valleys.
    k = clip(h / 209)
    z = np.sqrt(clip(h / 249)) * 300
    v = (X - 446) / (k * 0.41 + 0.71)
    field = paint(61, 21, v, z) + 0.4 * noise(17, 4)
    rock = paint(12, 11, v, z) + noise(31, 2) * 0.57
    trace = np.sin(0.119 * z) * 63 + np.sin(0.051 * z) * 98 + 62 * np.cos(0.02 * z) + 90 * k
    river = abs(v - trace + field * 7 + noise(17, 2) * 3) - 12 - k * 98
    trib = abs(v - trace * 0.44 + 95 + np.sin(0.038 * z) * 156 + 9 * field) - 14
    water = np.minimum(river, trib)
    bank = clip(water * 0.06)
    light = 0.59 * np.exp(-abs(dx) / 174) + 0.13 * field + 0.11 * rock - 0.21 * bank
    shore = ramp(0.34 + light - 0.48 * k, "151236 412555 93315b c0415b f87453 ffad4a", 14)
    shine = np.exp(-abs(dx) / (14 + 96 * k))
    pool = ramp(
        0.45 - k * 0.46 + shine * 0.88 + 0.069 * noise(17, 1),
        "242254 80305e ef5551 ff9548 ffda6b fff7ae",
        25,
    )
    land = mix(shore, pool, water < 0)
    flame = np.exp(-abs(dx) / 143)
    mist = ramp(0.27 + 0.53 * flame - 0.06 * field * 0.42, "b64364 ff6a54 ffaa4c ffe883 ffffad")
    land = mix(land, mist, clip(1 - k * 1.34) ** 1.08 * 0.97)
    save("valleys", land, clip(h - 0.43))
    # Nearer fins of basalt rise out of the dust.
    a = np.zeros_like(X)
    for base, pts, palette in [
        (
            532,
            [
                (-90, 395),
                (30, 412),
                (142, 428),
                (175, 405),
                (222, 420),
                (242, 458),
                (326, 468),
                (336, 444),
                (354, 446),
                (366, 481),
                (435, 492),
                (531, 480),
                (556, 454),
                (563, 429),
                (574, 427),
                (587, 466),
                (637, 452),
                (711, 423),
                (766, 425),
                (792, 408),
                (962, 445),
            ],
            "782454 b23755 e7584b ff9154 ffc360",
        ),
        (
            612,
            [
                (-90, 355),
                (27, 389),
                (42, 428),
                (87, 419),
                (91, 470),
                (167, 478),
                (201, 509),
                (232, 467),
                (255, 464),
                (258, 512),
                (283, 487),
                (294, 520),
                (328, 530),
                (353, 546),
                (391, 625),
                (601, 640),
                (646, 515),
                (660, 500),
                (684, 489),
                (692, 444),
                (710, 431),
                (722, 478),
                (739, 472),
                (759, 389),
                (782, 379),
                (795, 422),
                (823, 394),
                (854, 410),
                (957, 391),
            ],
            "281946 602155 963053 e14d4a ff8c4f",
        ),
        (
            710,
            [
                (-80, 388),
                (36, 438),
                (55, 460),
                (67, 420),
                (84, 422),
                (101, 503),
                (128, 516),
                (137, 468),
                (143, 460),
                (159, 523),
                (188, 536),
                (213, 579),
                (317, 604),
                (378, 691),
                (700, 712),
                (727, 562),
                (768, 510),
                (782, 480),
                (793, 549),
                (823, 501),
                (839, 454),
                (897, 403),
                (905, 460),
                (946, 465),
                (979, 378),
            ],
            "121330 241946 4a1e49 8e2b51 eb544e",
        ),
    ]:
        warp = X + 0.001 * (Y - base) * dx + 3 * paint(34, 87)
        fissure = paint(7, 56, warp, Y)
        top = np.interp(warp, *zip(*pts)) + 3.4 * fissure + 4.8 * paint(22, 62, warp, Y)
        gap = Y - top
        face = np.gradient(gaussian_filter(top, 1.5), axis=1) * -np.sign(dx)
        b = (
            0.24
            + 0.077 * fissure
            + 0.39 * clip(face * 0.67)
            + 0.26 * np.exp(-abs(gap) / 1.8)
            - 0.21 * clip(gap / 45)
        )
        cliff = ramp(b, palette, 10)
        cliff = mix(cliff, rgb("ff8050"), flame * 0.73)
        depth = clip((base - Y - 1) / 46) ** 1.36
        land = mix(land, cliff, depth * (gap > 0))
        a = np.maximum(a, depth * (gap > 0))
    save("buttes", land, a)


def aerostat():
    # Pleated silk. Measure the woven diamonds along the cloth, not
    # the picture plane. Each third diamond has a tiny catch of light.
    paper(208, 236, 503, 104, 8)
    width = PchipInterpolator(
        [0, 6, 16, 39, 65, 89, 117, 144, 169, 195, 214], [15, 37, 55, 77, 89, 94, 92, 83, 65, 37, 18]
    )(Y.clip(0, 214))
    u = np.clip((X + 0.5) / width, -1, 1)
    z = np.sqrt(clip(1 - u * u))
    distance = np.arcsin(u) * 96
    phase = distance / 28.4 - 0.29
    rib = abs((phase + 0.5) % 1 - 0.5) * 2
    edge = width - abs(X + 0.5) + 2.1 - 3.7 * rib**3
    edge = np.minimum(edge, np.minimum(Y - 2.4 * rib, 214 - Y))
    seam = (rib > 0.935) | (abs((Y - 11 * z) % 67 - 36) < 0.69)
    sheen = (
        0.52
        + 0.32 * u
        + 0.12 * z
        - 0.0018 * (Y - 81)
        + 0.1 * np.cos(phase * 6.28 - 0.9)
        + 0.107 * np.sin(0.032 * Y + 1.38)
        - 0.19 * rib**4
        - 0.16 * seam
        + 0.049 * noise(2, 26, distance, Y)
        + 0.018 * ink
    )
    sheen += (
        0.16 * np.exp(-abs(edge) / 4)
        + 0.23 * wash(X, Y - 195, 46, 23)
        + 0.19 * wash(X - 46, Y - 25, 30, 17)
        + 0.14 * wash(X - 79, Y - 119, 17, 52)
    )
    base = ramp(
        sheen, "4d1839 812039 b82a25 e44812 f87906 ffa40c ffc000 ffdd0c fff346 fffda3 fffff1", 25
    )
    # Belt, dark silk piping and the row of eyes.
    h = np.rint(Y - 99 - 16 * z)
    g = abs(h)
    a = abs((distance + 30) % 60 - 30)
    d = a + g
    border = ((g > 29) & (g <= 32)) | ((g > 24) & (g <= 26)) | ((g == 34) & (distance % 9 < 5))
    red = ramp(sheen, "281431 641736 a8212a ea3918 ff8021", 12)
    base = mix(base, red, border | (g <= 22))
    base = mix(base, ramp(sheen, "180f29 341637 5e1936 952632 c4381c", 11), g <= 17)
    base = mix(
        base,
        ramp(sheen, "9e2c24 e9620d ffb413 ffe73b fffb99", 13),
        (g <= 22) & ((d > 32) | (d <= 21)),
    )
    base = mix(base, rgb("691639"), (g <= 22) & (abs(d - 34) < 1))
    base = mix(base, rgb("241334"), d <= 16)
    base = mix(base, ramp(sheen, "145269 087a87 15bcab 60f3c4", 8), d <= 10)
    base = mix(base, rgb("fffbd5"), (d <= 4) | ((a <= 1) & (g <= 7)) | ((g <= 1) & (a <= 7)))
    base = mix(
        base, rgb("ffe873"), ((g == 28) & (distance % 6 < 3)) | ((g == 18) & (a > 10) & (a < 13))
    )
    base = mix(base, rgb("57203c"), (rib > 0.97) & (g < 34))
    base = mix(
        base, rgb("fffabc"), (u > 0.05) & (u < 0.76) & (Y < 45) & (rib < 0.42) & (sheen > 0.92)
    )
    base = mix(base, rgb("ffd360"), ((rib > 0.853) & (rib < 0.9) & (Y % 6 < 3)) * 0.67)
    base = mix(base, rgb("fffbbb"), (edge < 3.4) & (u > 0) & (Y < 174))
    base = mix(base, rgb("541435"), (edge < 1.7) & (u < 0))
    silk = Image.fromarray(base.astype("uint8"))
    silk.putalpha(Image.fromarray(((edge >= 0) * 255).astype("uint8")))
    dark = "#1a122e"
    layer = Image.new("RGBA", silk.size, dark)
    layer.putalpha(silk.getchannel("A").filter(ImageFilter.MaxFilter(7)))
    layer.alpha_composite(silk)
    p = ImageDraw.Draw(layer)
    for x, y, w, h in [(87, 2, 34, 7), (85, 221, 38, 11)]:
        p.rounded_rectangle((x, y, x + w, y + h), 3, dark)
        p.rectangle((x + 3, y + 2, x + w - 3, y + h - 2), "#aa2725")
        p.rectangle((x + 10, y + 2, x + w - 4, y + h - 4), "#f87512")
        p.line((x + 16, y + 2, x + w - 5, y + 2), "#fff6ac", 2)
        for i in range(6):
            p.line((x + 5 + i * 5, y + 3, x + 5 + i * 5, y + h - 2), dark)
    layer.save(OUT / "cinema-envelope.webp", lossless=True)

    # Near the antisolar point the cords, camera and trailing silk
    # still register separately through the penumbra.
    shadow = Image.new("L", (96, 120))
    shadow.paste(layer.getchannel("A").resize((62, 80)), (17, 8))
    pen = ImageDraw.Draw(shadow)
    for side in [-1, 1]:
        pen.line((48 + side * 21, 62, 48 + side * 8, 98), 255, 2)
    pen.line([(48, 89), (33, 92), (23, 90), (14, 92), (1, 90)], 255, 2)
    pen.rounded_rectangle((36, 96, 60, 109), 3, 255)
    pen.ellipse((47, 98, 59, 112), 255)
    pen.line((48, 3, 48, 11), 255, 2)
    umbra = Image.new("RGBA", shadow.size, "#140f2a")
    umbra.putalpha(shadow.filter(ImageFilter.GaussianBlur(0.96)))
    umbra.save(OUT / "cinema-shadow.webp", lossless=True)

    # Brass fittings, a ribbed heatsink, and the lake camera slung below.
    box = Image.new("RGBA", (100, 63))
    p = ImageDraw.Draw(box)

    def panel(rect, fill, stroke=dark, w=2):
        p.rounded_rectangle(rect, 3, fill, stroke, w)

    panel((15, 8, 84, 54), "#622034", dark, 4)
    panel((7, 14, 91, 47), "#d94b19", dark, 4)
    panel((13, 12, 86, 42), "#ffab15")
    p.rectangle((15, 14, 83, 18), "#ffe865")
    p.line((22, 14, 82, 14), "#ffffbb", 2)
    p.line((18, 45, 80, 45), "#ec5721", 2)
    for j in range(18, 42, 6):
        panel((j, 22, j + 4, 37), "#50223c", dark, 1)
        p.line((j + 5, 23, j + 5, 36), "#fff080")
        p.point((j + 2, 17), dark)
    for j in [18, 74]:
        panel((j, 2, j + 9, 14), "#ff9814")
        p.rectangle((j + 3, 4, j + 6, 8), dark)
    panel((0, 22, 11, 40), "#984036")
    p.line((3, 25, 3, 34), "#ffca45")
    for r, c in [
        (26, dark),
        (22, "#a53427"),
        (20, "#fffac6"),
        (18, "#eb8820"),
        (16, dark),
        (14, "#177589"),
        (12, "#0e3960"),
        (10, "#110e2c"),
    ]:
        p.ellipse((65 - r, 36 - r, 65 + r, 36 + r), c)
    p.arc((51, 22, 79, 50), 75, 140, "#2bdccc", 2)
    p.arc((45, 16, 85, 56), 235, 328, "#ffffdf", 3)
    p.ellipse((68, 26, 74, 32), "#6affed")
    p.rectangle((69, 26, 71, 28), "#ffffff")
    p.rectangle((65, 33, 66, 34), "#21bed3")
    p.rectangle((24, 46, 32, 48), "#ffb82a")
    box.save(OUT / "cinema-camera.webp", lossless=True)


def coastline():
    # The north arm splits around two small basalt bars. The five
    # narrows downstream are remnants of earlier river courses.
    mask = Image.new("L", X.shape[::-1])
    draw = ImageDraw.Draw(mask)

    def curve(points, loop=False):
        p = np.array(points, float) + [48, 38]
        if loop:
            p = np.vstack((p, p[:1]))
        t = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T) ** 0.64)]
        return CubicSpline(t, p, bc_type="periodic" if loop else "natural")(
            np.linspace(0, t[-1], int(t[-1] * 9))
        )

    def channel(points, widths):
        line = curve(points)
        for (x, y), r in zip(
            line, np.interp(np.linspace(0, 1, len(line)), np.linspace(0, 1, len(widths)), widths)
        ):
            draw.ellipse((x - r, y - r, x + r, y + r), 255)

    outline = [
        (129, 184),
        (173, 131),
        (235, 123),
        (213, 92),
        (147, 103),
        (93, 74),
        (217, 48),
        (311, 76),
        (347, 58),
        (349, 90),
        (399, 106),
        (492, 76),
        (542, 104),
        (490, 143),
        (521, 159),
        (583, 147),
        (611, 113),
        (673, 127),
        (641, 170),
        (670, 198),
        (727, 172),
        (758, 202),
        (693, 229),
        (646, 295),
        (690, 306),
        (757, 268),
        (791, 279),
        (793, 321),
        (732, 349),
        (619, 335),
        (556, 364),
        (598, 383),
        (658, 375),
        (643, 406),
        (569, 423),
        (478, 398),
        (432, 415),
        (387, 473),
        (312, 461),
        (352, 425),
        (310, 406),
        (209, 414),
        (128, 389),
        (157, 353),
        (225, 358),
        (197, 311),
        (93, 304),
        (61, 259),
        (88, 226),
        (158, 241),
        (218, 224),
        (188, 195),
    ]
    draw.polygon([tuple(q) for q in curve(outline, True)], 255)
    channel(
        [
            (580, 161),
            (634, 112),
            (699, 109),
            (726, 77),
            (658, 47),
            (596, 53),
            (579, 28),
            (650, 3),
            (753, 21),
            (797, 5),
            (778, -23),
            (700, -64),
        ],
        [27, 18, 13, 10, 8, 7, 5],
    )
    channel([(677, 108), (749, 119), (820, 74), (817, 33), (905, 17), (979, -45)], [13, 7, 6, 4, 2])
    channel([(620, 137), (598, 91), (551, 71), (570, 46), (610, 51)], [13, 6, 4, 3])
    channel([(704, 210), (753, 174), (861, 178), (898, 146), (829, 135), (799, 98)], [11, 8, 5, 4, 2])
    channel([(739, 316), (835, 316), (880, 247), (947, 257), (1017, 212)], [21, 13, 12, 7])
    channel([(92, 258), (45, 220), (68, 159), (41, 132), (-65, 175)], [20, 8, 5, 4])
    channel([(367, 422), (322, 463), (209, 458), (165, 485), (220, 562)], [24, 12, 8, 4])
    channel([(238, 381), (144, 400), (43, 373), (-77, 393)], [11, 7, 4])
    channel([(494, 383), (539, 455), (710, 462), (764, 395), (826, 403), (931, 515)], [16, 11, 6, 4])
    warp = paint(47, 22)
    f = (
        map_coordinates(
            np.asarray(mask, float), [Y + 38 + warp * 4.7, X + 48 + paint(32, 32) * 6.2], order=1
        )
        > 127
    )
    # Small outlying rocks with separate shoals.
    granule = paint(11, 6)
    for x, y, a, b in [
        (516, 309, 44, 11),
        (547, 300, 20, 7),
        (498, 317, 13, 11),
        (472, 326, 9, 4),
        (577, 292, 5, 3),
        (565, 115, 12, 5),
        (616, 142, 15, 5),
        (629, 133, 8, 4),
        (213, 265, 17, 6),
        (190, 269, 7, 4),
        (180, 275, 3, 2),
        (268, 136, 14, 4),
        (310, 371, 9, 5),
        (342, 365, 4, 3),
        (361, 358, 4, 2),
        (462, 116, 19, 7),
        (717, 323, 13, 5),
        (695, 321, 7, 6),
        (733, 318, 5, 4),
        (665, 105, 10, 4),
    ]:
        f &= np.hypot((X - x) / a, (Y - y + 0.33 * (X - x)) / b) + granule * 0.19 > 1
    return distance_transform_edt(~f) - distance_transform_edt(f)


def basin():
    paper(1056, 616, 706, 48, 38)
    coast = coastline()
    water = coast < 0
    # Broad, flat benches above the water, dissected by volcanic ridges.
    strata = paint(77, 38, X + Y * 0.51, Y)
    shard = paint(18, 8, X + Y * 0.8, Y)
    vein = paint(6, 3, octaves=3)
    ore = 0.63 * strata + 0.23 * shard + 0.11 * vein
    rock = abs(0.77 * strata + 0.27 * shard + 0.1 * vein)
    fold = (clip(rock) ** 0.8 + 0.31 * clip(rock * 2 - 0.7)) * (17 + 7 * ore)
    ledge = clip((coast + 1) / 8)
    height = ledge * (3 + 2 * ore + fold * clip((coast - 2) / 32))
    height += 4.5 * clip((coast - 7 + ore) / 3) + 3.4 * clip((coast - 14 + ore * 2) / 2)
    height += 16 * wash(X - 519, Y - 309, 18, 10) * ledge
    height += 10 * wash(X - 216, Y - 264, 13, 8) * ledge
    height += 13 * wash(X - 458, Y - 113, 10, 5) * ledge
    height *= 1 - 0.78 * wash(X - 708, Y - 61, 225, 135)
    height = height.clip(0)
    # For every sun ray, keep the highest obstruction above the surface.
    cast = np.zeros_like(X)
    for j in range(1, len(cast)):
        cast[j] = np.maximum(height[j], np.interp(X[j] + 0.88, X[j], cast[j - 1]) - 0.39)
    shade = clip((cast - height) * 0.48) * (1 - 0.57 * wash(X - 338, Y - 125, 113, 58))
    sy, sx = np.gradient(gaussian_filter(height, 0.98))
    lit = clip(0.59 * sy - 0.47 * sx + 0.19) * (1 - shade)
    gold = wash(X - 678 + 0.42 * (Y - 152), Y - 72, 210, 245)
    high = wash(X - 683, Y - 30, 360, 188)
    color = ramp(
        0.21
        + 0.42 * lit
        + 0.045 * ore
        + 0.04 * shard
        + 0.017 * vein
        - 0.15 * shade
        + 0.23 * high
        + 0.12 * np.exp(-abs(coast - 2) / 3),
        "100f2c 25163d 412050 76285b b93c54 ef5b4a ff9848 ffdd75",
        18,
    )
    color = mix(color, rgb("f95137"), 0.37 * gold)
    color = mix(color, rgb("ffab51"), 0.39 * wash(X - 649, Y + 16, 181, 144))
    color = mix(color, rgb("131330"), 0.51 * clip((Y - 345) / 193))
    # A mineral shelf and the last few wave fronts on the lee of each island.
    rip = 0.66 * noise(6, 1) + 0.54 * noise(23, 1.6) + 0.36 * noise(3, 1)
    surf = gaussian_filter(coast, 2.3) + 0.25 * rip
    seam = (
        0.95 * np.exp(-abs(surf + 3) * 1.13)
        + 0.63 * np.exp(-abs(surf + 6.5))
        + 0.4 * np.exp(-abs(surf + 12))
    )
    shoal = clip(1 + coast / 26)
    silt = clip(0.73 + 0.25 * strata + 0.2 * shard)
    glint = clip((rng.random(X.shape) - 0.948) * 19) * silt
    foam = seam * clip(0.45 + 0.29 * rip) + 0.42 * np.exp(-abs(coast) / 2) * silt + glint * 0.69
    shelf = ramp(
        0.24 + 0.19 * silt + 0.15 * shoal + 0.56 * foam + 0.05 * ore,
        "0f1741 183864 176388 1597a6 42e2cb b4fff3",
        20,
    )
    shelf = mix(shelf, rgb("a1fff4"), foam * 0.79)
    shelf = mix(
        shelf,
        ramp(0.22 + 0.28 * gold + 0.32 * foam + 0.16 * rip, "b54255 fc7142 ffb74d ffe678 fffff1"),
        clip(1.58 * high + 0.5 * gold),
    )
    shelf = mix(shelf, rgb("241436"), 0.56 * shade)
    cover = clip(0.27 + 0.42 * shoal + 0.67 * foam + 0.16 * silt) * shoal**0.68
    cover = np.maximum(cover, 0.62 * shade)
    shelf = mix(shelf, rgb("151431"), shade * (1 - shoal))
    save("caldera", np.where(water[..., None], shelf, color), np.where(water, cover, 1))

    # The dark side of the planet is barely lighter than the water.
    sky = ramp(
        0.11 + 0.28 * high + 0.09 * paint(106, 44) + 0.02 * rip,
        "0a1536 132458 42306a a94272 ff8055",
        29,
    )
    sky = mix(sky, rgb("fff1d5"), (rng.random(X.shape) < 0.0037) * rng.uniform(0.15, 0.9, X.shape))
    ref = orrery(sky, 353, 229, 109, True)
    ref = mix(sky, ref, 0.94)
    ref = mix(ref, rgb("276396"), 0.34 * wash(X - 264, Y - 378, 252, 108))
    radius = np.hypot(X - 353, Y - 229)
    ref = mix(ref, rgb("be74a7"), 0.29 * np.exp(-abs(radius - 109) / 5))
    ref = mix(ref, rgb("ed5748"), 0.85 * gold)
    dx = X - 676 + 0.49 * Y
    halo = wash(dx, Y - 103, 98, 209)
    ref = mix(ref, rgb("ffac41"), halo)
    spec = 0.88 - abs(dx + 5 * rip) / 64 - (Y - 135) / 157 + 0.19 * rip
    ref = mix(
        ref, ramp(spec, "ff7038 ffa73b ffdb57 fff7a7 fffff3"), clip(spec * 4) * clip(0.5 + halo)
    )
    ref = mix(ref, rgb("ffdc69"), clip(rip * 2 - 2.7) * gold)
    ref = mix(ref, rgb("ffb849"), 0.66 * wash(X - 705, Y - 53, 256, 100))
    ref = mix(ref, rgb("ffdc75"), 0.66 * high * clip(1.2 + coast / 18))
    ref = mix(ref, rgb("18153e"), clip(0.034 * rip + 0.014 * shard))
    # Break the rings in little local patches, before animating the swell.
    yy = np.rint(Y + 38 + 1.15 * rip).astype(int).clip(0, Y.shape[0] - 1)
    xx = np.rint(X + 48 + 1.94 * rip).astype(int).clip(0, X.shape[1] - 1)
    save("mirror", ref[yy, xx])


def curtains():
    # Thin veils remain awhile after the cloud heads drift apart.
    paper(700, 480, 377)
    filaments = paint(88, 22, X, Y + 0.21 * X)
    veil = (
        clip((filaments + 0.83) * 0.59) * clip(1 - abs(Y - 235) / 215) * clip(1 - abs(X - 340) / 321)
    )
    save("veil", ramp(0.43 + 0.12 * filaments, "6a3465 bb5167 ff875e ffe389", 11), veil)
    for i, name in enumerate(["west", "east"]):
        groups = [
            (-216, 290, 308, 476),
            (-223, 680, 308, 474),
            (3, 195, 290, 239),
            (142, 389, 190, 255),
            (-75, 552, 284, 220),
            (198, 553, 245, 128),
            (147, 72, 282, 117),
            (213, 214, 187, 99),
            (276, 442, 137, 91),
            (354, 180, 93, 49),
        ]
        if i:
            groups = [(a, 553 - b + h * 0.5, w, h) for a, b, w, h in groups]
        clouds(
            name,
            groups,
            672 + i,
            (830, 830),
            (296, 150),
            (471, -41) if not i else (-105, -235),
            "151333 271947 512251 872a59 c84058 f86b51 ffa855 fff393",
            0.17 if not i else 0.29,
            1.87,
        )


if __name__ == "__main__":
    for job in [firmament, weather, terrain, aerostat, basin, curtains]:
        if len(sys.argv) == 1 or job.__name__ in sys.argv:
            job()
