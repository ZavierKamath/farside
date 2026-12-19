"""A standalone Python project at each step of the walkthrough."""

UNROLL = """def unroll(pulses):
    row = []
    for i in range(0, len(pulses), 2):
        count, shade = pulses[i:i + 2]
        row.extend([shade] * count)
    return row
"""

COLLATE = """def collate(n, slips):
    row = [-1] * n
    latest = [-1] * n
    for i, version, shade in slips:
        if shade != -1 and version > latest[i]:
            latest[i] = version
            row[i] = shade
    return row
"""

STITCH = """def stitch(left, right):
    # Fallback lengths for partial matches.
    border = [0] * len(right)

    def extend(size, shade):
        while size and (size == len(right)
                        or right[size] != shade):
            size = border[size - 1]
        return size + (right[size] == shade)

    for i in range(1, len(right)):
        border[i] = extend(border[i - 1], right[i])
    overlap = 0
    for shade in left:
        overlap = extend(overlap, shade)
    return left + right[overlap:]
"""

MEND = """def mend(strip, sums):
    n = len(strip)
    graph = [[] for _ in range(n + 1)]
    known = [[i, i, x] for i, x in enumerate(strip)
             if x != -1]
    for a, b, total in sums + known:
        graph[a].append((b + 1, total))
        graph[b + 1].append((a, -total))

    prefix = {0: 0}
    queue = [0]
    for a in queue:
        for b, delta in graph[a]:
            if b not in prefix:
                prefix[b] = prefix[a] + delta
                queue.append(b)
    return [prefix[i+1] - prefix[i] for i in range(n)]
"""

ARRIVAL = """def arrival(n, links):
    seen = {0: 0}
    for a, b, start, end in sorted(links, key=lambda x: x[2]):
        if a in seen and seen[a] <= start:
            if b not in seen or end < seen[b]:
                seen[b] = end
    return seen.get(n - 1, -1)
"""

FLOW = """from collections import defaultdict, deque
from itertools import pairwise
from math import inf


def send(graph, start, moon):
    # A reverse edge lets us undo an earlier choice.
    cost = defaultdict(lambda: inf)
    cost[start] = 0
    via = {}
    queue = deque([start])
    while queue:
        u = queue.popleft()
        for edge in graph[u]:
            v, room, price, _, back = edge
            if room and cost[u] + price < cost[v]:
                cost[v] = cost[u] + price
                via[v] = edge
                queue.append(v)
    if moon not in via:
        return False
    v = moon
    while v != start:
        edge = via[v]
        edge[1] -= 1
        back = edge[-1]
        back[1] += 1
        v = back[0]
    return True


def book(n, links, count, limit):
    graph = defaultdict(list)

    def add(u, v, room, price, index=None):
        forward = [v, room, price, index]
        back = [u, 0, -price, None, forward]
        forward.append(back)
        graph[u].append(forward)
        graph[v].append(back)

    # One stop per sail and tick. Waiting is free.
    times = [set() for _ in range(n)]
    times[0].add(0)
    times[-1].add(limit)
    for i, (a, b, t, end) in enumerate(links):
        if end <= limit:
            times[a].add(t)
            times[b].add(end)
            add((a, t), (b, end), 1, 1, i)
    for a, ticks in enumerate(times):
        for t, u in pairwise(sorted(ticks)):
            add((a, t), (a, u), count, 0)

    start, moon = (0, 0), (n - 1, limit)
    for _ in range(count):
        if not send(graph, start, moon):
            return []

    # Read off the final routes in time order.
    plan = []
    for _ in range(count):
        if plan:
            plan.append(-1)
        u = start
        while u != moon:
            for v, _, _, index, back in graph[u]:
                if v[1] > u[1] and back[1]:
                    back[1] -= 1
                    if index is not None:
                        plan.append(index)
                    u = v
                    break
    return plan
"""

RESERVE = """def reserve(n, links, deadline):
    return book(n, links, 2, deadline)
"""

GREEDY = """def deliver(n, links, strips):
    # Lock in the earliest route for each strip.
    plan = []
    free = list(range(len(links)))
    for _ in range(strips):
        left = [links[i] for i in free]
        tick = arrival(n, left)
        if tick < 0:
            return []
        path = book(n, left, 1, tick)
        if plan:
            plan.append(-1)
        plan.extend(free[j] for j in path)
        free = [i for i in free if i not in plan]
    return plan
"""

DELIVER = """def deliver(n, links, strips):
    ticks = sorted({end for a, b, t, end in links
                    if b == n - 1})
    low, high = 0, len(ticks)
    best = []
    while low < high:
        mid = (low + high) // 2
        plan = book(n, links, strips, ticks[mid])
        if plan:
            best = plan
            high = mid
        else:
            low = mid + 1
    return best
"""


def project(i):
    image = [UNROLL, COLLATE, STITCH, MEND]
    if i < 4:
        return {"main.py": "\n\n".join(image[: i + 1])}
    files = {"image.py": "\n\n".join(image)}
    main = "from image import unroll, collate, stitch, mend\n"
    if i >= 5:
        files["flow.py"] = FLOW
        main += "from flow import book\n"
    main += "\n\n" + ARRIVAL
    if i >= 5:
        main += "\n\n" + RESERVE
    if i >= 6:
        main += "\n\n" + DELIVER
    files["main.py"] = main
    return files
