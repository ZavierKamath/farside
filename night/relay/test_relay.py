"""Independent checks of the photo, small schedules and real player projects."""

import unittest
from itertools import combinations, product
from random import Random

from .cases import ARGS, HOOKS, PRACTICE, SETS, SPEC, explain, make_case, verdict
from .examples import DELIVER, GREEDY, project
from .judge import play


def paths(n, links, sail=0, tick=0, path=()):
    """Exhaustive on small schedules. No flow graph or prefix pruning."""
    if sail == n - 1:
        yield tick, path
        return
    for j, (a, b, start, end) in enumerate(links):
        if sail == a and tick <= start:
            yield from paths(n, links, b, end, path + (j,))


def options(routes, count, deadline=None):
    for group in combinations(routes, count):
        end = max(t for t, _ in group)
        if deadline is not None and end > deadline:
            continue
        taken = [j for _, route in group for j in route]
        if len(taken) != len(set(taken)):
            continue
        plan = []
        for _, route in group:
            if plan:
                plan.append(-1)
            plan.extend(route)
        yield len(taken) if deadline is not None else [end, len(taken)], plan


class Cases(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(HOOKS, ["unroll", "collate", "stitch", "mend", "arrival", "reserve", "deliver"])
        self.assertEqual(
            ARGS,
            [
                "pulses",
                "n slips",
                "left right",
                "strip sums",
                "n links",
                "n links deadline",
                "n links strips",
            ],
        )
        self.assertEqual(len(SETS), 7)
        self.assertEqual(set(PRACTICE), set(range(7)))
        self.assertEqual(PRACTICE[6]["args"][2], 1)
        self.assertEqual({case["args"][2] for case in SETS[6]}, set(range(1, 9)))
        for i, tests in enumerate(SETS):
            self.assertGreaterEqual(len(tests), 16)
            for j, test in enumerate([PRACTICE[i], *tests]):
                with self.subTest(level=i, case=j - 1):
                    self.assertEqual(test["level"], i)
                    self.assertEqual(len(test["args"]), len(ARGS[i].split()))
                    self.assertIs(test["practice"], j == 0)
                    self.assertEqual("score" in test, i >= 5 and bool(test["expected"]))
                    self.assertTrue(verdict(i, test, test["expected"]))
                    self.assertEqual(explain(i, test, test["expected"]), "")
                    if j <= 1:
                        reference = make_case(i, test["args"], practice=j == 0)
                        self.assertTrue(verdict(i, reference, test["expected"]))
                        self.assertEqual(test.get("score"), reference.get("score"))
                    for bad in (None, True, 1.0, (), "0", [None], [True], [2.5], [[]]):
                        self.assertFalse(verdict(i, test, bad))
                        self.assertTrue(explain(i, test, bad))
        for call in SPEC["dependencies"]["calls"]:
            i = HOOKS.index(call["name"])
            self.assertEqual(make_case(i, call["args"])["expected"], call["expected"])

    def test_pixels(self):
        for test in SETS[0]:
            (pulses,) = test["args"]
            expected = []
            for j in range(0, len(pulses), 2):
                expected.extend([pulses[j + 1]] * pulses[j])
            self.assertEqual(test["expected"], expected)
        for test in SETS[1]:
            n, slips = test["args"]
            row = [-1] * n
            for k, _, shade in sorted(slips, key=lambda slip: slip[1]):
                if shade != -1:
                    row[k] = shade
            self.assertEqual(test["expected"], row)

    def test_longest_overlap(self):
        long_pairs = [t for t in SETS[2] if len(t["args"][0]) == 50000]
        self.assertEqual(sorted(len(t["expected"]) for t in long_pairs), [99998, 100000])
        words = [list(w) for n in range(1, 6) for w in product(range(2), repeat=n)]
        for left, right in product(words, repeat=2):
            size = max(k for k in range(min(len(left), len(right)) + 1) if left[len(left) - k :] == right[:k])
            self.assertEqual(make_case(2, [left, right])["expected"], left + right[size:])

    def test_mend(self):
        for test in SETS[3]:
            row, sums = test["args"]
            result = test["expected"]
            self.assertEqual(len(row), len(result))
            self.assertTrue(all(0 <= x <= 9 for x in result))
            for i, shade in enumerate(row):
                if shade != -1:
                    self.assertEqual(result[i], shade)
            for a, b, total in sums:
                self.assertEqual(sum(result[a : b + 1]), total)
        for row in product(range(4), repeat=3):
            a, b, c = row
            reports = [[0, 1, a + b], [1, 2, b + c], [0, 2, a + b + c]]
            self.assertEqual(make_case(3, [[-1] * 3, reports])["expected"], list(row))

    def test_edge_sizes(self):
        self.assertEqual(len(make_case(0, [[4, 9] * 4096])["expected"]), 16384)
        self.assertEqual(make_case(1, [4096, []])["expected"], [-1] * 4096)
        self.assertEqual(make_case(2, [[0] * 50000, [0] * 50000])["expected"], [0] * 50000)
        self.assertEqual(make_case(2, [[0] * 50000, [1] * 50000])["expected"], [0] * 50000 + [1] * 50000)
        reports = [[i, i, i % 10] for i in range(4096)] * 2
        self.assertEqual(make_case(3, [[-1] * 4096, reports])["expected"], [i % 10 for i in range(4096)])
        self.assertEqual(SETS[4][-1]["expected"], 199)
        self.assertEqual(SETS[5][-1]["score"], 398)
        self.assertEqual(SETS[6][-1]["score"], [199, 1592])
        self.assertEqual(len(SETS[6][-1]["args"][1]), 2000)

    def check_network(self, n, links, deadline, strips):
        routes = list(paths(n, links))
        first = min((t for t, _ in routes), default=-1)
        self.assertEqual(make_case(4, [n, links])["expected"], first)
        for i, limit, plans in [
            (5, deadline, list(options(routes, 2, deadline))),
            (6, strips, list(options(routes, strips))),
        ]:
            test = make_case(i, [n, links, limit])
            best = min((score for score, _ in plans), default=None)
            self.assertEqual(test.get("score"), best)
            self.assertEqual(verdict(i, test, []), not plans)
            self.assertTrue(verdict(i, test, test["expected"]))
            for score, plan in plans:
                self.assertEqual(verdict(i, test, plan), score == best)

    def test_brute_force(self):
        rng = Random(3903)
        for _ in range(320):
            n = rng.randint(2, 5)
            links = []
            for _ in range(rng.randrange(11)):
                a, b = rng.sample(range(n), 2)
                t = rng.randrange(6)
                links.append([a, b, t, t + rng.randint(1, 3)])
            self.check_network(n, links, rng.randrange(9), rng.randint(1, 3))
        for i in (5, 6):
            n, links, _ = SETS[i][0]["args"]
            self.check_network(n, links, 4, 3)

    def test_shortcut_and_ties(self):
        test = SETS[5][0]
        n, links, deadline = test["args"]
        routes = [p for t, p in paths(n, links) if t <= deadline]
        self.assertEqual([p for p in routes if len(p) <= 3], [(0, 1, 2)])
        self.assertTrue(all(set(p) & {0, 1, 2} for p in routes))
        self.assertTrue(verdict(5, test, [6, 7, 8, 2, -1, 0, 3, 4, 5]))
        ties = make_case(5, [2, [[0, 1, 0, 1]] * 3, 1])
        for a, b in product(range(3), repeat=2):
            self.assertEqual(verdict(5, ties, [a, -1, b]), a != b)

    def test_same_finish_fewer_contacts(self):
        test = SETS[6][-2]
        self.assertEqual(test["score"], [2, 4])
        self.assertTrue(verdict(6, test, [0, 1, -1, 4, -1, 5]))
        self.assertTrue(verdict(6, test, [4, -1, 5, -1, 2, 3]))
        self.assertFalse(verdict(6, test, [0, 1, -1, 2, 3, -1, 5]))

    def test_wrong_answers(self):
        for i, bad, reason in [
            (0, [2] * 9, "Pair 1"),
            (1, [4, -1, 1, -1, 2, 8], "version"),
            (2, [0] * 8, "overlap"),
            (3, [2, 0, 0, 0, 5], "report"),
            (4, 5, "contact 0"),
            (5, [0, 1, 2, -1, 0, 3, 4, 5], "reuses"),
            (5, [0, 1, 2, -1], "empty"),
            (5, [-1, 0], "empty"),
            (5, [0, -1, 2], "ends"),
            (5, [2], "leaves"),
            (5, [0, 1, 2], "needs 2"),
            (5, [0, -2], "does not exist"),
            (5, [9], "does not exist"),
            (6, [9, -1, 0, 1, 2, -1, 10], "tick 6"),
        ]:
            test = SETS[i][0]
            self.assertFalse(verdict(i, test, bad))
            self.assertIn(reason, explain(i, test, bad))
        links = [[0, 1, 0, 3], [1, 2, 2, 4], [0, 2, 1, 5], [0, 2, 2, 6]]
        test = make_case(5, [3, links, 5])
        self.assertIn("already left", explain(5, test, [0, 1, -1, 2]))
        self.assertIn("deadline", explain(5, test, [2, -1, 3]))
        test = make_case(6, [3, links + [[1, 2, 3, 5]], 1])
        self.assertIn("needs only 1", explain(6, test, [0, 4]))


class Gameplay(unittest.TestCase):
    def test_walkthrough(self):
        for i in range(7):
            files = project(i)
            warm = play("py", files, i, i, 0, practice=True)
            self.assertTrue(warm.get("pass"), warm.get("error"))
            self.assertEqual(warm["checked"], 1)
            self.assertEqual(warm["trace"], [])
            result = play("py", files, i, i, 1)
            self.assertTrue(result.get("pass"), result.get("error") or result.get("detail"))
            self.assertEqual(result["checked"], sum(map(len, SETS[: i + 1])))
            self.assertEqual(result["focus"]["problem"], SETS[i][1])
            self.assertEqual(result["problem"], SETS[i][0])
            if i < 6:
                self.assertEqual(result["trace"], [])
        trace = {entry["name"]: entry for entry in result["trace"]}
        self.assertEqual(set(trace), set(HOOKS[:6]))
        self.assertEqual(trace["unroll"]["count"], 2)
        receipts = result["receipts"]
        self.assertEqual(
            [r["shades"] for r in receipts], [SPEC["dependencies"]["calls"][k]["expected"] for k in (1, 3, 4)]
        )
        links = result["problem"]["args"][1]
        used = set()
        for row, hook in zip(receipts, ("reserve", "arrival")):
            used.update(row["route"])
            self.assertEqual(
                trace[hook]["sample"]["args"][1], [link for j, link in enumerate(links) if j not in used]
            )

    def test_each_instrument_gates_the_transfer(self):
        for i in range(6):
            files = project(6)
            files["main.py"] += f"\n{HOOKS[i]} = lambda *args: {0 if i == 4 else []}\n"
            result = play("py", files, 6, 6, 0)
            self.assertFalse(result["pass"])
            self.assertIsNone(result["case"])
            self.assertEqual(result["level"], i)
            self.assertIn("strip", result["detail"])

    def test_greedy(self):
        files = project(6)
        files["main.py"] = files["main.py"].replace(DELIVER, GREEDY)
        self.assertTrue(play("py", files, 6, 6, 0, practice=True)["pass"])
        miss = play("py", files, 6, 6, 0)
        self.assertFalse(miss["pass"])
        self.assertEqual(miss["answer"], [9, -1, 0, 1, 2, -1, 10])
        self.assertIn("tick 6", miss["detail"])
        self.assertIn("tick 4", miss["detail"])

    def test_errors_and_previous_jobs(self):
        files = project(1)
        files["main.py"] += "\ndef unroll(pulses):\n    print('bad decoder')\n    return []\n"
        miss = play("py", files, 1, 1, 0)
        self.assertEqual(miss["problem"], SETS[0][0])
        self.assertIn("bad decoder", miss["log"])
        files["main.py"] += "\ndef collate(n, slips):\n    return 1 // 0\n"
        crash = play("py", files, 1, 1, 0)
        self.assertIn("ZeroDivisionError", crash["error"])
        self.assertEqual(crash["problem"], SETS[1][0])
        for bad in (-1, False, 1.0, len(SETS[1])):
            self.assertRaises(ValueError, play, "py", files, 1, 1, bad)


if __name__ == "__main__":
    unittest.main()
