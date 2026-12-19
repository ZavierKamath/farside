"""The Way Home / The First Skip. Run score.py CHAPTER REELDIR (3 or 4).

Seven 24 fps cue sheets, 0.json through 6.json, in. One continuous 48 kHz
stereo music.wav out. All parts, instruments and sound effects live here.

The Way Home is in four. A pickup, a fifth, two steps back. First it's a
question in the electric piano, then the strings carry it between stations.
The First Skip is in five, three short steps and two long strides, with
a little falling third that keeps getting caught on the wrong foot.
"""

import json
import sys
import time
import wave
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

RATE = 48000
FPS = 24
TAU = 2 * np.pi

# Each line is four bars. Lower case starts at middle C, upper at high C,
# z is the B below middle C. One character per eighth, - holds, . rests.
# In Eb, x and h cancel the flats on A and B. In G, x raises high C.
# The pitches take the key signature. Each chord has a bass and four inner
# voices, kept close so the same voice can sing across a change of harmony.

# ---------------------------------------------------------------- The Way Home

HOME_NOTES = dict(
    zip("zcdefgabCDEFGABxh", (58, 60, 62, 63, 65, 67, 68, 70, 72, 74, 75, 77, 79, 80, 82, 69, 71))
)
HOME_CHORDS = {
    "c": (36, 48, 55, 62, 63),  # Cm(add9)
    "a": (32, 48, 55, 58, 63),  # Abmaj9
    "E": (39, 50, 55, 58, 63),  # Ebmaj7
    "g": (43, 51, 55, 58, 65),  # Eb/G
    "b": (34, 48, 53, 58, 63),  # Bbsus
    "B": (34, 50, 53, 58, 60),
    "d": (38, 50, 53, 58, 60),  # Bb/D
    "f": (41, 48, 55, 56, 63),  # Fm9
    "m": (43, 50, 53, 58, 62),  # Gm7
    "G": (31, 50, 53, 59, 62),  # G7
    "s": (31, 50, 55, 60, 62),
    "D": (37, 49, 53, 56, 63),  # Db(add9)
    "F": (41, 48, 55, 57, 60),  # F(add9)
    "L": (34, 50, 53, 57, 64),  # The photograph, Bbmaj7(#11)
    "H": (39, 46, 55, 60, 65),  # Eb6/9
}
# fmt: off
HOME_LINES = {
    # Across the dark. The eighth rest at the head belongs to the tune.
    "call":    "c .z-f--ed   a c--g---.   g .e-b--ag   b f----.ed",
    "listen":  "a c-e-g--b   E g---f-ed   f c--.z--c   B d----...",
    "glass":   "c g---..de   d f--.d--z   a c-----..   b ..c-d-f-",
    "far":     "f .c-g--fe   c d--b--g.   a .e-C--bg   B f---.dez",
    # A second sender. The answering figure starts ahead of the bar.
    "margin":  "E b---g-.f   m d---.z-d   a e--c--g-   f a-g-e---",
    "copy":    "g ..b-.C-b   a g--.e--f   c g---d-ec   s z-------",
    "lamps":   "f c--e.f-g   a b--a.g-e   E d-e-g--b   B C---b-..",
    "line":    "a .e-b--ag   g f--C--b-   f a--g--ef   b e----...",
    # Two strips line up. The pickup moves over to the last beat.
    "seam":    "E g-.b--.C   d b-.f--.g   c e-.g--.f   a e--d-c--",
    "thread":  "a ..g-ab-C   B ..f-gb-D   c C---g--e   g z---.c-d",
    "arc":     "f e--g-a-b   m d--f-g-a   a c--e-f-g   b f---.b-C",
    "both":    "c D---C-b-   g g--.f-ge   f c--g--fe   B d----...",
    # The gap. Fragments of the first chapter in the low register.
    "absent":  "c g-E----.   a D-C-D---   E b-----..   b ..f-e-..",
    "missing": "f c----...   D ..e-f---   a g--.e-..   s d----...",
    "join":    "a .c-e--g-   f .c-f--a-   D .c-f--a-   G h---d---",
    "whole":   "c c--g--b-   g C-----bg   a e-g-b--g   E e----...",
    # The real picture. Exchange the fifth for the balloon's wide sixth.
    "sail":    "L f-D----.   F C-x-g--f   c e--.g--b   B d--.f---",
    "time":    "a .e-C--bg   c .d-b--gf   f e-c-.e-f   B d---.z-d",
    "wake":    "E e--.g-b-   F x--.g-f-   m d--b--.g   B f-----..",
    "turn":    "g b---.g-e   a c--e-g-b   f a--g-f-e   B d---.efg",
    # A path forks. Cross accents between the two hands.
    "fork":    "c .g.d-egb   a .g.e-gbC   m .b.f-gbD   f C--a--g-",
    "cross":   "a b-g--e-c   B d-f--b-f   g g-b--C-b   f a-c--e-f",
    "hold":    "D a---.e-f   a g---.c-e   s d--g--dc   G h----...",
    "twin":    "c .c-g--fe   a .e-b--ag   f .f-C--ba   b b----.f-",
    # One last pass. A long dominant before the room lights go out.
    "send":    "c c--dg--b   d f--gb--D   E E---D-C-   a b--g--.e",
    "speed":   "f .a-g-fe-   g .b-a-gf-   a .C-b-ag-   B D--b--f-",
    "moon":    "a e--b-C-D   E E--b--g-   f a--g-f-e   c d--c--.z",
    "wait":    "D f--.e--.   a c-----..   b .z-f----   B d---....",
}
# fmt: on
# The outer phrases frame each scene. The middle can expand to accommodate
# a longer edit. No phrase is repeated within a scene.
HOME_BOOK = [
    "call glass far margin copy line absent listen",
    "margin copy listen lamps thread far seam line",
    "seam thread glass arc fork twin turn both",
    "absent missing listen join hold call line whole",
    "sail wake time thread arc lamps both turn",
    "fork cross twin missing hold speed time call",
    "send speed fork moon twin line turn wait",
]

# -------------------------------------------------------------- The First Skip

SKIP_NOTES = dict(
    zip("zcdefgabCDEFGABx", (59, 60, 62, 64, 66, 67, 69, 71, 72, 74, 76, 78, 79, 81, 83, 73))
)
SKIP_CHORDS = {
    "G": (43, 50, 55, 59, 62),
    "b": (35, 50, 55, 59, 64),  # G6/B
    "C": (36, 48, 55, 59, 64),
    "c": (36, 52, 55, 62, 64),
    "e": (40, 50, 55, 59, 64),
    "a": (33, 48, 55, 57, 64),
    "m": (35, 50, 54, 57, 62),  # Bm7
    "D": (38, 50, 54, 57, 64),
    "s": (38, 48, 55, 57, 62),
    "f": (42, 50, 57, 60, 62),  # D7/F#
    "A": (33, 49, 52, 57, 64),
    "F": (41, 48, 53, 57, 62),  # F6
    "E": (40, 48, 55, 60, 62),
    "H": (31, 50, 55, 59, 64),
}
# fmt: off
SKIP_LINES = {
    # The long-legged survey bird. Step, step, hold the level still.
    "bird":    "G d.g-b-.a-g   C e--.g.d--.   b z.d-g-.b-a   D f----.e-d.",
    "feet":    "C e.g-a--g-e   G d--.z.g--.   a e-a.g-e.cd   D d---.a.f-.",
    "rim":     "b ..d.g.b-d-   C ..e.g.C-b-   a a--.g.e--.   s d--.c.z-c-",
    "level":   "C e--g-a.b-g   D f--a-b.C-a   G g----d.g-.   G ....z.d--.",
    # Reading the gauge. Lift the last note of each call up another step.
    "mark":    "e z.e-g--f-e   C c.e-g--a-g   G d.g-b--C-b   D a-.d-.f-a.",
    "rise":    "a a---.e.g-a   b b---.d.g-b   c C---.e.g-C   D D--.a.f--.",
    "count":   "G b.g.d.b.g.   m a.f.d.a.f.   e g.e.z.e-g-   c e--.d.c--.",
    "full":    "a ..e-g.a-b-   D ..f-a.b-C-   G b--a-g.d-z   C c-----....",
    # Before the sill the tune slips into E minor.
    "sill":    "e g--e-z..de   m f--d-z..df   C g--e-c..eg   a a---g-e--.",
    "leak":    "e b-a-g.e--d   C c--.g.e-dc   a z-c-e.a--g   m f--.d.z--.",
    "bend":    "C .e.g-e-.cd   F .a.g-e-.dc   E .g.e-d-.cd   s a---g-d--.",
    "seal":    "a c.e-a----g   e z.e-b----g   A a.e-x--b-a   D f--.e.d--.",
    # Echoes across the bowl. Leave space for the low response.
    "well":    "c g---.e----   b d----...zg   a e---.a----   s g----.d--.",
    "rings":   "C .C--.b.a-g   G .b--.a.g-d   a .a--.g.e-c   D d-.f-.a--.",
    "sun":     "E e.d.g---.a   f f.d.a---.b   G g.d.b---.D   C C---b-g--.",
    "shore":   "b g--.d.g.a.   C e--.c.e.g.   D f--.a.d-f-   G g------...",
    # A longer stride for the landing. The two halves change places.
    "run":     "G ..dgb-a-g.   D ..dfa-g-f.   e ..zeg-f-e.   C d-e-g-.a-b",
    "reach":   "a C-e.a--g-e   b b-d.g--a-b   C C-e.g--b-C   D D-d.a--f-d",
    "long":    "G b--D-b.g-d   f a--C-a.f-d   e g--b-g.e-z   c e--g-e.d-c",
    "path":    "a e-a-C.b-a.   A e-a-x.b-a.   s d-g-a.C-a.   D f---.a--.d",
    # Opening the gates. Each new branch begins on a different eighth.
    "steps":   "C e.g.a.b--g   b .d.g.b.D-b   a ..c.e.a.C-   G b---a-g--.",
    "gate":    "F a--g-e.d-c   C g--e-c.d-e   e b--a-g.e-d   A x--b-a.e--",
    "stone":   "e z-g--.b-a-   C c-g--.C-b-   G d-g--.D-b-   D a----.f-d.",
    "open":    "a a.g.e--c-d   b b.g.d--z-d   c C.g.e--d-c   s d--g-a--C-",
    # The garden grows out of the bird's little walk.
    "garden":  "G d.g-b-.D-b   C e.g-C-.E-C   e g.b-D-.G-D   D f.a-C-.D-a",
    "crews":   "b g-b-D..g-d   C e-g-C..e-c   a c-e-a..c-e   D d-f-a..d-f",
    "flood":   "C e-g-b-C-b.   D f-a-C-D-C.   e g-b-D-E-D.   G b-D-G---.D",
    "brim":    "C E--D-C.b-g   b d--g-b.a-g   a e-g-a--g-e   s d----.....",
}
# fmt: on
SKIP_BOOK = [
    "bird rim feet well count mark shore level",
    "mark count rim rise steps bird rings full",
    "sill leak count gate bend well feet seal",
    "well rings stone bend full sun level shore",
    "run reach rise long bird open sun path",
    "steps gate leak seal long stone rings open",
    "garden crews reach steps sun flood bird brim",
]


def phrases(lake):
    result = {}
    lines = SKIP_LINES if lake else HOME_LINES
    for name, line in lines.items():
        words = line.split()
        assert len(words) == 8, name
        bars = []
        for chord, melody in zip(words[::2], words[1::2]):
            assert len(melody) == (10 if lake else 8), (name, melody)
            notes = []
            for i, letter in enumerate(melody):
                if letter == "-":
                    notes[-1][2] += 1
                elif letter != ".":
                    pitch = (SKIP_NOTES if lake else HOME_NOTES)[letter]
                    notes.append([pitch, i, 1])
            bars.append(((SKIP_CHORDS if lake else HOME_CHORDS)[chord], notes))
        result[name] = bars
    return result


# --------------------------------------------------------------- Instruments


def clock(d):
    return np.arange(max(1, round(d * RATE)), dtype=np.float32) / RATE


def hz(n):
    return 440 * 2 ** ((n - 69) / 12)


def envelope(t, attack, release):
    x = np.minimum(t / attack, (t[-1] - t) / release)
    return np.sin(np.minimum(1, x) * (np.pi / 2)) ** 2


@lru_cache(maxsize=128)
def filter_at(lo, hi):
    return butter(2, [lo, hi], fs=RATE, btype="bandpass", output="sos")


def wind(rng, t, lo, hi):
    y = sosfilt(filter_at(lo, hi), rng.standard_normal(len(t), dtype=np.float32))
    return (y / max(1e-6, np.std(y))).astype(np.float32)


# Mode frequency, strength, decay time. The two high modes of the wooden
# bars die away before the fundamental. On the electric piano the pickup
# also hears the short, bright clang of the tine and a slower beating bar.
MODES = {
    "keys": (
        (1, 1, 1.45),
        (1.002, 0.32, 2),
        (2, 0.24, 0.6),
        (3, 0.11, 0.31),
        (5.02, 0.09, 0.19),
        (6.81, 0.15, 0.065),
        (11.1, 0.035, 0.03),
    ),
    "wire": (
        (1, 1, 0.96),
        (1.004, 0.48, 1.35),
        (2.002, 0.57, 0.52),
        (3.01, 0.27, 0.27),
        (4.03, 0.14, 0.14),
        (5.05, 0.08, 0.08),
        (7.12, 0.05, 0.044),
    ),
    "wood": ((1, 1, 0.47), (3.997, 0.36, 0.135), (9.91, 0.12, 0.032), (2.12, 0.07, 0.06)),
    "nylon": (
        (1, 1, 0.68),
        (2, 0.52, 0.52),
        (3.001, 0.36, 0.36),
        (4.003, 0.075, 0.22),
        (5.004, 0.15, 0.21),
        (6.007, 0.08, 0.14),
        (7.011, 0.035, 0.08),
    ),
    "bass": (
        (1, 1, 0.57),
        (2, 0.59, 0.39),
        (3, 0.24, 0.19),
        (4, 0.095, 0.17),
        (5, 0.072, 0.072),
        (7, 0.032, 0.035),
    ),
}


@lru_cache(maxsize=240)
def struck(kind, n, hard):
    """Synthesize a dampable note, including the impact and body resonance."""
    rng = np.random.default_rng((n * 2 + hard) * 10 + list(MODES).index(kind))
    f = hz(n)
    length = {"wood": 2, "bass": 2, "nylon": 3, "keys": 5, "wire": 4}[kind]
    t = clock(length)
    y = np.zeros_like(t)
    pluck = kind in ("bass", "nylon")
    scale = float(np.clip((300 / f) ** 0.32, 0.58, 1.2))
    # A real string pulls sharp under the finger and settles back.
    cycles = f * (t - (0.00085 if pluck else 0.00012) * np.exp(-t * 21))
    for ratio, gain, decay in MODES[kind]:
        if ratio * f > 15500:
            continue
        if ratio > 1.1:
            gain *= (1 if hard else 0.69) * min(1, 3300 / (ratio * f))
        phase = rng.uniform(-0.5, 0.5) if pluck else rng.uniform(-2, 2)
        y += gain * np.sin(cycles * (TAU * ratio) + phase) * np.exp(-t / (decay * scale))
    tap = t[:4800]
    hit = wind(rng, tap, 550, 4200 if hard else 2500)
    if pluck:
        hit += 2 * wind(rng, tap, 90, 280)
    y[: len(tap)] += (0.105 if hard else 0.066) * hit * np.exp(-tap * 65)
    y *= envelope(t, 0.002 if kind == "wood" else 0.005, 0.28)
    return y / np.sqrt(2 * np.mean(y[450:4000] ** 2))


# Harmonics and colour of the bowed string, the soft wordless choir and
# the two ranks of a small button accordion.
SPECTRA = {
    "bow": (1, 0.61, 0.46, 0.26, 0.24, 0.15, 0.11, 0.08, 0.085, 0.05, 0.038, 0.031),
    "ooh": (1, 0.46, 0.26, 0.09, 0.042, 0.027, 0.02),
    "reed": (1, 0.32, 0.38, 0.13, 0.21, 0.082, 0.105, 0.04, 0.046, 0.031),
}


def sustained(rng, kind, n, d, previous):
    choir = kind == "ooh"
    bow = kind == "bow"
    f = hz(n)
    release = 0.51 if choir else 0.15 if bow else 0.105
    attack = 0.45 if choir else 0.086 if bow else 0.045
    attack = min(attack, 0.37 * d)
    t = clock(d + release)
    # Vibrato develops after the attack. Each note takes a different bow
    # pressure curve, and connected notes lean briefly from the last pitch.
    rate = rng.uniform(4.6, 5.45)
    motion = np.sin(TAU * rate * t + rng.uniform(0, TAU) + 0.35 * np.sin(13 * t))
    depth = 0.0058 if bow else 0.0027 if choir else 0.0012
    ratio = 1 + motion * depth * np.clip((t - 0.08) / 0.4, 0, 1)
    if previous is not None and abs(previous - n) <= 5 and bow:
        ratio += (hz(previous) / f - 1) * np.exp(-t / 0.019)
        attack *= 0.53
    else:
        ratio -= 0.007 * np.exp(-t / 0.023)
    points = np.arange(0, t[-1] + 0.45, 0.45)
    drift = np.interp(t, points, rng.normal(0, 0.0013, len(points)))
    phase = (TAU * f / RATE * np.cumsum(ratio + drift)).astype(np.float32)
    y = np.zeros_like(t)
    for h, amplitude in enumerate(SPECTRA[kind], 1):
        freq = f * h
        if freq > 12000:
            break
        if choir:
            amplitude *= 0.37 + 1.3 * np.exp(-(((freq - 570) / 225) ** 2))
        elif bow:
            amplitude *= 0.72 + 0.55 * np.exp(-(((freq - 495) / 170) ** 2))
        amplitude *= min(1, 2800 / freq)
        y += amplitude * np.sin(phase * h + rng.uniform(0, TAU))
    if not bow:
        # A quiet second reed or a pair of distant singers.
        spread = 0.004 if choir else 0.0027
        y += 0.36 * np.sin(phase * (1 + spread) + 0.4)
        if choir:
            y += 0.31 * np.sin(phase * 0.9967 - 0.75)
    y /= np.sqrt(2 * np.mean(y**2))
    air = wind(rng, t, 800, 4200)
    y += (0.018 if bow else 0.009) * air * (1 + 3 * np.exp(-32 * t))
    arch = np.sin(np.pi * np.minimum(1, t / d))
    y *= (0.77 + 0.23 * arch + 0.028 * motion) * envelope(t, attack, release)
    return y


class Score:
    def __init__(self, lake, frames):
        self.lake = lake
        self.rng = np.random.default_rng(2044 if lake else 2039)
        self.size = frames * (RATE // FPS)
        self.end = frames / FPS
        self.mix = np.zeros((2, self.size), np.float32)
        self.wet = np.zeros(self.size, np.float32)
        self.grid = []
        self.hushes = []

    def put(self, at, y, level, pan=0, send=0.35):
        start = round(at * RATE)
        a, b = max(start, 0), min(start + len(y), self.size)
        if a >= b or level <= 0:
            return
        x = y[a - start : b - start] * level
        angle = (1 + pan) * np.pi / 4
        self.mix[0, a:b] += x * np.cos(angle)
        self.mix[1, a:b] += x * np.sin(angle)
        self.wet[a:b] += x * send

    def play(self, kind, at, n, d, level, pan=0, send=0.39, previous=None):
        if d <= 0:
            return
        if kind in MODES:
            raw = struck(kind, n, level > 0.095)
            release = 0.23 if kind in ("keys", "wire") else 0.09
            y = raw[: round((d + release) * RATE)]
            if len(y) < len(raw):
                y = y.copy()
                count = round(release * RATE)
                y[-count:] *= np.linspace(1, 0, count, dtype=np.float32) ** 2
        else:
            y = sustained(self.rng, kind, n, d, previous)
        self.put(at, y, level, pan, send)

    def line(self, kind, at, notes, unit, level, pan, shift=0, send=0.42):
        previous, end = None, -1
        for j, (n, offset, beats) in enumerate(notes):
            if offset > end:
                previous = None
            hold = 0.93 if kind == "bow" else 0.82 if kind == "reed" else 1.18
            if kind == "wood":
                hold = 1.6
            accent = (1.06 if j == 0 else 0.95) * (1 if beats > 1 else 0.9)
            self.play(
                kind,
                at + unit * offset + self.rng.uniform(-0.012, 0.012),
                n + shift,
                beats * unit * hold,
                level * accent,
                pan,
                send,
                previous,
            )
            previous, end = n + shift, offset + beats

    def cushion(self, at, chord, d, level, kind="ooh"):
        for i, n in enumerate(chord):
            p = (-0.52, 0.45, -0.26, 0.6, -0.64)[i]
            self.play(kind, at + i * 0.025, n, d, level, p, 0.65)

    def drum(self, at, level, pan=0, high=False):
        t = clock(0.46)
        f = 132 if high else 73
        phase = TAU * f * (t - 0.015 * np.exp(-38 * t))
        y = (np.sin(phase) + 0.32 * np.sin(1.58 * phase)) * np.exp(-t * 11)
        y += 0.26 * wind(self.rng, t, 120, 1300) * np.exp(-t * 40)
        self.put(at, y * envelope(t, 0.003, 0.1), level, pan, 0.24)

    def brush(self, at, d, level, pan, lo=2400, hi=8600):
        t = clock(d)
        y = wind(self.rng, t, lo, hi)
        self.put(at, y * envelope(t, 0.28 * d, 0.72 * d), level, pan, 0.24)

    # ----------------------------------------------------------- Orchestration

    def reel(self, index, start, stop, material):
        """Fit whole phrases to picture, with a little time back at cadences."""
        span = stop - start
        if span < 1:
            return
        book = (SKIP_BOOK if self.lake else HOME_BOOK)[index].split()
        seconds = (
            (3.22, 3.03, 3.4, 3.66, 2.91, 3.1, 2.93)
            if self.lake
            else (3.64, 3.35, 3.1, 3.91, 3.41, 3.09, 2.98)
        )[index]
        count = max(1, min(8, round(span / (4 * seconds))))
        # Keep both bookends on shorter reels, including a very short last
        # job if discovery and the ending occupy nearly all of its time.
        slots = np.rint(np.linspace(0, 7, count)).astype(int)
        if count == 1 and index == 6:
            slots[0] = 7
        bars = [
            (slot, j, chord, tune)
            for slot in slots
            for j, (chord, tune) in enumerate(material[book[slot]])
        ]
        if span < seconds * 3:
            bars = bars[-max(1, round(span / seconds)) :]
        weights = np.array([(0.995, 0.985, 0.965, 1.055)[j] for _, j, _, _ in bars])
        weights[-1] *= 1.09
        times = start + np.r_[0, weights.cumsum()] * (span / weights.sum())
        for k, (slot, j, chord, tune) in enumerate(bars):
            at = float(times[k])
            d = float(times[k + 1]) - at
            # New tonal centre for each stage, with a return home for the last.
            key = ((0, 2, 0, -2, 2, -2, 0) if self.lake else (0, -2, 2, 0, 0, -2, 0))[index]
            chord = tuple(n + key for n in chord)
            tune = [(n + key, off, length) for n, off, length in tune]
            self.grid.append((at, chord))
            intensity = (0.85, 0.92, 0.96, 0.83, 1, 1.02, 1.10)[index]
            intensity *= (0.95, 1, 1.055, 0.93)[j]
            last = k == len(bars) - 1
            if self.lake:
                self.lake_bar(index, slot, j, at, d, chord, tune, intensity, last)
            else:
                self.home_bar(index, slot, j, at, d, chord, tune, intensity, last)

    def home_bar(self, i, slot, j, at, d, chord, tune, v, last):
        u = d / 8
        # K: bare keys, V: viola, T: wire, C: cello, A: all desks.
        chair = (
            "KKTVKCVV",
            "VCKTKCVK",
            "TCVVTKVA",
            "CKKVCVKA",
            "VKTCKVTA",
            "CTVKCVAA",
            "AVCTVAKK",
        )[i][slot]
        lead = {"K": "keys", "V": "bow", "T": "wire", "C": "bow", "A": "bow"}[chair]
        thin = (i == 0 and slot == 0) or (i == 3 and slot < 3) or slot == 4
        pull = last or (i == 6 and slot == 7)
        pan = {"K": -0.13, "V": 0.14, "T": 0.2, "C": -0.18, "A": 0.08}[chair]
        level = 0.151 if lead == "bow" else 0.193
        self.line(lead, at + 0.024, tune, u, level * v, pan, -12 if chair == "C" else 0)
        if chair == "A":
            self.line("keys", at, tune, u, 0.082 * v, -0.23, -12)
        elif chair in "VC" and not thin and j != 3:
            # A second station picks up just the longest note.
            n, off, length = max(tune, key=lambda m: m[2])
            if length >= 3:
                self.play(
                    "wire",
                    at + (off + 0.54) * u,
                    n + (12 if chair == "V" else 0),
                    d * 0.77,
                    0.048 * v,
                    -0.47,
                    0.72,
                )

        bass, *inner = chord
        self.play("keys", at, bass, d, 0.144 * v, -0.04)
        if not thin:
            self.play("bow", at + 0.06, bass, d * 0.93, 0.072 * v, 0.04, 0.32)
        if i >= 1 and not thin and not pull:
            self.cushion(
                at - 0.09,
                inner[1:] if chair != "C" else inner[::2],
                d,
                (0.037 if i >= 4 else 0.028) * v,
            )
        elif j in (0, 2) and not pull:
            self.play("ooh", at, inner[2], d, 0.038 * v, 0.32, 0.59)

        # The flashes travel from left to right in groups of 3, 3 and 2.
        # On the paired routes the other hand comes back against them.
        pattern = (
            ((0.1, 0), (3, 2), (6, 1)),
            ((0, 0), (1.5, 1), (3, 3), (4, 2), (6.5, 1)),
            ((0, 0), (2, 2), (3, 1), (5, 3), (6, 2), (7, 1)),
            ((0, 1), (0.12, 2), (4.5, 0), (5, 3)),
            ((0, 0), (1, 1), (3, 2), (4.5, 3), (6, 1), (7, 2)),
            ((0, 0), (1, 2), (2, 1), (3, 3), (4, 2), (6, 0), (7, 1)),
            ((0, 0), (1, 1), (2, 2), (3, 3), (4, 1), (5, 2), (6, 3), (7, 2)),
        )[i]
        if thin or pull:
            pattern = ((0, 0), (0.15, 2), (3.5, 1)) if not pull else ((0, 1), (0.14, 2))
        elif j == 3:
            pattern = pattern[:-1]
        for off, voice in pattern:
            tt = at + u * off + self.rng.uniform(-0.015, 0.015)
            p = (-0.56 + 0.14 * off) * (-1 if (slot + j) % 2 else 1)
            kind = "keys" if lead == "wire" or off < 1 or thin else "wire"
            amp = 0.084 if off < 1 else 0.066
            self.play(kind, tt, inner[voice], min(3.55, 8 - off) * u, amp * v, p, 0.48)
            if i >= 5 and j in (1, 2) and off in (1, 3, 6) and not thin:
                self.play(
                    "keys", tt + 0.48 * u, inner[3 - voice] + 12, u * 1.6, 0.038 * v, -p, 0.53
                )
        if i >= 2 and not thin and not pull:
            self.drum(at, 0.058 * v)
            if i >= 5:
                self.drum(at + 3 * u, 0.034 * v, -0.2, True)
                self.drum(at + 6 * u, 0.041 * v, 0.19)
        if j == 3 and not last and not thin:
            self.brush(at + 0.55 * d, d * 0.51, 0.005 * v, 0.38, 450, 2850)

    def lake_bar(self, i, slot, j, at, d, chord, tune, v, last):
        u = d / 10
        # A solo walk becomes a small band. Nylon takes the quieter middle
        # of the tune. The free reeds open their bellows on the long notes.
        chair = (
            "WMNNWRNW",
            "NWRMWNRR",
            "RNMNRWMR",
            "NNRWNMRW",
            "RMWNRWNA",
            "MNWNRMAA",
            "ARWNMRAN",
        )[i][slot]
        lead = {"W": "wood", "M": "wood", "N": "nylon", "R": "reed", "A": "reed"}[chair]
        sparse = (i == 0 and slot == 0) or (i == 3 and slot in (0, 3)) or slot == 3
        pan = {"W": 0.14, "M": -0.16, "N": -0.13, "R": 0.09, "A": 0.18}[chair]
        level = 0.154 if lead == "reed" else 0.203
        self.line(lead, at + 0.013, tune, u, level * v, pan, send=0.32)
        if chair == "A":
            self.line("wood", at, tune, u, 0.104 * v, -0.29, -12, 0.3)
        elif chair == "M" or (i >= 2 and chair == "W" and not sparse):
            self.play("reed", at + 0.11, chord[2], 0.42 * d, 0.049 * v, -0.35)
            self.play("reed", at + 5 * u, chord[3], 0.39 * d, 0.045 * v, -0.35)
        elif chair == "N" and j in (0, 2) and not sparse:
            self.play("wood", at + 5 * u, chord[3] + 12, 3 * u, 0.059 * v, 0.42)
        # On the second foot the bass steps up inside the chord.
        self.play("bass", at, chord[0], 3.3 * u, 0.168 * v, -0.06, 0.23)
        if not last:
            self.play(
                "bass",
                at + u * 5,
                chord[1] if j != 2 else chord[0] + 12,
                2.4 * u,
                0.112 * v,
                -0.06,
                0.24,
            )
        # Hand-rolled upstrokes, alternating with the loose single strings.
        figures = (
            ((1, 2), (3, 34), (6, 1), (8, 23)),
            ((0, 1), (2, 2), (3, 34), (5, 2), (7, 3), (8, 24)),
            ((0, 2), (1, 3), (3, 4), (5, 1), (6, 2), (8, 3), (9, 2)),
            ((0, 12), (3, 4), (6, 3), (8, 2)),
            ((1, 1), (2, 2), (3, 234), (5, 1), (6, 2), (8, 34), (9, 3)),
            ((0, 1), (1, 2), (2, 4), (3, 23), (5, 2), (7, 3), (8, 124)),
            ((0, 12), (2, 3), (3, 234), (4, 2), (6, 1), (7, 2), (8, 234), (9, 3)),
        )[i]
        if sparse or last:
            figures = ((0, 2), (3, 34), (6, 2)) if not last else ((0, 123),)
        for off, strings in figures:
            tt = at + off * u + self.rng.uniform(-0.014, 0.014)
            notes = str(strings)
            if off >= 5:
                notes = notes[::-1]
            for q, voice in enumerate(notes):
                vel = (0.067 if len(notes) > 1 else 0.086) * v * (0.89**q)
                self.play(
                    "nylon",
                    tt + 0.016 * q,
                    chord[int(voice)],
                    u * (1.2 if off in (3, 8) else 2),
                    vel,
                    -0.41 if chair != "N" else 0.39,
                    0.27,
                )
        if not sparse and not last:
            self.drum(at, 0.062 * v, -0.15)
            self.drum(at + u * 5, 0.044 * v, -0.1, True)
            if i >= 1:
                for off in (3, 8):
                    self.brush(at + u * off - 0.036, 0.14, 0.013 * v, 0.37, 1200, 6100)
            if i >= 4:
                for off in (1.5, 4, 6.5, 9):
                    self.brush(at + u * off, 0.077, 0.006 * v, -0.4)
                if j == 3:
                    self.drum(at + 9.5 * u, 0.038 * v, 0.2, True)

    # -------------------------------------------------------------- Sound stage

    def knock(self, at, f, level, pan, metal=False):
        t = clock(0.19 if metal else 0.095)
        y = wind(self.rng, t, 650, 7100) * np.exp(-215 * t)
        for m, amp in ((1, 1), (1.71, 0.45), (2.73, 0.27), (4.1, 0.12)):
            y += amp * np.sin(TAU * f * m * t) * np.exp(-(21 if metal else 60) * m * t)
        self.put(at, y * envelope(t, 0.0008, 0.025), level, pan, 0.19)

    def ratchet(self, at, level):
        # A wind-up survey bird, or the pawl on the receiving spool.
        for i in range(9):
            dt = 0.054 * i + 0.0032 * i * i
            self.knock(at + dt, 640 + 32 * i, level * (1 - i / 13), -0.31, i % 3 == 0)
        self.knock(at + 0.71, 253, level * 1.55, -0.31)
        self.brush(at, 0.67, level * 0.22, -0.3, 390, 2700)

    def drops(self, at, level, pan, count=8):
        # Rising bubble resonances over a short, broad splash.
        self.brush(at, 0.105, 0.52 * level, pan, 340, 3200)
        self.brush(at + 0.012, 0.26, 0.21 * level, pan, 1900, 9400)
        t = clock(0.108)
        for j in range(count):
            f = self.rng.uniform(390, 2150) if j else 246
            y = np.sin(TAU * f * t * (1 + t * 2.7)) * np.exp(-59 * t)
            self.put(
                at + 0.003 * j**1.8,
                y * envelope(t, 0.002, 0.02),
                level * 0.82**j,
                pan + self.rng.uniform(-0.07, 0.07),
                0.45,
            )

    def shallows(self, at, d, level):
        for p in (-0.61, 0.61):
            t = clock(d)
            y = wind(self.rng, t, 290, 1670) + 0.41 * wind(self.rng, t, 1800, 7600)
            y *= 0.78 + 0.14 * np.sin(t * 3.5 + p) + 0.08 * np.sin(t * 7.6)
            self.put(at, y * envelope(t, 0.68, 1.9), level, p, 0.21)
        for _ in range(round(d * 6)):
            off = self.rng.uniform(0, d)
            self.drops(
                at + off, level * self.rng.uniform(0.11, 0.59), self.rng.uniform(-0.68, 0.68), 3
            )

    def foley(self, events):
        times = [t for t, _ in self.grid]
        typed = -1
        for at, name in events:
            bass, a, b, c, e = self.grid[max(0, bisect_right(times, at) - 1)][1]
            if name == "type":
                if at - typed < 0.065 or self.rng.random() < 0.26:
                    continue
                typed = at
                p = self.rng.uniform(0.04, 0.28)
                f = self.rng.uniform(265, 590)
                v = self.rng.uniform(0.024, 0.042)
                self.knock(at, f, v, p)
                self.knock(at + 0.049, f * 1.46, 0.4 * v, p)
            elif name == "title":
                if self.lake:
                    self.ratchet(at + 0.48, 0.044)
                    self.drops(at + 2.96, 0.062, 0.23)
                else:
                    self.brush(at, 2.1, 0.016, -0.2, 150, 1620)
                    # One bright thread goes out from the box to the sails
                    # and the Moon. Take each glint from the harmony under it.
                    for j, p in enumerate((0.17, -0.38, 0.39, 0.62, 0.69)):
                        t = at + 0.39 + 1.29 * j
                        chord = self.grid[max(0, bisect_right(times, t) - 1)][1]
                        self.play(
                            "wire",
                            t,
                            chord[(2, 1, 2, 3, 4)[j]] + 24,
                            1.97,
                            0.041 - 0.003 * j,
                            p,
                            0.73,
                        )
            elif name == "job":
                self.ratchet(at, 0.034)
                if self.lake:
                    self.knock(at + 0.87, 440, 0.041, 0.2)
                    self.knock(at + 1.08, 313, 0.046, 0.34)
                else:
                    self.play("wire", at + 0.16, a + 12, 1.45, 0.067, -0.44)
                    self.play("wire", at + 0.43, c + 12, 1.32, 0.058, 0.44)
            elif name in ("rules", "output", "external", "next"):
                p = -0.19 if name in ("rules", "external") else 0.22
                self.knock(at, 475, 0.049, p)
                self.brush(at + 0.02, 0.32, 0.009, p, 880, 4700)
                self.knock(at + 0.12, 664, 0.023, -p)
            elif name == "run":
                self.knock(at, 186, 0.083, 0.13)
                self.knock(at + 0.081, 573, 0.036, 0.13, True)
            elif name == "miss":
                # A sprung lever. Let it land on a note in the current chord.
                self.knock(at, 205, 0.065, -0.21)
                for j, n in enumerate([b + 2, b]):
                    self.play(
                        "wood" if self.lake else "keys",
                        at + 0.19 * j,
                        n,
                        0.41,
                        0.122 - 0.022 * j,
                        -0.16,
                        0.23,
                    )
            elif name == "win":
                self.brush(at - 0.15, 0.54, 0.014, 0.21, 460, 3800)
                self.play("bass" if self.lake else "keys", at, bass, 1.63, 0.15)
                for j, n in enumerate([a, b, c, e, b + 12, e + 12]):
                    self.play(
                        "wood" if self.lake else "wire",
                        at + 0.09 * j + 0.009 * j * j,
                        n,
                        1.75,
                        0.104 - 0.006 * j,
                        -0.5 + 0.2 * j,
                        0.57,
                    )
                if self.lake:
                    self.drops(at + 0.7, 0.048, 0.53)
                else:
                    self.knock(at + 0.69, 725, 0.033, 0.57, True)

    # ----------------------------------------------------------- Room and mix

    def room(self):
        """Two independent room responses. Overlap-add keeps FFT sizes small."""
        # A change to the keystrokes shouldn't alter the acoustics of the room.
        rng = np.random.default_rng(149 if self.lake else 239)
        t = clock(2.65 if self.lake else 3.85)
        block = RATE * 10
        for ch in range(2):
            ir = wind(rng, t, 160, 4800)
            ir *= np.exp(-t * (2.55 if self.lake else 1.84)) * envelope(t, 0.065, 0.72)
            ir *= (0.29 if self.lake else 0.39) / np.linalg.norm(ir)
            for dt, amp in ((0.019, 0.16), (0.042, 0.12), (0.071, 0.073), (0.113, 0.049)):
                ir[round(RATE * (dt + 0.008 * ch))] += amp
            for a in range(0, self.size, block):
                y = fftconvolve(self.wet[a : a + block], ir)
                b = min(self.size, a + len(y))
                self.mix[ch, a:b] += y[: b - a]
        self.wet = None
        hp = butter(2, 32, fs=RATE, btype="highpass", output="sos")
        for x in self.mix:
            zi = np.zeros((len(hp), 2))
            for a in range(0, self.size, block):
                x[a : a + block], zi = sosfilt(hp, x[a : a + block], zi=zi)
        for at, down, hold, up, floor in self.hushes:
            a = max(0, round(RATE * (at - down)))
            b = min(self.size, round(RATE * (at + hold + up)))
            t = np.arange(a, b) / RATE - at
            w = np.maximum(-t / down, (t - hold) / up)
            self.mix[:, a:b] *= floor + (1 - floor) * np.sin(np.clip(w, 0, 1) * np.pi / 2) ** 2
        self.mix[:, :4800] *= np.linspace(0, 1, 4800, dtype=np.float32) ** 2
        tail = round(RATE * 2.1)
        self.mix[:, -tail:] *= np.linspace(1, 0, tail, dtype=np.float32) ** 1.6

    # --------------------------------------------------------------- Finales

    def return_home(self, photo, ending):
        s = (ending - photo) / 13
        # The loom makes eight traversals, reversing every .78 seconds.
        # Its last pass completes the high chord from the balloon's photo.
        chord = HOME_CHORDS["L"]
        self.play("bow", photo, 34, 6.7 * s, 0.088, 0, 0.55)
        for j, n in enumerate([46, 53, 57, 62, 65, 69, 74, 76]):
            at = photo + (0.46 + 0.78 * j) * s
            p = 0.59 if j % 2 else -0.59
            self.knock(at, 315, 0.049, p)
            self.brush(at, 0.46 * s, 0.012, p, 340, 2900)
            self.brush(at + 0.23 * s, 0.42 * s, 0.012, -p, 580, 4100)
            self.knock(at + 0.63 * s, 523, 0.046, -p, True)
            self.play("wire", at + 0.16 * s, n, 2.75 * s, 0.112, -p * 0.6, 0.66)
            self.play("ooh", at, n if j < 4 else n - 12, (6.71 - 0.78 * j) * s, 0.041, p, 0.57)
        self.hushes.append((photo + 6.92 * s, 0.24 * s, 0.53 * s, 0.73 * s, 0.035))
        at = photo + 7.65 * s
        self.cushion(at, chord[1:], 5.12 * s, 0.046)
        self.play("keys", at, 34, 5.44 * s, 0.174)
        # Puddle's sixth, in a human-sized voice at last.
        self.line(
            "bow",
            at + 0.36 * s,
            [(65, 0, 2), (74, 2, 4), (76, 6, 2), (74, 8, 1), (72, 9, 3)],
            0.38 * s,
            0.157,
            0.11,
            send=0.61,
        )
        for j, n in enumerate([53, 57, 64, 69]):
            self.play("keys", at + (0.09 + 0.55 * j) * s, n, 3 * s, 0.077, -0.32)

        # The child from the first waltz, now an octave lower, and Noor's
        # reply in the right hand. A single dry tap on the projection glass.
        s = (self.end - ending) / 14
        for offset, label, length in [
            (0, "E", 2.5),
            (2.5, "a", 2.5),
            (5, "c", 2.5),
            (7.5, "b", 1.3),
            (8.8, "B", 1.3),
            (10.1, "H", 3.9),
        ]:
            at = ending + offset * s
            root, *voices = HOME_CHORDS[label]
            self.play("keys", at, root, length * s, 0.16)
            self.cushion(at, voices[1:], length * s, 0.032 if offset < 10 else 0.052)
            for j, n in enumerate(voices):
                self.play(
                    "keys", at + (0.06 + j * 0.064) * s, n, length * s, 0.058, -0.48 + j * 0.27
                )
        self.line(
            "bow",
            ending,
            [(55, 0, 1), (63, 1, 2), (65, 3, 1), (67, 4, 1), (70, 5, 1), (67, 6, 1.63)],
            2.5 * s / 3,
            0.147,
            -0.14,
        )
        self.line(
            "keys",
            ending + 0.16 * s,
            [(75, 0, 1), (74, 1, 1), (72, 2, 1), (72, 3, 2), (67, 5, 1)],
            2.5 * s / 3,
            0.113,
            0.22,
        )
        tap = ending + 3.42 * s
        self.hushes.append((tap - 0.23 * s, 0.29 * s, 0.14 * s, 0.085 * s, 0.27))
        self.knock(tap, 674, 0.139, 0.17, True)
        self.knock(tap + 0.009, 282, 0.103, 0.17)
        self.hushes.append((ending + 6.69 * s, 0.43 * s, 0.52 * s, 0.57 * s, 0.16))
        self.line(
            "bow", ending + 7.5 * s, [(65, 0, 2), (62, 2, 2), (63, 4, 4)], 0.65 * s, 0.143, -0.12
        )
        self.line(
            "keys",
            ending + 7.5 * s,
            [(70, 0, 1), (72, 1, 1), (74, 2, 2), (75, 4, 3), (79, 7, 2)],
            0.65 * s,
            0.156,
            0.18,
            send=0.63,
        )

    def first_skip(self, water, ending):
        s = (ending - water) / 13
        self.hushes.append((water + 0.12 * s, 0.51 * s, 0.47 * s, 0.58 * s, 0.06))
        self.knock(water + 0.89 * s, 184, 0.104, -0.46, True)
        self.shallows(water + 0.89 * s, 11.9 * s, 0.017)
        for j in range(4):
            # Each sheet takes .53s to reach the pool below the lip.
            self.drops(water + (1.42 + 1.61 * j) * s, 0.076, -0.51 + j * 0.32)
        # The mirrored sun. Down the steps in the guitar, up the steps in
        # the reeds. The broad C chord keeps the raised fourth of the photo.
        for k, (root, notes) in enumerate(
            [
                (36, [52, 55, 59, 66]),
                (35, [50, 55, 59, 62]),
                (33, [52, 55, 60, 64]),
                (38, [50, 55, 57, 62]),
            ]
        ):
            at = water + (1.38 + 2.88 * k) * s
            self.play("bass", at, root, 2.74 * s, 0.165)
            self.cushion(at, notes, 2.82 * s, 0.04, "reed")
            for j, n in enumerate(reversed(notes)):
                self.play(
                    "nylon",
                    at + j * 0.38 * s,
                    n + 12,
                    1.65 * s,
                    0.117 - j * 0.009,
                    -0.47 + 0.19 * j,
                    0.58,
                )
        self.line(
            "reed",
            water + 4.26 * s,
            [(55, 0, 3), (62, 3, 2), (64, 5, 3), (67, 8, 3), (69, 11, 2), (71, 13, 2), (69, 15, 3)],
            0.46 * s,
            0.136,
            -0.14,
        )
        self.line(
            "wood",
            water + 7.14 * s,
            [(72, 0, 2), (76, 2, 2), (79, 4, 3), (78, 7, 1), (74, 8, 4)],
            0.48 * s,
            0.126,
            0.25,
        )

        s = (self.end - ending) / 14
        self.shallows(ending, 13 * s, 0.007)
        self.line(
            "nylon",
            ending,
            [(50, 0, 1), (55, 1, 2), (59, 3, 2), (62, 5, 2), (67, 7, 2)],
            0.29 * s,
            0.179,
            -0.21,
        )
        self.play("bass", ending, 43, 2.77 * s, 0.154)
        # His hand opens at 2.45. The room goes quiet during the first arc.
        self.brush(ending + 2.33 * s, 0.42 * s, 0.032, -0.32, 220, 2900)
        self.hushes.append((ending + 2.92 * s, 0.33 * s, 0.41 * s, 0.39 * s, 0.085))
        # One, two, three. Each contact sings one note of the bird's walk.
        for j, (dt, n) in enumerate(((3.78, 62), (5.21, 67), (6.34, 71))):
            at = ending + dt * s
            p = (0.12, 0.41, 0.69)[j]
            self.drops(at, 0.172 * 0.91**j, p, 12 - j)
            self.play("wood", at + 0.029, n, 1.14 * s, 0.137 * 0.95**j, p, 0.54)
        # Five comes back in the laugh after the throw. Both feet land on G.
        for k, label in enumerate(("C", "D", "H")):
            at = ending + (7.32 + 1.92 * k) * s
            root, *voices = SKIP_CHORDS[label]
            length = (1.92 if k < 2 else 2.8) * s
            self.drum(at, 0.092)
            self.play("bass", at, root, length, 0.19)
            for j, n in enumerate(voices):
                self.play("nylon", at + 0.032 * j, n, length, 0.092, -0.41)
                if k < 2:
                    self.play("nylon", at + 0.96 * s + 0.025 * j, n, 0.78 * s, 0.075, 0.39)
            self.cushion(at, voices[1:], length * 0.94, 0.042, "reed")
        tune = [
            (64, 0, 2),
            (67, 2, 1),
            (71, 3, 1),
            (72, 4, 1),
            (74, 5, 2),
            (69, 7, 1),
            (66, 8, 2),
            (67, 10, 5),
        ]
        self.line("reed", ending + 7.32 * s, tune, 0.384 * s, 0.181, 0.17)
        self.line("wood", ending + 7.32 * s, tune, 0.384 * s, 0.107, -0.19, 12)
        self.play("nylon", ending + 11.19 * s, 43, 2.72 * s, 0.18)
        self.play("wood", ending + 11.67 * s, 74, 2 * s, 0.102, 0.28)
        self.play("nylon", ending + 11.96 * s, 79, 1.83 * s, 0.129, 0.11, 0.57)


# --------------------------------------------------------------- Mastering

# BS.1770 K weighting at 48 kHz, as in the first two chapters.
K_FILTER = np.array(
    [
        [
            1.53512485958697,
            -2.69169618940638,
            1.19839281085285,
            1,
            -1.69065929318241,
            0.73248077421585,
        ],
        [1, -2, 1, 1, -1.99004745483398, 0.99007225036621],
    ]
)
BLOCK = RATE * 8


def lufs(mix):
    step = RATE // 10
    energy = np.zeros(mix.shape[1] // step)
    for x in mix:
        zi = np.zeros((2, 2))
        for a in range(0, len(x), BLOCK):
            y, zi = sosfilt(K_FILTER, x[a : a + BLOCK], zi=zi)
            count = len(y) // step
            energy[a // step : a // step + count] += (
                (y[: count * step] ** 2).reshape(-1, step).mean(1)
            )
    z = np.convolve(energy, np.full(4, 0.25), mode="valid")
    z = z[z > 10 ** ((-70 + 0.691) / 10)]
    gated = z[z > 0.1 * z.mean()]
    return -0.691 + 10 * np.log10(gated.mean())


def master(mix, path):
    # Look ahead on both channels together. Smooth over 25 ms and retain
    # 0.6 dB for reconstructed peaks. Verify afterwards at four times rate.
    mix *= 10 ** ((-17 - lufs(mix)) / 20)
    ceiling = 10 ** (-2.1 / 20)
    w = RATE // 40
    # The two smooths together reach one more window each way. Keep that
    # margin on both sides of a block, reading the peaks before any gain.
    need = np.maximum(np.abs(mix[0]), np.abs(mix[1]))
    np.maximum(need, ceiling, out=need)
    np.divide(ceiling, need, out=need)
    for a in range(0, len(need), BLOCK):
        b = min(len(need), a + BLOCK)
        left = max(0, a - 2 * w)
        segment = need[left : b + 2 * w]
        if segment.min() < 1:
            gain = minimum_filter1d(segment, 2 * w + 1)
            gain = uniform_filter1d(uniform_filter1d(gain, w), w)
            mix[:, a:b] *= np.minimum(need[a:b], gain[a - left : b - left])
    del need
    peak = 0
    for x in mix:
        for a in range(0, len(x), BLOCK):
            left = max(0, a - 64)
            y = resample_poly(x[left : a + BLOCK + 64], 4, 1)
            core = y[4 * (a - left) : 4 * (a - left + BLOCK)]
            peak = max(peak, float(np.abs(core).max()))
    db = 20 * np.log10(peak)
    loud = lufs(mix)
    trim = min(-17 - loud, -1.68 - db)
    scale = 32767 * 10 ** (trim / 20)
    rng = np.random.default_rng(24)
    with wave.open(str(path), "wb") as out:
        out.setparams((2, 2, RATE, mix.shape[1], "NONE", "not compressed"))
        for a in range(0, mix.shape[1], BLOCK):
            pcm = mix[:, a : a + BLOCK].T * scale
            pcm += rng.random(pcm.shape, dtype=np.float32) - rng.random(pcm.shape, dtype=np.float32)
            out.writeframesraw(np.rint(pcm).astype("<i2").tobytes())
    print(f"{path}  {mix.shape[1]} samples  {loud + trim:.2f} LUFS  {db + trim:.2f} dBTP")


def main(chapter, directory):
    started = time.monotonic()
    if chapter not in (3, 4):
        raise ValueError("Expected chapter 3 or 4")
    frames = 0
    starts, events = [], []
    for index in range(7):
        data = json.loads((directory / f"{index}.json").read_text())
        starts.append(frames / FPS)
        events.extend(((frames + frame) / FPS, name) for frame, name in data["events"])
        frames += data["frames"]
    score = Score(chapter == 4, frames)
    cues = {name: at for at, name in events if at >= starts[-1]}
    ending = cues.get("ending", score.end - 14)
    discovery = cues.get("discovery", max(starts[-1], ending - 13))
    music = phrases(score.lake)
    for i, (start, stop) in enumerate(zip(starts, starts[1:] + [discovery])):
        print(f"Reel {i}  {start:.3f}–{stop:.3f}s", flush=True)
        score.reel(i, start, stop, music)
    score.foley(sorted((at, name) for at, name in events if at < discovery))
    if score.lake:
        score.first_skip(discovery, ending)
    else:
        score.return_home(discovery, ending)
    struck.cache_clear()
    print("Room and master", flush=True)
    score.room()
    master(score.mix, directory / "music.wav")
    print(f"{frames} frames  {score.end:.3f}s  rendered in {time.monotonic() - started:.1f}s")


if __name__ == "__main__":
    main(int(sys.argv[1]), Path(sys.argv[2]))
