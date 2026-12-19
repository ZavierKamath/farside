"""Printing tools shared by the paper observatory and the balloon panoramas."""

import io
import subprocess
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates


class Press:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)

    def tooth(self, x, y, sx, sy):
        return map_coordinates(
            self.rng.standard_normal((256, 256)).astype("f"),
            [y / sy, x / sx],
            order=1,
            mode="wrap",
        )

    def print_ink(self, img, strength=1):
        # Pull along the paper fibres. Sample premultiplied ink at cut edges.
        color = np.array(img.convert("RGBa"), dtype="f")
        y, x = np.indices(color.shape[:2], dtype="f")
        tooth = self.tooth
        paper = tooth(x, y, 2.4, 1.85)
        drag = tooth(x, y, 26, 1.2)
        grain = self.rng.standard_normal(x.shape).astype("f")
        dx = 0.62 * paper + 0.83 * tooth(x, y, 14, 13) + 0.33 * grain
        dy = 0.63 * drag + 0.85 * tooth(x, y, 12, 19) + 0.47 * tooth(x, y, 2, 3)
        for i in range(4):
            color[:, :, i] = map_coordinates(color[:, :, i], [y + dy, x + dx], order=1, mode="nearest")
        # Uneven ink and the occasional bare fleck stay fixed to the moving pieces.
        pigment = 9 * grain + 8 * paper + 5 * drag + 4 * tooth(x, y, 54, 43)
        pigment += np.maximum(0, grain + paper * 1.1 + drag * 0.68 - 2.63) * 74
        color[:, :, :3] += (strength * pigment * color[:, :, 3] / 255)[:, :, None]
        return Image.frombytes("RGBa", img.size, color.clip(0, 255).astype("uint8").tobytes()).convert("RGBA")

    def plate(self, path, group, box, scale=2, strength=1):
        base = ET.parse(path).getroot()
        for part in list(base):
            if part.tag.endswith("}g") and part.get("id") != group:
                base.remove(part)
        x, y, w, h = box
        base.attrib.update(viewBox=f"{x} {y} {w} {h}", width=str(w * scale), height=str(h * scale))
        raw = subprocess.check_output(["rsvg-convert"], input=ET.tostring(base))
        return self.print_ink(Image.open(io.BytesIO(raw)), strength)
