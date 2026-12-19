"""Print the movable cutouts and the town. Needs rsvg-convert, Pillow, scipy, numpy."""

from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw
from ink import Press

HERE = Path(__file__).parent
OUT = HERE / "art"
OUT.mkdir(exist_ok=True)
press = Press(762)
rng, tooth, print_ink = press.rng, press.tooth, press.print_ink


def plate(name, group, box, scale=2):
    im = press.plate(HERE / (name + ".svg"), group, box, scale, 0.62 if group == "town" else 1)
    im.save(OUT / (group + ".webp"), quality=95, method=6)


cuts = json.loads((HERE / "cuts.json").read_text())
for key, box in cuts.items():
    plate("observatory", key, box)
plate("horizon", "earth", (0, 0, 360, 360))
plate("horizon", "town", (0, 0, 1920, 1080), 1)

# Dry brush across the top of an indigo page, warm unprinted paper at the horizon.
w, h = 1920, 1080
y, x = np.indices((h, w), dtype="f")
slant = y + 0.2 * x
smoke = tooth(x, slant, 110, 53) + 0.54 * tooth(x, slant, 64, 12) + 0.36 * tooth(x, slant, 45, 3)
ridge = y + smoke * 5
stops = [
    (0, (12, 23, 48)),
    (190, (18, 42, 76)),
    (338, (22, 69, 103)),
    (415, (54, 119, 143)),
    (482, (162, 175, 153)),
    (514, (251, 192, 100)),
    (586, (255, 138, 63)),
    (700, (140, 65, 54)),
]
colors = np.stack(
    [np.interp(ridge, [a for a, _ in stops], [c[j] for _, c in stops]) for j in range(3)],
    -1,
)
dust = np.exp(-(((slant - 433 + smoke * 14) / 87) ** 2))
colors += dust[..., None] * [5, 23, 32] + smoke[..., None] * [2, 3, 4]
sky = Image.fromarray(colors.clip(0, 255).astype("uint8"))
d = ImageDraw.Draw(sky)
for _ in range(4700):
    u, v = rng.integers([0, 0], [1920, 515])
    a = rng.uniform()
    if a > 0.16 + dust[v, u] * 0.9:
        continue
    r = rng.uniform() ** 4 * 2 + 0.6
    col = tuple(
        int(i + (j - i) * rng.uniform(0.3, 0.85)) for i, j in zip(sky.getpixel((u, v)), (255, 237, 186))
    )
    if r > 2.43:
        d.line((u - 4, v, u + 4, v), col, 1)
        d.line((u, v - 5, u, v + 5), col, 1)
    else:
        d.ellipse((u - r / 2, v - r / 2, u + r / 2, v + r / 2), fill=col)
print_ink(sky, 0.46).convert("RGB").save(OUT / "sky.webp", quality=85, method=6)
