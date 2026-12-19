"""Reference measurements, independent gate optimizer and reproducible calls."""

import json
from bisect import bisect_left
from functools import cache
from heapq import heapify, heappop, heappush
from importlib.resources import files
from itertools import accumulate, chain
from random import Random

_SPEC = json.loads(files(__package__).joinpath("spec.json").read_text(encoding="utf-8"))
SURVEY = _SPEC["survey"]
HOOKS = [job["name"] for job in _SPEC["jobs"]]
ARGS = [job["args"] for job in _SPEC["jobs"]]


def depth(floor, surface):
    return max(0, surface - floor)


def gauge(profile, water):
    floors = sorted(profile)
    # Raise all active columns until the next one joins them.
    mark = floors[0]
    for width, height in enumerate(floors[1:], 1):
        layer = (height - mark) * width
        if layer > water:
            return mark + water // width
        water -= layer
        mark = height
    return mark + water // len(floors)


def sill(ground):
    rows, cols = len(ground), len(ground[0])
    floors = list(chain.from_iterable(ground))
    levels = [-1] * len(floors)
    queue = []
    for i, floor in enumerate(floors):
        r, c = divmod(i, cols)
        if r in (0, rows - 1) or c in (0, cols - 1):
            levels[i] = floor
            queue.append((floor, i))
    heapify(queue)
    while queue:
        height, i = heappop(queue)
        for j in (i - cols, i + cols, i - 1, i + 1):
            # Both cells at any row wrap are already on the rim.
            if 0 <= j < len(levels) and levels[j] == -1:
                levels[j] = max(height, floors[j])
                heappush(queue, (levels[j], j))
    return levels


def soundings(ground, marks):
    # A column contributes (mark - floor)+ minus (mark - escape)+.
    def volumes(heights):
        heights = sorted(heights)
        prefix = list(accumulate(heights, initial=0))
        for mark in marks:
            count = bisect_left(heights, mark)
            yield count * mark - prefix[count]

    filled = volumes(chain.from_iterable(ground))
    lost = volumes(sill(ground))
    return [a - b for a, b in zip(filled, lost)]


def area(box):
    if not box:
        return 0
    top, left, bottom, right = box
    return (bottom - top + 1) * (right - left + 1)


def landing(depths, minimum):
    width = len(depths[0])
    top, left, right = [0] * width, [0] * width, [width] * width
    best = []
    for r, row in enumerate(depths):
        start = 0
        for c, d in enumerate(row):
            if d < minimum:
                top[c], left[c], right[c] = r + 1, 0, width
                start = c + 1
            else:
                left[c] = max(start, left[c])
        end = width
        for c in reversed(range(width)):
            if row[c] < minimum:
                end = c
                continue
            right[c] = min(right[c], end)
            box = [top[c], left[c], r, right[c] - 1]
            if area(box) > area(best) or (area(box) == area(best) and box < best):
                best = box
    return best


def _plan(parent, cost, gain, budget, crews=None):
    """In preorder, declining a gate skips its whole subtree.

    fresh means this gate's parent is still a tip. Its first open child
    inherits that watch. Only a sibling can inherit it after a skip.
    """
    children = [[] for _ in parent]
    for i in range(1, len(parent)):
        children[parent[i]].append(i)
    order, after = [], {}

    def visit(i):
        order.append(i)
        for child in children[i]:
            visit(child)
        after[i] = len(order)

    visit(0)

    @cache
    def solve(k, left, watches, fresh):
        if k == len(order):
            return 0, 0
        i = order[k]
        j = after[i]
        sibling = j < len(order) and parent[order[j]] == parent[i]
        best = solve(j, left, watches, fresh and sibling)
        extra = int(crews is not None and not fresh)
        if cost[i] <= left and extra <= watches:
            score, bits = solve(k + 1, left - cost[i], watches - extra, bool(children[i]))
            if gain[i] + score > best[0]:
                best = gain[i] + score, bits | (1 << i)
        return best

    score, mask = solve(0, budget, crews or 0, False)
    solve.cache_clear()
    return score, [i for i in range(len(parent)) if mask & (1 << i)]


def make_case(i, args, practice=False):
    case = {"level": i, "args": args, "practice": practice}
    if i in (5, 6):
        case["score"], case["expected"] = _plan(*args)
    else:
        case["expected"] = (depth, gauge, sill, soundings, landing)[i](*args)
    if i == 3:
        # Playback belongs to this call, not the survey on a different plot.
        case["caps"] = sill(args[0])
    return case


def tips(parent, plan):
    return sorted(set(plan) - {parent[i] for i in plan})


def _plan_error(test, answer):
    parent, cost, gain, budget, *limit = test["args"]
    chosen = set()
    for i in answer:
        if not 0 <= i < len(parent):
            return f"Gate {i} is outside the range 0 to {len(parent) - 1}."
        if i in chosen:
            return f"Gate {i} appears twice. Open each gate at most once."
        chosen.add(i)
    if answer != sorted(answer):
        return "List the open gates in increasing index order."
    for i in answer:
        if i and parent[i] not in chosen:
            return f"Gate {i} needs gate {parent[i]} open first. Your list leaves it closed."
    spent = sum(cost[i] for i in answer)
    if spent > budget:
        return f"Your gates use {spent} units of water. The budget is {budget}."
    ends = tips(parent, answer)
    if limit and len(ends) > limit[0]:
        return (
            f"Your open tips {ends} need {len(ends)} crews. You have {limit[0]}. "
            "Only gates with an open child can hand off their watch."
        )
    total = sum(gain[i] for i in answer)
    if total != test["score"]:
        return (
            f"Your gates use {spent} of {budget} water units and gain {total} squares. "
            f"A plan within the limits gains {test['score']}."
        )
    return ""


def _format_error(i, answer):
    if i < 2:
        if type(answer) is not int:
            return f"{HOOKS[i]} should return one integer."
    elif type(answer) is not list or any(type(v) is not int for v in answer):
        return f"{HOOKS[i]} should return a flat list of integers."
    return ""


def verdict(i, test, answer):
    if _format_error(i, answer):
        return False
    if i >= 5:
        return not _plan_error(test, answer)
    return answer == test["expected"]


def explain(i, test, answer):
    error = _format_error(i, answer)
    if error:
        return error
    args, want = test["args"], test["expected"]
    if i >= 5:
        return _plan_error(test, answer)
    if answer == want:
        return ""
    if i == 0:
        floor, surface = args
        if surface <= floor:
            return (
                f"At mark {surface} the floor at {floor} is dry. "
                f"You returned {answer}. A dry column has depth 0."
            )
        return (
            f"You returned {answer}. Measure from the floor at {floor} "
            f"to the surface at {surface}. That leaves {want} steps of water."
        )
    if i == 1:
        profile, water = args
        if answer < min(profile):
            return (
                f"Your mark {answer} is below the lowest floor at {min(profile)}. "
                "The gauge starts at that floor even with no water."
            )
        used = sum(depth(f, answer) for f in profile)
        if used > water:
            return f"Your mark {answer} needs {used} water units. Only {water} are available."
        needed = sum(depth(f, answer + 1) for f in profile)
        return (
            f"Your mark {answer} uses {used} units. Mark {answer + 1} needs "
            f"{needed}, still within the {water} available."
        )
    if i in (2, 3):
        if len(answer) != len(want):
            unit = "cell in row order" if i == 2 else "mark in input order"
            return f"You returned {len(answer)} values. There should be {len(want)}, one per {unit}."
        k = next(k for k, v in enumerate(answer) if v != want[k])
        if i == 2:
            r, c = divmod(k, len(args[0][0]))
            return (
                f"Cell [{r}, {c}] has floor {args[0][r][c]}. You gave {answer[k]}. "
                f"The lowest path to the rim peaks at {want[k]}."
            )
        return (
            f"At index {k}, mark {args[1][k]} holds {want[k]} water units. "
            f"You returned {answer[k]}. Stop each cell at its own escape height."
        )
    depths, minimum = args
    if not answer:
        return f"Your list is empty. The rectangle {want} has {area(want)} usable squares."
    if len(answer) != 4:
        return "Give four inclusive indices [top, left, bottom, right] or [] if none fit."
    t, l, b, r = answer
    if not (0 <= t <= b < len(depths) and 0 <= l <= r < len(depths[0])):
        return f"Your corners {answer} must run from top left to bottom right inside the grid."
    for y in range(t, b + 1):
        for x in range(l, r + 1):
            if depths[y][x] < minimum:
                return (
                    f"Your rectangle crosses [{y}, {x}] at depth {depths[y][x]}. "
                    f"Every square needs depth {minimum} or more."
                )
    if area(answer) == area(want):
        return f"Both cover {area(want)} squares. On a tie {want} comes before {answer}."
    return f"Your rectangle covers {area(answer)} squares. The rectangle {want} covers {area(want)}."


def _grids(rng):
    yield [[0]]
    yield [[50000, 0, 50000, 1, 50000]]
    yield [[5], [3], [1], [5]]
    yield [[1, 8, 3], [5, 4, 1]]
    yield [[1, 8, 8], [8, 0, 8], [8, 8, 1]]
    yield [[8, 4, 8], [8, 9, 8], [8, 8, 8]]
    yield [[6, 6, 6, 6], [6, 2, 1, 6], [6, 6, 1, 6], [6, 6, 0, 6]]
    yield [[7, 7, 7, 7, 7], [7, 1, 6, 2, 4], [7, 0, 6, 1, 7], [7, 7, 7, 7, 7]]
    yield [[4] * 5 for _ in range(5)]
    for rows, cols in [(3, 9), (7, 4), (8, 11), (17, 23), (11, 13), (21, 33), (32, 16)]:
        yield [[rng.randrange(15) for _ in range(cols)] for _ in range(rows)]
    yield [[50000] * 160] + [[50000] + [0] * 158 + [50000] for _ in range(158)] + [[50000] * 160]
    yield [[rng.randrange(50001) for _ in range(160)] for _ in range(160)]


def _gates(rng):
    # Each fixture includes the crew limit, removed for terrace.
    yield [[-1], [1], [2], 0, 1]
    yield [[-1], [100], [10000], 100, 1]
    yield [[-1], [1], [1], 1, 0]
    yield [[-1, 0, 1], [1, 1, 1], [0, 0, 0], 3, 1]
    yield [[-1, 0, 0], [1, 2, 2], [1, 4, 4], 3, 1]
    yield [[-1, 0, 1], [10, 1, 1], [1, 8, 8], 9, 2]
    yield [[-1, 0, 0, 1, 3], [1, 2, 3, 2, 3], [2, 0, 8, 0, 12], 8, 1]
    yield [[-1, 0, 0, 1, 1, 2, 2], [1] * 7, [1, 3, 1, 2, 9, 10, 1], 7, 2]
    yield [list(range(-1, 79)), [1] * 80, [10000] * 80, 100, 1]
    yield [[-1] + [0] * 79, [1] * 80, list(range(80)), 100, 8]
    for n in (6, 8, 11, 13, 16, 23, 35, 54, 80, 80):
        yield [
            [-1] + [rng.randrange(i) for i in range(1, n)],
            [rng.randint(1, 6) for _ in range(n)],
            [rng.randint(0, 20) for _ in range(n)],
            min(100, 2 * n),
            min(8, 1 + n // 7),
        ]


def _inputs(i):
    rng = Random(508 + i)
    if i == 0:
        yield from [
            [0, 0],
            [0, 1],
            [1, 0],
            [8, 8],
            [3, 8],
            [1, 10**9],
            [10**9, 0],
            [10**9, 10**9],
            [0, 10**9],
        ]
        for _ in range(10):
            yield [rng.randrange(100), rng.randrange(100)]
    elif i == 1:
        yield from [
            [[0], 0],
            [[50000], 10**9],
            [[2, 9, 2], 0],
            [[3, 3, 3], 2],
            [[3, 3, 3], 3],
            [[2, 7, 9], 5],
            [[7, 0, 2], 3],
            [[0, 8, 4, 4], 20],
            [[4, 1, 3], 11],
            [[4, 1, 3], 12],
            [[0, 0, 3, 7], 14],
        ]
        for n in (2, 5, 9, 11, 27, 91, 300, 12000):
            yield [[rng.randrange(50001) for _ in range(n)], rng.randint(1, 10**9)]
    elif i == 2:
        for grid in _grids(rng):
            yield [grid]
    elif i == 3:
        for grid in _grids(rng):
            if len(grid) == 160:
                marks = [rng.randrange(50001) for _ in range(11998)] + [10**9, 50000]
            else:
                marks = [7, 0, 2, 9, 7, 10**9] if len(grid) > 1 else [3]
            yield [grid, marks]
    elif i == 4:
        yield from [
            [[[0]], 1],
            [[[50000]], 50000],
            [[[2, 0, 2]], 2],
            [[[1, 1], [1, 0]], 1],
            [[[0, 1, 1], [1, 1, 0]], 1],
            [[[0, 2], [2, 0]], 2],
            [[[2], [3], [1], [2]], 2],
            [[[1, 2, 1], [2, 2, 2], [1, 2, 1]], 2],
            [[[1] * 160 for _ in range(160)], 1],
        ]
        for n in (3, 5, 7, 11, 14, 19, 24, 31, 48, 160):
            yield [[[rng.randrange(10) for _ in range(n)] for _ in range(n)], 2]
    else:
        for args in _gates(rng):
            yield args[:4] if i == 5 else args


PRACTICE = {}
SETS = []
for _i, _job in enumerate(_SPEC["jobs"]):
    PRACTICE[_i] = make_case(_i, _job["warm"]["args"], practice=True)
    SETS.append([make_case(_i, _job["full"]["args"])])
    SETS[-1].extend(make_case(_i, args) for args in _inputs(_i))
