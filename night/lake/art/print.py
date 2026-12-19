"""Print the Moon garden on paper. Requires librsvg, Pillow, NumPy and SciPy."""

import io
import random
import subprocess
import sys
from itertools import pairwise
from math import sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "toy"))
from ink import Press

defs = (here / "grotto.svg").read_text().split("</svg>")[0]
W, H = 1920, 1080
ink = "#121931"


def paint(sheet, w=W, h=H):
    data = (defs + "".join(sheet) + "</svg>").encode()
    return Image.open(
        io.BytesIO(subprocess.check_output(["rsvg-convert", "-w", str(w), "-h", str(h)], input=data))
    ).convert("RGBA")


def save(im, name, strength=0.78, quality=88):
    press = Press(632 + sum(map(ord, name)))
    printed = press.print_ink(im, strength)
    if im.getextrema()[3][0] == 255:
        printed = printed.convert("RGB")
    printed.save(here / f"lake-{name}.webp", quality=quality, method=5)


def path(d, fill, stroke="none", w=1, opacity=1):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" opacity="{opacity}"/>'


def line(d, col, w=1, opacity=1):
    return path(d, "none", col, w, opacity)


def dot(x, y, r, col):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}"/>'


def use(name, x, y, size, angle=0):
    return f'<use xlink:href="#{name}" transform="translate({x} {y}) rotate({angle}) scale({size})"/>'


def wash(f, stops):
    p, colors = zip(*stops)
    rgb = np.array([list(bytes.fromhex(c)) for c in colors])
    return Image.fromarray(np.stack([np.interp(f, p, a) for a in rgb.T], -1).astype("uint8")).convert("RGBA")


def cave(shot):
    end = shot == "cove"
    first = shot == "spring"
    rng = random.Random(291 + len(shot))
    U = rng.uniform
    noise = Press(284).tooth
    v, u = np.indices((H, W), dtype="f") / 2
    shore = 219 if end else 329
    sun = 676 if end else 609
    # Slant the brush along the incoming shaft of sunlight.
    n = noise(u + 0.48 * v, v, 13, 57) * 4 + noise(u, v, 48, 23) * 8 + noise(u, v, 4, 76) * 2
    dist = np.hypot(u - sun, (v - shore + 48) * 1.27) + n
    paper = wash(
        dist,
        [(0, "fff2ae"), (72, "ffbc55"), (152, "f67539"), (260, "864153"), (349, "385572"), (568, "122341")],
    )
    s = []
    # Scalloped roof and columnar basalt. The farther ribs catch more light.
    for j, (r, wall, face, edge) in enumerate(
        [
            (108, "#ee7745", "#ffad55", "#ffe18b"),
            (163, "#b44e44", "#e46a38", "#ffbe54"),
            (224, "#683451", "#af4643", "#ff8b3b"),
            (307, "#344263", "#663454", "#ee5b33"),
            (389, "#1e304b", "#244763", "#b34143"),
            (503, "#131d38", "#213551", "#354e65"),
            (647, "#0e152e", "#172341", "#1f304c"),
        ]
    ):
        rim = []
        x = -20
        while x < 990:
            q = (x - sun + 40 * sin(j * 3) - 74 * (1 - j * 0.18)) / (r * 1.29)
            y = shore - 32 - r * (0.76 if end else 0.93) * max(0, 1 - q * q) ** 0.48 + U(-9, 9)
            rim.append((x, y))
            x += U(9, 38)
        d = "M-20-20" + "".join(f"L{x} {y}" for x, y in rim) + "V-20Z"
        s.append(path(d, wall))
        for (x, y), (z, b) in pairwise(rim):
            k = U(8, 74)
            side = 1 if x < sun else -1
            dx = -k * 0.57 * side
            s.append(
                path(
                    f"M{x} {y}L{x + dx} {y - k} {z + dx * 0.5} {b - k * 0.56} {z} {b}Z",
                    rng.choice([face, face, wall, "url(#dots)"]),
                    opacity=U(0.35, 0.88),
                )
            )
            if U(0, 1) < 0.69:
                s.append(
                    path(
                        f"M{x} {y}L{x + dx * 0.56} {y - k * 0.56} {x + side * U(1, 5)} {y - 6} {z} {b}Z",
                        edge,
                        opacity=U(0.33, 1),
                    )
                )
    # A far train crossing the open chamber.
    gy = shore - (65 if end else 101)
    for x in range(230, 983, 48):
        s.append(path(f"M{x} {gy}h49v38q-24-61-44 4l-1 94h-4Z", "#783644", opacity=0.58))
    s.append(line(f"M213 {gy}H969", "#ffbe67", 2))
    for x in range(459, 889, 11):
        s.append(dot(x, gy - 2, 0.96, "#ffffb5"))
    # Irregular shelves and seams of minerals.
    for j, (col, top, lip) in enumerate(
        [
            ("#903949", "#e25636", "#ffd066"),
            ("#453253", "#a43e40", "#ff8038"),
            ("#23304a", "#445373", "#fb6234"),
            ("#121d35", "#275069", "#28a399"),
        ]
    ):
        steps = []
        x = -30
        while x < 1000:
            y = (
                shore
                - (3 - j) * 11
                - 2
                - (min(1, abs(x - sun) / (440 - j * 8)) ** 1.68) * (186 - j * 37)
                + U(-4, 5)
            )
            z = x + U(21, 98)
            steps.extend([(x, y), (z, y + U(-3, 3))])
            x = z + U(4, 19)
        d = "M" + " ".join(f"{x},{y}" for x, y in steps)
        s.append(path(d + "V552H-30Z", col))
        for (x, y), (z, b) in zip(steps[::2], steps[1::2]):
            s.append(path(f"M{x} {y}L{z} {b} {z + U(-10, 4)} {b + 7} {x + 4} {y + 4}Z", top))
            if U(0, 1) < 0.85:
                s.append(path(f"M{x} {y}L{z} {b} {x + 5} {y + 2.4}Z", lip))
            if j > 0:
                for a in np.arange(x, z - 6, 11):
                    s.append(
                        path(
                            f"M{a} {y + 4}l8 1 -1 {U(9, 36)} -4 -3Z",
                            rng.choice(["url(#dots)", ink, top]),
                            opacity=0.5,
                        )
                    )
            if j in (1, 2) and z - x > 38 and U(0, 1) < 0.65:
                size = U(0.22, 0.52) if j == 1 else U(0.37, 0.64)
                s.append(use("home", (x + z) / 2, y, size))
                if z - x > 70:
                    s.append(use("lock", x + 7, y, size * 0.94))
            if j == 3:
                for a in np.arange(x + 6, z, 7):
                    if U(0, 1) < 0.57:
                        s.append(dot(a, y + 9, U(0.5, 1.45), "#ffcf6e"))

    # Cables strung with warm work lights and a row of suspended heliostats.
    def cable(x, y, xx, yy, sag, lights):
        s.append(line(f"M{x} {y}Q{(x + xx) / 2} {(y + yy) / 2 + sag} {xx} {yy}", ink, 1.45))
        for i in range(1, lights):
            f = i / lights
            a = x + (xx - x) * f
            b = y + (yy - y) * f + 2 * sag * f * (1 - f)
            s.append(line(f"M{a} {b}v5", ink, 1.4))
            s.append(dot(a, b + 5, 1.6, "#ffcb67"))

    if end:
        mirrors = [(400, 54, 0.37, -19), (548, 38, 0.62, -13), (791, 28, 1.05, 16)]
        cable(792, 21, 998, 95, 55, 16)
        cable(-20, 22, 405, 49, 84, 31)
    elif first:
        mirrors = [(359, 74, 0.6, -14), (511, 83, 0.34, -12)]
    else:
        mirrors = [(344, 118, 0.35, -22), (435, 83, 0.58, -20), (573, 49, 0.83, -11), (870, 20, 0.94, 23)]
        cable(-10, 134, 344, 116, 68, 25)
        cable(870, 20, 1010, 106, 52, 13)
    for x, y, k, a in mirrors:
        for q in (-63, 63):
            s.append(line(f"M{x + q * k} {y + q * k * a * 0.017 - 11 * k}l{-q * 0.3} -170", ink, 2.5 * k + 1))
            s.append(
                line(
                    f"M{x + q * k + 2} {y + q * k * a * 0.017 - 11 * k}l{-q * 0.3} -170", "#ffad46", 0.85 * k
                )
            )
        for d, l, o in [(-67, 77, 0.52), (-61, -30, 0.58), (52, 67, 0.7), (-83, -79, 0.63)]:
            s.append(
                path(
                    f"M{x + d * k} {y}L{x + l * k} {y} {sun + l * k * 1.6} {shore + 6} {sun + d * k * 1.6} {shore + 6}Z",
                    "url(#ray)",
                    opacity=o,
                )
            )
        s.append(use("sun", x, y, k, a))
    paper.alpha_composite(paint(s))
    if first:
        save(paper, shot, 0.67, 84)
        return
    # Reflect the printed chamber. Water distorts horizontally in short strips.
    z = v - shore
    far = np.asarray(paper)
    uv = (
        (2 * u + noise(u, v, 58, 0.82) * (6 + np.maximum(z, 0) * 0.12) + noise(u, v, 22, 3) * 6)
        .clip(0, W - 1)
        .astype(int)
    )
    vv = (2 * (shore - z * 0.88 + noise(u, v, 44, 2) * 5)).clip(0, H - 1).astype(int)
    reflection = far[vv, uv, :3]
    wave = noise(u, v, 16, 0.67) * 6 + noise(u, v, 31, 2) * 11 + noise(u, v, 72, 3) * 16
    f = abs(u - sun + z * 0.23) + wave + np.maximum(z, 0) * 0.26
    water = np.array(
        wash(
            f,
            [
                (0, "ffef95"),
                (36, "ffbc52"),
                (54, "f8883a"),
                (81, "95dfbc"),
                (137, "32aea7"),
                (265, "166478"),
                (418, "122f51"),
                (680, "111936"),
            ],
        )
    )
    water[:, :, :3] = (0.75 * water[:, :, :3] + 0.25 * reflection).astype("uint8")
    water[: 2 * shore] = far[: 2 * shore]
    paper = Image.fromarray(water)
    p = ImageDraw.Draw(paper, "RGBA")
    for i in range(2000):
        y = U(shore, 545)
        x = rng.gauss(sun - 0.23 * (y - shore), 43) if i < 810 else U(0, 960)
        l = U(1, 2) + rng.random() ** 4 * 39
        hue = (
            rng.choice(["#fff2a4cd", "#ffc65abb", "#fffbd9df"])
            if i < 810
            else rng.choice(["#57cbba7f", "#98eec57d", "#111c3b60"])
        )
        p.polygon(
            [
                (2 * x - 2 * l, 2 * y),
                (2 * x, 2 * y - U(1, 3)),
                (2 * x + 2 * l, 2 * y - 0.7),
                (2 * x + 1, 2 * y + U(0.1, 2)),
            ],
            hue,
        )
    s = []
    for side in [1, -1]:
        s.append(f'<g transform="translate({0 if side == 1 else 960} 0) scale({side} 1)">')
        for j in range(3):
            y = shore + 14 + j * 48
            length = U(90, 250) if side == 1 else U(39, 118)
            if end and side < 0:
                length *= 0.76
            s.append(
                path(
                    f"M-5 {y - 45}L{length * 0.38} {y - 29} {length * 0.5} {y - 9} {length} {y} {length - 19} {y + 13} -5 {y + 22}Z",
                    "#121c36",
                )
            )
            s.append(
                path(f"M-5 {y - 21}L{length * 0.49} {y - 12} {length} {y} {length - 22} {y + 3}Z", "#267e7e")
            )
            s.append(line(f"M{length * 0.49} {y - 12}L{length - 15} {y - 3}", "#ffb33f", 1.6))
            for i in range(6):
                s.append(use("reed", U(0, length * 0.67), y - 14, U(0.1, 0.4) * (j * 0.42 + 0.4), U(-19, 14)))
        s.append("</g>")
    paper.alpha_composite(paint(s))
    if end:
        paper.alpha_composite(
            paint(
                [
                    path(
                        "M-10 316L122 306 239 307 322 315 344 325 391 330 406 345 378 359 332 361 304 395 115 410-4 421Z",
                        "#0e162e",
                    ),
                    path(
                        "M-5 322L153 310 259 310 305 318 340 319 361 332 390 333 357 344 288 341 200 356 105 341 0 356Z",
                        "#2a626d",
                    ),
                    path(
                        "M-5 328L80 307 282 309 337 318 354 328 366 331 292 335 226 328 188 343 103 341 0 348Z",
                        "#fb7431",
                    ),
                    path(
                        "M-1 327L107 312 224 313 237 317 266 312 332 319 348 327 286 325 217 331 177 322 75 329Z",
                        "#ffc658",
                    ),
                    path("M29 326L165 323 213 331 241 328 270 336 153 344Z", "#833144"),
                    path("M201 349L370 332 350 380 280 406Z", "url(#dots)"),
                ]
            )
        )
    save(paper, shot, 0.68, 82)


def cut(name, w, h):
    im = Press(6641).plate(here / (name + ".svg"), "parts", (0, 0, w, h), scale=2, strength=0.83)
    im.save(here / f"lake-{name}.webp", quality=92, method=5)


def garden():
    # Carry the three profile cuts from the projection room onto new costumes.
    # Save the assembled sheet so Chapter 4 has no runtime dependency on Chapter 3.
    room = (here.parents[1] / "relay/art/room.svg").read_text()
    page = (here / "garden.svg").read_text()
    page = page.replace("</defs>", room.split("<defs>")[1].split("</defs>")[0] + "</defs>")
    portraits = []
    for name, x, y, scale in [("zavier", -11, 195, 0.47), ("noor", -184, 189, 0.43), ("child", 0, 121, 0.44)]:
        content = room.split(f'<g id="{name}">')[1].split("</g>")[0]
        if name == "zavier":
            content += '<path d="M112 112Q111 89 126 91M125 118Q119 100 134 98M161 159L169 172M177 169L184 180M199 184L207 191M216 190L224 189" stroke="#96bdbe" stroke-width="4" fill="none"/>'
        portraits.append(f'<g transform="translate({x} {y}) scale({scale})">{content}</g>')
    page = page.replace("</svg>", "".join(portraits) + "</svg>")
    data = subprocess.check_output(["rsvg-convert", "-w", "1264", "-h", "720"], input=page.encode())
    save(Image.open(io.BytesIO(data)), "garden", 0.73, 94)


if __name__ == "__main__":
    for name in sys.argv[1:] or ["gallery", "cove", "spring", "piper", "canopy", "sluice", "garden"]:
        if name == "garden":
            garden()
            continue
        if name == "sluice":
            plate = Press(4486).plate(here / "sluice.svg", "parts", (0, 0, 960, 420), 2, 0.8)
            plate.save(here / "lake-sluice.webp", quality=85, method=5)
            continue
        if name == "canopy":
            plate = paint([use("sun", 106, 54, 1), use("reed", 52, 279, 1.0)])
            save(plate.crop((0, 0, 430, 574)), "canopy", 0.93, 94)
            continue
        if name == "piper":
            cut(name, 560, 430)
        else:
            cave(name)
