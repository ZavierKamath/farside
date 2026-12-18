import json
from pathlib import Path
import tempfile
import unittest

from engines import LANGUAGES, session, starter
from game import Project
from examples import project as moon
from .cases import HOOKS, SETS, PRACTICE
from .examples import project, PILOT, GREEDY
from .judge import fly


class Gameplay(unittest.TestCase):
    def call(self, game, op, **kw):
        return game.act(dict(op=op, rev=game.info()["rev"], **kw))

    def test_unlock(self):
        with tempfile.TemporaryDirectory() as home:
            g = Project(home, "py", True)
            for i in range(7):
                if i:
                    self.call(g, "move", level=i)
                self.assertTrue(g.info()["practice"])
                self.assertIn("def " + HOOKS[i], g.snapshot()[g.main])
                for name, code in project(i).items():
                    self.call(g, "save", name=name, text=code)
                self.assertTrue(self.call(g, "practice")["pass"])
                self.assertNotIn(i, g.info()["wins"])
                self.call(g, "full")
                result = self.call(g, "run")
                self.assertTrue(result["pass"])
                self.assertEqual(result["checked"], sum(map(len, SETS[: i + 1])))
                self.assertEqual(self.call(g, "read_win")["files"], project(i))
            restored = Project(home, "py", True)
            self.assertEqual(restored.state["wins"], list(range(7)))
            self.assertFalse((Path(home) / "py").exists())

    def test_inheritance(self):
        with tempfile.TemporaryDirectory() as home:
            old = Project(home, "py")
            old.snapshot_win(6).write_text(json.dumps(moon(6)))
            before = old.snapshot()
            g = Project(home, "py", True)
            self.assertTrue(g.info()["inherited"])
            self.assertEqual(g.snapshot()["lens.py"], moon(6)["lens.py"])
            self.assertTrue(
                g.snapshot()["main.py"].startswith(moon(6)["main.py"].rstrip())
            )
            files = {**g.snapshot(), **project(6)}
            files["main.py"] = moon(6)["main.py"] + "\n" + files["main.py"]
            result = fly("py", files, 6, 6, 0, inherited=True)
            self.assertTrue(result["pass"])
            self.assertIn("clean", [entry["name"] for entry in result["trace"]])
            self.assertEqual(before, old.snapshot())
            files["main.py"] += "\ndef clean(r):return 0\n"
            self.assertIn("clean(", fly("py", files, 6, 6, 0, inherited=True)["error"])

    def test_real_measurements(self):
        files = project(6)
        for name, source, loss in [
            ("basin", "lambda im: []", 21),
            ("shutter", "lambda a,b: [0,0]", None),
        ]:
            broken = files | {"main.py": files["main.py"] + f"\n{name} = {source}\n"}
            result = fly("py", broken, 6, 6, 0)
            self.assertFalse(result["pass"])
            self.assertEqual(result["level"], HOOKS.index(name))
            self.assertIsNone(result["case"])
            self.assertGreater(result["loss"], 0)
            if loss:
                self.assertEqual(result["loss"], loss)
            self.assertLess(result["preview"]["flight"]["score"], SETS[6][0]["score"])
        for name, source in [
            ("forecast", "lambda n,f: []"),
            ("trim", "lambda a,b,c: 101"),
            ("survey", "lambda a,b,c,d: []"),
        ]:
            broken = files | {"main.py": files["main.py"] + f"\n{name} = {source}\n"}
            result = fly("py", broken, 6, 6, 0)
            self.assertFalse(result["pass"])
            self.assertEqual(result["level"], HOOKS.index(name))

    def test_gust(self):
        files = project(6)
        files["main.py"] = files["main.py"].replace(PILOT, GREEDY)
        self.assertTrue(fly("py", files, 6, 6, 0, True)["pass"])
        result = fly("py", files, 6, 6, 0)
        self.assertFalse(result["pass"])
        self.assertEqual(result["flight"]["crash"], 4)
        self.assertEqual(result["flight"]["ordinary"]["score"], 59)
        result = fly("py", project(6), 6, 6, 1)
        self.assertTrue(result["pass"])
        self.assertEqual(result["focus"]["case"], 1)
        self.assertIn("guaranteed light", result["focus"]["log"])
        self.assertEqual(result["flight"]["score"], 53)
        self.assertIn("survey", [entry["name"] for entry in result["trace"]])

    def test_every_recovery(self):
        good = project(6)
        replay = fly("py", good, 6, 6, 0)
        self.assertEqual(
            [b["score"] for b in replay["flight"]["branches"]], [61, 53, 56, 54, 55]
        )
        good["main.py"] += (
            "\nordinary=survey\ndef survey(s,w,l,f):\n    if len(w)==7 and s==1 and w[0]==[0,0,0,-1]:return []\n    return ordinary(s,w,l,f)\n"
        )
        broken = fly("py", good, 6, 6, 0)
        self.assertEqual(broken["level"], 5)
        self.assertIn("Gust at 1", broken["detail"])
        self.assertIsNone(broken["case"])

    def test_errors(self):
        files = project(3)
        files["main.py"] += "\ndef shutter(a,b): print(a[0]); return 1//0\n"
        r = fly("py", files, 3, 3, 0)
        self.assertIn("ZeroDivisionError", r["error"])
        self.assertEqual(r["problem"], SETS[3][0])
        self.assertIn("8", r["log"])
        self.assertRaises(ValueError, fly, "py", files, 3, 3, -1)

    def test_adapters(self):
        for lang, desc in LANGUAGES.items():
            if not desc["available"]:
                continue
            for inherited in (False, True):
                if inherited and lang == "custom":
                    continue
                with (
                    self.subTest(lang=lang, inherited=inherited),
                    tempfile.TemporaryDirectory() as home,
                ):
                    if inherited:
                        prior = Project(home, lang)
                        prior.snapshot_win(6).write_text(
                            json.dumps(
                                {
                                    prior.main: "".join(
                                        starter(lang, j) for j in range(7)
                                    )
                                }
                            )
                        )
                    g = Project(home, lang, True)
                    files = g.snapshot()
                    files[g.main] += "".join(g.stub(i) for i in range(1, 7))
                    with session(lang, files, 13, inherited=inherited) as batch:
                        out = batch(
                            [
                                (name, PRACTICE[i]["args"])
                                for i, name in enumerate(HOOKS)
                            ]
                        )
                        self.assertFalse(out["error"], out["error"])
                        self.assertEqual(
                            out["answers"], [1, [], [], [0, 0], [], [], []]
                        )
                        self.assertEqual(
                            bool(batch([("clean", [[11]])])["error"]), not inherited
                        )
