"""Reproducible flight tests, reference plans and playback of the submitted commands."""

import json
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


# The two passes use the same ground scan. Each column holds one short
# trace from the camera gyroscope per lane. A stable beat is worth a unit
# of light; the isolated patch adds three on the inner four rows of the scan.
STRIPS = {
    5: """171166686776 603783312105 856459879 202801545344
455526683871 547718866766 887174448032 153580848673
522201312747 602306406443 338077513213 534445460126
706766867507 553335454833 856262627058 544361033223
853048514168 402260554011 705401223113 366767720404
771401808455 773708883223 283334227632 710444064100
876722137624 755682678403 143133132832 280583243460
454480525521 244334310072 554183843007 187301020856
822550386045 473544544352 383355300528 237581282335""",
    6: """658723233468 084327164012 406406656556 722131123764
013568678602 155554331554 466455864687 484552610168
530088866787 355464546536 148717461712 444643536738
167553433116 788768022323 230165766574 867337001110
486842245338 338406415103 766641781325 752310211220
872730478572 173440637766 084334243308 637776788681
563765576770 080683700830 387216036700 623233375558
742036433234 841120057086 700071151486 645436355830
710727467065 037702628606 674564655674 541123131134""",
}


def film(level):
    return [
        [list(map(int, trace)) for trace in row.split()]
        for row in STRIPS[level].splitlines()
    ]


def light_map(level, patch):
    def brightness(i, j, trace):
        first, last = shutter(trace, 2)
        return last - first + 1 + 3 * int((j + 1) * 9 + i in patch)

    return [
        [brightness(i, j, trace) for j, trace in enumerate(row)]
        for i, row in enumerate(film(level))
    ]


# Soundings at four altitudes. Some fronts cancel where they overlap.
FRONTS = {
    2: [
        [[0, 3, -1], [1, 2, 1], [2, 2, 1], [5, 7, 1]],
        [[0, 0, 1], [4, 4, -1], [5, 6, 1], [8, 8, -1]],
        [[0, 2, 1], [4, 7, -1], [6, 6, 1]],
        [[0, 0, 1], [2, 3, -1], [7, 7, 1]],
    ],
    5: [
        [[0, 3, 1], [1, 2, -1], [6, 6, -1], [7, 7, 1]],
        [[3, 3, 1]],
        [[1, 1, 1], [6, 8, 1], [7, 7, -1]],
        [[1, 2, 1], [7, 7, -1], [8, 8, 1]],
    ],
    6: [
        [[3, 3, -1], [8, 8, -1]],
        [[0, 1, 1], [1, 1, -2], [5, 6, 1]],
        [[4, 4, -1], [5, 5, 1], [8, 8, -1]],
        [[2, 3, -1], [5, 5, -1], [8, 8, 1]],
    ],
}
STORMS = {
    2: {(0, 2), (2, 3), (3, 1), (4, 2), (6, 3)},
    5: {(2, 3), (5, 0), (7, 1)},
    6: {(1, 3), (3, 3), (7, 0)},
}


def weather(level, lanes=None):
    if lanes is None:
        lanes = [forecast(9, fronts) for fronts in FRONTS[level]]
    return [
        [9 if (i, j) in STORMS[level] else v for j, v in enumerate(row)]
        for i, row in enumerate(zip(*lanes))
    ]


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
        weather(2),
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
    for h, w in [
        (4, 7),
        (6, 5),
        (7, 9),
        (9, 13),
        (16, 8),
        (13, 21),
        (27, 29),
        (42, 30),
    ]:
        add(4, [[int(rng.random() < 0.4) for _ in range(w)] for _ in range(h)])
    add(4, [[int(0 < i < 63 and 0 < j < 63) for j in range(64)] for i in range(64)])

    add(
        5,
        1,
        weather(5),
        light_map(5, sets[4][0]["expected"]),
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
        weather(6),
        light_map(6, sets[4][0]["expected"]),
        3,
        [0, -1, 0, -1, 1, 1, 0, -1, 0],
    )
    add(6, 1, [[0, 0, 0]], [[9, 3, 9]], 1, [1])
    add(6, 1, [[0, 0, 0]], [[8, 3, 2]], 1, [0])
    add(6, 1, [[0, 0, 0], [0, 0, 0]], [[2, 3, 4], [5, 6, 7]], 0, [-1, 1])
    add(6, 1, [[0, 0, 0], [9, 0, 0]], [[9, 5, 1], [8, 2, 9]], 1, [-1, 0])
    add(6, 1, [[0, 0, 0], [0, 0, 0]], [[9, 7, 1], [9, 2, 8]], 1, [1, 0])

    # Removing the lethal gust still leaves a viable but underexposed plan.
    add(6, *sets[6][0]["args"][:4], [0, -1, 0, -1, 0, 1, 0, -1, 0])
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
                [0, 1, [0, 1, 0]],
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


def _shown(value, limit=80):
    """Compact JSON for a player's value, cut short when it is long."""
    try:
        text = json.dumps(value, separators=(", ", ": "))
    except (TypeError, ValueError):
        text = repr(value)
    return text if len(text) <= limit else text[: limit - 1] + "…"


VERBS = {-1: "burn, up one lane", 0: "coast", 1: "vent, down one lane"}


def _step(lane, cmd, row):
    """Spell out one trim: the command first, then the wind in the entered lane."""
    sky = f"outside the sky, which has lanes 0 to {len(row) - 1}"
    entered = lane + cmd
    step = (
        f"Command 0 means coast, so the balloon starts the wind step in lane {lane}"
        if not cmd
        else f"Command {cmd:+d} ({VERBS[cmd]}) moves the balloon from lane {lane} to lane {entered}"
    )
    if not 0 <= entered < len(row):
        return f"{step}, {sky}."
    push = row[entered]
    if push == 9:
        return f"{step}. The wind value there is 9, which marks a storm."
    end = entered + push
    if not push:
        return f"{step}. There is no wind there, so the balloon stays in lane {end}."
    way = "down" if push > 0 else "up"
    step += (
        f". The wind there pushes it {abs(push)} lane{'s' * (abs(push) != 1)} {way}, "
        f"to lane {end} ({entered} {push:+d} = {end})"
    )
    return f"{step}, {sky}." if not 0 <= end < len(row) else f"{step}."


def _blocked(wind, start, lane, fuel, settling):
    """On a lost branch, locate the first column no recovery can cross."""
    states = {(lane, fuel, settling): ([], [])}
    for i in range(start, len(wind)):
        following = {
            (end, left, bool(cmd)): (path + [end], commands + [cmd])
            for state, (path, commands) in states.items()
            for cmd, end, left in _moves(wind[i], *state)
        }
        if not following:
            path, commands = next(iter(states.values()))
            return i, path, commands
        states = following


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
        if result["worst"] is not None:
            result["ordinary"] = dict(
                path=path, crash=None, score=total, worst=None, recovery=[], commands=[]
            )
        result["path"] = path[: i + 1]
        return result, f"Column {i}: {message}"

    if not isinstance(answer, list):
        return result, f"{HOOKS[level]} returned {_shown(answer)}. Return a list of {n} commands, one per column, each -1, 0 or 1."
    lane = start
    spent = 0
    total = 0
    for i, row in enumerate(wind):
        if i == len(answer):
            result["reason"] = "Missing command"
            return fail(
                i,
                f"no command. Your list has {i} command{'s' * (i != 1)}, but the flight has {n} columns, "
                f"numbered 0 to {n - 1}. Return one command for each column.",
            )
        cmd = answer[i]
        if type(cmd) is not int or cmd not in (-1, 0, 1):
            result["reason"] = "Invalid command"
            return fail(
                i,
                f"your command is {_shown(cmd)}. Each command must be the integer -1 (burn, up one lane), "
                f"0 (coast) or 1 (vent, down one lane).",
            )
        spent += abs(cmd)
        if level != 2 and cmd:
            if i and answer[i - 1]:
                result["reason"] = "Must coast"
                return fail(
                    i,
                    f"your command is {cmd:+d}, right after a pulse at column {i - 1}. "
                    f"After any pulse (a nonzero command) the next command must be 0, so the camera can settle.",
                )
            if spent > rest[1]:
                result["reason"] = "No fuel"
                return fail(
                    i,
                    f"this is pulse number {spent}, but there is only {rest[1]} fuel. "
                    f"Each pulse (a nonzero command) uses 1 fuel, so use at most {rest[1]}.",
                )
        end = trim(lane, cmd, row)
        if end < 0:
            return fail(
                i,
                f"{_step(lane, cmd, row)} The balloon is lost. Every column's move must stay in the sky and out of storms.",
            )
        path.append(end)
        if level == 2:
            gate = rest[0][i]
            if gate not in (-1, end):
                result["reason"] = f"Missed gate in lane {gate}"
                return fail(
                    i,
                    f"{_step(lane, cmd, row)} Gate requires lane {gate} after the wind at this column (gates[{i}] = {gate}).",
                )
        else:
            total += rest[0][i][end]
        lane = end
    if len(answer) > n:
        return (
            result,
            f"Your list has {len(answer)} commands, but the flight has only {n} columns, numbered 0 to {n - 1}. "
            f"Return exactly {n} commands.",
        )
    if level == 2:
        result["score"] = spent
        return (
            result,
            f"Your route survives and passes every gate, but it uses {spent} pulse{'s' * (spent != 1)} (nonzero commands). "
            f"It can be done with {case['score']}.",
        )
    if level == 5:
        result["score"] = total
        terms = (
            " + ".join(str(row[j]) for row, j in zip(rest[0], path)) if n <= 10 else ""
        )
        collected = f"{terms} = {total}" if terms else str(total)
        return (
            result,
            f"Your plan survives and collects {collected} light: the light of the lane it ends in at each column. "
            f"It uses {spent} of {rest[1]} fuel. The best plan collects {case['score']}.",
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
                result.update(
                    worst=i,
                    reason="Gust outside sky",
                    diversion=path[:i] + [drift],
                    diverted=answer[: i + 1],
                )
                return fail(
                    i,
                    f"your plan ends this column in lane {end}. Gust at {i} (gust[{i}] = {push:+d}) would push it to "
                    f"lane {end} {push:+d} = {drift}, outside the sky, which has lanes 0 to {len(wind[i]) - 1}. "
                    f"A gust may come at any column where gust isn't 0, so every one must leave the balloon in the sky.",
                )
            backup = recover(i + 1, drift, fuel, bool(cmd))
            if backup is None:
                result["worst"] = i
                crash, tail, cmds = _blocked(wind, i + 1, drift, fuel, bool(cmd))
                result.update(
                    diversion=path[:i] + [drift] + tail,
                    diverted=answer[: i + 1] + cmds + [0],
                )
                reason = (
                    f"no way through after a gust. Gust at {i} (gust[{i}] = {push:+d}) would push the balloon "
                    f"from lane {end} to lane {drift}, with {fuel} fuel left."
                )
                if cmd:
                    reason += f" Must coast at {i + 1}, because column {i} was a pulse."
                return fail(
                    crash,
                    f"{reason} From there, every possible sequence of commands is lost by column {crash}. "
                    f"End column {i} in a lane that leaves room for that push.",
                )
            value = prefix + light[i][drift] + backup[0]
            if worst is None or value < worst[0]:
                worst = value, i, drift, prefix, backup
        prefix += light[i][end]

    result["score"] = total
    message = f"Your plan survives every possible gust. With no gust it collects {total} light."
    if worst:
        value, i, drift, before, (tail, commands) = worst
        sum_ = f"{before} + {light[i][drift]} + {tail} = {value}"
        message += (
            f" Gust at {i}, the worst one, pushes it to lane {drift}: {before} light before column {i}, "
            f"{light[i][drift]} at column {i} and {tail} from the best recovery after it, so {sum_}."
            if value < total
            else f" Even the worst gust, at column {i}, collects {sum_}."
        )
        if value < total:
            result.update(score=value, worst=i, commands=answer[: i + 1] + commands)
            recovery = path[:i] + [drift]
            for row, cmd in zip(wind[i + 1 :], commands):
                recovery.append(trim(recovery[-1], cmd, row))
            result["recovery"] = recovery
    return (
        result,
        f"{message} A plan is worth its worst ending, so yours guarantees {result['score']}. "
        f"The best plan guarantees {case['score']}.",
    )


def simulate(level, case, answer):
    """Replay post-wind landings. A tie goes to the ordinary flight, then the first gust."""
    return _evaluate(level, case, answer)[0]


def verdict(case, answer):
    if "score" in case:
        return simulate(case["level"], case, answer)["score"] == case["score"]
    expected = case["expected"]
    if type(expected) is int:
        return type(answer) is int and answer == expected
    return (
        isinstance(answer, list)
        and answer == expected
        and all(type(v) is int for v in answer)
    )


def explain(level, case, answer):
    """One short paragraph: what the code returned, what the rule expects and
    why. Plans report scores only, never a reference plan."""
    args = case["args"]
    name = HOOKS[level]
    if level in (2, 5, 6):
        return _evaluate(level, case, answer)[1]
    if level == 0:
        if type(answer) is not int:
            return f"trim returned {_shown(answer)}. Return one integer: the lane the balloon ends in, or -1 if the move fails."
        tail = " A failed move returns -1." if case["expected"] == -1 else ""
        return f"trim returned {answer}, but it should return {case['expected']}. {_step(*args)}{tail}"
    if not isinstance(answer, list) or any(type(v) is not int for v in answer):
        return f"{name} returned {_shown(answer)}. Return a list of integers."
    expected = case["expected"]
    if level == 1:
        n, fronts = args
        if len(answer) != n:
            return f"forecast returned {len(answer)} total{'s' * (len(answer) != 1)}, but n = {n}, so it needs one for each column, 0 to {n - 1}."
        for i, (got, need) in enumerate(zip(answer, expected)):
            if got != need:
                pushes = [x for a, b, x in fronts if a <= i <= b]
                total = sum(pushes)
                if not pushes:
                    why = f"No front covers column {i}, so its total is 0"
                elif len(pushes) > 6:
                    why = f"{len(pushes)} fronts cover column {i}, adding up to {total}"
                else:
                    terms = " ".join(f"{x:+d}" for x in pushes)
                    why = f"The fronts covering column {i} add {terms} = {total}"
                clamp = (
                    f", which clamps to {need}: clamp once, after adding every front, to keep it from -2 to 2."
                    if total != need
                    else "."
                )
                return f"Column {i}: you returned {got}, but it should be {need}. {why}{clamp}"
        return ""
    if level == 3:
        offsets, limit = args
        if len(answer) != 2 or not 0 <= answer[0] <= answer[1] < len(offsets):
            return (
                f"shutter returned {_shown(answer)}. Return [first, last], the first and last beat of the stretch, "
                f"with 0 ≤ first ≤ last < {len(offsets)}."
            )
        a, b = answer
        segment = offsets[a : b + 1]
        low, high = min(segment), max(segment)
        if high - low > limit:
            return (
                f"Your stretch [{a}, {b}] isn't steady. Its highest tilt minus its lowest is "
                f"{high} − ({low}) = {high - low}, more than the limit of {limit}."
            )
        first, last = expected
        if b - a == last - first:
            return (
                f"Your stretch [{a}, {b}] is steady and as long as the best, {b - a + 1} beats, "
                f"but one of that length starts earlier, at beat {first}. On a tie, return the earlier one."
            )
        return (
            f"Your stretch [{a}, {b}] is steady but only {b} − {a} + 1 = {b - a + 1} beats long. "
            f"The longest steady stretch has {last - first + 1}."
        )

    image = args[0]
    h, w = len(image), len(image[0])
    for j, index in enumerate(answer):
        if not 0 <= index < h * w:
            return (
                f"Index {index} is outside the image. With {h} rows and {w} columns, "
                f"indices run from 0 to {h * w - 1} (row × {w} + column)."
            )
        if j and index <= answer[j - 1]:
            return f"Your list has {index} after {answer[j - 1]}. Return each index once, in increasing order."
        r, c = divmod(index, w)
        if not image[r][c]:
            return (
                f"Index {index} = {r} × {w} + {c} is row {r}, column {c}. "
                f"That cell is 0, which is bright. Return only dark cells, the 1s."
            )
        if r in (0, h - 1) or c in (0, w - 1):
            return (
                f"Row {r}, column {c} (index {index}) is on the edge of the image, so its region may go on past it. "
                f"Exclude that whole region."
            )
    if not expected:
        return "Every dark region here touches the edge, so none counts. Return []."
    if len(answer) == len(expected) and answer[0] > expected[0]:
        return (
            f"Your {len(answer)} cells match the size of the biggest enclosed region, "
            f"but the first region of that size starts at a smaller index, {expected[0]}. On a tie, return that one."
        )
    included = set(answer)
    missing = next((i for i in expected if i not in included), None)
    if missing is not None:
        r, c = divmod(missing, w)
        return (
            f"Missing row {r}, column {c}. Its index is {r} × {w} + {c} = {missing}. "
            f"It belongs to the biggest enclosed region, which has {len(expected)} cells."
        )
    return (
        f"Your list has all {len(expected)} cells of the biggest enclosed region, "
        f"plus {len(answer) - len(expected)} that aren't part of it. Return just that one region."
    )
