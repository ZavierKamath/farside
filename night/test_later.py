"""Interfaces shared by the fleet and lake. Run from the night/ directory."""

import json
import tempfile
import unittest

from engines import LANGUAGES, run
from engines.starters import HOOKS, JOBS
from game import Project
from lake import cases as lake
from relay import cases as fleet


class LaterChapters(unittest.TestCase):
    def test_starters(self):
        for chapter, calls in [(3, fleet), (4, lake)]:
            start = (chapter - 1) * JOBS
            for j, name in enumerate(calls.HOOKS):
                self.assertEqual((name, calls.ARGS[j]), HOOKS[start + j][:2])
            for lang, platform in LANGUAGES.items():
                if not platform["available"]:
                    continue
                with self.subTest(chapter=chapter, lang=lang), tempfile.TemporaryDirectory() as home:
                    project = Project(home, lang, chapter=chapter)
                    source = project.snapshot()[project.main] + "".join(
                        project.stub(i) for i in range(1, JOBS)
                    )
                    args = [(name, calls.PRACTICE[i]["args"]) for i, name in enumerate(calls.HOOKS)]
                    # The real adapter must also accept the largest scheduled
                    # graphs, 50,000-pixel strips and 160 by 160 surveys.
                    args.extend(
                        (calls.HOOKS[i], test["args"]) for i, tests in enumerate(calls.SETS) for test in tests
                    )
                    result = run(lang, {project.main: source}, args, start + JOBS - 1)
                    self.assertFalse(result["error"], result["error"])
                    self.assertEqual(len(result["answers"]), len(args))
                    self.assertEqual(
                        result["answers"][:JOBS],
                        [[1, 7, 2, 3], [], [], [], 0, [], []] if chapter == 3 else [8, 0, [], [], [], [], []],
                    )

    def test_chapter_isolation(self):
        with tempfile.TemporaryDirectory() as home:
            for chapter in range(1, 5):
                game = Project(home, "py", chapter=chapter)
                game.act({"op": "save", "rev": game.info()["rev"], "name": "draft.py", "text": str(chapter)})
            for chapter in range(1, 5):
                game = Project(home, "py", chapter=chapter)
                self.assertEqual(game.snapshot()["draft.py"], str(chapter))
                self.assertTrue(game.info()["practice"])
                with self.assertRaises(ValueError):
                    game.act({"op": "move", "level": 6, "rev": game.info()["rev"]})

    def test_custom_chapter_id(self):
        for chapter, cases in [(3, fleet), (4, lake)]:
            result = run(
                "custom",
                {"run.sh": 'printf "0\\n" > "$2"\ncat "$1"'},
                [(cases.HOOKS[0], cases.PRACTICE[0]["args"])],
                JOBS * (chapter - 1),
            )
            request = json.loads(result["log"])
            self.assertEqual((request["chapter"], request["level"]), (chapter, 0))
