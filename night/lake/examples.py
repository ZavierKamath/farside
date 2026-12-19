"""One player's Python files at each step of The First Skip."""

DEPTH = """def depth(floor, surface):
    return max(0, surface - floor)
"""

GAUGE = """def gauge(profile, water):
    low = min(profile)
    high = low + water + 1
    while high - low > 1:
        mid = (low + high) // 2
        used = sum(depth(f, mid) for f in profile)
        if used <= water:
            low = mid
        else:
            high = mid
    return low
"""

SILL = """from heapq import heappush, heappop


def sill(ground):
    h, w = len(ground), len(ground[0])
    level = [-1] * (h * w)
    rim = []

    def enter(r, c, mark):
        if not (0 <= r < h and 0 <= c < w):
            return
        i = r * w + c
        if level[i] == -1:
            level[i] = max(mark, ground[r][c])
            heappush(rim, (level[i], r, c))

    for r in range(h):
        enter(r, 0, 0)
        enter(r, w - 1, 0)
    for c in range(w):
        enter(0, c, 0)
        enter(h - 1, c, 0)

    while rim:
        mark, r, c = heappop(rim)
        enter(r + 1, c, mark)
        enter(r - 1, c, mark)
        enter(r, c + 1, mark)
        enter(r, c - 1, mark)
    return level
"""

SOUNDINGS = """def soundings(ground, marks):
    floors = [f for row in ground for f in row]
    events = [(f, 1) for f in floors]
    events += [(s, -1) for s in sill(ground)]
    events.sort(reverse=True)

    last = wet = total = 0
    result = [0] * len(marks)
    for mark, i in sorted((m, i) for i, m in enumerate(marks)):
        while events and events[-1][0] <= mark:
            height, change = events.pop()
            total += wet * (height - last)
            wet += change
            last = height
        result[i] = total + wet * (mark - last)
    return result
"""

LANDING = """def landing(depths, minimum):
    height = [0] * len(depths[0])
    best, area = [], 0
    for r, row in enumerate(depths):
        for c, d in enumerate(row):
            height[c] = height[c] + 1 if d >= minimum else 0

        stack = []
        for c, h in enumerate(height + [0]):
            left = c
            while stack and stack[-1][1] > h:
                left, tall = stack.pop()
                size = tall * (c - left)
                box = [r - tall + 1, left, r, c - 1]
                if size > area or (size == area and box < best):
                    best, area = box, size
            stack.append((left, h))
    return best
"""

TERRACE = """def terrace(parent, cost, gain, budget):
    children = [[] for _ in parent]
    for i in range(1, len(parent)):
        children[parent[i]].append(i)

    def open_gate(i):
        plans = {cost[i]: (gain[i], [i])}
        for child in children[i]:
            merged = plans.copy()
            options = open_gate(child)
            for a, (x, gates) in plans.items():
                for b, (y, more) in options.items():
                    if a + b <= budget:
                        old = merged.get(a + b, (0, []))
                        merged[a + b] = max(old, (x + y, gates + more))
            plans = merged
        return plans

    if cost[0] > budget:
        return []
    score, gates = max(open_gate(0).values())
    return sorted(gates)
"""

GARDEN = """def garden(parent, cost, gain, budget, crews):
    children = [[] for _ in parent]
    for i in range(1, len(parent)):
        children[parent[i]].append(i)

    def open_gate(i):
        # Count only the watches below this gate for now.
        plans = {(cost[i], 0): (gain[i], [i])}
        for child in children[i]:
            merged = plans.copy()
            options = open_gate(child)
            for (a, s), (x, gates) in plans.items():
                for (b, t), (y, more) in options.items():
                    key = a + b, s + t
                    if a + b <= budget and s + t <= crews:
                        old = merged.get(key, (0, []))
                        merged[key] = max(old, (x + y, gates + more))
            plans = merged

        # No open child means we watch this gate itself.
        return {(a, max(1, s)): plan
                for (a, s), plan in plans.items()}

    if not crews or cost[0] > budget:
        return []
    score, gates = max(open_gate(0).values())
    print("squares", score, "gates", sorted(gates))
    return sorted(gates)
"""

GREEDY = """def garden(parent, cost, gain, budget, crews):
    gates, tips = set(), set()
    while True:
        choices = [i for i, p in enumerate(parent)
                   if i not in gates and cost[i] <= budget
                   and (i == 0 or p in gates)
                   and (p in tips or len(tips) < crews)]
        if not choices:
            break
        i = max(choices, key=lambda k: gain[k])
        print("open", i, "gain", gain[i])
        gates.add(i)
        tips.discard(parent[i])
        tips.add(i)
        budget -= cost[i]
    return sorted(gates)
"""


def project(i):
    if i == 0:
        return {"main.py": DEPTH}
    if i == 1:
        return {"main.py": DEPTH + "\n\n" + GAUGE}

    files = {"water.py": DEPTH + "\n\n" + GAUGE}
    main = "from water import depth, gauge\n"
    if i < 4:
        main += SILL
        if i == 3:
            main += "\n\n" + SOUNDINGS
    else:
        files["basalt.py"] = SILL + "\n\n" + SOUNDINGS
        main += "from basalt import sill, soundings\n"
        if i == 4:
            main += "\n\n" + LANDING
        else:
            files["runway.py"] = LANDING
            main += "from runway import landing\n"
            if i == 5:
                main += "\n\n" + TERRACE
            else:
                files["gates.py"] = TERRACE
                main += "from gates import terrace\n\n\n" + GARDEN
    files["main.py"] = main
    return files
