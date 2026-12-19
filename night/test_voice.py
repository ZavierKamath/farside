"""Keep the worked examples in the player's instructions executable."""

import ast
import json
import re
import unittest
from pathlib import Path

import observations as moon
from flight import cases as flight
from lake import cases as lake
from relay import cases as relay

ROOT = Path(__file__).parent
EXAMPLE = re.compile(r"`(\w+)\(([^`\n]*)\)` returns `([^`\n]+)`")


def observation(level, args, warmup):
    if level <= 2:
        if level == 0 and warmup:
            readings = [x for x in args[0] if x < 90]
            # The one warm-up explicitly permits both dropping the fraction
            # and rounding half up. Don't publish an example where they differ.
            n = len(readings)
            assert n and (sum(readings) % n) * 2 < n
            return {"expected": sum(readings) // n}
        return {"expected": (moon.brightness, moon.peaks, moon.shift)[level](*args)}
    if level in (3, 4):
        if level == 3 and warmup:
            base, frames = args
            points = []
            for frame in frames:
                assert set(base) <= set(frame)
                (dot,) = set(frame) - set(base)
                points.append(dot)
            step = points[1] - points[0]
            assert step and all(x == points[0] + step * i for i, x in enumerate(points))
            return {"expected": [points[0], step]}
        (answer,) = (moon.tracks if level == 3 else moon.periods)(*args)
        if level == 4 and warmup:
            phase, gap = answer
            assert all(t % gap == phase for t in args[0])
        return {"expected": list(answer)}
    if level == 5:
        return moon.shot_case(*args)
    base, frames, dips, slots, budget = args
    (track,) = moon.tracks(base, frames)
    (period,) = moon.periods(dips)
    case = moon.shot_case(slots, budget, (base, frames, track), (dips, period))
    if warmup:
        case["practice"] = True
        case["score"], case["expected"] = moon.optimum(slots, budget, case["eligible"])
    return case


class Instructions(unittest.TestCase):
    def test_every_task_has_a_working_example(self):
        for directory, chapter in [
            (ROOT, moon),
            (ROOT / "flight", flight),
            (ROOT / "relay", relay),
            (ROOT / "lake", lake),
        ]:
            voice = json.loads((directory / "voice.json").read_text())
            self.assertEqual(len(voice["levels"]), len(chapter.HOOKS))
            self.assertEqual(set(map(int, voice["practice"])), set(chapter.PRACTICE))
            for warmup, pages in (
                (False, enumerate(voice["levels"])),
                (True, voice["practice"].items()),
            ):
                for key, page in pages:
                    level = int(key)
                    with self.subTest(task=page["title"], warmup=warmup):
                        for field in ("brief", "rules", "hint", "nudge", "win", "fail"):
                            self.assertTrue(page[field].strip())
                            self.assertEqual(page[field].count("`") % 2, 0, field)
                        examples = EXAMPLE.findall(page["rules"])
                        self.assertEqual(len(examples), page["rules"].count(")` returns"))
                        self.assertIn(chapter.HOOKS[level], [ex[0] for ex in examples])
                        if chapter in (lake, relay):
                            first = chapter.PRACTICE[level] if warmup else chapter.SETS[level][0]
                            self.assertEqual(examples[0][0], chapter.HOOKS[level])
                            self.assertEqual(ast.literal_eval("[" + examples[0][1] + "]"), first["args"])
                        for name, arguments, result in examples:
                            args = ast.literal_eval("[" + arguments + "]")
                            value = ast.literal_eval(result)
                            i = chapter.HOOKS.index(name)
                            self.assertEqual(len(args), len(chapter.ARGS[i].split()))
                            if chapter in (lake, relay):
                                case = chapter.make_case(i, args, warmup)
                                self.assertTrue(chapter.verdict(i, case, value), (name, args, value))
                                continue
                            case = (
                                flight._case(i, args)
                                if chapter is flight
                                else observation(i, args, warmup and i == level)
                            )
                            self.assertIsNotNone(case, arguments)
                            self.assertTrue(
                                chapter.verdict(case, value),
                                f"{name}({arguments}) → {value}, expected {case['expected']}",
                            )
