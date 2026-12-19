"""Run the selected call, the real transfer and the unlocked regression sets."""

from copy import deepcopy

from engines import session

from .cases import HOOKS, PRACTICE, SETS, SPEC, explain, make_case, verdict


class Fault(Exception):
    """Carry the failed call back through a dependent transfer."""


def play(lang, files, opened, level, selected, practice=False):
    cases = [PRACTICE[level]] if practice else SETS[level]
    if type(selected) is not int or not 0 <= selected < len(cases):
        raise ValueError("Unknown call.")
    with session(lang, files, 14 + opened) as batch:
        relay = Relay(batch)
        try:
            return relay.run(level, selected, cases, practice)
        except Fault as fault:
            return {**fault.args[0], "trace": list(relay.trace.values())}


class Relay:
    def __init__(self, batch):
        self.batch = batch
        self.trace = {}

    def check(self, jobs):
        """Each job is (case number, problem, consequence for the photo)."""
        if not jobs:
            return [], ""
        calls = [(HOOKS[test["level"]], test["args"]) for _, test, _ in jobs]
        result = self.batch(calls)
        if result["error"]:
            failed = result.get("failed_index", 0 if len(jobs) == 1 else None)
            if failed is not None:
                number, test, context = jobs[failed]
                result.update(level=test["level"], case=number, problem=test)
                if context:
                    result["detail"] = context
            raise Fault(result)

        answers, log = result["answers"], result["log"]
        for k, ((number, test, context), answer) in enumerate(zip(jobs, answers, strict=True)):
            i = test["level"]
            if not verdict(i, test, answer):
                # Keep the original answer. Only attach an isolated log if
                # repeating this call actually produces that same answer.
                if len(jobs) > 1:
                    repeat = self.batch([calls[k]])
                    if not repeat["error"] and repeat["answers"] == [answer]:
                        log = repeat["log"]
                detail = explain(i, test, answer)
                raise Fault(
                    {
                        "pass": False,
                        "level": i,
                        "case": number,
                        "problem": test,
                        "answer": answer,
                        "log": log,
                        "detail": f"{context} {detail}" if context else detail,
                    }
                )
            if context:
                name = HOOKS[i]
                entry = self.trace.setdefault(
                    name, {"name": name, "count": 0, "sample": {**test, "expected": answer}}
                )
                entry["count"] += 1
        return answers, log

    def payload(self):
        calls = SPEC["dependencies"]["calls"]

        def read(k, strip, first=None):
            call = calls[k]
            args = deepcopy(call["args"])
            if first is not None:
                args[0] = first
            i = HOOKS.index(call["name"])
            return None, make_case(i, args), f"Photo strip {strip} cannot be packed."

        (left, gaps, bottom), _ = self.check([read(0, 0), read(2, 1), read(4, 2)])
        (top, middle), _ = self.check([read(1, 0, left), read(3, 1, gaps)])
        return [top, middle, bottom]

    def receive(self, test, answer, rows):
        n, links, _ = test["args"]
        routes = [[]]
        for j in answer:
            if j == -1:
                routes.append([])
            else:
                routes[-1].append(j)
        receipts = [
            {"strip": k, "shades": row, "route": route, "tick": links[route[-1]][3]}
            for k, (row, route) in enumerate(zip(rows, routes, strict=True))
        ]
        deadline = max(item["tick"] for item in receipts)
        used = set(routes[0])
        after_one = [link for j, link in enumerate(links) if j not in used]
        used.update(routes[1])
        after_two = [link for j, link in enumerate(links) if j not in used]
        self.check(
            [
                (
                    None,
                    make_case(5, [n, after_one, deadline]),
                    (
                        f"With strip 0 booked, reserve must verify space for strips 1 and 2 "
                        f"by tick {deadline}. The remaining contacts are renumbered from zero."
                    ),
                ),
                (
                    None,
                    make_case(4, [n, after_two]),
                    (
                        "With strips 0 and 1 booked, arrival must check when strip 2 can "
                        "reach the Moon on the remaining contacts."
                    ),
                ),
            ]
        )
        return receipts

    def run(self, level, selected, cases, practice):
        def run_one(number):
            test = deepcopy(cases[number])
            transfer = level == 6 and number == 0 and not practice
            if transfer:
                rows = self.payload()
                test["args"][2] = len(rows)
            [answer], log = self.check([(number, test, "")])
            result = {"case": number, "problem": test, "answer": answer, "log": log}
            if transfer:
                result["receipts"] = self.receive(test, answer, rows)
            return result

        focus = run_one(selected) if selected else None
        story = run_one(0)
        checks = (
            []
            if practice
            else [
                (j, test, "")
                for i in range(level + 1)
                for j, test in enumerate(SETS[i])
                if i != level or j not in (0, selected)
            ]
        )
        self.check(checks)
        return {
            **story,
            "pass": True,
            "level": level,
            "focus": focus,
            "checked": len(checks) + 1 + int(bool(selected)),
            "trace": list(self.trace.values()),
        }
