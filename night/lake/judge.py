"""Run a lake project and feed its survey readings into the story calls."""

from copy import deepcopy
from itertools import chain

from engines import session

from .cases import HOOKS, PRACTICE, SETS, SURVEY, area, explain, make_case, tips, verdict


class Fault(Exception):
    """Stop at the call the player needs to repair."""


def play(lang, files, opened, level, selected, practice=False):
    with session(lang, files, 21 + opened) as batch:
        try:
            return Lake(batch).run(level, selected, practice)
        except Fault as fault:
            return fault.args[0]


class Lake:
    def __init__(self, batch):
        self.batch = batch
        self.trace = {}

    def calls(self, jobs):
        if not jobs:
            return [], ""
        result = self.batch([(HOOKS[test["level"]], test["args"]) for _, test in jobs])
        if result["error"]:
            if "failed_index" in result or len(jobs) == 1:
                n, test = jobs[result.get("failed_index", 0)]
                result.update(level=test["level"], case=n, problem=test)
            result.update({"pass": False, "trace": list(self.trace.values())})
            raise Fault(result)
        return result["answers"], result["log"]

    def checked(self, jobs):
        answers, log = self.calls(jobs)
        for (n, test), answer in zip(jobs, answers, strict=True):
            i = test["level"]
            if not verdict(i, test, answer):
                if len(jobs) > 1:
                    repeat = self.batch([(HOOKS[i], test["args"])])
                    if not repeat["error"] and repeat["answers"] == [answer]:
                        log = repeat["log"]
                detail = explain(i, test, answer)
                if n is None:
                    detail = f"Your {HOOKS[i]} reading failed during the survey. " + detail
                raise Fault(
                    {
                        "pass": False,
                        "level": i,
                        "case": n,
                        "problem": test,
                        "answer": answer,
                        "log": log,
                        "detail": detail,
                        "trace": list(self.trace.values()),
                    }
                )
        return answers, log

    def measure(self, *tests):
        answers, _ = self.checked([(None, t) for t in tests])
        for test, answer in zip(tests, answers):
            name = HOOKS[test["level"]]
            if name not in self.trace:
                self.trace[name] = {"name": name, "count": 0, "sample": {**test, "expected": answer}}
            self.trace[name]["count"] += 1
        return answers

    def columns(self, floors, caps, marks):
        tests = [
            make_case(0, [floor, min(cap, mark)])
            for mark in marks
            for floor, cap in zip(floors, caps, strict=True)
        ]
        values = self.measure(*tests)
        n = len(floors)
        return [values[i : i + n] for i in range(0, len(values), n)]

    def story(self, level):
        test = deepcopy(SETS[level][0])
        if level < 3:
            return test

        args = test["args"]
        ground = args[0] if level == 3 else SURVEY["ground"]
        floors = list(chain.from_iterable(ground))
        trough = SETS[1][0] if level == 3 else make_case(1, [floors, SURVEY["supply"]])
        mark, caps = self.measure(trough, make_case(2, [ground]))
        if level == 3:
            args[1][3] = mark
            test["caps"] = caps
            readings = self.columns(floors, caps, args[1])
            # Every column has already passed the independent reference check.
            test["expected"] = [sum(values) for values in readings]
            return test

        [depths] = self.columns(floors, caps, [mark])
        width = len(ground[0])
        grid = [depths[i : i + width] for i in range(0, len(depths), width)]
        sounding = make_case(3, [ground, [mark]])
        if level == 4:
            self.measure(sounding)
            args[0] = grid
            return test

        [volume], box = self.measure(sounding, make_case(4, [grid, SETS[4][0]["args"][1]]))
        args[3] = SURVEY["supply"] - volume
        args[2][0] = area(box)
        if level == 6:
            [plan] = self.measure(make_case(5, args[:4]))
            ends = tips(args[0], plan)
            total = sum(args[2][i] for i in plan)
            self.trace["terrace"]["note"] = (
                f"Your unrestricted plan gains {total} squares. Its tips {ends} "
                f"need {len(ends)} crews. You have {args[4]}."
            )
        return test

    def run(self, level, selected, practice):
        cases = [PRACTICE[level]] if practice else SETS[level]
        if type(selected) is not int or not 0 <= selected < len(cases):
            raise ValueError("Unknown call.")

        def instrument(n):
            test = cases[n] if practice or n else self.story(level)
            [answer], log = self.checked([(n, test)])
            if not practice and n == 0 and level == 1:
                profile, water = test["args"]
                marks = [answer, answer + 1]
                low, high = self.columns(profile, [marks[1]] * len(profile), marks)
                self.trace["depth"]["note"] = (
                    f"Mark {answer} uses {sum(low)} of {water} units. Mark {answer + 1} needs {sum(high)}."
                )
            return {"case": n, "problem": test, "answer": answer, "log": log}

        focus = instrument(selected)
        story = instrument(0) if selected else focus
        checks = (
            []
            if practice
            else [
                (n, test)
                for i in range(level + 1)
                for n, test in enumerate(SETS[i])
                if i != level or n not in (selected, 0)
            ]
        )
        self.checked(checks)
        return {
            **story,
            "level": level,
            "pass": True,
            "focus": focus if selected else None,
            "trace": list(self.trace.values()),
            "checked": len(checks) + 1 + bool(selected),
        }
