"""Reference receivers, time-expanded routing, and reproducible relay calls."""

import json
from collections import deque
from importlib.resources import files
from itertools import pairwise
from random import Random

SPEC = json.loads(files(__package__).joinpath("spec.json").read_text())
HOOKS = [job["name"] for job in SPEC["jobs"]]
ARGS = [job["args"] for job in SPEC["jobs"]]


def unroll(pulses):
    return [shade for count, shade in zip(pulses[::2], pulses[1::2]) for _ in range(count)]


def collate(n, slips):
    latest = [(-1, -1)] * n
    for i, version, shade in slips:
        if shade >= 0:
            latest[i] = max(latest[i], (version, shade))
    return [s for _, s in latest]


def stitch(left, right):
    # A separator outside the alphabet bounds every border by len(right).
    stream = right + [-1] + left
    border = [0] * len(stream)
    for i in range(1, len(stream)):
        size = border[i - 1]
        while size and stream[size] != stream[i]:
            size = border[size - 1]
        border[i] = size + (stream[size] == stream[i])
    return left + right[border[-1] :]


def mend(strip, sums):
    edges = [[] for _ in range(len(strip) + 1)]
    for a, b, total in sums + [[i, i, s] for i, s in enumerate(strip) if s >= 0]:
        edges[a].append((b + 1, total))
        edges[b + 1].append((a, -total))
    prefix = {0: 0}
    pending = [0]
    while pending:
        a = pending.pop()
        for b, delta in edges[a]:
            if b not in prefix:
                prefix[b] = prefix[a] + delta
                pending.append(b)
    return [prefix[i + 1] - prefix[i] for i in range(len(strip))]


def _earliest(n, links):
    times = [0] + [float("inf")] * (n - 1)
    via = [None] * n
    for j in sorted(range(len(links)), key=lambda j: links[j][2]):
        a, b, start, end = links[j]
        if times[a] <= start and end < times[b]:
            times[b], via[b] = end, j
    return times, via


def arrival(n, links):
    times, via = _earliest(n, links)
    return times[-1] if via[-1] is not None else -1


def _routes(n, links, count, limit):
    """Min-cost integral flow on the event graph up to an inclusive cutoff."""
    events = [set() for _ in range(n)]
    events[0].add(0)
    events[-1].add(limit)
    for a, b, start, end in links:
        if end <= limit:
            events[a].add(start)
            events[b].add(end)
    nodes = [(a, t) for a, times in enumerate(events) for t in sorted(times)]
    index = {event: i for i, event in enumerate(nodes)}
    graph = [[] for _ in nodes]
    to, capacity, costs, labels = [], [], [], []

    def edge(u, v, cap, label=None):
        cost = int(label is not None)
        graph[u].append(len(to))
        graph[v].append(len(to) + 1)
        to.extend((v, u))
        capacity.extend((cap, 0))
        costs.extend((cost, -cost))
        labels.append(label)

    # Waiting can carry the entire load. Each actual flash can carry only one.
    for i, (u, v) in enumerate(pairwise(nodes)):
        if u[0] == v[0]:
            edge(i, i + 1, count)
    for j, (a, b, start, end) in enumerate(links):
        if end <= limit:
            edge(index[a, start], index[b, end], 1, j)

    source, sink = 0, len(nodes) - 1
    for _ in range(count):
        # Reverse contacts refund one unit, so allow distances to improve.
        distance = [float("inf")] * len(nodes)
        previous = [None] * len(nodes)
        distance[source] = 0
        queue = deque([source])
        queued = {source}
        while queue:
            u = queue.popleft()
            queued.remove(u)
            for e in graph[u]:
                v = to[e]
                if capacity[e] and distance[u] + costs[e] < distance[v]:
                    distance[v] = distance[u] + costs[e]
                    previous[v] = e
                    if v not in queued:
                        queue.append(v)
                        queued.add(v)
        if previous[sink] is None:
            return []
        v = sink
        while v != source:
            e = previous[v]
            capacity[e] -= 1
            capacity[e ^ 1] += 1
            v = to[e ^ 1]

    # Only forward edges with positive flow remain. Time strictly increases.
    plan = []
    for i in range(count):
        if i:
            plan.append(-1)
        u = source
        while u != sink:
            e = next(e for e in graph[u] if e % 2 == 0 and capacity[e ^ 1])
            capacity[e ^ 1] -= 1
            if labels[e // 2] is not None:
                plan.append(labels[e // 2])
            u = to[e]
    return plan


def reserve(n, links, deadline):
    return _routes(n, links, 2, deadline)


def deliver(n, links, strips):
    ticks = sorted({end for _, b, _, end in links if b == n - 1})
    low, high = 0, len(ticks)
    plan = []
    while low < high:
        mid = (low + high) // 2
        candidate = _routes(n, links, strips, ticks[mid])
        if candidate:
            high, plan = mid, candidate
        else:
            low = mid + 1
    return plan


def make_case(i, args, practice=False):
    expected = (unroll, collate, stitch, mend, arrival, reserve, deliver)[i](*args)
    test = {"level": i, "args": args, "expected": expected, "practice": practice}
    if i >= 5 and expected:
        used = [j for j in expected if j != -1]
        test["score"] = len(used) if i == 5 else [max(args[1][j][3] for j in used), len(used)]
    return test


def _story(i, practice):
    data = SPEC["jobs"][i]["warm" if practice else "full"]
    return dict(level=i, practice=practice, **data)


def _sets():
    rng = Random(3927)
    sets = [[_story(i, False)] for i in range(7)]

    def add(i, *args):
        sets[i].append(make_case(i, list(args)))

    add(0, [1, 0])
    add(0, [16384, 9])
    add(0, [4, 0, 4, 9] * 2048)
    add(1, 1, [])
    add(1, 2, [[1, 0, 0], [1, 0, -1], [1, 0, 0]])
    add(1, 4096, [[i % 4096, 10**9 - i, i % 10] for i in range(8192)])
    add(2, [0], [9])
    add(2, [2], [2])
    add(2, [1, 2], [1, 2, 3])
    add(2, [3, 1, 2], [1, 2])
    add(2, [1, 2, 3], [2, 3, 1, 2, 4])
    add(2, [4] * 49999 + [0], [4] * 50000)
    add(3, [0], [])
    add(3, [-1], [[0, 0, 9]])
    add(3, [-1] * 3, [[0, 2, 10], [1, 2, 8], [0, 1, 7]])
    add(
        3,
        [-1] * 4096,
        [[0, 4095, 36864]] + [[i, 4095, 9 * (4096 - i)] for i in range(1, 4096)] * 2 + [[0, 0, 9]],
    )

    for k in range(14):
        add(0, [v for _ in range(k + 1) for v in (rng.randint(1, 12), rng.randrange(10))])
        n = k + 1
        slips = [[rng.randrange(n), j, rng.randrange(-1, 10)] for j in range(3 * n)]
        slips.extend([slips[-1][:], [0, 10**9, -1]])
        rng.shuffle(slips)
        add(1, n, slips)
        left = [rng.randrange(3) for _ in range(n * 3)]
        right = left[rng.randrange(len(left)) :] + [rng.randrange(3)] * k
        if k == 0:
            # A single blemish in a periodic strip leaves only the last
            # pair intact. Trying every shorter slice repeats the same work.
            left = [2, 5] * 24998 + [9, 5, 2, 5]
            right = [2, 5] * 25000
        add(2, left, right)

        # A random tree on prefix boundaries fixes all differences uniquely.
        row = [rng.randrange(10) for _ in range(n)]
        order = rng.sample(range(n + 1), n + 1)
        sums = []
        for j in range(1, n + 1):
            a, b = sorted((order[j], order[rng.randrange(j)]))
            sums.append([a, b - 1, sum(row[a:b])])
        rng.shuffle(sums)
        add(3, [v if rng.randrange(4) == 0 else -1 for v in row], sums)

    def network(n, links, deadline, strips=3):
        add(4, n, links)
        add(5, n, links, deadline)
        add(6, n, links, strips)

    network(2, [], 0)
    network(2, [[0, 1, 0, 1]], 1, 1)
    network(2, [[0, 1, 0, 1]] * 3, 0)
    network(2, [[0, 1, 0, 10**9]] * 8, 10**9, 8)
    network(3, [[0, 1, 0, 2], [1, 2, 1, 3], [2, 0, 3, 4]], 4)
    network(3, [[0, 1, 0, 1], [1, 2, 1, 2], [0, 2, 0, 2], [0, 2, 1, 4], [0, 2, 2, 4]], 4, 2)
    network(3, [[1, 2, 2, 3], [0, 1, 0, 2]] * 3, 3)
    network(4, [[0, 1, 0, 1], [1, 2, 2, 3], [2, 3, 3, 4], [1, 3, 2, 5], [0, 1, 1, 2], [0, 3, 6, 7]], 5)
    for k in range(10):
        n = rng.randint(3, 7)
        links = []
        for _ in range(20):
            a, b = rng.sample(range(n), 2)
            t = rng.randrange(10)
            links.append([a, b, t, t + rng.randint(1, 5)])
        for j in range(k % 6):
            links += [[0, 1, j, j + 2], [1, n - 1, j + 2, 8]]
        rng.shuffle(links)
        network(n, links, 8, {5: 6, 7: 7}.get(k, 3 + k % 3))

    # All four routes finish at tick 2. Use both direct contacts to get
    # the shortest three-strip plan under the second criterion.
    add(6, 4, [[0, 1, 0, 1], [1, 3, 1, 2], [0, 2, 0, 1], [2, 3, 1, 2], [0, 3, 0, 2], [0, 3, 1, 2]], 3)
    # Exponentially many possible routes, with a compact event graph.
    links = [[a, a + 1, a, a + 1] for a in range(199) for _ in range(10)]
    links += [[199, 0, 200, 201]] * 10
    rng.shuffle(links)
    network(200, links, 199, 8)
    return sets


PRACTICE = {i: _story(i, True) for i in range(7)}
SETS = _sets()


def _plan_error(i, test, answer):
    n, links, target = test["args"]
    count = 2 if i == 5 else target
    if not answer:
        if "score" not in test:
            return ""
        if i == 5:
            return (
                f"You returned []. Two routes can reach the Moon by tick {target} "
                f"using {test['score']} contacts in all."
            )
        end, cost = test["score"]
        return f"You returned []. Delivery is possible by tick {end} using {cost} contacts in all."
    used = set()
    route, sail, tick, last = 0, 0, 0, 0
    for pos, j in enumerate(answer + [-1]):
        if j == -1:
            if not tick:
                return (
                    f"Route {route} is empty. Put one -1 between consecutive routes and none at either end."
                )
            if sail != n - 1:
                return f"Route {route} ends at sail {sail}. It must reach the Moon at sail {n - 1}."
            if i == 5 and tick > target:
                return f"Route {route} reaches the Moon at tick {tick}, past the deadline of {target}."
            last = max(last, tick)
            route += 1
            sail = tick = 0
        elif not 0 <= j < len(links):
            return f"Entry {pos} names contact {j}, which does not exist. The list has {len(links)} contacts."
        elif j in used:
            return f"Route {route} reuses contact {j}. Each contact can carry just one strip once."
        else:
            a, b, start, end = links[j]
            if sail != a:
                return f"Route {route} is at sail {sail}, but contact {j} leaves from sail {a}."
            if start < tick:
                return (
                    f"Route {route} reaches sail {a} at tick {tick}. "
                    f"Contact {j} already left at tick {start}."
                )
            used.add(j)
            sail, tick = b, end
    if route != count:
        return f"Your plan has {route} route{'s' if route != 1 else ''}. This call needs {count}."
    if i == 5:
        end, score = target, test["score"]
    else:
        end, score = test["score"]
        if last != end:
            return (
                f"Your last strip arrives at tick {last}. Delivery can finish at tick {end}. "
                "Minimize the last arrival before counting contacts."
            )
    if len(used) != score:
        return f"Your plan uses {len(used)} contacts. A plan that finishes by tick {end} needs only {score}."
    return ""


def _vector(answer):
    return isinstance(answer, list) and all(type(v) is int for v in answer)


def verdict(i, test, answer):
    if i == 4:
        return type(answer) is int and answer == test["expected"]
    if not _vector(answer):
        return False
    if i >= 5:
        return not _plan_error(i, test, answer)
    return answer == test["expected"]


def explain(i, test, answer):
    """Explain the violated rule using the actual call. Never print a winning plan."""
    want, args = test["expected"], test["args"]
    if i == 4:
        if type(answer) is not int:
            return "Return one integer for the earliest arrival tick, or -1 if no route exists."
        if answer == want:
            return ""
        n, links = args
        times, via = _earliest(n, links)
        if want == -1:
            reached = sum(t != float("inf") for t in times)
            return (
                f"You returned {answer}. The strip can reach {reached} of {n} sails. "
                f"No sequence of contacts reaches sail {n - 1}. Return -1."
            )
        j = via[-1]
        a, _, start, end = links[j]
        return (
            f"You returned {answer}. Sail {a} can hold the strip at tick {times[a]}, "
            f"catch contact {j} at tick {start} and reach the Moon at tick {end}. "
            f"That is the earliest arrival."
        )
    if not _vector(answer):
        return f"{HOOKS[i]} must return a list of integers."
    if i >= 5:
        return _plan_error(i, test, answer)
    if answer == want:
        return ""
    if i == 2:
        left, right = args
        size = len(left) + len(right) - len(want)
        why = (
            f"The longest overlap has length {size}. Keep it once."
            if size
            else "There is no overlap. Keep both strips in full."
        )
    elif i == 0:
        why = f"The counts add up to {len(want)}."
    elif i == 1:
        why = "Keep a place for every pixel, even when all its slips are unreadable."
    else:
        why = "Fill each gap without moving any of the known shades."
    if len(answer) != len(want):
        return f"You returned {len(answer)} entries. This call needs {len(want)}. {why}"
    j = next(j for j, v in enumerate(answer) if v != want[j])
    if i == 0:
        start = 0
        for k in range(0, len(args[0]), 2):
            count, shade = args[0][k : k + 2]
            if start + count > j:
                why = f"Pair {k // 2} gives {count} copies of shade {shade} starting at index {start}."
                break
            start += count
    if i == 1:
        versions = [v for a, v, shade in args[1] if a == j and shade != -1]
        why = (
            f"The latest readable version of pixel {j} is {max(versions)}."
            if versions
            else f"Pixel {j} has no readable slip."
        )
    if i == 3:
        strip, sums = args
        for k, shade in enumerate(strip):
            if shade != -1 and shade != answer[k]:
                return f"Index {k} was already shade {shade}. Your answer changed it to {answer[k]}."
        for a, b, total in sums:
            got = sum(answer[a : b + 1])
            if got != total:
                return f"From index {a} through {b} your shades add up to {got}. The report gives {total}."
    return f"At index {j} you returned {answer[j]} instead of {want[j]}. {why}"
