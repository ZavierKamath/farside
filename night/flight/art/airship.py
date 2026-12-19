"""Paper balloon and its shorebird camera. Writes airship.svg, then the 2x plates.

Run with python night/flight/art/airship.py (needs rsvg-convert).
Plate units match scene.js balloon(): the envelope spans x -104..104, y -117..119
around the balloon origin; the camera spans x -50..50, y -30..33 around the
gondola pivot. Every plate is printed at two pixels per unit.
"""

import subprocess
import tempfile
from math import cos, pi, sin, sqrt
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

OUT = Path(__file__).parent
INK, INK2 = "#141a2e", "#0d1322"
PET, PET_D, PET_L, PET_XL = "#0f4c5c", "#0a3442", "#1d7f84", "#80d1bd"
VER, VER_D, VER_L = "#ec4a26", "#b8321c", "#ff7043"
IVO, IVO_D = "#fbeccb", "#e3c995"
GOLD, GOLD_L, GOLD_D = "#f2b437", "#ffd36b", "#b97a1e"

# --- envelope geometry -------------------------------------------------------
TOP, THROAT, BELLY = -114.0, 112.0, -18.0


def R(y):
    if y <= BELLY:
        return 100 * sqrt(max(0.0, 1 - ((y - BELLY) / (BELLY - TOP)) ** 2))
    f = min(1.0, (y - BELLY) / (THROAT - BELLY))
    return 17 + 83 * cos(pi / 2 * f) ** 1.25


BOW = 7.0  # latitudes smile: we look up at the balloon


def lat(phi, y0):
    return y0 + BOW * cos(phi) * (R(y0) / 100)


def pt(phi, y):
    return sin(phi) * R(y), y


def fmt(points):
    return "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in points) + "Z"


def gore(pa, pb, y0, y1, n=24):
    """Panel between meridians pa..pb and latitudes y0..y1."""
    pts = []
    a0, a1 = lat(pa, y0), lat(pa, y1)
    for i in range(n + 1):
        pts.append(pt(pa, a0 + (a1 - a0) * i / n))
    for i in range(9):
        p = pa + (pb - pa) * i / 8
        pts.append(pt(p, lat(p, y1)))
    b0, b1 = lat(pb, y0), lat(pb, y1)
    for i in range(n + 1):
        pts.append(pt(pb, b1 + (b0 - b1) * i / n))
    for i in range(9):
        p = pb + (pa - pb) * i / 8
        pts.append(pt(p, lat(p, y0)))
    return fmt(pts)


def latline(y0, n=40):
    pts = [pt(-pi / 2 + pi * i / n, lat(-pi / 2 + pi * i / n, y0)) for i in range(n + 1)]
    return "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def meridian(phi, y0=TOP, y1=THROAT, n=60):
    pts = [pt(phi, y0 + (y1 - y0) * i / n) for i in range(n + 1)]
    return "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def silhouette():
    ys = [TOP + (THROAT - TOP) * (1 - cos(pi * i / 120)) / 2 for i in range(121)]
    right = [(R(y), y) for y in ys]
    left = [(-R(y), y) for y in reversed(ys)]
    return fmt(right + left)


STEP = pi / 12
GORES = [(-pi / 2 + i * STEP, -pi / 2 + (i + 1) * STEP) for i in range(12)]

BIRD = (  # the shorebird, facing right, ~16 units long, origin at its middle
    f'<path d="M-8,1 Q-9,-5 -2,-5 L3,-6 Q7,-7 8,-4 L13,-3 L8,-1 Q7,4 1,5 L-6,5 L-10,8 L-9,3Z" fill="{IVO}"/>'
    f'<path d="M3,-6 Q7,-7 8,-4 L5,-3 Q4,-5 1,-5Z" fill="{INK}"/>'
    f'<path d="M8,-4 L13,-3 L8,-2Z" fill="{GOLD}"/>'
    f'<path d="M-6,-1 Q0,-3 4,0 Q0,3 -6,2Z" fill="{VER}"/>'
    f'<path d="M-1,5 L-2,9 M2,5 L3,9" stroke="{GOLD}" stroke-width="0.9"/>'
)
KITE = (  # a little diamond kite with a bowed tail
    f'<path d="M0,-8 L5,-1 L0,7 L-5,-1Z" fill="{GOLD}" stroke="{INK}" stroke-width="0.8"/>'
    f'<path d="M0,-8 L0,7 M-5,-1 L5,-1" stroke="{VER}" stroke-width="0.9"/>'
    f'<path d="M0,7 Q3,10 0,12 Q-3,14 0,16" fill="none" stroke="{IVO}" stroke-width="0.9"/>'
    f'<path d="M-1.5,11 L1.5,13 M1.5,14 L-1.5,16" stroke="{VER}" stroke-width="1.2"/>'
)
STAR = f'<path fill="{IVO}" d="M0-6L1-1 6 0 1 1 0 6-1 1-6 0-1-1Z"/>'


def envelope():
    s = []
    sil = silhouette()
    s.append(f'<path d="{sil}" transform="translate(3,3)" fill="{INK2}"/>')  # backing plate
    s.append(f'<clipPath id="env"><path d="{sil}"/></clipPath><g clip-path="url(#env)">')
    zones = [  # y0, y1, colour pair
        (TOP - 8, -84, (PET, PET_D)),
        (-84, -40, (VER, IVO)),
        (-40, -8, (PET, PET)),
        (-8, 62, (IVO, VER)),
        (62, 92, (PET, PET_D)),
        (92, THROAT + 6, (VER, IVO)),
    ]
    for y0, y1, pair in zones:
        for i, (a, b) in enumerate(GORES):
            s.append(f'<path d="{gore(a, b, y0, y1)}" fill="{pair[i % 2]}"/>')
    # chevrons of flying birds on the upper ivory gores, kites on the lower ones
    for i, (a, b) in enumerate(GORES):
        m = (a + b) / 2
        sq = cos(m)
        if sq < 0.2:
            continue
        if i % 2:  # ivory in upper zone
            for yy in (-72, -60, -50):
                x, y = pt(m, lat(m, yy))
                s.append(
                    f'<path transform="matrix({sq:.3f},0,0,1,{x:.2f},{y:.2f})" d="M-5,-1 Q-2.5,-3 0,0 Q2.5,-3 5,-1" '
                    f'fill="none" stroke="{PET}" stroke-width="1.6"/>'
                )
        else:  # ivory in the middle zone
            for yy, sz in ((20, 1.0), (44, 0.75)):
                x, y = pt(m, lat(m, yy))
                s.append(
                    f'<path transform="matrix({sq * sz:.3f},0,0,{sz},{x:.2f},{y:.2f})" d="M0,-7 L4,0 L0,7 L-4,0Z" '
                    f'fill="{VER}"/><circle cx="{x:.2f}" cy="{y:.2f}" r="{1.2 * sz:.2f}" fill="{GOLD}"/>'
                )
        if i % 2:  # vermilion in middle zone: three ivory stitches
            for yy in (12, 30, 48):
                x, y = pt(m, lat(m, yy))
                s.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{1.4 * sq:.2f}" fill="{IVO}"/>')
    # crown stars
    for i, (a, b) in enumerate(GORES):
        m = (a + b) / 2
        if cos(m) > 0.35 and i % 2 == 0:
            x, y = pt(m, lat(m, -94))
            s.append(f'<g transform="matrix({0.7 * cos(m):.3f},0,0,0.7,{x:.2f},{y:.2f})">{STAR}</g>')
    # the frieze: shorebirds and kites marching round the petrol belt
    for j in range(-8, 9):
        m = j * pi / 18
        sq = cos(m)
        if sq < 0.18:
            continue
        x, y = pt(m, lat(m, -24))
        art = BIRD if j % 2 == 0 else KITE
        sc = 0.95 if j % 2 == 0 else 0.8
        s.append(f'<g transform="matrix({sq * sc:.3f},0,0,{sc},{x:.2f},{y:.2f})">{art}</g>')
    # skirt: scallops of ivory hanging into the petrol, with a gold drop each
    for j in range(-11, 12):
        m = j * pi / 24
        sq = cos(m)
        if sq < 0.15:
            continue
        x, y = pt(m, lat(m, 62))
        s.append(
            f'<path transform="matrix({sq:.3f},0,0,1,{x:.2f},{y:.2f})" d="M-6.5,0 Q0,13 6.5,0Z" fill="{IVO}"/>'
            f'<circle cx="{x:.2f}" cy="{y + 14:.2f}" r="{1.3:.2f}" fill="{GOLD}"/>'
        )
    # gold rules at every zone boundary (double at the belt)
    for yy, w in ((-84, 2.2), (-42, 1.6), (-38, 2.4), (-10, 2.4), (-6, 1.6), (62, 2.2), (92, 2.0)):
        s.append(f'<path d="{latline(yy)}" fill="none" stroke="{INK}" stroke-width="{w + 1.4}"/>')
        s.append(f'<path d="{latline(yy)}" fill="none" stroke="{GOLD}" stroke-width="{w}"/>')
    # load tapes: gold seams down every meridian
    for i in range(1, 12):
        d = meridian(-pi / 2 + i * STEP)
        s.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-opacity="0.55" stroke-width="2.4"/>')
        s.append(f'<path d="{d}" fill="none" stroke="{GOLD_L}" stroke-width="0.9"/>')
    # stepped paper shading: the right gores are cut from darker stock
    for a, b in GORES:
        m = (a + b) / 2
        if m > 0.6:
            s.append(f'<path d="{gore(a, b, TOP - 8, THROAT + 6)}" fill="{INK}" fill-opacity="0.22"/>')
        if m > 1.0:
            s.append(f'<path d="{gore(a, b, TOP - 8, THROAT + 6)}" fill="url(#screen)" fill-opacity="0.7"/>')
            s.append(f'<path d="{gore(a, b, TOP - 8, THROAT + 6)}" fill="{INK}" fill-opacity="0.12"/>')
    s.append(f'<path d="{gore(-pi / 2, pi / 2, 66, THROAT + 6)}" fill="{INK}" fill-opacity="0.16"/>')
    # highlight: a narrow cut of thin tissue on the lit side
    s.append(f'<path d="{gore(-1.05, -0.78, -100, 40)}" fill="#fff8e4" fill-opacity="0.22"/>')
    s.append(f'<path d="{gore(-0.98, -0.88, -92, -50)}" fill="#fffdf2" fill-opacity="0.35"/>')
    s.append("</g>")
    s.append(f'<path d="{sil}" fill="none" stroke="{INK}" stroke-width="3"/>')
    # throat ring and crown cap
    s.append(
        f'<path d="M-19,{THROAT - 3} Q0,{THROAT + 3} 19,{THROAT - 3} L18,{THROAT + 3} Q0,{THROAT + 8} -18,{THROAT + 3}Z" '
        f'fill="{GOLD}" stroke="{INK}" stroke-width="2"/>'
    )
    s.append(
        f'<ellipse cx="0" cy="{TOP + 1}" rx="12" ry="3.4" fill="{GOLD}" stroke="{INK}" stroke-width="2"/>'
    )
    return "".join(s)


def camera():
    s = []
    body = "M-34,8 C-34,-8 -14,-13 6,-13 C24,-13 36,-6 36,6 C36,20 20,26 0,26 C-20,26 -34,20 -34,8Z"
    tail = "M-30,2 L-50,-4 L-44,5 L-50,13 L-29,15Z"
    s.append(
        f'<g transform="translate(1.6,1.6)" fill="{INK2}"><path d="{tail}"/><path d="{body}"/>'
        f'<path d="M33,-6 L50,-1 L49,0 L33,4Z"/><circle cx="16" cy="8" r="16"/></g>'
    )
    # tail feathers
    s.append(f'<path d="{tail}" fill="{PET_D}" stroke="{INK}" stroke-width="1.4"/>')
    s.append(f'<path d="M-30,6 L-46,1 L-42,6 L-46,11 L-30,11Z" fill="{PET_L}"/>')
    s.append(f'<path d="M-46,1 L-42,6 L-46,11 L-49,12 L-44,5 L-49,-3Z" fill="{VER}"/>')
    s.append(f'<g transform="translate(-37,6) scale(0.45)">{STAR}</g>')
    # crest (behind the yoke bar)
    s.append(
        f'<path d="M0,-11 L-5,-25 L4,-15 L5,-29 L10,-15 L18,-25 L15,-11Z" fill="{VER}" stroke="{INK}" stroke-width="1.3"/>'
    )
    s.append(f'<path d="M4,-15 L5,-25 M10,-15 L15,-22" stroke="{GOLD_L}" stroke-width="0.8"/>')
    # body
    s.append(f'<clipPath id="bod"><path d="{body}"/></clipPath>')
    s.append(f'<path d="{body}" fill="{IVO}"/>')
    s.append(f'<g clip-path="url(#bod)">')
    s.append(f'<path d="M-40,18 Q0,30 40,14 L40,40 L-40,40Z" fill="{IVO_D}"/>')
    s.append(f'<path d="M-32,13 Q-4,24 24,13 L30,18 Q4,31 -26,22Z" fill="{VER}"/>')
    s.append(f'<path d="M-30,16 Q-4,26 26,15" fill="none" stroke="{GOLD_L}" stroke-width="0.9"/>')
    s.append(f'<path d="M-40,20 Q0,34 40,16 L40,40 L-40,40Z" fill="url(#screen)" fill-opacity="0.55"/>')
    # cap
    s.append(
        f'<path d="M-8,-14 C6,-17 28,-15 38,-4 L38,3 C28,-2 20,-4 12,-3 C3,-3 -3,-7 -8,-14Z" fill="{INK}"/>'
    )
    s.append(f'<path d="M-4,-10 C8,-12 22,-10 30,-4" fill="none" stroke="{PET_L}" stroke-width="1.2"/>')
    s.append("</g>")
    s.append(f'<path d="{body}" fill="none" stroke="{INK}" stroke-width="1.6"/>')
    # beak: vermilion upper, gold lower mandible
    s.append(f'<path d="M33,-6 L50,-1 L34,1Z" fill="{VER}" stroke="{INK}" stroke-width="1.1"/>')
    s.append(f'<path d="M34,1 L49,0 L33,4Z" fill="{GOLD}" stroke="{INK}" stroke-width="1.1"/>')
    s.append(f'<path d="M36,-3 L44,-1.5" stroke="{VER_L}" stroke-width="0.8"/>')
    # cheek marks and shutter button
    s.append(f'<path d="M-14,4 L-6,2 M-13,8 L-5,6" stroke="{VER_D}" stroke-width="1.8"/>')
    s.append(
        f'<rect x="18" y="-17" width="7" height="4" rx="1.2" fill="{GOLD}" stroke="{INK}" stroke-width="1.1"/>'
    )
    # lens bezel, knurled, with an engraved scale; glass is painted live
    s.append(f'<circle cx="16" cy="8" r="15.5" fill="{GOLD}" stroke="{INK}" stroke-width="1.6"/>')
    for k in range(36):
        a = k * pi / 18
        r0, r1 = (13.4, 15.2) if k % 3 else (12.8, 15.2)
        s.append(
            f'<path d="M{16 + r0 * cos(a):.2f},{8 + r0 * sin(a):.2f} L{16 + r1 * cos(a):.2f},{8 + r1 * sin(a):.2f}" '
            f'stroke="{GOLD_D}" stroke-width="0.7"/>'
        )
    s.append(f'<circle cx="16" cy="8" r="12.6" fill="{INK}"/>')
    s.append(
        f'<circle cx="16" cy="8" r="12.6" fill="none" stroke="{GOLD_L}" stroke-width="0.6" stroke-opacity="0.8"/>'
    )
    # yoke that the rigging is seamed to
    s.append(f'<path d="M-22,-17 L-14,-9 M22,-17 L14,-10" stroke="{INK}" stroke-width="3.2"/>')
    s.append(f'<path d="M-22,-17 L-14,-9 M22,-17 L14,-10" stroke="{GOLD}" stroke-width="1.4"/>')
    s.append(f'<path d="M-30,-17 L30,-17" stroke="{INK}" stroke-width="4"/>')
    s.append(f'<path d="M-29,-17.4 L29,-17.4" stroke="{GOLD}" stroke-width="1.8"/>')
    for xx in (-28, -22, -10, 10, 22, 28):
        s.append(f'<circle cx="{xx}" cy="-17" r="1.5" fill="{GOLD_L}" stroke="{INK}" stroke-width="0.8"/>')
    return "".join(s)


def wing():
    w = "M4,0 Q2,-10 -10,-8 L-34,-12 L-26,-4 L-36,-1 L-24,4 L-30,8 Q-12,12 -2,9 Q6,6 4,0Z"
    s = [f'<path d="{w}" transform="translate(1.4,1.4)" fill="{INK2}"/>']
    s.append(f'<path d="{w}" fill="{PET_L}" stroke="{INK}" stroke-width="1.3"/>')
    s.append(f'<path d="M-6,-4 L-32,-10 L-24,-3 L-34,-1 L-22,3 L-12,2Z" fill="{PET_XL}"/>')
    s.append(f'<path d="M-8,-3 L-28,-8 M-8,0 L-30,-2 M-8,3 L-26,4" stroke="{INK}" stroke-width="1.1"/>')
    s.append(f'<circle cx="-2" cy="1" r="5.2" fill="{GOLD}" stroke="{INK}" stroke-width="1"/>')
    s.append(f'<circle cx="-2" cy="1" r="2.7" fill="{VER}"/>')
    s.append(f'<path d="M-4,3 L0,-1" stroke="{INK}" stroke-width="1.1"/>')
    return "".join(s)


# Plates on one sheet: (name, group svg, origin on sheet, box relative to origin)
PLATES = [
    ("envelope", envelope, (104, 117), (-104, -117, 208, 236)),
    ("camera", camera, (270, 30), (-50, -30, 100, 63)),
    ("wing", wing, (270, 130), (-38, -14, 46, 26)),
]
W, H = 330, 240


def sheet():
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        'stroke-linejoin="round" stroke-linecap="round">',
        "<!-- Generated by airship.py. Each root group is one plate; its translate is the plate origin. -->",
        f'<defs><pattern id="screen" width="2.6" height="2.6" patternUnits="userSpaceOnUse" '
        f'patternTransform="rotate(25)"><circle r="0.75" cx="1.3" cy="1.3" fill="{INK}"/></pattern></defs>',
    ]
    for name, fn, (ox, oy), _ in PLATES:
        parts.append(f'<g id="{name}" transform="translate({ox},{oy})">{fn()}</g>')
    parts.append("</svg>")
    return "\n".join(parts)


def paper(img, seed):
    """Two pixels per unit: lay grain and fibre into the ink without blurring it."""
    rng = np.random.default_rng(seed)
    a = np.asarray(img, float)
    rgb, alpha = a[..., :3], a[..., 3:]
    h, w = alpha.shape[:2]
    grain = gaussian_filter(rng.normal(size=(h, w)), 0.7)
    fibre = gaussian_filter(rng.normal(size=(h, w)), (0.6, 5)) + gaussian_filter(
        rng.normal(size=(h, w)), (4, 0.6)
    )
    tone = 1 + 0.10 * grain / grain.std() * 0.45 + 0.05 * fibre / fibre.std()
    speck = rng.random((h, w)) < 0.0025
    rgb = rgb * tone[..., None]
    rgb[speck] *= 0.82
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), alpha], -1).astype("uint8"), "RGBA")


def main():
    svg = sheet()
    (OUT / "airship.svg").write_text(svg)
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "sheet.png"
        subprocess.run(["rsvg-convert", "-z", "4", "-o", str(png), str(OUT / "airship.svg")], check=True)
        big = Image.open(png).convert("RGBA")
    for i, (name, _, (ox, oy), (bx, by, bw, bh)) in enumerate(PLATES):
        crop = big.crop((4 * (ox + bx), 4 * (oy + by), 4 * (ox + bx + bw), 4 * (oy + by + bh)))
        plate = paper(crop.resize((2 * bw, 2 * bh), Image.LANCZOS), 7 + i)
        plate.save(OUT / f"airship-{name}.webp", lossless=True, method=6)
        print(name, plate.size)


if __name__ == "__main__":
    main()
