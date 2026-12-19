"""Print the layers of the rehearsal sky. Run with Python, scipy, numpy, Pillow and rsvg-convert."""

from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "toy"))
from ink import Press

press = Press(8809)
for name, w, h in [
    ("bank", 1920, 330),
    ("distance", 1920, 720),
    ("arches", 1920, 720),
    ("giant", 980, 534),
    ("storm", 158, 115),
]:
    plate = press.plate(here / "passage.svg", name, (0, 0, w, h), 2 if name == "storm" else 1, 0.76)
    plate.save(here / f"passage-{name}.webp", quality=90, method=6)

# A sweep of dry ink in the direction of the prevailing winds. The star field
# sits on its own sheet so that it never gets dragged along with the clouds.
h, w = 1080, 1920
y, x = np.indices((h, w), dtype="f")
s = y + 0.078 * x
z = press.tooth(x, s, 147, 26) + press.tooth(x, s, 38, 4) * 0.53 + press.tooth(x, s, 110, 1.8) * 0.7
mix = y + z * 5
stops = [
    (0, [12, 24, 52]),
    (180, [27, 49, 84]),
    (310, [57, 88, 120]),
    (423, [180, 110, 124]),
    (521, [251, 128, 76]),
    (628, [255, 201, 101]),
    (730, [246, 142, 64]),
    (908, [33, 42, 69]),
]
col = np.stack(
    [np.interp(mix, [a for a, _ in stops], [c[i] for _, c in stops]) for i in range(3)],
    -1,
)
col += (np.exp(-(((s - 423) / 100) ** 2)) * z)[:, :, None] * [9, 9, 9]
page = Image.fromarray(col.clip(0, 255).astype("uint8"))
d = ImageDraw.Draw(page)
for j in range(1840):
    x, y = press.rng.integers([0, 0], [w, 460])
    r = press.rng.random() ** 7 * 4
    if press.rng.random() < y / 520:
        continue
    shade = tuple(
        int(i + (q - i) * (0.25 + r * 0.15)) for i, q in zip(page.getpixel((x, y)), [255, 237, 184])
    )
    d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=shade)
    if r > 2.3:
        d.polygon(
            [
                (x, y - r * 2),
                (x + 1, y - 1),
                (x + r, y),
                (x + 1, y + 1),
                (x, y + r * 2),
                (x - 1, y + 1),
                (x - r, y),
                (x - 1, y - 1),
            ],
            fill=shade,
        )
press.print_ink(page, 0.48).convert("RGB").save(here / "passage-sky.webp", quality=86, method=6)
