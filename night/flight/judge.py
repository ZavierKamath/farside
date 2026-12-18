"""Fly the submitted program. Reference scoring never calls player code."""

from copy import deepcopy

from engines import session
from engines.starters import FLIGHT
from .cases import (
    HOOKS,
    PRACTICE,
    SETS,
    FRONTS,
    explain,
    film,
    forecast,
    shutter,
    simulate,
    verdict,
    weather,
    trim,
    _case,
)


class Fault(Exception):
    """Stop at a bad call, retaining its argument, prints, and telemetry."""


def fly(lang, files, opened, level, selected, practice=False, *, inherited=False):
    with session(lang, files, FLIGHT + opened, inherited=inherited) as batch:
        try:
            return Flight(batch, inherited).run(level, selected, practice)
        except Fault as fault:
            return fault.args[0]


class Flight:
    def __init__(self, batch, inherited):
        self.batch = batch
        self.inherited = inherited
        self.trace = {}
        self.sensor_fault = None
        self.patch = []
        self.loss = 0

    def calls(self, jobs):
        if not jobs:
            return [], ""
        result = self.batch(
            [(HOOKS[i] if i >= 0 else "clean", case["args"]) for i, n, case in jobs]
        )
        if result["error"]:
            if "failed_index" in result:
                i, n, case = jobs[result["failed_index"]]
                if i >= 0:
                    result.update(level=i, case=n, problem=case)
            raise Fault(result)
        return result["answers"], result["log"]

    def miss(self, i, n, case, actual, log):
        result = {
            "pass": False,
            "level": i,
            "case": n,
            "answer": actual,
            "problem": case,
            "log": log,
            "detail": explain(i, case, actual),
            "trace": list(self.trace.values()),
        }
        if i in (2, 5, 6):
            result["flight"] = simulate(i, case, actual)
        return result

    def measure(self, i, inputs, allow_partial=False):
        jobs = [
            (i, None, dict(level=i, args=args, expected=value))
            for args, value in inputs
        ]
        answers, _ = self.calls(jobs)
        for job, actual in zip(jobs, answers, strict=True):
            case = job[2]
            name = HOOKS[i] if i >= 0 else "clean"
            if actual != case["expected"]:
                _, log = self.calls([job])
                if i < 0:
                    raise Fault(
                        dict(
                            error=(
                                f"clean({case['args'][0]}) returned {actual}, but should return {case['expected']}. "
                                f"The flight camera reads the ground scan through the clean function that came over "
                                f"with your code from The Long Night. It should ignore the one flare, "
                                f"{max(case['args'][0])}, and average the rest. Fix clean in this project."
                            ),
                            log=log,
                        )
                    )
                fault = self.miss(*job, actual, log)
                if not allow_partial or not isinstance(actual, list):
                    raise Fault(fault)
                if not self.sensor_fault:
                    self.sensor_fault = fault
            entry = self.trace.setdefault(
                name, dict(name=name, count=0, sample={**case, "expected": actual})
            )
            entry["count"] += 1
        return answers

    def camera(self, level):
        # This is the same six-row ground scan the player segmented at dusk.
        # Four inner rows line up with the flight lanes; the horizon and the
        # near edge are only needed to distinguish shadows at the border.
        photo = SETS[4][0]
        scan = photo["args"][0]
        if self.inherited:
            shades = self.measure(
                -1, [([[v, v + 1, 228, v - 1, v]], v) for v in (18, 6)]
            )
            scan = [[int(shades[v] < 10) for v in row] for row in scan]
        identified = self.measure(4, [([scan], photo["expected"])], allow_partial=True)[
            0
        ]
        self.patch = sorted(set(identified).intersection(photo["expected"]))
        traces = [trace for row in film(level) for trace in row]
        windows = self.measure(
            3, [([v, 2], shutter(v, 2)) for v in traces], allow_partial=True
        )

        # Even a short exposure still works. A shaky or empty one is black.
        def exposure(k):
            trace = traces[k]
            window = windows[k]
            if len(window) != 2:
                return 0
            a, b = window
            if not 0 <= a <= b < len(trace):
                return 0
            span = trace[a : b + 1]
            if max(span) - min(span) > 2:
                return 0
            column, lane = divmod(k, 4)
            return len(span) + 3 * int((lane + 1) * 9 + column in self.patch)

        measured = [[exposure(4 * i + j) for j in range(4)] for i in range(9)]
        self.loss = sum(map(sum, SETS[level][0]["args"][2])) - sum(map(sum, measured))
        return measured

    def airframe(self, case, answer, playback):
        start, wind = case["args"][:2]
        path = playback["path"]
        calls = [
            ([here, cmd, wind[i]], there)
            for i, (here, cmd, there) in enumerate(zip([start] + path, answer, path))
        ]
        playback["path"] = self.measure(0, calls)
        if case["level"] != 6:
            return
        # Execute every legal handoff, not just the one with the lowest score.
        # Batch the calls so each native language only starts one process per phase.
        _, _, light, fuel, gust = case["args"]
        branches = playback["branches"] = []
        jobs = []
        coasts = []
        tails = []
        for j, push in enumerate(gust):
            if not push:
                continue
            k = j + 1
            lane = playback["path"][j] + push
            branch = dict(worst=j, recovery=path[:j] + [lane], commands=answer[:k])
            branches.append(branch)
            if answer[j] and k < len(wind):
                args = [lane, 0, wind[k]]
                lane = trim(*args)
                coasts.append((args, lane))
                branch["commands"].append(0)
                branch["recovery"].append(lane)
                k += 1
            if k < len(wind):
                left = fuel - sum(map(abs, branch["commands"]))
                jobs.append((5, None, _case(5, [lane, wind[k:], light[k:], left])))
                tails.append(branch)
        self.measure(0, coasts)
        answers, _ = self.calls(jobs)
        actuators = []
        for job, actual, branch in zip(jobs, answers, tails, strict=True):
            recovery = job[2]
            prefix = branch["recovery"]
            k = len(prefix)
            if not verdict(recovery, actual):
                _, log = self.calls([job])
                fault = self.miss(*job, actual, log)
                fault["detail"] = (
                    f"Gust at {branch['worst']}: this call is your survey flying the rest of the flight after that gust. "
                    f"Its column 0 is column {k} of the full flight. "
                    + fault["detail"]
                )
                # The failed survey is the useful replay: its columns count from zero.
                raise Fault(fault)
            trace = self.trace.setdefault(
                "survey",
                dict(name="survey", count=0, sample={**recovery, "expected": actual}),
            )
            trace["count"] += 1
            tail = simulate(5, recovery, actual)["path"]
            actuators.extend(
                ([here, cmd, wind[k + i]], there)
                for i, (here, cmd, there) in enumerate(
                    zip([prefix[-1]] + tail, actual, tail)
                )
            )
            prefix.extend(tail)
            branch["commands"].extend(actual)
        self.measure(0, actuators)
        for branch in branches:
            branch["score"] = sum(
                row[k] for row, k in zip(light, branch["recovery"], strict=True)
            )
            if branch["worst"] == playback["worst"]:
                playback.update(branch)

    def run(self, level, selected, practice):
        cases = [PRACTICE[level]] if practice else SETS[level]
        if type(selected) is not int or not 0 <= selected < len(cases):
            raise ValueError("Unknown call.")

        def instrument(n):
            case = deepcopy(cases[n])
            args = case["args"]
            if n == 0 and level in (2, 5, 6) and (not practice or level == 6):
                lanes = self.measure(
                    1, [([9, r], forecast(9, r)) for r in FRONTS[level]]
                )
                args[1] = weather(level, lanes)
                if level >= 5:
                    args[2] = self.camera(level)
                    case["patch"] = self.patch
            job = (level, n, case)
            [actual], log = self.calls([job])
            if self.sensor_fault:
                # Fly with reduced light, but keep the bad sensor as the
                # actionable failing call. It must be repaired before takeoff.
                preview = dict(
                    level=level,
                    problem=case,
                    answer=actual,
                    flight=simulate(level, case, actual),
                )
                raise Fault(
                    {**self.sensor_fault, "preview": preview, "loss": self.loss}
                )
            if not verdict(case, actual):
                raise Fault(self.miss(*job, actual, log))
            return dict(case=n, problem=case, answer=actual, log=log)

        focus = instrument(selected)
        story = instrument(0) if selected else focus
        checks = (
            []
            if practice
            else [
                (i, n, c)
                for i in range(level + 1)
                for n, c in enumerate(SETS[i])
                if i != level or n not in (selected, 0)
            ]
        )
        answers, _ = self.calls(checks)
        for job, actual in zip(checks, answers, strict=True):
            if not verdict(job[2], actual):
                _, log = self.calls([job])
                raise Fault(self.miss(*job, actual, log))
        if level in (2, 5, 6):
            movement = simulate(level, story["problem"], story["answer"])
            self.airframe(story["problem"], story["answer"], movement)
            story["flight"] = movement
            if selected:
                focus["flight"] = simulate(level, focus["problem"], focus["answer"])
        return {
            **story,
            "level": level,
            "pass": True,
            "focus": focus if selected else None,
            "trace": list(self.trace.values()),
            "checked": len(checks) + 1 + int(bool(selected)),
        }
