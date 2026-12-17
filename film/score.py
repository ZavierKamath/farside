"""The Far Lake. Original stereo score and foley, locked to the editor cue sheets.
No samples or network. Uses NumPy and SciPy. Run after record.py.
"""

from pathlib import Path
import json
import numpy as np
from scipy.signal import butter, sosfilt, oaconvolve
from scipy.io.wavfile import write

DIR = Path(__file__).resolve().parent / "reels"
R = 48000
TAU = 2 * np.pi
rng = np.random.default_rng(2111)
parts = []
length = 0
for i in range(9):
    cue = json.loads((DIR / f"{i}.json").read_text())
    parts.append((length / 24, cue["frames"] / 24, [(a / 24, b) for a, b in cue["events"]]))
    length += cue["frames"]
size = length * 2000
mix = np.zeros((2, size), np.float32)
wet = np.zeros_like(mix)


def seconds(d):
    return np.arange(round(R * d), dtype=np.float32) / R


def pitch(note):
    return 440 * 2 ** ((note - 69) / 12)


def band(y, f, btype="lowpass"):
    return sosfilt(butter(2, f, fs=R, output="sos", btype=btype), y).astype("f")


def noise(t):
    return rng.standard_normal(len(t), dtype="f")


def pan(x):
    return np.cos((x + 1) * np.pi * 0.25), np.sin((x + 1) * np.pi * 0.25)


def env(t, attack, release):
    return np.sin(np.clip(np.minimum(t / attack, (t[-1] - t) / release), 0, 1) * np.pi * 0.5) ** 2


def add(when, y, v, p=0, send=0.33):
    k = round(R * when)
    left = max(k, 0)
    right = min(k + len(y), size)
    if right <= left:
        return
    a = y[left - k : right - k] * v
    for ch, g in enumerate(pan(p)):
        mix[ch, left:right] += a * g
        wet[ch, left:right] += a * (g * send)


def keys(when, n, v, p=0, dur=3.3, kind=0):
    t = seconds(dur)
    f = pitch(n)
    w = TAU * f * t
    knock = (1 - np.exp(-t * 830)) * np.exp(-t * 41)
    # Felt hammers, a pair of slightly mistuned tines, or a plucked glass string.
    if kind == 0:
        y = np.sin(w + 0.61 * np.sin(2 * w) * np.exp(-t * 17)) * 0.61 + np.sin(w * 1.0018) * 0.32
        y += 0.31 * np.sin(w * 2.001) * np.exp(-t * 3.3) + 0.08 * np.sin(w * 3.007) * np.exp(-t * 8)
        y = y * np.exp(-4.6 * t / dur) + 0.12 * band(noise(t), 1840) * knock
    elif kind == 1:
        y = np.sin(w + np.sin(3 * w) * 0.82 * np.exp(-t * 6)) + 0.22 * np.sin(w * 2.005 + 0.3) * np.exp(
            -2 * t
        )
        y = y * np.exp(-5.7 * t / dur) + 0.085 * np.sin(w * 4.14) * np.exp(-t * 13)
    else:
        y = (
            np.sin(w) + 0.47 * np.sin(2 * w + 0.8) + 0.14 * np.sin(3 * w + 0.6) + 0.09 * np.sin(w * 4)
        ) * np.exp(-7 * t / dur)
        y += 0.18 * band(noise(t), 3900) * knock
    add(when, y * env(t, 0.009 if kind != 2 else 0.003, 0.19), v, p, 0.47)


def string(when, n, d, v, p):
    t = seconds(d)
    f = pitch(n)
    offset = rng.uniform(0.0, TAU)
    y = 0
    for k, ratio in enumerate([0.9976, 1, 1.0022]):
        phase = TAU * t * f * ratio + 0.25 * np.sin(t * (1.42 + k * 0.25) + offset) + k * 0.47
        y = (
            y
            + np.sin(phase) * 0.36
            + np.sin(2 * phase + 0.11 * np.cos(t * 2)) * 0.085
            + np.sin(3 * phase) * 0.027
        )
    y *= env(t, d * 0.32, d * 0.43) * (0.92 + 0.08 * np.sin(2 * t + offset))
    add(when, y, v, p, 0.54)


def low(when, n, d, v):
    t = seconds(d)
    w = t * pitch(n) * TAU
    y = np.sin(w) + 0.25 * np.sin(2 * w + 0.5) + 0.083 * np.sin(3 * w) * np.exp(-3 * t)
    add(when, y * env(t, 0.09, 0.45) * np.exp(-1.38 * t / d), v, 0, 0.085)


def brush(when, d, v, p=0, wind=False):
    t = seconds(d)
    for j, f in enumerate([430, 1540, 4600]):
        y = band(noise(t), [f * 0.5, f * 1.12], "bandpass")
        mod = 1 + 0.25 * np.sin(t * 0.94 + 2 * j) if wind else 1
        add(
            when,
            y * mod * env(t, d * (0.51 if wind else 0.76), d * 0.34),
            v * [1, 0.19, 0.056][j],
            p,
            0.6,
        )


def tick(when, v, deep=False):
    t = seconds(0.32 if deep else 0.084)
    if deep:
        y = np.sin(TAU * (57 * t + 1.4 * (1 - np.exp(-34 * t)))) * np.exp(-14 * t)
    else:
        y = band(noise(t), [4400, 9100], "bandpass") * np.exp(-54 * t)
    add(when, y * env(t, 0.001, 0.016), v, 0.32 if not deep else 0, 0.072)


def clack(when, v, space=False):
    t = seconds(0.071)
    f = rng.uniform(320, 558) * (0.68 if space else 1)
    y = band(noise(t), rng.uniform(1700, 4000)) * np.exp(-t * 142)
    y += sum(
        np.sin(t * TAU * f * a) * np.exp(-t * b) * g
        for a, b, g in [(1, 99, 0.37), (2.9, 181, 0.23), (5.8, 203, 0.1)]
    )
    y += 0.35 * np.roll(y, round(R * rng.uniform(0.009, 0.02)))
    add(when, y * env(t, 0.0006, 0.012), v, rng.uniform(0.08, 0.51), 0.042)


def shutter(when):
    for start in [when, when + 0.123]:
        t = seconds(0.18)
        y = band(noise(t), 2800) * np.exp(-t * 52)
        add(start, y + 0.14 * np.sin(TAU * 180 * t) * np.exp(-44 * t), 0.156, 0, 0.3)
        clack(start + 0.038, 0.124, True)


# Bass note and an open voicing, in MIDI semitones. Preserve the opening
# three-note figure through the changes of key and instrument.
A = (38, [50, 57, 64, 65, 69])
B = (34, [50, 53, 57, 60, 65])
C = (41, [48, 57, 60, 64, 67])
D = (36, [48, 55, 62, 64, 69])
E = (31, [50, 55, 57, 58, 65])
F = (33, [48, 52, 57, 62, 67])
G = (38, [50, 57, 62, 66, 69])
H = (35, [50, 54, 57, 61, 66])
I = (31, [50, 55, 59, 62, 69])
J = (33, [49, 52, 57, 59, 64])
K = (40, [47, 52, 55, 62, 66])
L = (42, [49, 52, 57, 61, 64])
M = (36, [48, 55, 59, 62, 67])
progressions = [
    [A, B, C, D, A, B, E, D, A, B, C, D],
    [E, B, C, F, A, D],
    [B, C, E, A, B, D, G],
    [G, L, I, J, H, I, G, J, H, I],
    [K, H, I, J, G],
    [H, I, G, J, H, I, G],
    [I, K, H, J, G, I, H, J],
    [K, I, H, J, K, I, J, G],
    [H, K, I, J, H, I, G, J, K, I, H, L, K, M, I, H, J, I, J, G],
]
# Dynamics follow the story and leave space for the keystrokes.
for i, (start, duration, cues) in enumerate(parts):
    phrase = progressions[i]
    bar = duration / len(phrase)
    beat = bar / 6
    act = i // 3
    print("Scoring", i + 1, round(start, 2), flush=True)
    for j, (bass, notes) in enumerate(phrase):
        at = start + j * bar
        ending = i == 8 and j >= len(phrase) - 2
        dialog = i in (0, 3, 6) and j == 0
        level = 1.18 if ending or dialog or j == len(phrase) - 1 else 0.87
        for k, n in enumerate(notes):
            string(
                at - bar * 0.26 + k * 0.079,
                n,
                bar * 1.61,
                [0.059, 0.048, 0.042, 0.043, 0.035][k] * level,
                [-0.23, 0.43, -0.62, 0.15, 0.68][k],
            )
        low(at, bass, bar * 1.13, 0.094 * level)
        if ending:
            for k, n in enumerate(notes):
                keys(at + k * 0.19, n, 0.065, 0.11 * k - 0.24, 4.8)
        elif act == 0:
            cycle = (
                [(0, 0), (0.73, 1), (2.5, 4), (4, 3)]
                if j % 2 == 0
                else [(0, 1), (1.5, 2), (3, 4), (3.75, 3)]
            )
            for b, k in cycle:
                keys(
                    at + beat * b,
                    notes[k],
                    (0.067 if b == 0 else 0.043) * level,
                    rng.uniform(-0.52, 0.41),
                    4.4,
                )
            if j % 3 == 0:
                for k, n in enumerate([76, 69, 72]):
                    keys(at + beat * (0.25 + 1.34 * k), n, 0.029, -0.2 + k * 0.24, 4.2, 1)
        elif act == 1:
            for k, p in enumerate(([0, 1, 3, 2, 4, 1], [1, 2, 4, 0, 3, 2])[j % 2]):
                keys(at + beat * k, notes[p], (0.065 - 0.006 * k) * level, 0.45 * np.sin(k), 2.5, 2)
                if k in (0, 3):
                    tick(at + k * beat, 0.052, True)
                if k in (1, 3, 5):
                    tick(at + beat * (k + 0.52), 0.018)
            if j % 2 == 0:
                for k, n in enumerate([76, 69, 73]):
                    keys(at + beat * (0.2 + 1.34 * k), n, 0.045, -0.25 + k * 0.3, 3.6)
        else:
            for k, p in enumerate([0, 1, 3, 2, 4, 3, 2, 1, 2, 3, 4, 1]):
                v = 0.041 if k % 3 == 0 else 0.019
                keys(
                    at + 0.5 * beat * k,
                    notes[p] + (12 if k in [4, 9] else 0),
                    v * level,
                    0.54 * np.sin(k * 0.68),
                    1.95,
                    1,
                )
                if k % 3 == 0:
                    tick(at + 0.5 * beat * k, 0.052, True)
                elif k % 2 == 0:
                    tick(at + 0.5 * beat * k, 0.012)
            if j % 2:
                for k, h in enumerate([2, 3, 4]):
                    keys(at + beat * (0.06 + 1.5 * k), notes[h] + 12, 0.038, -0.22 + k * 0.27, 4.8)
    if act == 1:
        for k in range(6):
            brush(start + k * duration / 6 - 2, 9, 0.097, -0.54 if k % 2 else 0.54, True)
    if i in (0, 3, 6):
        brush(start - 0.34, 5, 0.16, 0.13, True)
    for t, kind in cues:
        at = start + t
        if kind == "key":
            clack(at, 0.058, True)
        if kind == "click":
            clack(at, 0.10, True)
        if kind == "type" and rng.uniform(0, 1) < 0.51:
            clack(at + rng.uniform(0, 0.026), rng.uniform(0.025, 0.047))
        if kind == "miss":
            keys(at, 51, 0.071, 0.23, 0.73)
            keys(at + 0.125, 45, 0.062, 0.1, 1.1)
        if kind == "solve":
            notes = phrase[min(len(phrase) - 1, int(t / bar))][1]
            for k, n in enumerate(notes[1::2] + [notes[0] + 24]):
                keys(at + 0.155 * k, n, 0.075, 0.31 - 0.25 * k, 2.3, 1)
            if i == 2:
                brush(at + 0.25, 5.24, 0.38, -0.2)
            if i in (3, 5):
                for k in range(7):
                    keys(at + (k + 1) * 0.83, notes[(2 * k) % 5] + 12, 0.029, -0.65 + 0.19 * k, 1.25, 1)
            if i == 5:
                shutter(at + 5.8)
        if kind == "outro":
            brush(at - 1.94, 2.85, 0.25, 0.32)
        if kind == "photo":
            brush(at - 2.6, 3.53, 0.29, -0.42)
            for j, n in enumerate([76, 69, 73, 78, 74]):
                keys(at + 0.9 * j, n, 0.072 - j * 0.006, 0.29 - 0.14 * j, 4.7)
        if kind == "task":
            for j, n in enumerate([62, 69]):
                keys(at + j * 0.11, n, 0.045, -0.35, 1.3, 1)

print("Mixing", flush=True)
for ch in range(2):
    t = seconds(3.5)
    ir = noise(t) * np.exp(-t * 2.16) * env(t, 0.06, 0.83)
    ir = band(ir, 4700)
    ir /= np.linalg.norm(ir)
    mix[ch] += oaconvolve(wet[ch], ir)[:size] * 0.77
    for delay, gain in zip([0.192, 0.48, 0.652], [0.24, 0.18, 0.094]):
        samples = round(R * (delay + 0.033 * ch))
        mix[ch, samples:] += wet[1 - ch, :-samples] * gain
    mix[ch] = band(mix[ch], 36, "highpass")
    mix[ch, :R] *= np.linspace(0, 1, R)
    mix[ch, -R * 4 :] *= np.linspace(1, 0, R * 4)
master = np.tanh(mix * 2.24) * 0.91
write(DIR / "sound.wav", R, np.rint(master.T * 32767).astype("<i2"))
