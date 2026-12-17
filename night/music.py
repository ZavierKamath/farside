"""The Long Night. Original stereo score and Foley for the Moon chapter.

Reads seven cue sheets, reels/0.json .. reels/6.json beside this file (or in a
directory given as the first argument). Each is {"frames": n, "events":
[[frame, name], ...]} at 24 fps. Writes music.wav into the same directory:
48 kHz stereo, 16-bit, exactly 2000 samples per frame, about -17 LUFS.
No samples or network. NumPy and SciPy only.

The theme is a slow waltz in C minor whose phrases fall, like a long night.
At dawn the same opening rises instead, in E flat. Each solved job adds a voice
that keeps playing in every later part, the way each tool keeps running in the
player's project. Solves glimmer in the rhythm of a skipping stone, and at the
very end the stone skips for real.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.io.wavfile import write
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import butter, oaconvolve, resample_poly, sosfilt

R = 48000
FPS = 24
PER_FRAME = R // FPS
TAU = 2 * np.pi
TARGET_LUFS = -17.0
CEILING_DBTP = -1.5

DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "reels"
OUT = DIR / "music.wav"
rng = np.random.default_rng(1409)  # Fourteen days. Nine years old.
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

# Dawn: the cue in part 6, or the last thirteen seconds if it is missing.
DAWN = parts[6].first("dawn")
if DAWN is None:
    DAWN = max(parts[6].start, END - 13)
DAWN = min(DAWN, END)

# A solved job adds its voice a breath after the glimmer, for good.
UNLOCK = [0.0] * 8
for L in range(1, 7):
    s = parts[L - 1].first("solve")
    UNLOCK[L] = s + 0.8 if s is not None else parts[L].start
UNLOCK[7] = DAWN


def on(layer, t):
    return t >= UNLOCK[layer]


# ---------------------------------------------------------------- primitives


def seconds(d):
    return np.arange(max(1, round(R * d)), dtype=np.float32) / R


def pitch(n):
    return 440.0 * 2 ** ((n - 69) / 12)


_filters = {}


def band(y, f, btype="lowpass", order=2):
    key = (tuple(np.atleast_1d(f)), btype, order)
    if key not in _filters:
        _filters[key] = butter(order, f, fs=R, output="sos", btype=btype)
    return sosfilt(_filters[key], y).astype(np.float32)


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


# ---------------------------------------------------------------- instruments

_tones = {}


def piano_tone(n, bright):
    """A felt-damped piano string pair, cached at full ring length."""
    key = (n, bright)
    if key in _tones:
        return _tones[key]
    f = pitch(n)
    tau2 = float(np.clip(2.2 * (261.6 / f) ** 0.6, 0.55, 4.0))  # aftersound
    tau1 = tau2 / 3.0  # prompt sound
    t = seconds(min(7.5, 5 * tau2 + 0.5))
    B = 1.1e-4 * (f / 65.0) ** 0.7
    cutoff = 650 + 2300 * bright
    y = np.zeros_like(t)
    total = 0.0
    for k in range(1, 13):
        fk = f * k * np.sqrt(1 + B * k * k)
        if fk > 9000:
            break
        amp = k**-1.05 * abs(np.sin(np.pi * k * 0.118)) * np.exp(-fk / cutoff)
        if amp < 2e-3:
            continue
        total += amp
        e = 0.55 * np.exp(-t * ((1 + 0.38 * (k - 1)) / tau1)) + 0.45 * np.exp(
            -t * ((1 + 0.22 * (k - 1)) / tau2)
        )
        beat = 0.82 + 0.18 * np.cos(TAU * fk * 0.0007 * t + k)
        y += (amp * e * beat * np.sin(TAU * fk * t + 0.37 * k)).astype(np.float32)
    y /= max(total, 1e-6)
    m = min(len(t), round(R * 0.06))
    thump = band(noise(m), 500 + 800 * bright) * np.exp(-t[:m] * 60)
    y[:m] += thump * (0.10 + 0.08 * bright)
    y *= 1 - np.exp(-t / (0.0055 - 0.0025 * bright))
    _tones[key] = y.astype(np.float32)
    return _tones[key]


def piano(when, n, vel, dur=2.0, p=None, send=0.42):
    """vel 0..1 sets both loudness and the hardness of the felt."""
    n = int(n)
    vel = float(np.clip(vel * rng.normal(1, 0.05), 0.05, 1.0))
    tone = piano_tone(n, round(vel * 4) / 4)
    hold = round(R * max(dur, 0.12))
    L = min(len(tone), hold + round(R * 0.32))
    y = tone[:L].copy()
    if hold < L:
        y[hold:] *= np.linspace(1, 0, L - hold, dtype=np.float32) ** 2
    if p is None:
        p = np.clip((n - 62) / 38, -0.6, 0.6)
    add(when + rng.normal(0, 0.005), y, 0.40 * vel**1.35, p, send)


BELLS = {
    # partial ratio, gain, decay in seconds
    "celesta": [(1, 1, 1.1), (2, 0.12, 0.35), (3.0, 0.05, 0.16), (4.07, 0.10, 0.10), (8.2, 0.03, 0.02)],
    "glass": [(1, 1, 1.5), (2.32, 0.18, 0.45), (4.25, 0.08, 0.16), (6.8, 0.035, 0.05)],
    "box": [(1, 1, 0.95), (2.0, 0.05, 0.3), (5.93, 0.22, 0.07), (11.1, 0.06, 0.02)],
}


def bell(when, n, v, p=0.0, dur=2.4, kind="celesta", send=0.5):
    f = pitch(n)
    t = seconds(dur)
    y = np.zeros_like(t)
    for ratio, g, d in BELLS[kind]:
        if f * ratio < 15000:
            y += g * np.exp(-t / d) * np.sin(TAU * f * ratio * t + ratio)
    if kind == "glass":
        y *= 1 + 0.06 * np.sin(TAU * 5.1 * t)
    m = round(R * 0.01)
    y[:m] += band(noise(m), [3000, 9000], "bandpass") * np.exp(-t[:m] * 500) * 0.25
    add(when, y * fade(t, 0.0015, dur * 0.4), v, p, send)


def pluck(when, n, v, p=0.0, dur=1.2, low=False, send=0.3):
    """A light plucked string. low=True is a soft pizzicato bass."""
    f = pitch(n)
    t = seconds(dur)
    y = np.zeros_like(t)
    for k in range(1, 9 if not low else 6):
        if f * k > 12000:
            break
        amp = abs(np.sin(np.pi * k * 0.22)) / k ** (1.5 if not low else 1.3)
        d = (0.9 if not low else 0.55) / (1 + 0.7 * (k - 1))
        y += amp * np.exp(-t / d) * np.sin(TAU * f * k * t + k)
    y *= np.exp(-t / (dur * 0.5))
    if low:
        y = band(y, 900)
    add(when, y * fade(t, 0.002, dur * 0.3), v, p, send)


def strings(when, n, d, v, p, vib=0.25, send=0.55):
    f = pitch(n)
    t = seconds(d)
    off = rng.uniform(0, TAU)
    y = np.zeros_like(t)
    for k, ratio in enumerate([0.9975, 1.0, 1.0024]):
        ph = TAU * f * ratio * t + vib * np.sin(TAU * (4.6 + 0.4 * k) * t * 0.31 + off + k) + k
        y += 0.36 * np.sin(ph) + 0.09 * np.sin(2 * ph + 0.1) + 0.03 * np.sin(3 * ph)
    y = band(y, min(4200, f * 6))
    y *= fade(t, d * 0.33, d * 0.42) * (0.92 + 0.08 * np.sin(1.7 * t + off))
    add(when, y, v, p, send)


def swell(when, notes, d, v):
    """A string chord that grows toward a cut, then stops dead for a breath."""
    t = seconds(d + 0.25)
    shape = np.clip(t / d, 0, 1) ** 2.2
    shape[t > d] *= np.exp(-(t[t > d] - d) / 0.06)
    for k, n in enumerate(notes):
        f = pitch(n)
        y = np.zeros_like(t)
        for ratio in (0.997, 1, 1.003):
            ph = TAU * f * ratio * t + 0.2 * np.sin(TAU * 1.5 * t + k)
            y += np.sin(ph) + 0.2 * np.sin(2 * ph) + 0.06 * np.sin(3 * ph)
        y = band(y, min(5000, f * 7)) * shape
        add(
            when,
            y,
            v * [1, 0.8, 0.7, 0.6, 0.55, 0.5][k % 6],
            [-0.6, 0.5, -0.3, 0.7, 0, -0.7][k % 6],
            0.5,
        )


def thump(when, v):
    t = seconds(0.45)
    y = np.sin(TAU * (48 * t + 3.0 * (1 - np.exp(-28 * t)))) * np.exp(-t * 9)
    y += 0.15 * band(noise(len(t)), 260) * np.exp(-t * 40)
    add(when, y * fade(t, 0.004, 0.1), v, 0, 0.12)


def wash(when, d, v, p):
    """A slow wave of air, like water arriving on a shore."""
    t = seconds(d)
    y = band(noise(len(t)), [300, 2600], "bandpass")
    sweep = band(noise(len(t)), [2600, 7000], "bandpass") * 0.25
    shape = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2 * np.exp(-1.5 * t / d)
    add(when, (y + sweep) * shape, v, p, 0.5)


def tick(when, v, high, p):
    t = seconds(0.05)
    f = 2600 if high else 1900
    y = band(noise(len(t)), [f * 0.7, f * 1.6], "bandpass") * np.exp(-t * 260)
    y += 0.4 * np.sin(TAU * f * t) * np.exp(-t * 180)
    add(when, y, v, p, 0.15)


# ---------------------------------------------------------------- Foley banks


def keybank(count, crisp):
    bank = []
    for _ in range(count):
        t = seconds(0.11)
        n = len(t)
        f0 = rng.uniform(160, 240) * (1.25 if crisp else 1)
        body = 0.5 * np.sin(TAU * f0 * t) * np.exp(-t * 75) + 0.2 * np.sin(TAU * f0 * 2.7 * t) * np.exp(
            -t * 130
        )
        top = band(noise(n), [2200, 7500], "bandpass") * np.exp(-t * 650)
        lag = round(R * rng.uniform(0.006, 0.012))
        bottom = np.zeros(n, np.float32)
        bottom[lag:] = band(noise(n - lag), [350, 1700], "bandpass") * np.exp(-t[: n - lag] * 110)
        y = body + (0.9 if crisp else 0.55) * top + (0.6 if crisp else 0.9) * bottom
        if crisp:  # the key coming back up
            up = round(R * rng.uniform(0.055, 0.075))
            y[up:] += 0.35 * band(noise(n - up), [2500, 8000], "bandpass") * np.exp(-t[: n - up] * 700)
        y *= fade(t, 0.0004, 0.02)
        bank.append((y / np.abs(y).max()).astype(np.float32))
    return bank


TYPE_BANK = keybank(28, False)
KEY_BANK = keybank(14, True)
SPACE_BANK = []
for _y in keybank(6, False):
    SPACE_BANK.append(band(_y, 1500) * 1.6)


def keystroke(when, bank, v, p):
    y = bank[rng.integers(len(bank))]
    add(when, y, v * rng.uniform(0.75, 1.1), p, 0.05)


def mouse(when):
    for dt, v in ((0, 0.04), (0.075, 0.022)):
        t = seconds(0.03)
        y = band(noise(len(t)), [1800, 6500], "bandpass") * np.exp(-t * 900)
        y += 0.5 * np.sin(TAU * 3400 * t) * np.exp(-t * 600)
        add(when + dt, y, v, 0.25, 0.06)


def winding(when, d=1.35, v=0.05, p=-0.25):
    """The telescope drive slewing: a pawl on a ratchet, a gear train, a stop."""
    t = seconds(d)
    rate = 7 + 17 * np.sin(np.pi * t / d) ** 1.4
    phase = np.cumsum(rate) / R
    clicks = np.nonzero(np.diff(np.floor(phase)) > 0)[0]
    for j, c in enumerate(clicks):
        u = seconds(0.035)
        fm = (3150 if j % 2 else 2750) * rng.uniform(0.98, 1.02)
        y = band(noise(len(u)), [2200, 6500], "bandpass") * np.exp(-u * 420)
        y += 0.35 * np.sin(TAU * fm * u) * np.exp(-u * 110)
        add(when + c / R, y, v * (0.55 + 0.45 * np.sin(np.pi * c / len(t))), p + 0.1 * (j % 2), 0.12)
    gear = np.zeros_like(t)
    gp = np.cumsum(rate * 9.0) / R
    for k in range(1, 6):
        gear += np.sin(TAU * k * gp) / k
    gear = band(gear, [140, 1300], "bandpass") * fade(t, d * 0.25, d * 0.3)
    add(when, gear, v * 0.55, p, 0.1)
    u = seconds(0.3)
    stop = np.sin(TAU * (85 * u + 2 * (1 - np.exp(-40 * u)))) * np.exp(-u * 24)
    stop += 0.3 * band(noise(len(u)), [900, 3000], "bandpass") * np.exp(-u * 160)
    add(when + d - 0.02, stop * fade(u, 0.001, 0.05), v * 0.8, p, 0.15)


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


# ---------------------------------------------------------------- the theme
# (bass, voicing) in MIDI, C minor. Melody is (note, beat, beats) in 3/4.
NIGHT = [
    (36, [48, 55, 62, 63]),  # C minor, added ninth
    (32, [48, 51, 55, 60]),  # A flat major seventh
    (39, [46, 51, 55, 62]),  # E flat major seventh
    (34, [46, 51, 53, 58]),  # B flat, suspended
    (36, [48, 55, 62, 63]),  # C minor
    (41, [48, 51, 55, 56]),  # F minor ninth
    (31, [48, 50, 55, 60]),  # G, suspended
    (31, [47, 50, 55, 62]),  # G
]
THEME = [  # Each phrase falls. The night is long.
    [(67, 0, 1), (75, 1, 2)],
    [(74, 0, 1), (72, 1, 1), (74, 2, 1)],
    [(70, 0, 3)],
    [(65, 1, 1), (63, 2, 1)],
    [(67, 0, 1), (75, 1, 2)],
    [(77, 0, 1), (75, 1, 1), (74, 2, 1)],
    [(72, 0, 3)],
    [(74, 0, 1), (71, 1, 2)],
]
ANSWER = [  # Noor's part: lower, rocking, patient.
    [(75, 0, 1), (74, 1, 1), (72, 2, 1)],
    [(72, 0, 2), (67, 2, 1)],
    [(70, 0, 1), (67, 1, 2)],
    [(65, 0, 3)],
    [(63, 0, 1), (67, 1, 1), (72, 2, 1)],
    [(75, 0, 2), (72, 2, 1)],
    [(74, 0, 3)],
    [(74, 0, 2), (71, 2, 1)],
]
MIRROR = [  # The sky below the sky: moves against the melody.
    [(55, 0, 1), (48, 1, 2)],
    [(51, 0, 3)],
    [(55, 0, 3)],
    [(53, 0, 3)],
    [(55, 0, 1), (48, 1, 2)],
    [(44, 0, 1), (48, 1, 1), (51, 2, 1)],
    [(50, 0, 3)],
    [(47, 0, 3)],
]
DOMINANT = (31, [47, 50, 55, 62])
# The same opening, rising. E flat major.
DAWN_CHORDS = [
    (39, [51, 55, 58, 62]),
    (32, [48, 51, 55, 58]),
    (36, [51, 55, 58, 62]),
    (34, [50, 53, 58, 65]),
]
DAWN_TUNE = [
    [(67, 0, 1), (75, 1, 2)],
    [(77, 0, 1), (79, 1, 1), (82, 2, 1)],
    [(79, 0, 3)],
    [(77, 0, 1.5), (74, 1.5, 1.5)],
]
KEY = [0, 0, 0, 0, 5, 0, 0]  # "Find the beat" leans into F minor.
LEVEL = [0.9, 0.91, 0.93, 0.95, 0.97, 1.0, 1.04]
SKIP = [0, 0.24, 0.42, 0.56, 0.66, 0.73]  # A stone across water.


def shift(chord, k):
    return chord[0] + k, [n + k for n in chord[1]]


def bar_count(d):
    if d < 2.5:
        return 0
    if d < 9:
        return max(1, round(d / 2.6))
    return 4 * max(1, round(d / 2.6 / 4))


# Where each bar and chord falls, for cues that need the harmony.
grid = []


def chord_at(t):
    best = (0.0, NIGHT[0])
    for start, chord in grid:
        if start <= t + 0.05:
            best = (start, chord)
    return best[1]


def score_part(part):
    i = part.index
    k = KEY[i]
    stop = DAWN if i == 6 else part.end
    n = bar_count(stop - part.start)
    if n == 0:
        return
    bar = (stop - part.start) / n
    beat = bar / 3
    level = LEVEL[i]
    texture = [0, 1, 2, 2, 1, 2, 1][i]
    next_key = KEY[i + 1] if i < 6 else 0
    for j in range(n):
        at = part.start + j * bar
        tb, phrase = j % 8, j // 8
        last = j == n - 1
        dawn_next = last and abs(stop - DAWN) < 0.05
        chord = shift(DOMINANT, next_key) if last else shift(NIGHT[tb], k)
        bass, voicing = chord
        grid.append((at, chord))
        lift = level * (0.9 + 0.2 * np.sin(np.pi * (tb + 0.5) / 8))
        if i == 6:
            lift *= 1 + 0.25 * j / max(1, n - 1)
        ring = bar + 0.02 if dawn_next else bar + 0.25

        # Left hand, growing with the night.
        if texture == 0:
            piano(at, bass, 0.42 * lift, ring)
            for q, m in enumerate(voicing):
                piano(at + 0.03 + q * 0.035, m, 0.27 * lift, ring)
            piano(at + 2 * beat, voicing[2 if tb % 2 else 1] + 12, 0.2 * lift, beat + 0.3)
        elif texture == 1:
            piano(at, bass, 0.45 * lift, ring)
            piano(at + beat, voicing[1], 0.25 * lift, ring - beat)
            piano(at + beat + 0.02, voicing[2], 0.23 * lift, ring - beat)
            piano(at + 2 * beat, voicing[3], 0.24 * lift, ring - 2 * beat)
        else:
            for e, q in enumerate([None, 0, 2, 3, 1, 2]):
                m = bass if q is None else voicing[q]
                piano(
                    at + e * beat / 2,
                    m,
                    (0.42 if q is None else 0.22 + 0.03 * (e == 3)) * lift,
                    ring - e * beat / 2,
                )
        if i == 6 and j >= n - 4:
            piano(at, bass - 12, 0.38 * lift, ring)

        # The tune: theme and answer, phrase by phrase. Silent on the turn.
        if not last:
            tune = THEME if phrase % 2 == 0 else ANSWER
            for m, b, d in tune[tb]:
                m += k
                v = (0.58 if tune is THEME else 0.46) * lift
                piano(at + b * beat, m, v, d * beat + 0.4, None, 0.5)
                if tune is ANSWER and i >= 1:
                    pluck(at + b * beat + 0.01, m + 12, 0.06 * level, 0.3, 1.4)
                if i == 6 and j >= n - 8 and tune is THEME:
                    piano(at + b * beat + 0.012, m - 12, v * 0.6, d * beat + 0.4)

        # 1. Clean readings: a few true stars, glinting.
        for b in (1.5, 2.5):
            tt = at + b * beat
            if on(1, tt) and rng.uniform() < (0.6 if i <= 2 else 0.35):
                m = int(rng.choice(voicing)) + 24 + 12 * int(rng.uniform() < 0.3)
                while m > 96:
                    m -= 12
                bell(tt, m, 0.045, rng.uniform(-0.7, 0.7), 2.2, "glass")

        # 2. Counted from a dock: warm strings under everything.
        if on(2, at):
            for q, m in enumerate(voicing):
                strings(
                    at - 0.25 * bar + q * 0.07,
                    m,
                    bar * 1.55,
                    [0.028, 0.022, 0.02, 0.018][q] * level,
                    [-0.5, 0.45, -0.2, 0.65][q],
                )
            strings(at - 0.25 * bar, bass + 12, bar * 1.5, 0.026 * level, 0, 0.12)

        # 3. One sky above, the same below: a line that moves against the tune.
        if not last:
            for m, b, d in MIRROR[tb]:
                tt = at + b * beat
                if on(3, tt):
                    strings(tt - 0.08, m + k, d * beat + 0.6, 0.036 * level, -0.35, 0.35)

        # 4. A dot walking a straight line: pizzicato and a clock.
        if on(4, at):
            for b, m, v in ((0, bass + 12, 0.16), (1, bass + 19, 0.10), (2, bass + 24, 0.09)):
                pluck(at + b * beat, m, v * level, -0.3, 1.0, True)
            for e in range(6):
                tick(at + e * beat / 2, 0.016 if e % 2 == 0 else 0.010, e % 2 == 0, 0.45)

        # 5. The star dims on a beat, and the waves came like that.
        if on(5, at):
            thump(at, 0.16 * level)
            if j % 2 == 0:
                wash(at, 2 * bar, 0.045, -0.5 if j % 4 == 0 else 0.5)

        # 6. Not one minute wasted: a music box, wound tight.
        for e, q in enumerate([0, 2, 3, 1, 2, 3]):
            tt = at + e * beat / 2
            if on(6, tt):
                m = voicing[q] + 24
                while m > 93:
                    m -= 12
                bell(tt, m, (0.05 if e == 0 else 0.032) * level, 0.35 * np.sin(e), 1.6, "box", 0.4)

        # The last bar before dawn swells and stops.
        if dawn_next:
            swell(at - 0.25 * bar, [43, 50, 55, 59, 62, 67], DAWN - at + 0.25 * bar, 0.05)


def glimmer(when):
    """A solve: chord tones skipping upward, a warm root under them."""
    bass, voicing = chord_at(when)
    tones = sorted({(m - 72) % 12 + 72 for m in voicing + [bass]})
    run = [m for m in tones + [x + 12 for x in tones] if m >= 74][: len(SKIP) - 1]
    run.append(run[-1] + 12 if run[-1] + 12 <= 98 else run[-1])
    for q, (dt, m) in enumerate(zip(SKIP, run)):
        bell(when + dt * 1.15, m, 0.045 * (1 - 0.1 * q), 0.4 - 0.16 * q, 2.6, "celesta", 0.6)
    bell(when + 0.95, run[-1] + (0 if run[-1] > 90 else 12), 0.03, -0.3, 3.4, "glass", 0.7)
    piano(when, bass, 0.32, 3.0)
    piano(when + 0.02, bass + 12, 0.26, 3.0)


def foley(part):
    k = KEY[part.index]
    last_type = -1.0
    for t, kind in part.cues:
        at = part.start + t
        if kind == "title":
            strings(at, 36, 7, 0.06, -0.2, 0.1)
            strings(at + 0.4, 43, 6.5, 0.04, 0.3, 0.1)
            bell(at + 1.1, 91, 0.035, 0.5, 3.5, "glass", 0.8)
            bell(at + 2.9, 86, 0.022, -0.55, 3.0, "glass", 0.8)
        elif kind == "task":
            winding(at)
            bell(at + 0.2, 79 + k, 0.05, -0.15, 2.4, "celesta")
            bell(at + 0.44, 87 + k, 0.045, 0.2, 2.8, "celesta")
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
                keystroke(at + jitter, TYPE_BANK, rng.uniform(0.028, 0.045), rng.uniform(0.05, 0.3))
        elif kind == "click":
            mouse(at)
        elif kind == "miss":
            bass = chord_at(at)[0]
            piano(at, bass + 13, 0.34, 0.32)
            piano(at + 0.16, bass + 12, 0.3, 0.5)
            t2 = seconds(0.12)
            knock = band(noise(len(t2)), [250, 900], "bandpass") * np.exp(-t2 * 45)
            add(at, knock, 0.05, -0.1, 0.2)
        elif kind == "solve":
            glimmer(at)


def dawn():
    """Sunrise after fourteen days. The opening rises. The stone skips."""
    span = END - DAWN
    if span < 1.5:
        return
    light = DAWN + min(0.55, span * 0.05)  # after the breath
    t0 = light + min(1.1, span * 0.085)
    bb = float(np.clip((span - (t0 - DAWN) - 4.0) / 4, 0.6, 2.4))
    beat = bb / 3
    # First light: a low swell and glints climbing.
    strings(light - 0.2, 27, bb * 2 + 1.5, 0.05, 0, 0.1)
    strings(light - 0.1, 39, bb * 2 + 1.5, 0.05, -0.1, 0.3)
    for q, m in enumerate([75, 79, 82, 84, 87, 89, 91, 94]):
        bell(light + (t0 - light) * q / 8, m, 0.02 + 0.003 * q, 0.8 * np.sin(q * 1.7), 3.0, "glass", 0.8)
    for j in range(4):
        at = t0 + j * bb
        bass, voicing = DAWN_CHORDS[j]
        grid.append((at, DAWN_CHORDS[j]))
        lift = 1.1 + 0.07 * j
        piano(at, bass, 0.5 * lift, bb + 0.3)
        piano(at + 0.01, bass - 12, 0.36 * lift, bb + 0.3)
        for e, q in enumerate([None, 0, 2, 3, 1, 2]):
            if q is not None:
                piano(at + e * beat / 2, voicing[q], 0.25 * lift, bb + 0.3 - e * beat / 2)
        for m, b, d in DAWN_TUNE[j]:
            piano(at + b * beat, m, 0.66 * lift, d * beat + 0.5, None, 0.55)
            piano(at + b * beat + 0.012, m - 12, 0.4 * lift, d * beat + 0.5)
        for q, m in enumerate(voicing + [voicing[-1] + 12]):
            strings(
                at - 0.3 * bb + q * 0.06,
                m,
                bb * 1.6,
                [0.06, 0.05, 0.045, 0.045, 0.035][q] * lift,
                [-0.6, 0.5, -0.25, 0.7, -0.75][q],
            )
        strings(at - 0.3 * bb, bass + 12, bb * 1.5, 0.06 * lift, 0, 0.12)
        if j == 3:
            bell(at + beat, 82, 0.03, -0.4, 2.5, "celesta")
    # Home: E flat, the tune landing where it began.
    tf = t0 + 4 * bb
    hold = max(1.5, END - tf)
    grid.append((tf, (39, [51, 55, 58, 63])))
    for q, m in enumerate([27, 39, 46, 51, 55, 58, 63, 67]):
        piano(tf + q * 0.045, m, [0.42, 0.48, 0.34, 0.32, 0.32, 0.3, 0.36, 0.38][q], hold)
    piano(tf + 0.36, 75, 0.62, hold, None, 0.55)
    for q, m in enumerate([39, 46, 51, 55, 58, 63, 70]):
        strings(
            tf - 0.4 + q * 0.07,
            m,
            hold + 0.4,
            [0.06, 0.055, 0.05, 0.045, 0.045, 0.04, 0.03][q],
            [0, -0.55, 0.5, -0.3, 0.65, -0.7, 0.3][q],
            0.25,
            0.6,
        )
    bell(tf + 0.4, 87, 0.04, 0.35, 3.5, "celesta", 0.7)
    bell(tf + 0.7, 94, 0.025, -0.45, 3.5, "glass", 0.8)
    # "It's for skipping. When you find the water."
    ts = min(tf + 1.4, END - 2.8)
    if ts > tf + 0.4:
        for q, (dt, m) in enumerate(zip(SKIP, [82, 87, 89, 91, 94, 96])):
            bell(ts + dt * 1.25, m, 0.05 * 0.84**q, 0.5 - 0.2 * q, 2.2, "celesta", 0.65)
            ripple(ts + dt * 1.25 + 0.01, 0.012 * 0.8**q)
        ripple(ts + SKIP[-1] * 1.25 + 0.35, 0.02)


# ---------------------------------------------------------------- render

for part in parts:
    print(f"Scoring part {part.index}  {part.start:7.2f}s  {part.length:6.2f}s", flush=True)
    score_part(part)
dawn()
grid.sort(key=lambda g: g[0])
for part in parts:
    foley(part)

print("Room tone", flush=True)
air = band(noise(size), 260) * 0.004
air *= (1 + 0.3 * np.sin(TAU * np.arange(size, dtype=np.float32) / (R * 23.0))).astype(np.float32)
for ch in range(2):
    mix[ch] += np.roll(air, ch * R // 3)
del air

print("Reverb", flush=True)
for ch in range(2):
    t = seconds(3.4)
    ir = rng.standard_normal(len(t)).astype(np.float32) * np.exp(-t * 2.1) * fade(t, 0.05, 0.8)
    ir = band(band(ir, 5200), 120, "highpass")
    ir /= np.linalg.norm(ir)
    mix[ch] += oaconvolve(wet[ch], ir)[:size].astype(np.float32) * 0.62
for ch in range(2):
    for delay, gain in ((0.021, 0.16), (0.037, 0.11), (0.063, 0.07)):
        s = round(R * (delay + 0.006 * ch))
        mix[ch, s:] += wet[1 - ch, :-s] * gain
wet = None  # free the reverb buses before measuring the master
for ch in range(2):
    mix[ch] = band(mix[ch], 32, "highpass")
mix[:, : R // 4] *= np.linspace(0, 1, R // 4, dtype=np.float32) ** 2
# A breath of near silence as the sun clears the ridge, reverb tail and all.
if 2 < DAWN < END - 1:
    a, b = max(0, round(R * (DAWN - 0.12))), min(size, round(R * (DAWN + 0.8)))
    t = np.arange(a, b, dtype=np.float64) / R - DAWN
    w = np.where(t < 0, (t + 0.12) / 0.12, np.where(t < 0.35, 1.0, 1 - (t - 0.35) / 0.45))
    w = np.sin(np.clip(w, 0, 1) * np.pi / 2) ** 2
    mix[:, a:b] *= (1 - 0.93 * w).astype(np.float32)
tail = min(size, round(R * 1.5))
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
    """Integrated loudness, ITU-R BS.1770-4, for 48 kHz stereo."""
    power = np.zeros(x.shape[1], np.float64)
    for ch in range(2):
        power += sosfilt(K1, x[ch].astype(np.float64)) ** 2
    c = np.concatenate([[0.0], np.cumsum(power)])
    block, step = round(0.4 * R), round(0.1 * R)
    starts = np.arange(0, x.shape[1] - block + 1, step)
    z = (c[starts + block] - c[starts]) / block
    del power, c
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
    peak = np.abs(x).max(0)
    need = np.minimum(1.0, ceiling / np.maximum(peak, 1e-9)).astype(np.float32)
    if need.min() >= 1.0:
        return x
    w = round(R * 0.025)
    g = minimum_filter1d(need, 2 * w + 1)
    g = uniform_filter1d(g, w // 2)
    g = uniform_filter1d(g, w // 2)
    return x * np.minimum(g, need)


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
dither = (rng.uniform(-0.5, 0.5, mix.shape) + rng.uniform(-0.5, 0.5, mix.shape)).astype(np.float32)
pcm = np.clip(np.rint(mix * 32767 + dither), -32768, 32767).astype("<i2")
write(OUT, R, pcm.T)
print(
    f"Wrote {OUT}  {frames} frames  {pcm.shape[1]} samples  {pcm.shape[1] / R:.2f}s  "
    f"{loud:.2f} LUFS  true peak {tp:.2f} dBTP  ({time.time() - clock:.1f}s)",
    flush=True,
)
