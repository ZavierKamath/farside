"""Repeatable telescope runs. The first case in each set is the story observation."""

from collections import Counter
from itertools import groupby
from random import Random

HOOKS = "clean stars align track period plan watch".split()
ARGS = [
    "readings",
    "pixels",
    "base shot",
    "base frames",
    "dips",
    "slots budget",
    "base frames dips slots budget",
]


def brightness(ns):
    groups = [[v for v in ns if low <= v <= low + 2] for low in sorted(set(ns))]
    winner = max(groups, key=len)
    return (2 * sum(winner) + len(winner)) // (2 * len(winner))


def peaks(pixels):
    levels = list(map(brightness, pixels))
    return [
        max(run, key=levels.__getitem__)
        for lit, run in groupby(range(len(levels)), lambda x: levels[x] >= 10)
        if lit
    ]


def shift(base, shot):
    votes = Counter(x - y for x in base for y in shot).most_common(2)
    return votes[0][0] if len(votes) == 1 or votes[0][1] > votes[1][1] else None


def tracks(base, frames):
    sky = [{x + shift(base, f) for x in f} - set(base) for f in frames]
    # The slope of any two consecutive detections is integral.
    candidates = {
        (a - i * (b - a), b - a)
        for i in range(len(sky) - 1)
        for a in sky[i]
        for b in sky[i + 1]
        if a != b
    }
    return sorted(
        (x, v) for x, v in candidates if sum(x + i * v not in f for i, f in enumerate(sky)) <= 1
    )


def periods(dips):
    # The endpoints can each be outliers. Enumerate the possible spans and count of steps.
    seen = set(dips)
    candidates = set()
    for lo in dips[:2]:
        for hi in dips[-2:]:
            for steps in [len(dips) - 2, len(dips) - 1, len(dips)]:
                gap, rem = divmod(hi - lo, steps)
                if rem or gap < 2:
                    continue
                grid = set(range(lo, hi + 1, gap))
                if len(grid - seen) <= 1 and len(seen - grid) <= 1 and len(grid & seen) >= 6:
                    candidates.add((lo % gap, gap))
    return sorted(candidates)


def can_reach(a, b):
    return b[0] - a[0] > abs(b[1] - a[1])


def optimum(slots, budget, eligible):
    # A frontier for each possible last pointing: spent -> (science, exposures).
    ends = {}
    for i in eligible:
        _, _, cost, value = slots[i]
        options = {cost: (value, [i])} if cost <= budget else {}
        for j, states in ends.items():
            if not can_reach(slots[j], slots[i]):
                continue
            for spent, (score, ids) in states.items():
                total = spent + cost
                if total <= budget and score + value > options.get(total, (-1,))[0]:
                    options[total] = (score + value, ids + [i])
        ends[i] = options
    return max((entry for states in ends.values() for entry in states.values()), default=(0, []))


def scan(xs, width, rng):
    return [
        [v, v + 1, v - 1, v, 80 + rng.randrange(100)]
        for v in [rng.randint(12, 20) if x in xs else rng.randint(1, 6) for x in range(width)]
    ]


def make_sky(rng, first=False, slow=False):
    for _ in range(10000):
        base = [5, 12, 37, 46, 53, 71] if first else sorted(rng.sample(range(6, 75), 7))
        if any(b - a < 2 for a, b in zip(base, base[1:])):
            continue
        n = 7 if first else rng.randrange(6, 10)
        step = 3 if first else rng.choice([1, -1] if slow else [1, 2, 3, 4, -1, -2, -3])
        x = 15 if first else rng.randrange(10, 37) + (n - 1) * max(-step, 0)
        if set(base) & {x + step * i for i in range(n)}:
            continue
        frames = []
        absent = 2 if first else rng.randrange(n + 1)
        for i in range(n):
            offset = [2, -3, 1, 4, -2, 0, 3][i] if first else rng.randint(-4, 4)
            stars = set(base)
            stars.discard(base[i % len(base)])
            if i != absent:
                stars.add(x + step * i)
            stars.add(rng.randrange(8, 76))
            row = sorted(v + offset for v in stars)
            if any(b - a < 2 for a, b in zip(row, row[1:])) or shift(base, row) != -offset:
                break
            frames.append(row)
        if len(frames) == n and tracks(base, frames) == [(x, step)]:
            return base, frames, [x, step]
    raise ValueError("No clear track")


def make_clock(rng, i):
    if i == 0:
        return [2, 7, 12, 16, 22, 27, 32], [2, 5]
    while True:
        gap = rng.randrange(3, 29)
        phase = rng.randrange(gap)
        dips = list(range(phase, phase + gap * rng.randrange(7, 18), gap))
        if i % 4:
            dips.pop(rng.randrange(1, len(dips) - 1))
        if i % 4 != 2:
            dips = sorted(set(dips + [rng.randrange(dips[-1] + gap * 3)]))
        if periods(dips) == [(phase, gap)]:
            return dips, [phase, gap]


def shot_case(slots, budget, sky=None, clock=None):
    eligible = list(range(len(slots)))
    args = []
    info = {}
    if sky:
        base, frames, (x, v) = sky
        dips, (phase, gap) = clock
        args = [base, frames, dips]
        eligible = [
            i for i, (t, p, *_) in enumerate(slots) if t % gap == phase and abs(x + v * t - p) <= 2
        ]
        info = {"track": [x, v], "period": [phase, gap]}
    if sky:
        # The tracking speed is exactly one pixel per tick. Each reset
        # consumes at least one of the four pixels of pointing tolerance.
        # That bounds a watch at five shots, so enumerate feasible chains
        # as an independent oracle for the player's dynamic program.
        def visit(chain, left, total, largest):
            yield total - largest, chain
            for j in eligible:
                _, _, c, v = slots[j]
                if c > left or (chain and not can_reach(slots[chain[-1]], slots[j])):
                    continue
                yield from visit(chain + [j], left - c, total + v, max(v, largest))

        score, ids = max(visit([], budget, 0, 0))
    else:
        score, ids = optimum(slots, budget, eligible)
    return dict(args=args + [slots, budget], expected=ids, score=score, eligible=eligible, **info)


def cases():
    rng = Random(92161)
    sets = [[] for _ in HOOKS]

    def add(i, args, expected, **info):
        sets[i].append(dict(args=args, expected=expected, **info))

    for readings in [
        [12, 11, 240, 13, 12, 90, 14],
        [9, 10, 10, 11, 30, 30],
        [9, 10, 10, 30, 30, 30],
        [3, 4],
        [51],
    ] + [[rng.randrange(31) for _ in range(5 + rng.randrange(60))] for _ in range(15)]:
        add(0, [readings], brightness(readings))
    for row in [
        [2, 10, 14, 14, 7, 3, 15, 6, 12, 18, 13, 7, 4, 11],
        [12, 10, 2, 8, 9],
        [3, 6],
        [10],
        [9, 10, 9, 9, 12, 18, 18],
    ] + [[rng.randrange(2, 19) for _ in range(3 + rng.randrange(40))] for _ in range(13)]:
        pixels = [[v + 1, v, v - 1, rng.randint(42, 150), v] for v in row]
        add(1, [pixels], peaks(pixels), row=row)
    add(2, [[17, 35, 62, 91, 70, 48], [42, 74, 29, 56, 85, 11]], 6)
    for i in range(17):
        ns = rng.sample(range(6, 150), 9 + i)
        d = rng.randint(-18, 6)
        base, shot = ns[1:], [x - d for x in ns[:-1]]
        assert shift(base, shot) == d
        add(2, [base, shot], d)
    for i in range(16):
        base, frames, target = make_sky(rng, i == 0)
        add(3, [base, frames], target, shifts=[shift(base, f) for f in frames])
    for i in range(20):
        dips, pair = make_clock(rng, i)
        add(4, [dips], pair)
    sets[5].append(
        shot_case(
            [
                [1, 3, 2, 5],
                [3, 8, 1, 6],
                [5, 4, 2, 10],
                [7, 6, 1, 8],
                [9, 4, 3, 12],
                [12, 2, 2, 7],
                [14, 8, 3, 14],
                [17, 3, 2, 8],
            ],
            7,
        )
    )
    for n in [1, 3, 4, 5, 6, 7, 8, 10, 14, 16, 20, 25, 32, 40, 48, 60, 64]:
        times = sorted(rng.sample(range(n * 3), n))
        sets[5].append(
            shot_case(
                [[t, rng.randint(1, 15), rng.randint(1, 8), rng.randint(1, 23)] for t in times],
                min(80, n + 1),
            )
        )
    for attempt in range(300):
        i = len(sets[6])
        if i == 15:
            break
        sky = make_sky(rng, slow=True)
        clock = make_clock(rng, i)
        if not i:
            # Keep raw sensor peaks separated, even when the dot grazes a star.
            sky = (
                [4, 10, 33, 41, 58, 72],
                [
                    [v + d for v in [4, 10, 20 + j if j != 2 else 15, 33, 41, 58, 72]]
                    for j, d in enumerate([1, 0, -2, 3, 2, -1])
                ],
                [20, 1],
            )
        x, v = sky[2]
        phase, gap = clock[1]
        times = sorted(
            {phase + k * gap for k in range(5, 13 + i)} | {phase + 7 * gap + 1, phase + 9 * gap - 1}
        )
        slots = [
            [t, x + v * t + rng.choice([-2, -1, 0, 1, 2, 5]), rng.randint(1, 6), rng.randint(3, 16)]
            for t in times
        ]
        if not i:
            slots = [
                [t, 20 + t + offset, cost, value]
                for t, offset, cost, value in [
                    (12, 1, 2, 5),
                    (15, 0, 1, 18),
                    (17, -2, 2, 7),
                    (22, 0, 2, 8),
                    (27, 4, 1, 22),
                    (32, -1, 3, 13),
                    (37, 1, 1, 36),
                    (42, -2, 2, 10),
                    (47, -2, 1, 9),
                ]
            ]
        # Bright, expensive shots are tempting but fragile if hit by a flare.
        if i and i % 2 == 0:
            lure = rng.choice(slots)
            lure[1] = x + v * lure[0]
            lure[2:] = [6 + i, 90]
        test = shot_case(slots, 7 + i, sky, clock)
        if len(test["expected"]) >= 3 and test["score"] > 0:
            sets[6].append(test)
    assert len(sets[6]) == 15
    return sets


SETS = cases()


def practice_cases():
    # No special solution functions. Each rehearsal runs the same code as its
    # full observation, on a single exposure with the next constraint absent.
    watch = SETS[6][0].copy()
    watch["score"], watch["expected"] = optimum(*watch["args"][-2:], watch["eligible"])
    base = [4, 12, 38, 51, 70]
    frames = [sorted(base + [17 + k * 3]) for k in range(5)]
    trial = dict(args=[base, frames], expected=[17, 3], shifts=[0] * 5)
    return {
        i: dict(case, practice=True)
        for i, case in {
            0: SETS[0][0],
            3: trial,
            4: dict(args=[[2, 7, 12, 22, 27, 32]], expected=[2, 5]),
            5: shot_case([[1, 3, 2, 5], [4, 3, 2, 6], [7, 3, 3, 9]], 4),
            6: watch,
        }.items()
    }


PRACTICE = practice_cases()


def verdict(case, answer):
    target = case["expected"]
    if isinstance(target, int):
        return type(answer) is int and answer == target
    if not isinstance(answer, list) or not all(type(v) is int for v in answer):
        return False
    if "score" not in case:
        return answer == target
    slots, budget = case["args"][-2:]
    if len(answer) > len(slots) or not set(answer) <= set(case["eligible"]):
        return False
    values = [slots[i][3] for i in answer]
    score = sum(values) - (max(values, default=0) if "track" in case and not case.get("practice") else 0)
    return (
        all(i < j and can_reach(slots[i], slots[j]) for i, j in zip(answer, answer[1:]))
        and sum(slots[i][2] for i in answer) <= budget
        and score == case["score"]
    )
