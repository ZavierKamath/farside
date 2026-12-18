"""Check the flight judge independently, including every legal short command vector."""

import unittest
from itertools import pairwise, product

if __package__:
    from .cases import ARGS, HOOKS, PRACTICE, SETS, explain, simulate, verdict
else:
    from cases import ARGS, HOOKS, PRACTICE, SETS, explain, simulate, verdict


def replay(case, commands, gust_at=None):
    """Apply one fixed vector, including the part after an optional gust."""
    level = case["level"]
    lane, rows, *rest = case["args"]
    width = len(rows[0])
    pulses = len(commands) - commands.count(0)
    if level != 2 and (pulses > rest[1] or any(a and b for a, b in pairwise(commands))):
        return None
    path = []
    for i, cmd in enumerate(commands):
        lane += cmd
        if lane not in range(width) or rows[i][lane] == 9:
            return None
        lane += rows[i][lane]
        if lane not in range(width):
            return None
        if i == gust_at:
            lane += rest[2][i]
            if lane not in range(width):
                return None
        if level == 2 and rest[0][i] not in (lane, -1):
            return None
        path.append(lane)
    value = pulses if level == 2 else sum(row[j] for row, j in zip(rest[0], path))
    return value, path


def brute(case):
    # Enumerate whole flights even on diverted skies. A backup may disagree
    # with the submitted flight only AFTER the gust, so group by shared prefix.
    n = len(case["args"][1])
    gusts = (
        [i for i, g in enumerate(case["args"][-1]) if g] if case["level"] == 6 else []
    )
    ordinary = {}
    backups = {}
    for cmds in product((-1, 0, 1), repeat=n):
        normal = replay(case, cmds)
        if normal:
            ordinary[cmds] = normal[0]
        for i in gusts:
            branch = replay(case, cmds, i)
            if branch:
                key = cmds[: i + 1]
                backups[key] = max(backups.get(key, 0), branch[0])
    scores = {}
    for cmds, value in ordinary.items():
        choices = [backups.get(cmds[: i + 1]) for i in gusts]
        if None not in choices:
            scores[cmds] = min([value] + choices)
    return scores


class FlightCases(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(len(SETS), 7)
        self.assertEqual(set(PRACTICE), set(range(7)))
        self.assertEqual(
            HOOKS, ["trim", "forecast", "route", "shutter", "basin", "survey", "pilot"]
        )
        for level, group in enumerate(SETS):
            self.assertTrue(16 <= len(group) <= 24)
            self.assertIs(PRACTICE[level]["practice"], True)
            for i, case in enumerate([PRACTICE[level], *group]):
                with self.subTest(level=level, case=i):
                    self.assertEqual(case["level"], level)
                    self.assertEqual(len(case["args"]), len(ARGS[level].split()))
                    self.assertEqual("score" in case, level in (2, 5, 6))
                    answer = case["expected"]
                    self.assertTrue(verdict(case, answer))
                    if "score" in case:
                        self.assertIs(type(case["score"]), int)
                        self.check_flight(case, answer)
                    if level in (5, 6) and not case.get("practice"):
                        for row in case["args"][2]:
                            self.assertTrue(all(1 <= x <= 12 for x in row))

    def check_flight(self, case, answer):
        flight = simulate(case["level"], case, answer)
        self.assertIsNone(flight["crash"])
        self.assertEqual(len(answer), len(case["args"][1]))
        normal, path = replay(case, answer)
        self.assertEqual(flight["path"], path)
        i = flight["worst"]
        if i is None:
            self.assertEqual(flight["score"], normal)
            self.assertEqual((flight["recovery"], flight["commands"]), ([], []))
            return
        commands = flight["commands"]
        self.assertEqual(len(commands), len(answer))
        self.assertEqual(commands[: i + 1], answer[: i + 1])
        self.assertEqual(flight["recovery"][:i], path[:i])
        self.assertEqual(
            replay(case, commands, i), (flight["score"], flight["recovery"])
        )

    def test_brute_force(self):
        for level in (2, 5, 6):
            tied = False
            for i, case in enumerate([PRACTICE[level], *SETS[level]]):
                n = len(case["args"][1])
                if n > 6:
                    continue
                with self.subTest(level=level, case=i):
                    scores = brute(case)
                    best = (min if level == 2 else max)(scores.values())
                    self.assertEqual(case["score"], best)
                    tied |= list(scores.values()).count(best) > 1
                    for cmds in product((-1, 0, 1), repeat=n):
                        actual = simulate(level, case, list(cmds))
                        self.assertEqual(actual["score"], scores.get(cmds), cmds)
                        self.assertEqual(
                            verdict(case, list(cmds)), scores.get(cmds) == best, cmds
                        )
            self.assertTrue(tied, level)

    def test_story(self):
        for level in (2, 5, 6):
            case = SETS[level][0]
            wind = case["args"][1]
            self.assertTrue(7 <= len(wind) <= 10 and 3 <= len(wind[0]) <= 4)
            self.assertTrue(any(9 in row for row in wind))
            scores = brute(case)
            best = (min if level == 2 else max)(scores.values())
            self.assertEqual(best, case["score"])
            for cmds, value in scores.items():
                if value == best:
                    self.assertGreaterEqual(sum(map(abs, cmds)), 2)
                    self.assertTrue(verdict(case, list(cmds)))
        pilot = SETS[6][0]
        practice = PRACTICE[6]
        self.assertEqual(practice["args"][:-1], pilot["args"][:-1])
        self.assertFalse(any(practice["args"][-1]))
        plain = brute(practice)
        best_plain = max(plain.values())
        for cmds, value in plain.items():
            if value == best_plain:
                flight = simulate(6, pilot, list(cmds))
                self.assertEqual(flight["crash"], 4)
                self.assertEqual(flight["ordinary"]["score"], 59)
                self.assertEqual(flight["diversion"][-1], 4)
                self.assertFalse(verdict(pilot, list(cmds)))
                detail = explain(6, SETS[6][6], list(cmds))
                for text in ("59", "Gust at 3", "15 + 6 + 28 = 49", "53"):
                    self.assertIn(text, detail)
        flight = simulate(6, pilot, pilot["expected"])
        self.assertTrue(0 < flight["worst"] < len(flight["path"]) - 1)
        self.assertNotEqual(flight["commands"], pilot["expected"])

    def test_instruments(self):
        self.assertEqual(SETS[0][0]["expected"], 2)
        self.assertEqual(SETS[1][0]["expected"], [2, 2, 2, 1, -1, 1, -1])
        self.assertEqual(SETS[3][0]["expected"], [1, 4])
        self.assertEqual(PRACTICE[4]["expected"], [6, 7, 12])
        self.assertEqual(SETS[4][0]["expected"], [22, 23, 30, 31, 32, 39, 40])
        self.assertEqual(SETS[4][5]["expected"], [12, 13])
        self.assertEqual(SETS[4][6]["expected"], [8, 9])
        for case in SETS[1][:-1]:
            n, reports = case["args"]
            pushes = [sum(x for a, b, x in reports if a <= i <= b) for i in range(n)]
            self.assertEqual(case["expected"], [min(2, max(-2, x)) for x in pushes])
        for case in SETS[3][:-1]:
            data, limit = case["args"]
            spans = (
                [i, j]
                for i in range(len(data))
                for j in range(i, len(data))
                if max(data[i : j + 1]) - min(data[i : j + 1]) <= limit
            )
            self.assertEqual(case["expected"], max(spans, key=lambda p: p[1] - p[0]))

    def test_failures(self):
        for case, answer, at, text in [
            (PRACTICE[2], [0, 0, 0], 1, "Gate requires lane 0"),
            (SETS[2][0], [0] * 9, 2, "storm"),
            (PRACTICE[5], [-1, 1, 0], 1, "settle"),
            (PRACTICE[5], [-1, 0, 1], 2, "fuel"),
            (SETS[6][1], [1], 0, "Gust"),
        ]:
            level = case["level"]
            result = simulate(level, case, answer)
            self.assertEqual(result["crash"], at)
            self.assertIsNone(result["score"])
            detail = explain(level, case, answer)
            self.assertIn(f"Column {at}", detail)
            self.assertIn(text, detail)
        # The pulse reaches lane 1. A gust pushes back to lane 0, where a
        # mandatory coast would leave the sky one column later.
        lost = {
            "level": 6,
            "args": [0, [[0, 0, 0], [-1, 0, 0]], [[1] * 3, [1] * 3], 2, [-1, 0]],
        }
        result = simulate(6, lost, [1, 0])
        self.assertEqual((result["worst"], result["crash"]), (0, 1))
        self.assertIn("Must coast at 1", explain(6, lost, [1, 0]))
        blown = simulate(6, SETS[6][5], [1, 0])
        self.assertEqual((blown["path"], blown["crash"], blown["worst"]), ([2], 0, 0))

    def test_diagnostics(self):
        self.assertIn("0 +2 = 2", explain(0, SETS[0][0], 0))
        self.assertIn("+2 +1 -2 = 1", explain(1, SETS[1][0], [2, 2, 2, 0, -1, 1, -1]))
        self.assertIn("8 − (4) = 4", explain(3, SETS[3][0], [0, 4]))
        self.assertIn("2 × 5 + 2 = 12", explain(4, PRACTICE[4], [6, 7]))
        self.assertIn("1 + 2 + 3 = 6", explain(5, PRACTICE[5], [0, 0, 0]))
        # Commands, lanes and wind are spelled out in words, with the numbers.
        trim = explain(0, SETS[0][0], 0)
        for text in ("trim returned 0", "should return 2", "burn, up one lane", "2 lanes down"):
            self.assertIn(text, trim)
        self.assertIn("A failed move returns -1", explain(0, SETS[0][1], 0))
        self.assertIn("No front covers column 3", explain(1, SETS[1][1], [0, 0, 0, 1]))
        self.assertIn("1 total,", explain(1, SETS[1][0], [1]))
        self.assertIn("one of that length starts earlier, at beat 1", explain(3, SETS[3][0], [5, 8]))
        self.assertIn("Return each index once", explain(4, PRACTICE[4], [7, 6]))
        self.assertIn("plus 1 that", explain(4, SETS[4][0], [16] + SETS[4][0]["expected"]))
        self.assertIn("gates[1] = 0", explain(2, PRACTICE[2], [0, 0, 0]))
        self.assertIn("4 commands, but the flight has only 3", explain(2, PRACTICE[2], PRACTICE[2]["expected"] + [0]))
        self.assertIn("pulse number 2", explain(5, PRACTICE[5], [-1, 0, 1]))

    def test_shape(self):
        for level, case in PRACTICE.items():
            for answer in (None, 2.0, True, "0", [False], [1.0], [[1]]):
                self.assertFalse(verdict(case, answer))
                self.assertTrue(explain(level, case, answer))
            if level in (2, 5, 6):
                cmds = case["expected"]
                for answer in (
                    cmds[:-1],
                    cmds + [0],
                    [2] + cmds[1:],
                    [False] + cmds[1:],
                ):
                    self.assertFalse(verdict(case, answer))


if __name__ == "__main__":
    unittest.main()
