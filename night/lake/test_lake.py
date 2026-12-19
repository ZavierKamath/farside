"""Independent small oracles, boundary cases and complete player runs."""

import json
import unittest
from importlib.resources import files
from itertools import product
from random import Random

from engines.starters import HOOKS as SIGNATURES

from .cases import ARGS, HOOKS, PRACTICE, SETS, SURVEY, explain, make_case, verdict
from .examples import GARDEN, GREEDY, project
from .judge import play


def escape(ground, r, c):
    """Try every waterline, looking for an open path to a border."""
    h, w = len(ground), len(ground[0])
    for mark in sorted({x for row in ground for x in row}):
        if ground[r][c] > mark:
            continue
        queue = [(r, c)]
        for y, x in queue:
            if y == 0 or x == 0 or y == h - 1 or x == w - 1:
                return mark
            for a, b in [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]:
                if ground[a][b] <= mark and (a, b) not in queue:
                    queue.append((a, b))


def rectangle(grid, minimum):
    h, w = len(grid), len(grid[0])
    best, size = [], 0
    # In tuple order, the first largest box wins.
    for t, l, b, r in product(range(h), range(w), range(h), range(w)):
        if t > b or l > r:
            continue
        if all(min(row[l : r + 1]) >= minimum for row in grid[t : b + 1]):
            count = (b - t + 1) * (r - l + 1)
            if count > size:
                best, size = [t, l, b, r], count
    return best


def optimal(parent, cost, gain, budget, crews=None):
    winners, best = [], -1
    for flags in product((False, True), repeat=len(parent)):
        gates = [i for i, used in enumerate(flags) if used]
        if any(i and not flags[parent[i]] for i in gates):
            continue
        if sum(cost[i] for i in gates) > budget:
            continue
        leaves = sum(all(parent[j] != i for j in gates) for i in gates)
        if crews is not None and leaves > crews:
            continue
        score = sum(gain[i] for i in gates)
        if score > best:
            best, winners = score, []
        if score == best:
            winners.append(gates)
    return best, winners


class References(unittest.TestCase):
    def test_spec(self):
        spec = json.loads(files(__package__).joinpath("spec.json").read_text())
        self.assertEqual(len(SETS), 7)
        for i, job in enumerate(spec["jobs"]):
            self.assertEqual(SIGNATURES[21 + i], (HOOKS[i], ARGS[i], job["kinds"], job["returns"]))
            self.assertGreaterEqual(len(SETS[i]), 16)
            for key, case in (("full", SETS[i][0]), ("warm", PRACTICE[i])):
                self.assertEqual(case, dict(job[key], level=i, practice=key == "warm"))
            for test in [PRACTICE[i]] + SETS[i]:
                self.assertTrue(verdict(i, test, test["expected"]))
                self.assertEqual(explain(i, test, test["expected"]), "")
        ground = SURVEY["ground"]
        levels = make_case(2, [ground])["expected"]
        self.assertEqual(levels, SURVEY["sill"])
        mark = SETS[1][0]["expected"]
        self.assertEqual(mark, SURVEY["mark"])
        depths, minimum = SETS[4][0]["args"]
        self.assertEqual(
            [v for row in depths for v in row],
            [max(0, min(mark, levels[i]) - f) for i, f in enumerate(v for row in ground for v in row)],
        )
        self.assertEqual(sum(map(sum, depths)), SURVEY["volume"])
        self.assertEqual(SURVEY["supply"] - SURVEY["volume"], SURVEY["budget"])
        t, l, b, r = rectangle(depths, minimum)
        self.assertEqual(SURVEY["area"], (b - t + 1) * (r - l + 1))
        for i in (5, 6):
            args = SETS[i][0]["args"]
            self.assertEqual((args[2][0], args[3]), (SURVEY["area"], SURVEY["budget"]))
            self.assertEqual(optimal(*args), (SETS[i][0]["score"], [SETS[i][0]["expected"]]))

    def test_columns(self):
        for f, h in product(range(6), repeat=2):
            self.assertEqual(make_case(0, [f, h])["expected"], len(range(f, h)))
        for floors in product(range(4), repeat=3):
            for water in range(16):
                level = min(floors)
                while sum(max(0, level + 1 - f) for f in floors) <= water:
                    level += 1
                self.assertEqual(make_case(1, [list(floors), water])["expected"], level)

    def test_grids(self):
        rng = Random(2026)
        for _ in range(90):
            h, w = rng.randint(1, 6), rng.randint(1, 7)
            grid = [[rng.randrange(8) for _ in range(w)] for _ in range(h)]
            marks = [4, 3, 3, 1, 7, 0, 10**9]
            caps = [escape(grid, y, x) for y in range(h) for x in range(w)]
            volumes = [
                sum(max(0, min(m, caps[y * w + x]) - grid[y][x]) for y in range(h) for x in range(w))
                for m in marks
            ]
            self.assertEqual(make_case(2, [grid])["expected"], caps)
            self.assertEqual(make_case(3, [grid, marks])["expected"], volumes)
            d = rng.randint(1, 7)
            self.assertEqual(make_case(4, [grid, d])["expected"], rectangle(grid, d))

    def test_gate_optima(self):
        rng = Random(7217)
        for _ in range(120):
            n = rng.randint(1, 11)
            args = [
                [-1] + [rng.randrange(i) for i in range(1, n)],
                [rng.randint(1, 4) for _ in range(n)],
                [rng.randint(0, 6) for _ in range(n)],
                rng.randint(0, 3 * n),
            ]
            for i in (5, 6):
                if i == 6:
                    args = args + [rng.randrange(5)]
                score, winners = optimal(*args)
                test = make_case(i, args)
                self.assertEqual(test["score"], score)
                self.assertIn(test["expected"], winners)
                for plan in winners:
                    self.assertTrue(verdict(i, test, plan))

    def test_limits(self):
        self.assertEqual(make_case(1, [[50000], 10**9])["expected"], 1000050000)
        self.assertEqual(make_case(1, [[0] * 12000, 10**9])["expected"], 83333)
        bowl, marks = SETS[3][-2]["args"]
        self.assertEqual((len(bowl), len(bowl[0]), len(marks)), (160, 160, 12000))
        self.assertEqual(SETS[3][-2]["expected"], [min(m, 50000) * 158**2 for m in marks])
        for i in (5, 6):
            self.assertEqual(SETS[i][9]["score"], 800000)
        self.assertEqual(SETS[6][10]["expected"], [0] + list(range(72, 80)))

    def test_rejected_answers(self):
        for i in range(7):
            test = SETS[i][0]
            for answer in [None, False, True, 0.0, {}, "0", [False], [[1]], [1.0]]:
                self.assertFalse(verdict(i, test, answer))
                self.assertTrue(explain(i, test, answer))
        bad = [
            (0, 4, "dry"),
            (1, 5, "10 water"),
            (1, 3, "Mark 4"),
            (2, [], "20"),
            (2, [6] * 20, "[0, 1]"),
            (3, [0] * 5, "mark 2"),
            (4, [0, 1], "four"),
            (4, [0, 0, 1, 1], "depth 0"),
            (4, [1, 1, 5, 5], "inside"),
            (5, [9], "outside"),
            (5, [-1], "outside"),
            (5, [0, 0], "twice"),
            (5, [1, 0], "increasing"),
            (5, [0, 4], "gate 2"),
            (5, list(range(9)), "budget"),
            (6, [], "37"),
            (6, SETS[5][0]["expected"], "3 crews"),
        ]
        for i, answer, reason in bad:
            self.assertFalse(verdict(i, SETS[i][0], answer))
            self.assertIn(reason, explain(i, SETS[i][0], answer))
        tie = make_case(4, [[[1, 1], [1, 0]], 1])
        self.assertFalse(verdict(4, tie, [0, 0, 1, 0]))
        self.assertIn("tie", explain(4, tie, [0, 0, 1, 0]))


class Gameplay(unittest.TestCase):
    def test_walkthrough(self):
        for i in range(7):
            work = project(i)
            warm = play("py", work, i, i, 0, True)
            self.assertTrue(warm.get("pass"), warm)
            self.assertEqual((warm["checked"], warm["problem"]), (1, PRACTICE[i]))
            run = play("py", work, i, i, 1)
            self.assertTrue(run.get("pass"), run.get("error") or run.get("detail"))
            self.assertEqual(run["checked"], sum(map(len, SETS[: i + 1])))
            self.assertEqual(run["problem"], SETS[i][0])
            self.assertEqual(run["focus"]["problem"], SETS[i][1])
        trace = {sample["name"]: sample for sample in run["trace"]}
        self.assertEqual(set(trace), set(HOOKS[:6]))
        self.assertEqual(trace["depth"]["count"], 35)
        self.assertEqual(trace["gauge"]["sample"]["args"], [[v for row in SURVEY["ground"] for v in row], 48])
        self.assertEqual(SETS[3][1]["caps"], [0])
        self.assertEqual(PRACTICE[3]["caps"][4], 4)
        self.assertEqual(trace["soundings"]["sample"]["expected"], [38])
        self.assertIn("3 crews", trace["terrace"]["note"])

    def test_greedy(self):
        work = project(6)
        work["main.py"] = work["main.py"].replace(GARDEN, GREEDY)
        self.assertTrue(play("py", work, 6, 6, 0, True)["pass"])
        result = play("py", work, 6, 6, 0)
        self.assertFalse(result["pass"])
        self.assertEqual(result["answer"], [0, 1, 3, 6])
        self.assertIn("30 squares", result["detail"])
        self.assertIn("37", result["detail"])
        self.assertIn("open 1 gain 10", result["log"])

    def test_dependencies(self):
        for i in range(6):
            files = project(6)
            files["main.py"] += f"\ndef {HOOKS[i]}(*args): print('survey'); return -1\n"
            result = play("py", files, 6, 6, 0)
            self.assertFalse(result["pass"])
            self.assertEqual((result["level"], result["case"]), (i, None))
            self.assertIn("survey", result["log"])
            self.assertIn(HOOKS[i], result["detail"])

    def test_stateful_debug_output(self):
        code = """
calls = 0
def depth(floor,surface):
    global calls
    calls += 1
    print('call', calls)
    return max(0, surface-floor) if calls==1 else 5
"""
        result = play("py", {"main.py": code}, 0, 0, 0)
        self.assertEqual(result["answer"], 5)
        self.assertIn("call 2", result["log"])

    def test_errors_and_rechecks(self):
        files = project(1)
        files["main.py"] += "\ndef gauge(p,w): print(w); return 1 // 0\n"
        result = play("py", files, 1, 1, 0)
        self.assertIn("ZeroDivisionError", result["error"])
        self.assertIn("8", result["log"])
        self.assertEqual(result["problem"], SETS[1][0])
        for selected in (-1, True, len(SETS[1])):
            self.assertRaises(ValueError, play, "py", files, 1, 1, selected)
        self.assertRaises(ValueError, play, "py", files, 1, 1, 1, True)
        files = project(2)
        files["main.py"] += "\ndef depth(f, s): return 0\n"
        result = play("py", files, 2, 2, 0)
        self.assertEqual((result["level"], result["case"]), (0, 2))
        self.assertFalse(result["pass"])


if __name__ == "__main__":
    unittest.main()
