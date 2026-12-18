"""Lock the difficulty curve, the live instrument chain and on-disk safety properties."""

import itertools
import tempfile
import unittest
from pathlib import Path

from examples import GREEDY, WATCH, project
from game import Conflict, Project, explain, observe
from observations import PRACTICE, SETS, can_reach, optimum, periods, tracks, verdict


class Astronomy(unittest.TestCase):
    def test_cases(self):
        self.assertEqual([len(s) for s in SETS], [20, 18, 18, 16, 20, 18, 15])
        for group in SETS:
            for test in group:
                self.assertTrue(verdict(test, test["expected"]))
        for test in SETS[3]:
            self.assertEqual(tracks(*test["args"]), [tuple(test["expected"])])
        for test in SETS[4]:
            self.assertEqual(periods(*test["args"]), [tuple(test["expected"])])
        # A single valuable slot or the highest-sum plan must not clear dawn.
        greedy_wins = 0
        for test in SETS[6]:
            base, frames, dips, slots, budget = test["args"]
            self.assertEqual(tracks(base, frames), [tuple(test["track"])])
            self.assertEqual(periods(dips), [tuple(test["period"])])
            self.assertGreaterEqual(len(test["expected"]), 3)
            greedy_wins += verdict(test, optimum(slots, budget, test["eligible"])[1])
        self.assertLessEqual(greedy_wins, 7)

    def test_brute_force(self):
        for test in SETS[5][:8] + SETS[6][:4]:
            slots, budget = test["args"][-2:]
            best = 0
            for take in itertools.product((False, True), repeat=len(test["eligible"])):
                path = [slots[i] for i, use in zip(test["eligible"], take) if use]
                if sum(s[2] for s in path) > budget:
                    continue
                if not all(can_reach(a, b) for a, b in zip(path, path[1:])):
                    continue
                values = [s[3] for s in path]
                best = max(best, sum(values) - (max(values, default=0) if "track" in test else 0))
            self.assertEqual(best, test["score"])

    def test_rehearsals(self):
        self.assertEqual(sorted(PRACTICE), [0, 3, 4, 5, 6])
        for level, test in PRACTICE.items():
            with self.subTest(level=level):
                files = project(level)
                if level == 6:
                    files["main.py"] = files["main.py"].replace(WATCH, GREEDY)
                result = observe("py", files, level, level, 0, True)
                self.assertTrue(result["pass"], result)
                self.assertEqual(result["checked"], 1)
                self.assertTrue(verdict(test, result["answer"]))

    def test_explanations(self):
        self.assertIn("4 readings", explain(0, SETS[0][1], 16))
        self.assertIn("Start at 9", explain(0, SETS[0][2], 30))
        self.assertIn("3.5", explain(0, SETS[0][3], 3))
        self.assertIn("No slot", explain(6, SETS[6][0], [-1]))
        self.assertIn("integers", explain(6, SETS[6][0], [3.2]))
        self.assertIn("0 is a fixed star", explain(3, PRACTICE[3], [0, 0]))

    def test_explanations_name_the_cause(self):
        # Each message quotes the returned value and the concrete numbers behind the rule.
        practice = explain(0, PRACTICE[0], 56)
        for text in ("clean returned 56", "240 and 90", "62 / 5 = 12.4", "rounds to 12"):
            self.assertIn(text, practice)
        self.assertIn("average 10.67", explain(0, dict(args=[[10, 11, 11]], expected=11), 10))
        stars = SETS[1][0]["expected"]
        self.assertIn(f"x = {stars[0]}", explain(1, SETS[1][0], stars[1:]))
        self.assertIn("x = 999", explain(1, SETS[1][0], stars + [999]))
        self.assertIn("left to right", explain(1, SETS[1][0], stars[::-1]))
        self.assertIn("[x, step]", explain(3, PRACTICE[3], [1]))
        self.assertIn("0 to 4", explain(4, PRACTICE[4], [9, 5]))
        self.assertIn("larger gap", explain(4, dict(args=[[0, 4, 8, 12, 16, 20]], expected=[0, 4]), [0, 2]))
        self.assertIn("time order", explain(5, PRACTICE[5], [1, 0]))
        self.assertIn("over the budget of 4", explain(5, PRACTICE[5], [0, 1, 2]))
        self.assertIn("worth 5", explain(5, PRACTICE[5], [0]))
        for level, test in PRACTICE.items():
            for answer in (None, 7, [], [99]):
                with self.subTest(level=level, answer=answer):
                    self.assertTrue(explain(level, test, answer))

    def test_chain(self):
        files = project(6)
        result = observe("py", files, 6, 6, 0)
        self.assertTrue(result["pass"])
        self.assertEqual(result["checked"], 125)
        files["main.py"] = files["main.py"].replace(WATCH, GREEDY)
        self.assertIn("46 − 36 = 10", observe("py", files, 6, 6, 0)["detail"])
        files["lens.py"] = "def clean(x): return 0\ndef stars(row): return []"
        result = observe("py", files, 6, 6, 0)
        self.assertFalse(result["pass"])
        self.assertEqual(result["level"], 1)
        self.assertEqual(len(result["problem"]["args"][0]), 84)
        for i in [4, 5]:
            self.assertEqual(observe("py", files, 6, i, 0)["level"], 0)

    def test_replay(self):
        answer = observe("py", project(0), 0, 0, 1)
        self.assertEqual(answer["answer"], 12)
        self.assertIn("cluster", answer["log"])
        self.assertEqual(answer["focus"]["case"], 1)
        self.assertEqual(answer["focus"]["answer"], 10)
        self.assertIn("9, 10, 10, 11", answer["focus"]["log"])
        bad = {"main.py": "def clean(xs): return 12"}
        self.assertFalse(observe("py", bad, 0, 0, 0)["pass"])
        bug = {"main.py": 'def clean(xs):\n    if xs[0]==9: raise ValueError("oops")\n    return 12'}
        error = observe("py", bug, 0, 0, 0)
        self.assertIn("oops", error["error"])
        self.assertEqual(error["case"], 1)


class Files(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        self.game = Project(self.home, "py")

    def act(self, op, **kwargs):
        return self.game.act(dict(op=op, rev=self.game.info()["rev"], **kwargs))

    def test_play(self):
        with self.assertRaises(ValueError):
            self.act("move", level=1)
        self.assertEqual(self.act("run")["answer"], 56)
        for i in range(7):
            if i:
                self.act("move", level=i)
            for name, code in project(i).items():
                self.act("save", name=name, text=code)
            self.assertTrue(self.act("run")["pass"])
            self.game = Project(self.home, "py")
            self.assertEqual(self.game.state["wins"], list(range(i + 1)))
        self.act("save", name="main.py", text="def broken(")
        self.assertIn("SyntaxError", self.act("run")["error"])
        self.assertEqual(self.act("read_win")["files"], project(6))
        self.assertEqual(self.act("move", level=0)["files"]["main.py"], "def broken(")

    def test_practice_progress(self):
        self.assertTrue(self.game.info()["practice"])
        self.act("save", name="main.py", text="def clean(xs): return 12")
        self.assertTrue(self.act("practice")["pass"])
        self.assertFalse(self.game.state["wins"])
        with self.assertRaises(ValueError):
            self.act("move", level=1)
        self.assertFalse(self.act("full")["practice"])
        self.game = Project(self.home, "py")
        self.assertFalse(self.game.info()["practice"])
        result = self.act("run")
        self.assertFalse(result["pass"])
        self.assertEqual(result["case"], 1)

    def test_writes(self):
        for bad in ["/tmp/unsafe.py", "../other.py", ".night/progress.json", "a/../../other.py"]:
            with self.assertRaises(ValueError):
                self.act("save", name=bad, text="")
        old = self.game.info()
        f = self.game.root / "main.py"
        f.write_text("saved elsewhere")
        with self.assertRaises(Conflict):
            self.game.act(dict(op="save", name="main.py", text="stale", rev=old["rev"]))
        self.assertEqual(f.read_text(), "saved elsewhere")
        (self.game.root / "shortcut.py").symlink_to(f)
        with self.assertRaises(ValueError):
            self.act("save", name="shortcut.py", text="through a link")
        self.assertNotIn("shortcut.py", self.game.snapshot())

    def test_restore(self):
        self.act("save", name="main.py", text=project(0)["main.py"])
        self.act("run")
        self.act("move", level=1)
        self.assertIn("def stars", self.act("read_win")["files"]["main.py"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
