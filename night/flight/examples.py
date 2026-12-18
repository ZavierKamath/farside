"""One player's flight computer, as typed during the recording."""

TRIM = """def trim(lane, command, wind):
    lane += command
    if not 0 <= lane < len(wind):
        return -1
    if wind[lane] == 9:
        return -1
    print("lane", lane, "push", wind[lane])
    lane += wind[lane]
    return lane if 0 <= lane < len(wind) else -1
"""

FORECAST = """def forecast(n, fronts):
    change = [0] * (n + 1)
    for first, last, push in fronts:
        change[first] += push
        change[last + 1] -= push

    wind = []
    total = 0
    for delta in change[:n]:
        total += delta
        wind.append(max(-2, min(2, total)))
    return wind
"""

ROUTE = """def route(start, wind, gates):
    @cache
    def best(i, lane):
        if i == len(wind):
            return 0, []
        win = (inf, [])
        for cmd in (0, -1, 1):
            end = trim(lane, cmd, wind[i])
            if end < 0 or gates[i] not in (-1, end):
                continue
            cost, path = best(i + 1, end)
            cost += abs(cmd)
            if cost < win[0]:
                win = cost, [cmd] + path
        return win

    return best(0, start)[1]
"""

SHUTTER = """from collections import deque


def shutter(offsets, limit):
    low, high = deque(), deque()
    left = 0
    best = [0, 0]
    for right, x in enumerate(offsets):
        while low and low[-1] > x:
            low.pop()
        while high and high[-1] < x:
            high.pop()
        low.append(x)
        high.append(x)

        while high[0] - low[0] > limit:
            if low[0] == offsets[left]:
                low.popleft()
            if high[0] == offsets[left]:
                high.popleft()
            left += 1
        if right - left > best[1] - best[0]:
            best = [left, right]
    return best
"""

BASIN = """def basin(image):
    if not image:
        return []
    h, w = len(image), len(image[0])
    dark = {(r, c) for r in range(h)
            for c in range(w) if image[r][c]}
    best = []
    for seed in sorted(dark):
        if seed not in dark:
            continue
        dark.remove(seed)
        stack = [seed]
        patch = []
        edge = False
        while stack:
            r, c = stack.pop()
            patch.append(r * w + c)
            if r in (0, h - 1) or c in (0, w - 1):
                edge = True
            for p in ((r - 1, c), (r + 1, c),
                      (r, c - 1), (r, c + 1)):
                if p in dark:
                    dark.remove(p)
                    stack.append(p)
        if not edge and len(patch) > len(best):
            best = patch
    return sorted(best)
"""

SURVEY = """from functools import cache
from math import inf
from air import trim


def moves(row, lane, fuel, prev):
    for cmd in (0, -1, 1):
        if cmd and (prev or not fuel):
            continue
        end = trim(lane, cmd, row)
        if end >= 0:
            yield cmd, end, fuel - abs(cmd)


def planner(wind, light):
    @cache
    def best(i, lane, fuel, prev):
        if i == len(wind):
            return 0, []
        win = (-inf, [])
        options = moves(wind[i], lane, fuel, prev)
        for cmd, end, left in options:
            score, path = best(i+1, end, left, cmd)
            score += light[i][end]
            if score > win[0]:
                win = score, [cmd] + path
        return win

    return best


def survey(start, wind, light, fuel):
    best = planner(wind, light)
    return best(0, start, fuel, 0)[1]
"""

GREEDY = """def pilot(start, wind, light, fuel, gust):
    return survey(start, wind, light, fuel)
"""

PILOT = """def pilot(start, wind, light, fuel, gust):
    recover = planner(wind, light)

    @cache
    def best(i, lane, fuel, prev):
        if i == len(wind):
            return 0, []
        win = (-inf, [])
        options = moves(wind[i], lane, fuel, prev)
        for cmd, end, left in options:
            score, path = best(i+1, end, left, cmd)
            score += light[i][end]
            if gust[i]:
                drift = end + gust[i]
                if not 0 <= drift < len(wind[i]):
                    continue
                safe, _ = recover(i+1, drift,
                                  left, cmd)
                safe += light[i][drift]
                score = min(score, safe)
            if score > win[0]:
                win = score, [cmd] + path
        return win

    score, path = best(0, start, fuel, 0)
    print("guaranteed light", score)
    return path
"""


def project(i):
    if i == 0:
        return {"main.py": TRIM}

    quiet = TRIM.replace('    print("lane", lane, "push", wind[lane])\n', "")
    files = {"air.py": quiet + "\n\n" + FORECAST}
    main = "from air import trim, forecast\n"
    if i >= 2:
        imports = "from functools import cache\nfrom math import inf\n"
        main = imports + main + "\n\n" + ROUTE
    if i >= 3:
        files["camera.py"] = SHUTTER
        if i >= 4:
            files["camera.py"] += "\n\n" + BASIN
        camera = "shutter, basin" if i >= 4 else "shutter"
        main = f"from camera import {camera}\n" + main
    if i >= 5:
        files["survey.py"] = SURVEY
        main = "from survey import survey, planner, moves\n" + main
    if i >= 6:
        main += "\n\n" + PILOT
    files["main.py"] = main
    return files
