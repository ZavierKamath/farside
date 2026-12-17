"""One player's notebook for the walkthrough and tests. Not shipped in the game."""

CLEAN = """def clean(readings):
    best = []
    for lo in sorted(set(readings)):
        group = [x for x in readings
                 if lo <= x <= lo + 2]
        if len(group) > len(best):
            best = group
    print("cluster", best)
    return int(sum(best) / len(best) + .5)
"""
LENS = (
    CLEAN.replace('    print("cluster", best)\n', "")
    + """

def stars(pixels):
    peaks = []
    high = 0
    for x, pixel in enumerate(pixels):
        light = clean(pixel)
        if light < 10:
            high = 0
        elif high == 0:
            peaks.append(x)
            high = light
        elif light > high:
            peaks[-1] = x
            high = light
    return peaks
"""
)
ALIGN = """def align(base, shot):
    votes = Counter(a - b for a in base
                    for b in shot)
    return votes.most_common(1)[0][0]
"""
TRACK = """class Sky:
    def __init__(self, base, frames):
        self.dots = []
        for frame in frames:
            dx = align(base, frame)
            fixed = {x + dx for x in frame}
            self.dots.append(fixed - set(base))

    def hits(self, start, step):
        return sum(start + i * step in row
                   for i, row in enumerate(self.dots))

    def planet(self):
        rows = self.dots
        for i in range(3):
            for x in rows[i]:
                for y in rows[i+1]:
                    step = y - x
                    start = x - step * i
                    hits = self.hits(start, step)
                    if step and hits >= len(rows) - 1:
                        return [start, step]
"""
CLOCK = """def period(dips):
    for gap in range(2, dips[-1] + 1):
        for phase in {t % gap for t in dips[:2]}:
            hits = [t for t in dips if t % gap == phase]
            if len(hits) < max(6, len(dips) - 1):
                continue
            span = (hits[-1] - hits[0]) // gap + 1
            if span - len(hits) <= 1:
                return [phase, gap]
"""
PLAN = """from functools import cache


def plan(slots, budget):
    @cache
    def best(last, left):
        win = (0, [])
        for i in range(last + 1, len(slots)):
            t, x, cost, value = slots[i]
            if cost > left:
                continue
            if last >= 0:
                prev, y, _, _ = slots[last]
                if t - prev <= abs(x - y):
                    continue
            score, path = best(i, left - cost)
            win = max(win, (value + score, [i] + path))
        return win

    return best(-1, budget)[1]
"""
FILTER = """def watch(base, frames, dips, slots, budget):
    x, step = track(base, frames)
    phase, gap = period(dips)
    targets = []
    for i, (t, aim, cost, val) in enumerate(slots):
        if t % gap != phase:
            continue
        if abs(x + step * t - aim) <= 2:
            targets.append(i)
"""
GREEDY = (
    FILTER
    + """
    picks = plan([slots[i] for i in targets], budget)
    return [targets[j] for j in picks]
"""
)
WATCH = (
    FILTER
    + """
    best = (0, [])
    for cap in {slots[i][3] for i in targets}:
        ids = [i for i in targets if slots[i][3] <= cap]
        picks = plan([slots[i] for i in ids], budget)
        chosen = [ids[j] for j in picks]
        values = [slots[i][3] for i in chosen]
        kept = sum(values) - max(values, default=0)
        best = max(best, (kept, chosen))
    print("kept", best[0])
    return best[1]
"""
)


def project(i):
    if i == 0:
        return {"main.py": CLEAN}
    files = {"lens.py": LENS}
    main = "from lens import clean, stars\n"
    if i >= 2:
        main += "from collections import Counter\n\n\n" + ALIGN
    if i >= 3:
        files["sky.py"] = "from collections import Counter\n\n\n" + ALIGN + "\n\n" + TRACK
        main = "from lens import clean, stars\nfrom sky import Sky, align\n\n\ndef track(base, frames):\n    return Sky(base, frames).planet()\n"
    if i >= 4:
        main += "\n\n" + CLOCK
    if i >= 5:
        files["schedule.py"] = PLAN
        main = "from schedule import plan\n" + main
    if i == 6:
        main += "\n\n" + WATCH
    files["main.py"] = main
    return files
