"""Above the Lake. Original stereo score and Foley for the balloon chapter.

Reads seven cue sheets, reels/0.json .. reels/6.json beside this file (or in a
directory given as the first argument). Each is {"frames": n, "events":
[[frame, name], ...]} at 24 fps. Writes music.wav into the same directory:
48 kHz stereo, 16-bit, exactly 2000 samples per frame, about -17 LUFS.
No samples or network. NumPy and SciPy only.

The Long Night was a piano waltz whose phrases fell. This is a slow, drifting
6/8 in D lydian for flute, harp, clarinet and a soft analog synth. Its tune
opens on a rising major sixth, the night's minor sixth made wide, and floats on
the raised fourth. In bad weather the sixth turns minor again. Each solved job
adds a voice that keeps playing for the rest of the flight. The burner answers
each new job, the wind follows the sky, thunder gathers in the anvils, and the
camera clicks. Under the photograph the music goes still and dark. When the
picture waits for a sail, the tune comes home, and Noor's skipping stone
finally finds water.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.io.wavfile import write
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt, sosfilt_zi

R = 48000
FPS = 24
PER_FRAME = R // FPS
TAU = 2 * np.pi
TARGET_LUFS = -17.0
CEILING_DBTP = -1.5
PHOTO_SECONDS = 14.0
ENDING_SECONDS = 9.0

DIR = (
    Path(sys.argv[1])
    if len(sys.argv) > 1
    else Path(__file__).resolve().parent / "reels"
)
OUT = DIR / "music.wav"
rng = np.random.default_rng(2039)
clock = time.time()

# ---------------------------------------------------------------- cue sheets


class Part:
    def __init__(self, index, start, frames, events):
        self.index = index
        self.start = start
        self.length = frames / FPS
        self.end = start + self.length
        self.cues = sorted((f / FPS, str(name)) for f, name in events)

    def first(self, name):
        for t, k in self.cues:
            if k == name:
                return self.start + t
        return None


parts = []
frames = 0
for i in range(7):
    cue = json.loads((DIR / f"{i}.json").read_text())
    parts.append(Part(i, frames / FPS, int(cue["frames"]), cue.get("events", [])))
    frames += int(cue["frames"])
size = frames * PER_FRAME
END = size / R
mix = np.zeros((2, size), np.float32)
wet = np.zeros_like(mix)

# The photograph: the 'photo' cue in part 6, then 14 seconds of picture, then
# the ending at 'send'. Missing cues fall back to the last 23 seconds.
PHOTO = parts[6].first("photo")
if PHOTO is None:
    PHOTO = END - PHOTO_SECONDS - ENDING_SECONDS
PHOTO = float(np.clip(PHOTO, parts[6].start, END))
SEND = parts[6].first("send")
if SEND is None or SEND < PHOTO:
    SEND = PHOTO + PHOTO_SECONDS
SEND = float(min(SEND, END))
# The photo cue begins the passage through cloud. The aperture closes on
# frame 187 of this shot, once the lake is entirely in view.
PHOTO = min(PHOTO + 187 / FPS, SEND)

# A solved job adds its voice a breath after the updraft, for good.
UNLOCK = [0.0] * 8
for L in range(1, 7):
    s = parts[L - 1].first("solve")
    UNLOCK[L] = s + 0.8 if s is not None else parts[L].start
UNLOCK[7] = PHOTO


def on(layer, t):
    return t >= UNLOCK[layer]


# ---------------------------------------------------------------- primitives


def seconds(d):
    return np.arange(max(1, round(R * d)), dtype=np.float32) / R


def pitch(n):
    return 440.0 * 2 ** ((n - 69) / 12)


_filters = {}


def design(f, btype="lowpass", order=2):
    f = tuple(float(np.clip(x, 10, R / 2 - 200)) for x in np.atleast_1d(f))
    key = (f, btype, order)
    if key not in _filters:
        _filters[key] = butter(
            order, f if len(f) > 1 else f[0], fs=R, output="sos", btype=btype
        )
    return _filters[key]


def band(y, f, btype="lowpass", order=2):
    return sosfilt(design(f, btype, order), y).astype(np.float32)


def noise(n):
    return rng.standard_normal(n, dtype=np.float32)


def pan(x):
    x = float(np.clip(x, -1, 1))
    return np.cos((x + 1) * np.pi / 4), np.sin((x + 1) * np.pi / 4)


def fade(t, attack, release):
    """Smooth attack and release over a buffer of times t."""
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    r = np.clip((t[-1] - t) / max(release, 1e-4), 0, 1)
    return (np.sin(np.minimum(a, r) * np.pi / 2) ** 2).astype(np.float32)


def add(when, y, v, p=0.0, send=0.35):
    k = round(R * when)
    left, right = max(k, 0), min(k + len(y), size)
    if right <= left or v <= 0:
        return
    a = y[left - k : right - k] * np.float32(v)
    gl, gr = pan(p)
    mix[0, left:right] += a * gl
    mix[1, left:right] += a * gr
    if send:
        wet[0, left:right] += a * (gl * send)
        wet[1, left:right] += a * (gr * send)


def slow_wobble(n, rate, depth):
    """A smooth random curve around 1, for breath and flicker."""
    m = max(4, int(n / R * rate) + 4)
    pts = rng.standard_normal(m)
    x = np.interp(np.arange(n) / R * rate, np.arange(m), pts)
    return (1 + depth * x).astype(np.float32)


# ---------------------------------------------------------------- instruments

WINDS = {
    # (harmonic, gain); breath level; attack seconds
    "flute": ([(1, 1), (2, 0.2), (3, 0.075), (4, 0.03), (5, 0.012)], 0.055, 0.06),
    "alto": ([(1, 1), (2, 0.32), (3, 0.12), (4, 0.05), (5, 0.02)], 0.07, 0.075),
    "clarinet": (
        [(1, 1), (2, 0.04), (3, 0.4), (4, 0.03), (5, 0.19), (7, 0.08), (9, 0.035)],
        0.018,
        0.085,
    ),
}


def blow(when, n, d, v, p=0.0, kind="flute", prev=None, send=0.5):
    """A breathed note. prev slurs up or down from the last pitch."""
    f = pitch(n)
    rel = 0.16 if kind != "clarinet" else 0.12
    t = seconds(d + rel)
    tt = t.astype(np.float64)
    ratio = np.ones_like(tt)
    if prev is not None:
        ratio = (pitch(prev) / f) ** np.exp(-tt / 0.038)
    depth = (
        0.0058 * np.clip((tt - 0.24) / 0.6, 0, 1) * (0.5 if kind == "clarinet" else 1)
    )
    rate = 5.0 + rng.uniform(-0.25, 0.25)
    fr = f * ratio * (1 + depth * np.sin(TAU * rate * tt + rng.uniform(0, TAU)))
    ph = TAU * np.cumsum(fr) / R
    partials, breath, attack = WINDS[kind]
    lowness = float(np.clip((76 - n) / 14, 0, 1))
    y = np.zeros(len(t), np.float32)
    for h, g in partials:
        if f * h < 14000:
            gain = g * (1 + 0.6 * lowness * (h > 1)) if kind != "clarinet" else g
            y += (gain * np.sin(h * ph + 0.3 * h)).astype(np.float32)
    y = band(y, min(9000, f * 7))
    air = band(noise(len(t)), [f * 0.9, min(f * 5, 12000)], "bandpass") * slow_wobble(
        len(t), 9, 0.25
    )
    y += air * (breath * 6 * (1 + lowness))
    if prev is None and kind != "clarinet":
        m = min(len(t), round(R * 0.05))
        chiff = band(noise(m), [1800, 6500], "bandpass") * np.exp(-t[:m] * 95)
        y[:m] += chiff * (0.35 if kind == "flute" else 0.25)
    a = np.clip(t / (attack * (0.5 if prev is not None else 1)), 0, 1)
    shape = 0.86 + 0.14 * np.sin(np.pi * np.clip(t / max(d, 0.1), 0, 1))
    r = np.where(t > d, np.exp(-np.maximum(t - d, 0) / (rel / 3)), 1.0)
    env = (np.sin(a * np.pi / 2) ** 2 * shape * r).astype(np.float32)
    add(when, y * env, v, p, send)


def phrase(at, notes, beat, v, p, kind, k=0, send=0.5, legato=True):
    """Notes are (midi, eighth, eighths). Close notes slur into each other."""
    prev, prev_end = None, -9.0
    for m, b, d in notes:
        tt = at + b * beat
        slur = legato and tt - prev_end < 0.06
        blow(tt, m + k, d * beat + 0.04, v, p, kind, prev if slur else None, send)
        prev, prev_end = m + k, tt + d * beat + 0.04


_harp = {}


def harp_tone(n, bright):
    """A nylon harp string, cached at full ring length."""
    key = (n, bright)
    if key in _harp:
        return _harp[key]
    f = pitch(n)
    tau = float(np.clip(3.4 * (196 / f) ** 0.6, 0.6, 6.5))
    t = seconds(min(9.0, 4 * tau))
    y = np.zeros_like(t)
    total = 0.0
    for k in range(1, 14):
        fk = f * k * (1 + 0.00025 * k * k)
        if fk > 11000:
            break
        amp = abs(np.sin(np.pi * k * 0.27)) / k ** (1.45 - 0.4 * bright)
        if amp < 2e-3:
            continue
        total += amp
        d = tau / (1 + 0.75 * (k - 1))
        beat = 0.9 + 0.1 * np.cos(TAU * 0.35 * k * t + k)
        y += (amp * np.exp(-t / d) * beat * np.sin(TAU * fk * t + 0.5 * k)).astype(
            np.float32
        )
    y /= max(total, 1e-6)
    m = min(len(t), round(R * 0.03))
    y[:m] += (
        band(noise(m), [900, 4200 + 2000 * bright], "bandpass")
        * np.exp(-t[:m] * 260)
        * 0.12
    )
    y *= 1 - np.exp(-t / 0.0018)
    body = band(y, [180, 420], "bandpass") * 0.5
    _harp[key] = (y + body).astype(np.float32)
    return _harp[key]


def harp(when, n, v, p=None, send=0.4, damp=None):
    n = int(n)
    while n > 96:
        n -= 12
    v = float(v * rng.normal(1, 0.06))
    tone = harp_tone(n, round(float(np.clip(v * 3.5, 0, 1)) * 3) / 3)
    if damp is not None:
        L = min(len(tone), round(R * (damp + 0.25)))
        y = tone[:L].copy()
        cut = min(L, round(R * damp))
        y[cut:] *= np.linspace(1, 0, L - cut, dtype=np.float32) ** 2
    else:
        y = tone
    if p is None:
        p = np.clip((n - 60) / 36, -0.55, 0.55)
    add(when + rng.normal(0, 0.004), y, v, p, send)


def pad(when, notes, d, v, bright=0.5, send=0.55, spread=0.7):
    """A soft analog chord: three detuned saws each, a filter that breathes open."""
    t = seconds(d)
    tt = t.astype(np.float64)
    env = fade(t, d * 0.35, d * 0.42)
    opening = (np.sin(np.pi * np.clip(tt / d, 0, 1)) ** 2).astype(np.float32)
    for q, n in enumerate(notes):
        f = pitch(n)
        y = np.zeros(len(t), np.float32)
        for cents in (-7, 0, 6.5):
            ph = (f * 2 ** (cents / 1200) * tt + rng.uniform()) % 1.0
            y += (2 * ph - 1).astype(np.float32)
        y *= slow_wobble(len(t), 0.6, 0.06)
        dark = band(y, 380 + 380 * bright, order=2)
        light = band(y, 1100 + 1500 * bright, order=2)
        y = dark + (light - dark) * (0.25 + 0.6 * opening)
        p = spread * (-1 if q % 2 else 1) * (0.35 + 0.65 * (q + 1) / len(notes))
        add(when, y * env, v / 3, p, send)


def sub(when, n, d, v, p=0.0):
    """Synth bass: a round sine, a little growl, gently shaped."""
    f = pitch(n)
    t = seconds(d + 0.25)
    ph = TAU * f * t
    y = np.sin(ph) + 0.28 * np.sin(2 * ph + 0.4) + 0.1 * np.sin(3 * ph)
    y = np.tanh(1.4 * y) / np.tanh(1.4)
    y = band(y.astype(np.float32), 900)
    env = np.clip(t / 0.018, 0, 1) * (0.55 + 0.45 * np.exp(-t / 0.7))
    env *= np.where(t > d, np.exp(-np.maximum(t - d, 0) / 0.07), 1.0)
    add(when, (y * env).astype(np.float32), v, p, 0.12)


BELLS = {
    # partial ratio, gain, decay in seconds
    "glass": [(1, 1, 1.6), (2.32, 0.18, 0.45), (4.25, 0.08, 0.16), (6.8, 0.035, 0.05)],
    "kalimba": [(1, 1, 0.75), (5.4, 0.13, 0.07), (8.9, 0.05, 0.03)],
    "celesta": [
        (1, 1, 1.1),
        (2, 0.12, 0.35),
        (3.0, 0.05, 0.16),
        (4.07, 0.10, 0.10),
        (8.2, 0.03, 0.02),
    ],
}


def bell(when, n, v, p=0.0, dur=2.4, kind="glass", send=0.5):
    while n > 100:
        n -= 12
    f = pitch(n)
    t = seconds(dur)
    y = np.zeros_like(t)
    for ratio, g, d in BELLS[kind]:
        if f * ratio < 15000:
            y += g * np.exp(-t / d) * np.sin(TAU * f * ratio * t + ratio)
    if kind == "glass":
        y *= 1 + 0.06 * np.sin(TAU * 5.1 * t)
    m = round(R * 0.008)
    y[:m] += band(noise(m), [3000, 9000], "bandpass") * np.exp(-t[:m] * 500) * 0.2
    add(when, y * fade(t, 0.0015, dur * 0.4), v, p, send)


def drum(when, v, p=0.0):
    """A frame drum, felt beater, like a heartbeat in the basket."""
    t = seconds(0.6)
    y = np.sin(TAU * (62 * t + 2.2 * (1 - np.exp(-30 * t)))) * np.exp(-t * 7)
    y += 0.25 * band(noise(len(t)), [180, 900], "bandpass") * np.exp(-t * 35)
    add(when, y * fade(t, 0.003, 0.15), v, p, 0.2)


# ---------------------------------------------------------------- weather and Foley


def burner(when, d, v, p=-0.1):
    """Propane burner: a valve, a whump of flame, a roar that flickers."""
    t = seconds(d + 0.45)
    n = len(t)
    flick = slow_wobble(n, 14, 0.22) * slow_wobble(n, 3, 0.12)
    roar = band(noise(n), 1300, order=2) + 0.9 * band(noise(n), [55, 240], "bandpass")
    hiss = band(noise(n), [3500, 9500], "bandpass") * 0.08
    env = np.clip(t / 0.07, 0, 1) ** 1.5 * np.where(
        t > d, np.exp(-np.maximum(t - d, 0) / 0.12), 1.0
    )
    y = (roar * flick + hiss) * env
    whump = np.sin(TAU * (38 * t + 3.5 * (1 - np.exp(-14 * t)))) * np.exp(-t * 9) * 0.9
    y += whump
    m = round(R * 0.02)
    y[:m] += band(noise(m), [1500, 6000], "bandpass") * np.exp(-t[:m] * 400) * 0.6
    add(when, y.astype(np.float32), v, p, 0.18)


def thunder(when, v, p, near=0.0):
    """Distance in the low end. near adds a crack before the roll."""
    d = 5.5 + 2 * rng.uniform()
    t = seconds(d)
    n = len(t)
    env = np.zeros(n, np.float32)
    for _ in range(int(5 + 4 * rng.uniform())):
        at = rng.uniform(0, 1.8)
        a = rng.uniform(0.3, 1.0)
        env += (
            a
            * np.clip((t - at) / 0.12, 0, 1)
            * np.exp(-np.maximum(t - at, 0) / rng.uniform(0.5, 1.6))
        ).astype(np.float32)
    env *= np.exp(-t / 2.6) * fade(t, 0.15, 1.5)
    cut = 140 + 260 * near
    for side in (-1, 1):
        y = band(noise(n), cut, order=2) + 0.5 * band(noise(n), [28, 90], "bandpass")
        add(
            when + 0.03 * (side > 0),
            y * env,
            v,
            float(np.clip(p + 0.45 * side, -1, 1)),
            0.25,
        )
    if near > 0.3:
        m = round(R * 0.35)
        crack = band(noise(m), [350, 3200], "bandpass") * np.exp(-t[:m] * 14)
        add(when - 0.12, crack, v * near * 0.45, p, 0.4)


def gust(when, v, p0, p1, d=1.6):
    """A gust passing the basket from one side to the other."""
    t = seconds(d)
    n = len(t)
    shape = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    lo = band(noise(n), [180, 900], "bandpass")
    hi = band(noise(n), [900, 3600], "bandpass")
    y = (lo + hi * np.clip(shape * 1.4 - 0.2, 0, 1)) * shape
    steps = 6
    for s in range(steps):
        a, b = s * n // steps, (s + 1) * n // steps
        seg = np.zeros(n, np.float32)
        w = np.hanning(2 * (b - a) + 2)[1:-1].astype(np.float32)
        lo_i = max(0, a - (b - a) // 2)
        seg[lo_i : lo_i + len(w)] = w[: n - lo_i]
        add(when, y * seg * 0.55, v, p0 + (p1 - p0) * (s + 0.5) / steps, 0.2)


def wash(when, d, v, p):
    """Water lapping at a shore far below."""
    t = seconds(d)
    y = band(noise(len(t)), [200, 1500], "bandpass")
    shape = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2 * np.exp(-1.2 * t / d)
    add(when, y * shape, v, p, 0.5)


def ripple(when, v):
    """A small stone settling into still water."""
    for k in range(5):
        t = seconds(0.06)
        f0 = rng.uniform(700, 1100)
        y = np.sin(TAU * f0 * (t + 9 * t * t)) * np.exp(-t * 70)
        add(
            when + k * rng.uniform(0.05, 0.11),
            y * fade(t, 0.002, 0.02),
            v * 0.7**k,
            rng.uniform(-0.3, 0.3),
            0.6,
        )


def shutter(when, v, room=1.0):
    """A mechanical camera: blade open, mirror, blade shut, then the advance."""

    def tickle(at, f, gain, decay):
        t = seconds(0.04)
        y = band(noise(len(t)), [f * 0.6, f * 2.2], "bandpass") * np.exp(-t * decay)
        y += 0.45 * np.sin(TAU * f * t) * np.exp(-t * decay * 0.7)
        add(at, y * fade(t, 0.0003, 0.01), gain, 0.12, 0.12 * room)

    tickle(when, 3800, v, 650)
    t = seconds(0.12)
    slap = np.sin(TAU * (170 * t + 2 * (1 - np.exp(-50 * t)))) * np.exp(-t * 55)
    slap += 0.4 * band(noise(len(t)), [500, 2200], "bandpass") * np.exp(-t * 90)
    add(when + 0.012, slap * fade(t, 0.0005, 0.03), v * 0.6, 0.1, 0.15 * room)
    tickle(when + 0.07, 2900, v * 0.85, 560)
    # The film advance: a lever stroke over a ratchet.
    for j in range(9):
        at = when + 0.52 + 0.034 * j + 0.004 * rng.uniform()
        tickle(
            at,
            2400 + 300 * (j % 2),
            v * 0.22 * (0.6 + 0.4 * np.sin(np.pi * j / 8)),
            900,
        )
    t = seconds(0.34)
    whirr = band(noise(len(t)), [700, 2600], "bandpass") * fade(t, 0.05, 0.1)
    add(when + 0.52, whirr, v * 0.05, 0.15, 0.1 * room)
    tickle(when + 0.9, 1900, v * 0.4, 400)


def keybank(count, crisp):
    bank = []
    for _ in range(count):
        t = seconds(0.11)
        n = len(t)
        f0 = rng.uniform(160, 240) * (1.25 if crisp else 1)
        body = 0.5 * np.sin(TAU * f0 * t) * np.exp(-t * 75) + 0.2 * np.sin(
            TAU * f0 * 2.7 * t
        ) * np.exp(-t * 130)
        top = band(noise(n), [2200, 7500], "bandpass") * np.exp(-t * 650)
        lag = round(R * rng.uniform(0.006, 0.012))
        bottom = np.zeros(n, np.float32)
        bottom[lag:] = band(noise(n - lag), [350, 1700], "bandpass") * np.exp(
            -t[: n - lag] * 110
        )
        y = body + (0.9 if crisp else 0.55) * top + (0.6 if crisp else 0.9) * bottom
        if crisp:  # the key coming back up
            up = round(R * rng.uniform(0.055, 0.075))
            y[up:] += (
                0.35
                * band(noise(n - up), [2500, 8000], "bandpass")
                * np.exp(-t[: n - up] * 700)
            )
        y *= fade(t, 0.0004, 0.02)
        bank.append((y / np.abs(y).max()).astype(np.float32))
    return bank


TYPE_BANK = keybank(28, False)
KEY_BANK = keybank(14, True)
SPACE_BANK = [band(y, 1500) * 1.6 for y in keybank(6, False)]


def keystroke(when, bank, v, p):
    y = bank[rng.integers(len(bank))]
    add(when, y, v * rng.uniform(0.75, 1.1), p, 0.05)


def mouse(when):
    for dt, v in ((0, 0.04), (0.075, 0.022)):
        t = seconds(0.03)
        y = band(noise(len(t)), [1800, 6500], "bandpass") * np.exp(-t * 900)
        y += 0.5 * np.sin(TAU * 3400 * t) * np.exp(-t * 600)
        add(when + dt, y, v, 0.25, 0.06)


# ---------------------------------------------------------------- the tune
# (bass, voicing) in MIDI. Melody is (note, eighth, eighths) in 6/8.
LYDIAN = [  # D, with the raised fourth that makes the air feel foreign.
    (38, [50, 57, 64, 66]),  # D, added ninth
    (38, [52, 56, 59, 64]),  # E over D
    (47, [50, 54, 57, 61]),  # B minor ninth
    (43, [50, 54, 59, 61]),  # G major seventh, raised eleventh
    (42, [50, 57, 62, 64]),  # D over F sharp
    (40, [55, 59, 62, 66]),  # E minor ninth
    (45, [52, 57, 62, 64]),  # A, suspended
    (45, [52, 55, 61, 64]),  # A seventh
]
THEME = [  # It opens on a wide sixth and keeps rising, then drifts down.
    [(69, 0, 2), (78, 2, 4)],
    [(80, 0, 2), (78, 2, 1), (76, 3, 3)],
    [(74, 0, 3), (73, 3, 2), (71, 5, 1)],
    [(73, 0, 4), (69, 4, 2)],
    [(69, 0, 2), (78, 2, 3), (81, 5, 1)],
    [(83, 0, 3), (81, 3, 2), (79, 5, 1)],
    [(74, 0, 2), (76, 2, 4)],
    [(73, 0, 3), (76, 3, 3)],
]
ANSWER = [  # Lower and patient, like reading the wind.
    [(66, 0, 3), (64, 3, 2), (62, 5, 1)],
    [(64, 0, 4), (68, 4, 2)],
    [(66, 0, 2), (62, 2, 4)],
    [(59, 0, 3), (61, 3, 3)],
    [(62, 0, 2), (66, 2, 2), (69, 4, 2)],
    [(71, 0, 4), (67, 4, 2)],
    [(69, 0, 6)],
    [(69, 0, 2), (67, 2, 2), (64, 4, 2)],
]
COUNTER = [  # Long notes moving against the tune.
    [(57, 0, 6)],
    [(59, 0, 3), (56, 3, 3)],
    [(54, 0, 6)],
    [(55, 0, 3), (54, 3, 3)],
    [(57, 0, 6)],
    [(55, 0, 3), (59, 3, 3)],
    [(57, 0, 6)],
    [(55, 0, 3), (57, 3, 3)],
]
STORM = [  # The same flight in D minor. The sixth closes, as on the Moon.
    (38, [50, 57, 64, 65]),  # D minor ninth
    (46, [50, 53, 57, 64]),  # B flat major seventh, raised eleventh
    (43, [50, 53, 57, 58]),  # G minor ninth
    (45, [52, 57, 62, 64]),  # A, suspended
    (41, [50, 57, 62, 65]),  # D minor over F
    (36, [52, 55, 60, 62]),  # C, added ninth
    (46, [50, 53, 57, 62]),  # B flat major seventh
    (45, [52, 55, 61, 64]),  # A seventh
]
STORM_THEME = [
    [(69, 0, 2), (77, 2, 4)],
    [(76, 0, 2), (77, 2, 1), (74, 3, 3)],
    [(74, 0, 3), (72, 3, 2), (70, 5, 1)],
    [(76, 0, 4), (74, 4, 2)],
    [(69, 0, 2), (77, 2, 3), (81, 5, 1)],
    [(79, 0, 3), (76, 3, 2), (74, 5, 1)],
    [(77, 0, 2), (74, 2, 4)],
    [(73, 0, 3), (76, 3, 3)],
]
STORM_ANSWER = [
    [(65, 0, 3), (64, 3, 2), (62, 5, 1)],
    [(65, 0, 4), (62, 4, 2)],
    [(62, 0, 2), (58, 2, 4)],
    [(57, 0, 3), (62, 3, 3)],
    [(62, 0, 2), (65, 2, 2), (69, 4, 2)],
    [(67, 0, 4), (64, 4, 2)],
    [(65, 0, 6)],
    [(64, 0, 2), (67, 2, 2), (61, 4, 2)],
]
STORM_COUNTER = [
    [(57, 0, 6)],
    [(58, 0, 3), (57, 3, 3)],
    [(55, 0, 6)],
    [(57, 0, 6)],
    [(57, 0, 6)],
    [(55, 0, 3), (52, 3, 3)],
    [(53, 0, 6)],
    [(55, 0, 3), (57, 3, 3)],
]
DOMINANT = (45, [52, 57, 61, 64])
LAKE = (34, [46, 53, 57, 60, 64])  # B flat, major ninth, raised eleventh
SKIP = [0, 0.24, 0.42, 0.56, 0.66, 0.73]  # Noor's stone, from the first chapter.

# One row per job: trim in golden cloud, forecast in the jets, route between
# buttes, a steady shutter, a dark patch below the anvils, survey in evening
# light, and the pilot through the gusts.
KEY = [0, 0, 2, -2, -3, 3, 0]
STORMY = [False, False, False, False, True, False, True]
TEXTURE = ["sparse", "flow", "high", "still", "storm", "flow", "squall"]
VOICES = [  # theme, answer
    ("flute", "alto"),
    ("flute", "alto"),
    ("flute", "clarinet"),
    ("clarinet", "alto"),
    ("flute", "clarinet"),
    ("flute", "alto"),
    ("flute", "clarinet"),
]
LEVEL = [0.88, 0.9, 0.93, 0.9, 0.96, 0.98, 1.04]
BRIGHT = [0.7, 0.6, 0.8, 0.45, 0.3, 0.55, 0.25]
PATTERNS = {  # (eighth, voice) where -1 is the bass and 10+ is an octave up
    "sparse": [(0, -1), (1, 1), (2, 3), (3, 2)],
    "flow": [(0, -1), (1, 0), (2, 2), (3, 3), (4, 1), (5, 2)],
    "high": [(0, -1), (1, 2), (2, 13), (3, 3), (4, 12), (5, 1)],
    "still": [(0, -1), (2, 1), (3, 3), (5, 12)],
    "storm": [(0, -1), (1, 0), (2, 2), (3, -1), (4, 3), (5, 1)],
    "squall": [
        (e / 2, q) for e, q in enumerate([-1, 0, 2, 3, 12, 3, 2, 0, -1, 1, 3, 12])
    ],
}


def shift(chord, k):
    return chord[0] + k, [n + k for n in chord[1]]


def bar_count(d):
    if d < 2.5:
        return 0
    if d < 9:
        return max(1, round(d / 2.7))
    return 4 * max(1, round(d / 2.7 / 4))


grid = []


def chord_at(t):
    best = (0.0, LYDIAN[0])
    for start, chord in grid:
        if start <= t + 0.05:
            best = (start, chord)
    return best[1]


def tone(chord, q):
    bass, voicing = chord
    return bass if q == -1 else voicing[q % 10] + 12 * (q >= 10)


def score_part(part):
    i = part.index
    k = KEY[i]
    stop = PHOTO if i == 6 else part.end
    n = bar_count(stop - part.start)
    if n == 0:
        return
    bar = (stop - part.start) / n
    e8 = bar / 6
    level = LEVEL[i]
    stormy = STORMY[i]
    chords = STORM if stormy else LYDIAN
    theme, answer, counter = (
        (STORM_THEME, STORM_ANSWER, STORM_COUNTER)
        if stormy
        else (THEME, ANSWER, COUNTER)
    )
    lead, second = VOICES[i]
    low = "alto" if lead == "clarinet" else "clarinet"
    next_key = KEY[i + 1] if i < 6 else 0
    task = part.first("task")
    tune_from = task - 0.2 if task is not None and i == 0 else part.start
    pattern = PATTERNS[TEXTURE[i]]
    for j in range(n):
        at = part.start + j * bar
        tb, ph = j % 8, j // 8
        last = j == n - 1
        to_photo = last and i == 6
        if to_photo:
            chord = LAKE
        elif last:
            chord = shift(DOMINANT, next_key)
        else:
            chord = shift(chords[tb], k)
        bass, voicing = chord
        grid.append((at, chord))
        lift = level * (0.9 + 0.2 * np.sin(np.pi * (tb + 0.5) / 8))
        ring = bar + 0.3

        # Harp, always: the balloon's own motion.
        if to_photo:
            for q, m in enumerate([bass + 12] + voicing):
                harp(at + q * 0.09, m, 0.12 * lift)
        else:
            for e, q in pattern:
                m = tone(chord, q)
                v = (0.15 if q == -1 else 0.085) * lift
                if TEXTURE[i] == "squall":
                    v *= 0.75
                if TEXTURE[i] == "high" and q != -1:
                    m += 12 * (m < 60)
                harp(at + e * e8, m, v)
            if TEXTURE[i] in ("storm", "squall") or (i == 6 and j >= n - 5):
                harp(at, bass - 12 if bass - 12 >= 28 else bass, 0.1 * lift)

        # The tune: theme and answer, phrase by phrase. Silent on the turn.
        if not last and at >= tune_from:
            tune = theme if ph % 2 == 0 else answer
            kind = lead if tune is theme else second
            mk = k if k <= 3 else k - 12
            v = (0.12 if tune is theme else 0.1) * lift
            if kind == "clarinet":
                v *= 0.9
            phrase(at, tune[tb], e8, v, 0.08 if tune is theme else -0.15, kind, mk)
            if i == 6 and tune is theme and j >= n - 9:  # the last pass, doubled
                phrase(at + 0.01, tune[tb], e8, v * 0.5, -0.3, "clarinet", mk - 12)

        # 1. Trim: a warm analog chord under everything.
        if on(1, at):
            notes = voicing + [bass + 12]
            if to_photo:
                pad(at - 0.25 * bar, notes, bar * 1.25 + 0.2, 0.045 * level, 0.2)
            else:
                pad(at - 0.25 * bar, notes, bar * 1.55, 0.038 * level, BRIGHT[i])

        # 2. Forecast: a clarinet line reading the winds against the tune.
        if on(2, at) and not last:
            phrase(at, counter[tb], e8, 0.07 * level, -0.45, low, k, 0.45)

        # 3. Route: a synth bass that knows where it's going.
        if on(3, at) and not to_photo:
            sub(at, bass, 2.6 * e8, 0.11 * level)
            sub(
                at + 3 * e8,
                bass + (7 if bass + 7 < 52 else -5),
                1.4 * e8,
                0.075 * level,
            )
            sub(at + 5 * e8, bass + 12, 0.8 * e8, 0.05 * level)

        # 4. Shutter: still glints of light, high up.
        for e in (1.5, 4.5):
            tt = at + e * e8
            if on(4, tt) and not to_photo and rng.uniform() < 0.55:
                m = int(rng.choice(voicing)) + 24 + 12 * int(rng.uniform() < 0.3)
                bell(tt, m, 0.04, rng.uniform(-0.75, 0.75), 2.4, "glass", 0.6)

        # 5. Basin: a frame drum, a pulse under the dark patch.
        if on(5, at) and not to_photo:
            drum(at, (0.15 if stormy else 0.11) * level, -0.05)
            drum(at + 3 * e8, (0.08 if stormy else 0.055) * level, 0.05)

        # 6. Survey: a kalimba counting the light across the beats.
        for e, q in zip((1, 2, 4, 5), (2, 3, 1, 12)):
            tt = at + e * e8
            if on(6, tt) and not to_photo:
                bell(
                    tt,
                    tone(chord, q) + 24,
                    (0.03 if e == 1 else 0.022) * level,
                    0.4 * np.sin(e + j),
                    1.4,
                    "kalimba",
                    0.35,
                )

        # Weather.
        if (
            stormy
            and not to_photo
            and j % 3 == 1
            and rng.uniform() < (0.45 if i == 4 else 0.8)
        ):
            near = 0.0 if i == 4 else rng.uniform(0.2, 0.8)
            thunder(
                at + rng.uniform(0, bar),
                (0.07 if i == 4 else 0.12) * (0.6 + 0.4 * rng.uniform()),
                rng.uniform(-0.6, 0.6),
                near,
            )
        if TEXTURE[i] == "squall" and not to_photo and j % 4 == 2:
            side = rng.choice([-1, 1])
            gust(at + rng.uniform(0, bar * 0.5), 0.05, -0.7 * side, 0.7 * side, 1.8)

        # The last bar before the photograph swells into the shutter.
        if to_photo:
            pad(
                at - 0.4 * bar,
                [46, 53, 57, 60, 64, 69],
                PHOTO - at + 0.4 * bar + 0.08,
                0.06,
                0.6,
            )

    if i == 3 and part.length > 20:  # the first anvil, very far away
        thunder(part.end - 7, 0.035, 0.6, 0.0)
    if i == 5 and part.length > 20:
        thunder(part.end - 9, 0.05, -0.5, 0.0)


def updraft(when):
    """A solve: the harp climbs the chord like warm air, the burner breathes."""
    bass, voicing = chord_at(when)
    tones = sorted({(m - 60) % 12 + 60 for m in voicing + [bass]})
    run = [
        m for m in tones + [x + 12 for x in tones] + [x + 24 for x in tones] if m >= 62
    ][:9]
    for q, m in enumerate(run):
        harp(
            when + 0.055 * q + 0.004 * q * q, m, 0.09 + 0.008 * q, -0.45 + 0.1 * q, 0.5
        )
    top = run[-1]
    bell(when + 0.6, top + 12, 0.04, 0.4, 3.2, "glass", 0.7)
    blow(when + 0.45, top, 1.7, 0.07, 0.2, "flute", None, 0.65)
    burner(when + 0.1, 0.7, 0.05, -0.2)
    sub(when, bass, 2.2, 0.08)


def foley(part):
    k = KEY[part.index]
    last_type = -1.0
    for t, kind in part.cues:
        at = part.start + t
        if at >= SEND:
            continue
        if kind == "title":
            burner(at + 1.2, 2.6, 0.12, -0.15)
            bell(at + 0.6, 93, 0.03, 0.5, 3.5, "glass", 0.8)
            pad(at, [38, 50, 57, 64], 7.5, 0.04, 0.4)
            phrase(at + 4.2, [(69, 0, 2), (78, 2, 4)], 0.45, 0.085, 0.1, "flute")
        elif kind == "task":
            burner(at, 1.3, 0.09)
            minor = STORMY[part.index]
            harp(at + 0.25, 74 + k, 0.11, 0.3)
            harp(at + 0.5, (77 if minor else 78) + k, 0.1, 0.35)
            harp(at + 0.75, 81 + k, 0.09, 0.4)
        elif kind == "key":
            keystroke(at, KEY_BANK, 0.055, 0.18 + rng.uniform(-0.05, 0.05))
        elif kind == "type":
            if at - last_type < 0.045 or rng.uniform() > 0.55:
                continue
            last_type = at
            jitter = rng.uniform(0, 0.02)
            if rng.uniform() < 0.14:
                keystroke(at + jitter, SPACE_BANK, 0.034, 0.12)
            else:
                keystroke(
                    at + jitter,
                    TYPE_BANK,
                    rng.uniform(0.028, 0.045),
                    rng.uniform(0.05, 0.3),
                )
        elif kind == "click":
            mouse(at)
        elif kind == "miss":
            # Carried past the beacon: a gust, and the flute sags a tone.
            bass, voicing = chord_at(at)
            top = voicing[-1] + 12
            gust(at - 0.2, 0.09, -0.6, 0.7, 1.5)
            blow(at, top, 0.3, 0.075, 0.25, "flute")
            blow(at + 0.3, top - 2, 0.75, 0.07, 0.25, "flute", top)
            harp(at + 0.02, bass + 13, 0.12, -0.2, 0.3, 0.5)
            harp(at + 0.04, bass + 12, 0.11, -0.25, 0.3, 0.5)
        elif kind == "solve":
            updraft(at)


def photograph():
    """The camera clicks. A lake, dark and still. The music holds its breath."""
    span = SEND - PHOTO
    if span < 2:
        return
    s = span / PHOTO_SECONDS
    grid.append((PHOTO, LAKE))
    still = PHOTO + 0.75 * s
    bass, voicing = LAKE
    hold = SEND - still + 1.6
    pad(still, voicing, hold, 0.05, 0.15, 0.7)
    sub(still + 0.3, bass, hold - 1.0, 0.07)
    harp(PHOTO + 1.5 * s, bass + 12, 0.1, -0.3)
    harp(PHOTO + 1.9 * s, 53, 0.07, 0.1)
    harp(PHOTO + 5.6 * s, 57, 0.06, 0.3)
    harp(PHOTO + 9.2 * s, 64, 0.055, -0.2)
    wash(PHOTO + 1.0 * s, 9 * s, 0.025, -0.4)
    wash(PHOTO + 6.0 * s, 8 * s, 0.02, 0.45)
    # The opening sixth again, slow and low, on the lake's raised fourth.
    phrase(
        PHOTO + 3.0 * s,
        [(65, 0, 2.2), (74, 2.2, 4.6), (76, 6.8, 1.6), (74, 8.4, 1.0), (72, 9.4, 2.8)],
        0.55 * s,
        0.085,
        0.05,
        "alto",
        send=0.7,
    )
    for q, (dt, m) in enumerate(
        [(2.4, 89), (4.6, 84), (7.1, 93), (8.8, 86), (10.3, 88)]
    ):
        bell(
            PHOTO + dt * s,
            m,
            0.02,
            [-0.7, 0.6, -0.4, 0.75, -0.2][q],
            3.6,
            "glass",
            0.85,
        )


def ending():
    """The picture waits for a sail. The tune comes home. The stone skips."""
    span = END - SEND
    if span < 2:
        return
    bb = float(np.clip((span - 3.5) / 2, 0.9, 3.0))
    e8 = bb / 6
    for q, m in enumerate([81, 86, 90]):  # the picture, packed and waiting
        t = seconds(0.2)
        y = np.sin(TAU * pitch(m) * t) * np.exp(-t * 18)
        add(SEND + 0.06 * q, y * fade(t, 0.004, 0.05), 0.02, 0.3 + 0.1 * q, 0.5)
    chords = [(43, [50, 54, 59, 61]), (38, [50, 57, 64, 66, 68])]
    for j, (bass, voicing) in enumerate(chords):
        at = SEND + j * bb
        grid.append((at, (bass, voicing)))
        last = j == len(chords) - 1
        ring = END - at if last else bb + 0.4
        harp(at, bass, 0.16)
        for q, m in enumerate(voicing + [voicing[1] + 12]):
            harp(at + (q + 1) * e8 * 0.75, m, 0.08 + 0.01 * q)
        pad(at - 0.3 * bb, voicing + [bass + 12], ring + 0.3 * bb, 0.042, 0.55)
        sub(at, bass, ring - 0.6, 0.09)
        drum(at, 0.07)
    phrase(SEND, [(69, 0, 2), (78, 2, 4)], e8, 0.12, 0.08, "flute", send=0.6)
    tail = max(1.0, END - SEND - bb - 1.4)
    phrase(
        SEND + bb,
        [(80, 0, 2), (78, 2, 1), (76, 3, tail / e8)],
        e8,
        0.11,
        0.08,
        "flute",
        send=0.65,
    )
    phrase(
        SEND,
        [(57, 0, 6), (59, 6, 3), (57, 9, max(3, (tail - 0.5) / e8))],
        e8,
        0.06,
        -0.45,
        "clarinet",
    )
    # "It's for skipping. When you find the water."
    ts = min(SEND + bb + 1.0, END - 2.6)
    if ts > SEND:
        for q, (dt, m) in enumerate(zip(SKIP, [81, 86, 88, 90, 93, 95])):
            bell(
                ts + dt * 1.25, m, 0.045 * 0.84**q, 0.5 - 0.2 * q, 2.2, "celesta", 0.65
            )
            ripple(ts + dt * 1.25 + 0.01, 0.012 * 0.8**q)
        ripple(ts + SKIP[-1] * 1.25 + 0.35, 0.02)


# ---------------------------------------------------------------- sky


def sky():
    """Wind in two colours and rain, rendered in chunks with running filters."""
    # Per part: low wind, high wind, rain. The photograph is almost still.
    low = [0.5, 0.8, 0.55, 0.3, 0.55, 0.45, 1.0]
    high = [0.35, 0.75, 0.5, 0.15, 0.35, 0.3, 0.85]
    rain = [0, 0, 0, 0, 0.12, 0, 0.8]
    knots_t, knots = [0.0], [(0.15, 0.1, 0.0)]
    for p in parts:
        stop = PHOTO if p.index == 6 else p.end
        a, b = p.start + min(3.0, p.length / 3), stop - min(2.0, p.length / 4)
        level = (low[p.index], high[p.index], rain[p.index])
        knots_t += [a, max(a, b)]
        knots += [level, level]
    knots_t += [PHOTO + 0.3, SEND - 1, SEND + 2, END]
    knots += [(0.12, 0.03, 0.0), (0.12, 0.03, 0), (0.18, 0.08, 0), (0.12, 0.05, 0)]
    order = np.argsort(knots_t, kind="stable")
    kt = np.array(knots_t)[order]
    kv = np.array(knots)[order]
    lo_f, hi_f, rn_f = (
        design([70, 420], "bandpass"),
        design([800, 3000], "bandpass"),
        design([2500, 9000], "bandpass"),
    )
    drop_f = design([1200, 5000], "bandpass")
    states = {}
    hop = R * 10
    gusts = []
    for ch in range(2):  # slow, independent gusts on each side
        m = int(END / 0.5) + 8
        g = np.convolve(rng.standard_normal(m), np.hanning(9), "same")
        gusts.append(np.clip(1 + 0.35 * g / (g.std() + 1e-9), 0.3, 1.9))
    for s in range(0, size, hop):
        e = min(size, s + hop)
        tt = np.arange(s, e) / R
        lv = [np.interp(tt, kt, kv[:, c]).astype(np.float32) for c in range(3)]
        for ch in range(2):
            gst = np.interp(tt / 0.5, np.arange(len(gusts[ch])), gusts[ch]).astype(
                np.float32
            )
            parts_out = []
            for name, f in (("lo", lo_f), ("hi", hi_f), ("rn", rn_f)):
                x = noise(e - s)
                key = (name, ch)
                if key not in states:
                    states[key] = sosfilt_zi(f) * 0
                y, states[key] = sosfilt(f, x, zi=states[key])
                parts_out.append(y.astype(np.float32))
            drops = np.zeros(e - s, np.float32)
            count = int(55 * (e - s) / R)
            idx = rng.integers(0, e - s, count)
            drops[idx] = rng.uniform(-1, 1, count).astype(np.float32) * 6
            key = ("drop", ch)
            if key not in states:
                states[key] = sosfilt_zi(drop_f) * 0
            dy, states[key] = sosfilt(drop_f, drops, zi=states[key])
            bed = (
                parts_out[0] * lv[0] * gst * 0.16
                + parts_out[1] * lv[1] * gst**1.6 * 0.045
                + (parts_out[2] * 0.03 + dy.astype(np.float32) * 0.05) * lv[2]
            )
            mix[ch, s:e] += bed
            wet[ch, s:e] += bed * 0.12


# ---------------------------------------------------------------- render

for part in parts:
    print(
        f"Scoring part {part.index}  {part.start:7.2f}s  {part.length:6.2f}s",
        flush=True,
    )
    score_part(part)
grid.sort(key=lambda g: g[0])
for part in parts:
    foley(part)
print("Photograph and ending", flush=True)
photograph()
ending()
grid.sort(key=lambda g: g[0])

print("Sky", flush=True)
sky()

print("Reverb", flush=True)
t = seconds(3.8)
for ch in range(2):
    ir = (
        rng.standard_normal(len(t)).astype(np.float32)
        * np.exp(-t * 1.9)
        * fade(t, 0.06, 0.9)
    )
    ir = band(band(ir, 4800), 140, "highpass")
    ir /= np.linalg.norm(ir)
    hop = R * 20
    for s in range(0, size, hop):
        y = fftconvolve(wet[ch, s : s + hop], ir).astype(np.float32)
        e = min(size, s + len(y))
        mix[ch, s:e] += y[: e - s] * 0.62
for ch in range(2):
    for delay, gain in ((0.023, 0.15), (0.041, 0.1), (0.067, 0.07)):
        s = round(R * (delay + 0.006 * ch))
        mix[ch, s:] += wet[1 - ch, :-s] * gain
wet = None  # free the reverb bus before measuring the master
for ch in range(2):
    hp = design(30, "highpass")
    zi = sosfilt_zi(hp) * 0
    for s in range(0, size, R * 20):
        y, zi = sosfilt(hp, mix[ch, s : s + R * 20], zi=zi)
        mix[ch, s : s + R * 20] = y
mix[:, : R // 4] *= np.linspace(0, 1, R // 4, dtype=np.float32) ** 2
# A breath of near silence after the shutter, reverb tail and all.
if 2 < PHOTO < END - 2:
    a, b = max(0, round(R * (PHOTO + 0.1))), min(size, round(R * (PHOTO + 1.6)))
    tt = np.arange(a, b, dtype=np.float64) / R - PHOTO
    w = np.where(
        tt < 0.25, (tt - 0.1) / 0.15, np.where(tt < 0.7, 1.0, 1 - (tt - 0.7) / 0.9)
    )
    w = np.sin(np.clip(w, 0, 1) * np.pi / 2) ** 2
    mix[:, a:b] *= (1 - 0.85 * w).astype(np.float32)
if PHOTO < END - 1:
    shutter(PHOTO, 0.3, room=0)  # dry, after the hush, so the click stays clear
tail = min(size, round(R * 2.2))
mix[:, -tail:] *= np.linspace(1, 0, tail, dtype=np.float32) ** 1.6

# ---------------------------------------------------------------- master

K1 = np.array(
    [
        [
            1.53512485958697,
            -2.69169618940638,
            1.19839281085285,
            1.0,
            -1.69065929318241,
            0.73248077421585,
        ],
        [1.0, -2.0, 1.0, 1.0, -1.99004745483398, 0.99007225036621],
    ]
)


def lufs(x):
    """Integrated loudness, ITU-R BS.1770-4, for 48 kHz stereo, in chunks."""
    step = round(0.1 * R)  # blocks are four steps: 400 ms, 75 % overlap
    energy = 0
    for ch in range(2):
        zi = sosfilt_zi(K1) * 0
        steps = []
        for s in range(0, x.shape[1], step * 200):
            y, zi = sosfilt(K1, x[ch, s : s + step * 200].astype(np.float64), zi=zi)
            whole = len(y) // step * step
            steps.append((y[:whole] ** 2).reshape(-1, step).sum(1))
        energy = energy + np.concatenate(steps)
    z = (energy[:-3] + energy[1:-2] + energy[2:-1] + energy[3:]) / (4 * step)
    z = z[z > 0]
    gated = z[-0.691 + 10 * np.log10(z) > -70]
    if len(gated) == 0:
        return -120.0
    rel = -0.691 + 10 * np.log10(gated.mean()) - 10
    gated = gated[-0.691 + 10 * np.log10(gated) > rel]
    return -0.691 + 10 * np.log10(gated.mean())


def true_peak(x):
    peak = 0.0
    hop = R * 10
    for ch in range(2):
        for s in range(0, x.shape[1], hop):
            seg = x[ch, max(0, s - 64) : s + hop + 64].astype(np.float64)
            peak = max(peak, float(np.abs(resample_poly(seg, 4, 1)).max()))
    return 20 * np.log10(max(peak, 1e-12))


def limit(x, ceiling):
    """Look-ahead brickwall: the gain never exceeds what the next 25 ms need."""
    peak = np.maximum(np.abs(x[0]), np.abs(x[1]))
    need = np.minimum(1.0, ceiling / np.maximum(peak, 1e-9)).astype(np.float32)
    del peak
    if need.min() >= 1.0:
        return x
    w = round(R * 0.025)
    g = minimum_filter1d(need, 2 * w + 1)
    g = uniform_filter1d(g, w // 2)
    g = uniform_filter1d(g, w // 2)
    g = np.minimum(g, need)
    x *= g
    return x


print("Mastering", flush=True)
ceiling = 10 ** ((CEILING_DBTP - 0.6) / 20)
for _ in range(3):
    gain = 10 ** ((TARGET_LUFS - lufs(mix)) / 20)
    mix *= np.float32(gain)
    mix = limit(mix, ceiling)
    if abs(lufs(mix) - TARGET_LUFS) < 0.1:
        break
tp = true_peak(mix)
if tp > CEILING_DBTP:
    mix *= np.float32(10 ** ((CEILING_DBTP - tp - 0.05) / 20))
    tp = true_peak(mix)
loud = lufs(mix)
pcm = np.empty((size, 2), "<i2")
for ch in range(2):
    for s in range(0, size, R * 20):
        seg = mix[ch, s : s + R * 20]
        dither = rng.uniform(-0.5, 0.5, len(seg)) + rng.uniform(-0.5, 0.5, len(seg))
        pcm[s : s + len(seg), ch] = np.clip(
            np.rint(seg * 32767 + dither), -32768, 32767
        )
write(OUT, R, pcm)
print(
    f"Wrote {OUT}  {frames} frames  {pcm.shape[0]} samples  {pcm.shape[0] / R:.2f}s  "
    f"{loud:.2f} LUFS  true peak {tp:.2f} dBTP  ({time.time() - clock:.1f}s)",
    flush=True,
)
