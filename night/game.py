"""Chapter state and grading, shared by the browser and terminal."""

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from random import Random
from threading import Lock

import editor_files
from engines import LANGUAGES, session, starter
from engines.starters import FLIGHT, FLIGHT_HEADERS, JOBS
from observations import HOOKS, PRACTICE, SETS, scan, verdict

CHAPTER_DIRS = {1: '', 2: 'flight', 3: 'relay', 4: 'lake'}


class Conflict(Exception):
    pass


def atomic(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf8", dir=path.parent, delete=False) as f:
        f.write(text)
    os.replace(f.name, path)


def revision(files):
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def valid_path(name):
    parts = name.split("/")
    return len(parts) <= 6 and all(
        re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,90}", part) for part in parts
    )


class Project:
    def __init__(self, home, lang, flight=False, *, chapter=None):
        self.lang = lang
        self.chapter = chapter if chapter is not None else (2 if flight else 1)
        self.flight = self.chapter == 2
        self.main = LANGUAGES[lang]["main"]
        home = Path(home).expanduser().resolve()
        folder = home / CHAPTER_DIRS[self.chapter]
        if folder.is_symlink():
            raise ValueError('Project folders cannot be links.')
        self.root = folder / lang
        self.meta = self.root / ".night"
        self.progress = self.meta / "progress.json"
        self.lock = Lock()
        self.state = {"level": 0, "opened": 0, "wins": [], "started": []}
        if self.root.is_symlink() or self.meta.is_symlink():
            raise ValueError("Project folders cannot be links.")
        if self.progress.exists():
            self.state.update(json.loads(self.progress.read_text()))
        else:
            if not (self.root / self.main).exists():
                if self.flight:
                    self.launch(home)
                else:
                    preamble = FLIGHT_HEADERS.get(lang, '') if self.chapter > 1 else ''
                    atomic(self.root / self.main, preamble + self.stub(0).lstrip('\n'))
            self.save()
        # The launcher also opens older folders created before editor support.
        editor_files.prepare(self.root, self.lang)

    def launch(self, home):
        # Never edit the observatory or pick up unfinished experiments. Start
        # with a private copy of the final working snapshot, if one exists.
        old = home / self.lang / '.night' / '6.json'
        files = {}
        if old.is_file() and old.resolve() == old and not self.snapshot() and self.lang != 'custom':
            files = json.loads(old.read_text())
            if self.main not in files or not all(valid_path(name) and (self.root / name).resolve() == self.root / name and not (self.root / name).exists() for name in files):
                raise ValueError('Flight project conflicts with an existing file.')
            self.state['inherited'] = True
        source = files.pop(self.main, FLIGHT_HEADERS.get(self.lang, ''))
        for name, text in files.items():
            atomic(self.root / name, text)
        atomic(self.root / self.main, (source.rstrip() + starter(self.lang, FLIGHT)).lstrip('\n'))

    def stub(self, level):
        return starter(self.lang, level + JOBS * (self.chapter - 1))

    def save(self):
        atomic(self.progress, json.dumps(self.state))

    def snapshot(self):
        files = {}
        for folder, dirs, names in os.walk(self.root):
            dirs[:] = [
                d
                for d in dirs
                if d not in {"target", "node_modules", "__pycache__", "bin", "obj", "build", "vendor"}
                and not d.startswith(".")
                and not (Path(folder) / d).is_symlink()
            ]
            for leaf in names:
                path = Path(folder) / leaf
                name = path.relative_to(self.root).as_posix()
                if not valid_path(name) or path.is_symlink() or not path.is_file():
                    continue
                if (
                    path.suffix
                    not in ".py .mjs .js .cjs .ts .mts .rs .h .hpp .c .cc .cpp .cxx .java .lua .go .rb .cs .php .kt .zig .toml .json .mod .sum .txt .md .swift .sh".split()
                    and name != self.main
                ):
                    continue
                if path.stat().st_size > 512000:
                    raise ValueError(f"{name} is too large. Keep source files under 512 KB.")
                text = path.read_text(encoding="utf8")
                # Generated metadata belongs to the editor, not a winning snapshot.
                # As soon as the player customizes it, treat it like any other file.
                if text != editor_files.TEMPLATES.get(self.lang, {}).get(name):
                    files[name] = text
                if len(files) > 128:
                    raise ValueError("Use at most 128 source files in one project.")
        return files

    def info(self, files=None):
        files = self.snapshot() if files is None else files
        i = self.state["level"]
        practice = (self.chapter != 1 or i in PRACTICE) and i not in self.state["started"] + self.state["wins"]
        return dict(
            self.state,
            path=str(self.root),
            files=files,
            rev=revision(files),
            main=self.main,
            lang=self.lang,
            practice=practice,
        )

    def snapshot_win(self, level):
        return self.meta / f"{level}.json"

    def act(self, q):
        with self.lock:
            files = self.snapshot()
            op = q["op"]
            level = self.state["level"]
            if op == "load":
                return self.info(files)
            if op == "sync":
                return (
                    {}
                    if q["rev"] == revision(files) and q.get("level", level) == level
                    else self.info(files)
                )
            if q["rev"] != revision(files):
                raise Conflict("Files changed on disk.")
            if op == "save":
                name = q["name"]
                text = q["text"]
                if not valid_path(name) or not isinstance(text, str) or len(text.encode()) > 512000:
                    raise ValueError("Use a short filename and at most 512 KB of text.")
                path = self.root / name
                if path.resolve() != path or (name not in files and path.exists()):
                    raise ValueError("Choose another filename.")
                if q.get("create") and name in files:
                    raise ValueError("That file already exists.")
                atomic(path, text)
                if name not in self.snapshot() and name not in editor_files.TEMPLATES.get(self.lang, {}):
                    path.unlink()
                    raise ValueError("Choose a source file extension.")
            elif op == "move":
                target = q["level"]
                if (
                    type(target) is not int
                    or not 0 <= target < len(HOOKS)
                    or (target and target - 1 not in self.state["wins"])
                ):
                    raise ValueError("That observation is not available yet.")
                if target > self.state["opened"]:
                    if self.main not in files:
                        raise ValueError(f"Restore {self.main} before continuing.")
                    segment = self.stub(target)
                    if not files[self.main].endswith(segment):
                        atomic(
                            self.root / self.main,
                            files[self.main].rstrip() + "\n\n" + segment.lstrip("\n"),
                        )
                    self.state["opened"] = target
                self.state["level"] = target
                self.save()
            elif op == "full":
                if level not in self.state["started"]:
                    self.state["started"].append(level)
                    self.save()
            elif op in ("run", "practice"):
                practice = op == "practice"
                checker = observe
                if self.flight:
                    from functools import partial
                    from flight.judge import fly
                    checker = partial(fly, inherited=self.state.get('inherited', False))
                elif self.chapter == 3:
                    from relay.judge import play as checker
                elif self.chapter == 4:
                    from lake.judge import play as checker
                answer = checker(
                    self.lang,
                    files,
                    self.state["opened"],
                    level,
                    0 if practice else q.get("case", 0),
                    practice,
                )
                if revision(self.snapshot()) != q["rev"]:
                    raise Conflict("Files changed during this run.")
                if not practice and answer.get("pass"):
                    if level not in self.state["wins"]:
                        self.state["wins"].append(level)
                    atomic(self.snapshot_win(level), json.dumps(files))
                    self.save()
                return dict(answer, wins=self.state["wins"])
            elif op == "read_win":
                last = max(self.state["wins"])
                old = json.loads(self.snapshot_win(last).read_text())
                for i in range(last + 1, self.state["opened"] + 1):
                    old[self.main] += self.stub(i)
                return {"files": old}
            else:
                raise ValueError("Unknown action")
            return self.info()


def shown(value, limit=80):
    """Compact JSON for a player's value, cut short when it is long."""
    try:
        text = json.dumps(value, separators=(", ", ": "))
    except (TypeError, ValueError):
        text = repr(value)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def explain(level, test, answer):
    """One short paragraph: what the code returned, what the rule expects and
    where to look next. Uses only the failing call, never a reference plan."""
    name = HOOKS[level]
    if level >= 3 and (not isinstance(answer, list) or any(type(n) is not int for n in answer)):
        return f"{name} returned {shown(answer)}. Return a list of integers (whole numbers), as the rules describe."
    if level == 0:
        ns = test["args"][0]
        groups = sorted(
            ([x for x in ns if lo <= x <= lo + 2] for lo in sorted(set(ns))), key=len, reverse=True
        )
        g = groups[0]
        avg = sum(g) / len(g)
        expected = test["expected"]
        got = f"clean returned {shown(answer)}, but {expected} was expected."
        if test.get("practice"):
            # The warm-up only asks to drop the obvious flares, then average.
            flares = [x for x in ns if x >= 90]
            kept = [x for x in ns if x < 90]
            return (
                f"{got} The readings {' and '.join(map(str, flares))} are flares, far brighter than the rest. "
                f"Leave them out and average the other {len(kept)}: {sum(kept)} / {len(kept)} = {sum(kept) / len(kept):g}, "
                f"which rounds to {expected}."
            )
        near = type(answer) is int and abs(answer - avg) < 1
        if near and avg % 1 == 0.5:
            return (
                f"{got} The {len(g)} kept readings average exactly {avg:g}, halfway between two whole numbers. "
                f"Round a half up, to {expected}. Some built-in round functions send halves to the even number instead."
            )
        if near:
            return (
                f"{got} The {len(g)} kept readings average {avg:.2f}. "
                f"Round to the nearest whole number, {expected}."
            )
        if len(groups) > 1 and len(groups[1]) == len(g):
            return (
                f"{got} Two groups tie for biggest, {len(g)} readings each with highest minus lowest at most 2: "
                f"one from {min(g)} to {max(g)} and one from {min(groups[1])} to {max(groups[1])}. "
                f"Start at {min(g)}, the lower minimum, and average just that group."
            )
        half = f" Their mean is {avg:g}; round a half up, to {expected}." if avg % 1 == 0.5 else ""
        return (
            f"{got} The biggest group whose highest and lowest readings differ by at most 2 "
            f"has {len(g)} readings, from {min(g)} to {max(g)}. Treat the rest as flares and average just those {len(g)}.{half}"
        )
    expected = test["expected"]
    if level == 1:
        if not isinstance(answer, list):
            return f"stars returned {shown(answer)}. Return a list of x positions, left to right, or [] if there are no stars."
        missing = next((k for k in expected if k not in answer), None)
        if missing is not None:
            return (
                f"Your list is missing the star whose brightest pixel is x = {missing}. "
                f"A star is a run of side-by-side pixels that clean to 10 or more; "
                f"run your clean on the pixels around x = {missing} and check where the run starts and ends."
            )
        extra = next((k for k in answer if k not in expected), None)
        if extra is not None:
            return (
                f"Your list has x = {extra}, but no star peaks there. Report one x per star: "
                f"the brightest pixel of its run, the leftmost one on a tie. Pixels that clean below 10 never count."
            )
        if len(answer) != len(expected):
            return f"Your list repeats a position. Report each star once, {len(expected)} in all here."
        return f"You found the right stars in the wrong order. Return their x positions left to right: {shown(expected)}."
    if level == 2:
        if type(answer) is not int:
            return f"align returned {shown(answer)}. Return one integer: the shift d."
        base, shot = test["args"]
        hits = lambda delta: sum(x + delta in base for x in shot)
        return (
            f"With your shift d = {answer}, {hits(answer)} of the {len(shot)} shot positions plus d land on a base position. "
            f"d = {expected} lines up {hits(expected)}, the most of any shift."
        )
    if level == 3:
        base, frames = test["args"]
        if len(answer) != 2:
            return f"track returned {shown(answer)}. Return exactly two numbers: [x, step]."
        x, v = answer
        if not v:
            return (
                f"You returned [{x}, 0]. A step of 0 is a fixed star: it sits still in every frame. "
                f"The dot you want moves by the same nonzero step each frame, so after aligning, drop positions that land on a base star and look among what is left."
            )
        hits = sum(
            x + j * v - d in frame and x + j * v not in base
            for j, (frame, d) in enumerate(zip(frames, test["shifts"]))
        )
        return (
            f"Your guess [x = {x}, step = {v}] predicts the dot at x + step × frame number, after aligning each frame to base. "
            f"A leftover position sits there in only {hits} of the {len(frames)} frames; the real dot shows up in at least {len(frames) - 1}."
        )
    if level == 4:
        if len(answer) != 2:
            return f"period returned {shown(answer)}. Return exactly two numbers: [phase, gap]."
        phase, gap = answer
        if gap < 2:
            return f"You returned gap {gap}. The gap must be at least 2 ticks, with phase from 0 to gap − 1."
        if not 0 <= phase < gap:
            return f"You returned phase {phase} with gap {gap}. phase must be from 0 to gap − 1, here 0 to {gap - 1}."
        dips = test["args"][0]
        missed = [t for t in dips if t % gap != phase]
        beat = f"With phase {phase} and gap {gap}, true dips fall at {phase}, {phase + gap}, {phase + 2 * gap}, and so on."
        if test.get("practice") and missed:
            return f"{beat} The dip at {missed[0]} doesn't fit. In this warm-up every listed dip is real."
        if len(missed) > 1:
            return (
                f"{beat} {len(missed)} listed dips are off that beat, starting with {missed[:6]}. "
                f"At most one listed dip is false, so look for another gap or phase."
            )
        fit = [t for t in dips if t % gap == phase]
        unseen = (fit[-1] - fit[0]) // gap + 1 - len(fit) if fit else 0
        if unseen > 1:
            return (
                f"{beat} That beat predicts {unseen} unseen dips between {fit[0]} and {fit[-1]}, "
                f"but at most one true dip goes unseen. Look for a larger gap."
            )
        return f"{beat} Only {len(fit)} listed dips match. At least 6 must match. Check the gap and phase."
    slots, budget = test["args"][-2:]
    highest = total = spent = 0
    last = None
    if not isinstance(answer, list):
        return f"{name} returned {shown(answer)}. Return a list of slot indices, like [0, 2]."
    for j in answer:
        if j not in test["eligible"]:
            if not 0 <= j < len(slots):
                return f"No slot {j} exists. The {len(slots)} slots are numbered 0 to {len(slots) - 1}."
            t, x = slots[j][:2]
            phase, gap = test["period"]
            x0, step = test["track"]
            if t % gap != phase:
                return (
                    f"Slot {j} is at time {t}, but the star only dims at times where time % {gap} == {phase}, "
                    f"from your period. {t} % {gap} is {t % gap}, so slot {j} isn't eligible."
                )
            return (
                f"Slot {j} aims at x = {x} at time {t}, but track puts the star at "
                f"{x0} + {step} × {t} = {x0 + t * step} then. An eligible slot aims within 2 of it."
            )
        t, x, cost, value = slots[j]
        if last is not None:
            dt = t - slots[last][0]
            needed = 1 + abs(x - slots[last][1])
            if last >= j:
                return f"Slot {j} comes after slot {last} in your list. Return indices in time order, each once."
            if dt < needed:
                return (
                    f"Slot {last} (time {slots[last][0]}, x {slots[last][1]}) to slot {j} (time {t}, x {x}) leaves {dt} ticks, "
                    f"but the telescope needs 1 + |{x} − {slots[last][1]}| = {needed} to reset and swing. Drop one of them."
                )
        spent += cost
        last = j
        highest = max(highest, value)
        total += value
        if spent > budget:
            return f"Adding slot {j} (cost {cost}) brings your total cost to {spent}, over the budget of {budget}."
    score = test["score"]
    if level == 5 or test.get("practice"):
        return f"Your plan fits the budget and timing and is worth {total} in value. The best plan is worth {score}."
    if not answer:
        return f"You picked no slots, so the plan keeps 0. The best plan keeps {score} after the flare."
    return (
        f"Your plan fits the budget and timing. Its shots are worth {total}, and the flare ruins the most valuable one, "
        f"so it keeps {total} − {highest} = {total - highest}. The best plan keeps {score}."
    )


def observe(lang, files, opened, level, selected, practice=False):
    with session(lang, files, opened) as batch:
        return check_night(batch, level, selected, practice)


def check_night(batch, level, selected, practice):
    from copy import deepcopy

    tests = deepcopy([PRACTICE[level]] if practice else SETS[level])
    sample = tests[selected]

    def failure(i, n, case, got, log, **kw):
        return dict(
            {
                "pass": False,
                "level": i,
                "case": n,
                "problem": case,
                "answer": got,
                "log": log,
                "detail": explain(i, case, got),
            },
            **kw,
        )

    def single(i, case):
        return batch([(HOOKS[i], case["args"])])

    # Instrument pass. The answers here become the actual arguments to the
    # player's next hook. An outlier stops at its source, with the exact scan.
    rng = Random(904)
    sensors = []
    trace = []

    def measure(i, args, expected, dest, key):
        sensors.append((i, dict(args=args, expected=expected), dest, key))

    def calibrate(levels, key):
        value = levels[key]
        measure(0, [[value + 1, value, 137, value - 1, value]], value, levels, key)

    def detect(parent, k):
        row = parent[k]
        measure(1, [scan(row, 84, rng)], row, parent, k)

    for n, case in enumerate(tests):
        args = case["args"]
        if level == 2 and n == 0:
            for j in (0, 1):
                args[j] = sorted(args[j])
                row = args[j]
                measure(1, [scan(row, 96, rng)], row, args, j)
        if level in (3, 6):
            detect(args, 0)
            for j in range(len(args[1])):
                detect(args[1], j)
        if level in (4, 6):
            # Integrate brightness readings at candidate dip times. A bright
            # point is a passing flash, not a dip in the light curve.
            j = 0 if level == 4 else 2
            times = args[j]
            samples = sorted(set(times + [t + 1 for t in times]))
            flux = [7 if t in times else 14 for t in samples]
            for k in range(len(flux)):
                calibrate(flux, k)
            case["curve"] = (samples, flux)
        if level in (5, 6):
            for slot in args[-2]:
                calibrate(slot, 3)
    if sensors:
        raw = batch([(HOOKS[i], test["args"]) for i, test, _, _ in sensors])
        if raw["error"]:
            if "failed_index" in raw:
                i, test, _, _ = sensors[raw["failed_index"]]
                raw.update(level=i, case=None, problem=test)
            return raw
        for (i, test, dest, key), actual in zip(sensors, raw["answers"], strict=True):
            if not verdict(test, actual):
                return failure(i, None, test, actual, single(i, test)["log"], prior=True)
            dest[key] = actual
        if level in (4, 6):
            for case in tests:
                samples, flux = case.pop("curve")
                case["args"][0 if level == 4 else 2] = [t for t, v in zip(samples, flux) if v < 10]
        for i in [0, 1]:
            group = [test for idx, test, _, _ in sensors if idx == i]
            if group:
                trace.append(dict(name=HOOKS[i], count=len(group), sample=group[0]))
    result = single(level, sample)
    if result["error"]:
        return dict(result, level=level, case=selected, problem=sample)
    log = result["log"]
    got = result["answers"][0]
    if not verdict(sample, got):
        return failure(level, selected, sample, got, log, trace=trace)
    checks = []
    for i in range(level, -1, -1) if not practice else []:
        for n, case in enumerate(tests if i == level else SETS[i]):
            if i != level or n != selected:
                checks.append((i, n, case))
    rest = (
        batch([(HOOKS[i], test["args"]) for i, n, test in checks])
        if checks
        else {"answers": [], "error": ""}
    )
    if rest["error"]:
        if "failed_index" in rest:
            i, n, test = checks[rest["failed_index"]]
            rest.update(level=i, case=n, problem=test)
        return rest
    for (i, n, test), actual in zip(checks, rest["answers"], strict=True):
        if not verdict(test, actual):
            debug = single(i, test)
            return failure(i, n, test, actual, debug["log"], prior=True)
    # A different selected test can pass with a different brightness. Bring
    # the story back to the real observation, including its matching prints.
    focus = dict(case=selected, problem=sample, answer=got, log=log) if selected else None
    if selected:
        result = single(level, tests[0])
        if result["error"]:
            return result
        got = result["answers"][0]
        log = result["log"]
    return {
        "pass": True,
        "level": level,
        "case": 0,
        "problem": tests[0],
        "answer": got,
        "log": log,
        "trace": trace,
        "focus": focus,
        "checked": len(checks) + 1,
    }
