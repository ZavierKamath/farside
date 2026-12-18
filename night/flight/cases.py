"""Reproducible flight tests, reference plans and playback of the submitted commands."""

from collections import deque
from functools import cache
from itertools import accumulate, chain
from random import Random

HOOKS = ["trim", "forecast", "route", "shutter", "basin", "survey", "pilot"]
ARGS = [
    "lane command wind",
    "n fronts",
    "start wind gates",
    "offsets limit",
    "image",
    "start wind light fuel",
    "start wind light fuel gust",
]


def trim(lane, command, wind):
    entered = lane + command
    if not 0 <= entered < len(wind) or wind[entered] == 9:
        return -1
    end = entered + wind[entered]
    return end if 0 <= end < len(wind) else -1


def forecast(n, fronts):
    changes = [0] * (n + 1)
    for a, b, push in fronts:
        changes[a] += push
        changes[b + 1] -= push
    return [max(-2, min(2, x)) for x in accumulate(changes[:n])]


def shutter(offsets, limit):
    low, high = deque(), deque()
    first = 0
    best = [0, 0]
    for last, x in enumerate(offsets):
        while low and offsets[low[-1]] >= x:
            low.pop()
        while high and offsets[high[-1]] <= x:
            high.pop()
        low.append(last)
        high.append(last)
        while offsets[high[0]] - offsets[low[0]] > limit:
            first = min(low[0], high[0]) + 1
            if low[0] < first:
                low.popleft()
            else:
                high.popleft()
        if last - first > best[1] - best[0]:
            best = [first, last]
    return best


def basin(image):
    h, w = len(image), len(image[0])
    unseen = {i for i, x in enumerate(chain.from_iterable(image)) if x}
    best = []
    for seed in range(h * w):
        if seed not in unseen:
            continue
        unseen.remove(seed)
        patch = [seed]
        edge = False
        for i in patch:
            r, c = divmod(i, w)
            if r in (0, h - 1) or c in (0, w - 1):
                edge = True
            for j in (i - w, i + w, i - 1 if c else -1, i + 1 if c + 1 < w else -1):
                if j in unseen:
                    unseen.remove(j)
                    patch.append(j)
        if not edge and len(patch) > len(best):
            best = patch
    return sorted(best)


def route(start, wind, gates):
    # Keep the cheapest prefix for each reachable landing lane.
    states = {start: (0, [])}
    for row, gate in zip(wind, gates):
        after = {}
        for lane, (cost, prefix) in states.items():
            for cmd in (0, -1, 1):
                end = trim(lane, cmd, row)
                if end < 0 or gate not in (-1, end):
                    continue
                if end not in after or cost + abs(cmd) < after[end][0]:
                    after[end] = cost + abs(cmd), prefix + [cmd]
        states = after
    return min(states.values(), default=None)


def _moves(row, lane, fuel, settling):
    for cmd in (0,) if settling or not fuel else (0, -1, 1):
        end = trim(lane, cmd, row)
        if end >= 0:
            yield cmd, end, fuel - abs(cmd)


def _planner(wind, light, gust=None):
    """Only the ordinary branch supplies commands. Both branches constrain the score."""

    @cache
    def best(i, lane, fuel, settling, exposed=False):
        if i == len(wind):
            return 0, []
        winner = None
        for cmd, end, left in _moves(wind[i], lane, fuel, settling):
            normal = best(i + 1, end, left, bool(cmd), exposed)
            if normal is None:
                continue
            value = light[i][end] + normal[0]
            if exposed and gust[i]:
                drift = end + gust[i]
                if not 0 <= drift < len(wind[i]):
                    continue
                backup = best(i + 1, drift, left, bool(cmd), False)
                if backup is None:
                    continue
                value = min(value, light[i][drift] + backup[0])
            if winner is None or value > winner[0]:
                winner = value, [cmd] + normal[1]
        return winner

    return best


def _case(level, args):
    case = {"level": level, "args": args}
    if level in (2, 5, 6):
        if level == 2:
            plan = route(*args)
        else:
            start, wind, light, fuel, *gust = args
            plan = _planner(wind, light, *gust)(0, start, fuel, False, level == 6)
        if plan is None:
            return None
        case["score"], case["expected"] = plan
    else:
        case["expected"] = {0: trim, 1: forecast, 3: shutter, 4: basin}[level](*args)
    return case


def _sky(rng, level, n, lanes, fuel):
    """Draw short weather systems. Discard skies with no complete flight."""
    for _ in range(100):
        start = rng.randrange(lanes)
        wind = [
            [rng.choice([0] * 10 + [-1, -1, 1, 1, -2, 2, 9]) for _ in range(lanes)]
            for _ in range(n)
        ]
        args = [start, wind]
        if level == 2:
            # Place the gates along a real flight, then minimize its pulse count.
            gates = []
            lane = start
            for row in wind:
                landings = [trim(lane, c, row) for c in (0, -1, 1)]
                if max(landings) < 0:
                    row[lane] = 0
                    landings = [lane]
                lane = rng.choice([x for x in landings if x >= 0])
                gates.append(lane if rng.random() < 0.35 else -1)
            args.append(gates)
        else:
            light = [[rng.randint(1, 12) for _ in row] for row in wind]
            args.extend([light, fuel])
            if level == 6:
                args.append([rng.choice([0, 0, -1, 1]) for _ in wind])
        case = _case(level, args)
        if case:
            return case
    raise ValueError("No safe flight")


def _image(*rows):
    return [list(map(int, row)) for row in rows]


def cases():
    rng = Random(24601)
    sets = [[] for _ in HOOKS]

    def add(level, *args):
        sets[level].append(_case(level, list(args)))

    for args in [
        (1, -1, [2, 0, 0]),
        (0, -1, [1, 0, 0]),
        (1, 1, [0, 0, 9]),
        (2, 1, [0, 0, -1]),
        (1, 0, [0, -2, 0]),
        (0, 1, [0, 2, 0]),
        (2, 0, [9, 1, -2]),
        (1, -1, [1, 9, 0]),
        (1, 1, [0, 9, 0]),
        (1, 0, [0, 0, 0]),
    ]:
        add(0, *args)
    for _ in range(10):
        lanes = rng.randint(3, 7)
        add(
            0,
            rng.randrange(lanes),
            rng.randint(-1, 1),
            [rng.choice([-2, -1, 0, 1, 2, 9]) for _ in range(lanes)],
        )

    add(1, 7, [[0, 3, 2], [2, 5, 1], [3, 4, -2], [6, 6, -1]])
    add(1, 4, [])
    add(1, 1, [[0, 0, -2], [0, 0, -1], [0, 0, 2]])
    add(1, 5, [[4, 4, 1], [0, 0, -1]])
    add(1, 6, [[0, 5, 2], [0, 5, 2], [1, 4, -2], [2, 3, -1]])
    for n in [2, 3, 4, 6, 8, 9, 12, 15, 24, 36, 65, 120, 10000]:
        fronts = []
        for _ in range(12000 if n == 10000 else n + 2):
            a, b = sorted([rng.randrange(n), rng.randrange(n)])
            fronts.append([a, b, rng.choice([-2, -1, 1, 2])])
        add(1, n, fronts)

    add(
        2,
        1,
        [
            [-1, 1, 9, 1],
            [0, 0, 1, 0],
            [1, 0, 1, 9],
            [-1, 9, 0, -1],
            [0, -1, 9, 0],
            [1, 1, -1, 0],
            [1, 1, 0, 9],
            [1, 0, -1, 1],
            [0, -1, 0, 0],
        ],
        [-1, -1, 3, -1, -1, 3, -1, -1, 0],
    )
    add(2, 0, [[0, 0, 0]], [-1])
    add(2, 1, [[0, 9, 0]], [-1])
    add(2, 0, [[0, 0, 0], [0, 0, 0]], [-1, 2])
    add(2, 1, [[0, -1, 0], [1, 0, 0]], [0, 1])
    add(2, 1, [[0, 0, 0], [0, 0, 0], [9, 9, 0]], [-1, -1, -1])

    add(3, [8, 5, 6, 4, 5, 9, 8, 7, 9], 2)
    add(3, [-3], 0)
    add(3, [-2, 2, -2, 2], 3)
    add(3, [3, 3, 4, 4, -1, -1], 0)
    add(3, [1, 1, 2, 1, 3, 3, 3, 2], 1)
    add(3, [-4, 1, 1, -4, 1], 5)
    for n in [4, 5, 7, 9, 11, 15, 22, 30, 52, 93, 230]:
        add(3, [rng.randint(-8, 8) for _ in range(n)], rng.randrange(10))
    add(3, [rng.randint(-8, 8) for _ in range(16000)], 16)

    for rows in [
        ("110000000", "111000010", "011011000", "010111010", "000110010", "000000000"),
        ("0",),
        ("11111",),
        ("010", "111", "010"),
        ("000", "010", "000"),
        ("10000", "01000", "00110", "00000"),
        ("0000000", "0110010", "0000010", "0000000"),
        ("000000", "011110", "010010", "011110", "000000"),
        ("00000", "01110", "00010", "00010"),
    ]:
        add(4, _image(*rows))
    for h, w in [(4, 7), (6, 5), (7, 9), (9, 13), (16, 8), (13, 21), (27, 29), (42, 30)]:
        add(4, [[int(rng.random() < 0.4) for _ in range(w)] for _ in range(h)])
    add(4, [[int(0 < i < 63 and 0 < j < 63) for j in range(64)] for i in range(64)])

    add(
        5,
        1,
        [
            [1, 0, 0, 0],
            [0, 0, 1, 1],
            [0, 0, 0, 9],
            [1, 1, 0, 0],
            [0, 0, 0, 0],
            [9, 0, 0, 0],
            [-1, 0, 1, 0],
            [1, 9, 0, -1],
            [0, 0, 1, 1],
        ],
        [
            [8, 5, 4, 6],
            [4, 7, 3, 3],
            [5, 3, 5, 7],
            [7, 9, 3, 6],
            [2, 4, 8, 7],
            [3, 5, 7, 3],
            [4, 4, 7, 5],
            [4, 7, 3, 5],
            [2, 9, 5, 3],
        ],
        3,
    )
    add(5, 1, [[0, 0, 0]], [[8, 2, 8]], 1)
    add(5, 1, [[0, -1, 0], [2, 9, 0]], [[3, 6, 9], [9, 6, 3]], 0)
    add(5, 0, [[0, 0, 0], [0, 0, 0]], [[1, 2, 3], [1, 2, 12]], 2)
    add(5, 1, [[0, 0, 0], [9, 0, 9]], [[12, 1, 12], [2, 1, 2]], 1)
    add(5, 1, [[0, 0, 0], [0, 0, 0]], [[2, 8, 4], [2, 8, 5]], 2)

    add(
        6,
        1,
        [
            [0, 1, 0, 0],
            [0, -1, 0, 9],
            [0, 0, 0, -1],
            [-1, 0, 0, 9],
            [0, 0, -1, 0],
            [0, 1, 1, -1],
            [0, 1, 0, 0],
            [9, 0, 0, 0],
            [-1, 0, -1, 1],
        ],
        [
            [6, 3, 7, 8],
            [6, 7, 6, 3],
            [8, 9, 2, 5],
            [6, 6, 8, 7],
            [4, 3, 5, 9],
            [2, 5, 9, 9],
            [8, 2, 2, 6],
            [6, 5, 3, 4],
            [2, 2, 8, 9],
        ],
        3,
        [0, -1, 0, -1, 0, 1, 0, -1, 0],
    )
    add(6, 1, [[0, 0, 0]], [[9, 3, 9]], 1, [1])
    add(6, 1, [[0, 0, 0]], [[8, 3, 2]], 1, [0])
    add(6, 1, [[0, 0, 0], [0, 0, 0]], [[2, 3, 4], [5, 6, 7]], 0, [-1, 1])
    add(6, 1, [[0, 0, 0], [9, 0, 0]], [[9, 5, 1], [8, 2, 9]], 1, [-1, 0])
    add(6, 1, [[0, 0, 0], [0, 0, 0]], [[9, 7, 1], [9, 2, 8]], 1, [1, 0])

    for level, maximum in [(2, (90, 7, 0)), (5, (80, 7, 24)), (6, (48, 6, 16))]:
        for n in [3, 4, 5, 6, 7, 8, 9, 10, 12, 16, 24]:
            sets[level].append(_sky(rng, level, n, rng.randint(3, 6), 1 + n // 3))
        sets[level].append(_sky(rng, level, *maximum))
    return sets


SETS = cases()


def practice_cases():
    calm = [[0, 0, 0] for _ in range(3)]
    start, wind, light, fuel, gust = SETS[6][0]["args"]
    return {
        level: dict(_case(level, args), practice=True)
        for level, args in enumerate(
            [
                [1, 0, [0, 1, 0]],
                [5, [[1, 3, -1]]],
                [1, calm, [-1, 0, 1]],
                [[2, 2, 4, 4, 4, 3], 0],
                [_image("00000", "01100", "00100", "00000")],
                [1, calm, [[2, 1, 0], [6, 2, 0], [0, 3, 1]], 1],
                [start, wind, light, fuel, [0] * len(gust)],
            ]
        )
    }


PRACTICE = practice_cases()


def _step(lane, cmd, row):
    entered = lane + cmd
    step = f"Lane {lane} {cmd:+d} = {entered}."
    if not 0 <= entered < len(row):
        return f"{step} Outside lanes 0–{len(row) - 1} before wind."
    push = row[entered]
    if push == 9:
        return f"{step} Lane {entered} has a storm (9)."
    end = entered + push
    step += f" Wind gives {entered} {push:+d} = {end}."
    if not 0 <= end < len(row):
        return f"{step} Outside lanes 0–{len(row) - 1}."
    return step


def _blocked(wind, start, lane, fuel, settling):
    """On a lost branch, locate the first column no recovery can cross."""
    states = {(lane, fuel, settling)}
    for i in range(start, len(wind)):
        states = {
            (end, left, bool(cmd)) for state in states for cmd, end, left in _moves(wind[i], *state)
        }
        if not states:
            return i


def _evaluate(level, case, answer):
    start, wind, *rest = case["args"]
    n = len(wind)
    path = []
    result = {
        "path": path,
        "crash": None,
        "score": None,
        "worst": None,
        "recovery": [],
        "commands": [],
    }

    def fail(i, message):
        result["crash"] = i
        # A failed gust can be discovered after the ordinary path is complete.
        result["path"] = path[: i + 1]
        return result, f"Column {i}. {message}"

    if not isinstance(answer, list):
        return result, f"Return a list of {n} commands."
    lane = start
    spent = 0
    total = 0
    for i, row in enumerate(wind):
        if i == len(answer):
            return fail(i, f"Missing command. Got {i} for {n} columns.")
        cmd = answer[i]
        if type(cmd) is not int or cmd not in (-1, 0, 1):
            return fail(i, "Commands must be integers −1, 0 or 1.")
        spent += abs(cmd)
        if level != 2 and cmd:
            if i and answer[i - 1]:
                return fail(i, f"Pulse at {i - 1}. Use 0 here to let the camera settle.")
            if spent > rest[1]:
                return fail(i, f"Pulse {spent} exceeds the {rest[1]} fuel available.")
        end = trim(lane, cmd, row)
        if end < 0:
            return fail(i, _step(lane, cmd, row))
        path.append(end)
        if level == 2:
            gate = rest[0][i]
            if gate not in (-1, end):
                return fail(i, f"{_step(lane, cmd, row)} Gate requires lane {gate} after wind.")
        else:
            total += rest[0][i][end]
        lane = end
    if len(answer) > n:
        return result, f"Got {len(answer)} commands for {n} columns. Last index is {n - 1}."
    if level == 2:
        result["score"] = spent
        return result, f"Used {spent} pulses. Minimum is {case['score']}."
    if level == 5:
        result["score"] = total
        terms = " + ".join(str(row[j]) for row, j in zip(rest[0], path)) if n <= 10 else ""
        collected = f"{terms} = {total}" if terms else str(total)
        return (
            result,
            f"Collected {collected} light using {spent} of {rest[1]} fuel. Best is {case['score']}.",
        )

    # The submitted plan is fixed until a gust occurs. Optimize only its suffix.
    light, fuel, gust = rest
    recover = _planner(wind, light)
    prefix = 0
    worst = None
    for i, (cmd, end, push) in enumerate(zip(answer, path, gust)):
        fuel -= abs(cmd)
        if push:
            drift = end + push
            if not 0 <= drift < len(wind[i]):
                result["worst"] = i
                return fail(i, f"Gust sends lane {end} {push:+d} = {drift} outside the sky.")
            backup = recover(i + 1, drift, fuel, bool(cmd))
            if backup is None:
                result["worst"] = i
                crash = _blocked(wind, i + 1, drift, fuel, bool(cmd))
                reason = f"Gust at {i} sends lane {end} {push:+d} = {drift} with {fuel} fuel."
                if cmd:
                    reason += f" Must coast at {i + 1}."
                return fail(crash, f"{reason} No recovery gets through column {crash}.")
            value = prefix + light[i][drift] + backup[0]
            if worst is None or value < worst[0]:
                worst = value, i, drift, prefix, backup
        prefix += light[i][end]

    result["score"] = total
    message = f"No gust gives {total} light."
    if worst:
        value, i, drift, before, (tail, commands) = worst
        message += f" Gust at {i} gives {before} + {light[i][drift]} + {tail} = {value}."
        if value < total:
            result.update(score=value, worst=i, commands=answer[: i + 1] + commands)
            recovery = path[:i] + [drift]
            for row, cmd in zip(wind[i + 1 :], commands):
                recovery.append(trim(recovery[-1], cmd, row))
            result["recovery"] = recovery
    return result, f"{message} Guaranteed {result['score']}. Best is {case['score']}."


def simulate(level, case, answer):
    """Replay post-wind landings. A tie goes to the ordinary flight, then the first gust."""
    return _evaluate(level, case, answer)[0]


def verdict(case, answer):
    if "score" in case:
        return simulate(case["level"], case, answer)["score"] == case["score"]
    expected = case["expected"]
    if type(expected) is int:
        return type(answer) is int and answer == expected
    return isinstance(answer, list) and answer == expected and all(type(v) is int for v in answer)


def explain(level, case, answer):
    args = case["args"]
    if level in (2, 5, 6):
        return _evaluate(level, case, answer)[1]
    if level == 0:
        if type(answer) is not int:
            return "Return one integer lane or -1."
        return _step(*args) + (" Return -1." if case["expected"] == -1 else "")
    if not isinstance(answer, list) or any(type(v) is not int for v in answer):
        return "Return a list of integers."
    expected = case["expected"]
    if level == 1:
        n, fronts = args
        if len(answer) != n:
            return f"Got {len(answer)} wind offsets. Need one for each of {n} columns."
        for i, (got, need) in enumerate(zip(answer, expected)):
            if got != need:
                pushes = [x for a, b, x in fronts if a <= i <= b]
                if len(pushes) > 6:
                    terms = f"{len(pushes)} pushes"
                else:
                    terms = " ".join(f"{x:+d}" for x in pushes) or "0"
                return f"Column {i}. {terms} = {sum(pushes)}. Clamp once to get {need}. Got {got}."
        return ""
    if level == 3:
        offsets, limit = args
        if len(answer) != 2 or not 0 <= answer[0] <= answer[1] < len(offsets):
            return f"Return [first, last] with 0 ≤ first ≤ last < {len(offsets)}."
        a, b = answer
        segment = offsets[a : b + 1]
        low, high = min(segment), max(segment)
        if high - low > limit:
            return (
                f"From {a} to {b}, the spread is {high} − ({low}) = {high - low}. Limit is {limit}."
            )
        first, last = expected
        if b - a == last - first:
            return f"Both spans have {b - a + 1} readings. The earlier one starts at {first}."
        return f"Your span has {b} − {a} + 1 = {b - a + 1} readings. Best has {last - first + 1}."

    image = args[0]
    h, w = len(image), len(image[0])
    for j, index in enumerate(answer):
        if not 0 <= index < h * w:
            return f"Index {index} is outside the {h} × {w} scan."
        if j and index <= answer[j - 1]:
            return "Return each index once, in increasing order."
        r, c = divmod(index, w)
        if not image[r][c]:
            return f"Index {index} = {r} × {w} + {c}. That cell is bright."
        if r in (0, h - 1) or c in (0, w - 1):
            return f"Row {r}, column {c} touches an edge. Exclude that whole region."
    if not expected:
        return "No dark region is enclosed. Return []."
    if len(answer) == len(expected) and answer[0] > expected[0]:
        return f"The first enclosed region of size {len(expected)} starts at index {expected[0]}."
    included = set(answer)
    missing = next((i for i in expected if i not in included), None)
    if missing is not None:
        r, c = divmod(missing, w)
        return f"Missing row {r}, column {c}. Its index is {r} × {w} + {c} = {missing}."
    return f"Got {len(answer)} cells. The largest enclosed region has {len(expected)}."
