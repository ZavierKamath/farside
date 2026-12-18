"""Run batches of calls in a private copy of a trusted, local telescope project.

run(lang, files, calls, level) handles one batch. session(lang, files, opened)
keeps one copy open for several batches (the game makes 2-4 per click):

    with session(lang, files, opened) as batch:
        first = batch(calls)
        second = batch(other_calls)

Each batch starts a new process with its own console log and answers, and
returns the same dict as run: {"answers", "log", "error"} plus, sometimes,
"failed_index" (see FAILED_INDEX). Compiled languages build once per session,
on the first non-empty batch, with a runner for every hook through `opened`;
the build log is added to that batch's log, and a failed build is returned by
every batch. Nothing is shared between sessions: the copy, build and any files
the program wrote are deleted when the `with` block ends.
"""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import signal
import subprocess
import sys
import tempfile
import time

from . import compiled, interpreted
from .starters import FLIGHT, HOOKS, starter

__all__ = ["LANGUAGES", "starter", "run", "session"]

COMPILE_SECONDS = 30
RUN_SECONDS = 5
LOG_LIMIT = 32_768
ANSWER_LIMIT = 2_000_000
COMPILED = ("c", "cpp", "rust", "go", "java")
# Languages whose runner writes .night/answers only after the module has
# loaded and flushes it line by line even when a call raises. When the program
# exits with a nonzero status there, the number of finished lines is the
# zero-based index of the call that failed, reported as result["failed_index"].
# Native runners don't qualify: a crash in C or C++ loses buffered output.
FAILED_INDEX = ("py", "js", "ts")
# What a fatal signal usually means in the player's own code.
SIGNAL_HINTS = {
    "SIGSEGV": " That is a memory error, often an index past the end of an array or a null pointer.",
    "SIGBUS": " That is a memory error, often an index past the end of an array or a null pointer.",
    "SIGFPE": " That is an arithmetic error, often an integer division by zero.",
    "SIGABRT": " The program aborted itself, often from a failed assertion, panic or uncaught exception.",
}


def _version(*cmd):
    if shutil.which(cmd[0]):
        try:
            output = subprocess.check_output(cmd, stderr=subprocess.STDOUT, timeout=2)
            match = re.search(rb"(\d+)(?:\.(\d+))?", output)
            if match:
                return int(match[1]), int(match[2] or 0)
        except (OSError, subprocess.SubprocessError):
            pass
    return (0, 0)


def _info(name, main, mode, requires, ready):
    return dict(name=name, main=main, mode=mode, available=bool(ready), requires=requires)


_node = _version("node", "--version") >= (22, 18)
LANGUAGES = {
    "py": _info("Python", "main.py", "text/x-python", "Python 3.11+", sys.version_info >= (3, 11)),
    "js": _info("JavaScript", "main.js", "text/javascript", "Node.js 22.18+", _node),
    "ts": _info("TypeScript", "main.ts", "text/typescript", "Node.js 22.18+", _node),
    "rust": _info("Rust", "main.rs", "text/x-rustsrc", "Rust 1.58+", _version("rustc", "--version") >= (1, 58)),
    "c": _info("C", "main.c", "text/x-csrc", "C17 compiler (cc)", shutil.which("cc")),
    "cpp": _info("C++", "main.cpp", "text/x-c++src", "C++17 compiler (c++)", shutil.which("c++")),
    "go": _info("Go", "main.go", "text/x-go", "Go 1.18+", _version("go", "version") >= (1, 18)),
    "lua": _info("Lua", "main.lua", "text/x-lua", "Lua 5.3+", _version("lua", "-v") >= (5, 3)),
    "ruby": _info("Ruby", "main.rb", "text/x-ruby", "Ruby 2.4+", _version("ruby", "-v") >= (2, 4)),
    "java": _info("Java", "Main.java", "text/x-java", "JDK 25+",
                  _version("javac", "-version") >= (25, 0) and _version("java", "-version") >= (25, 0)),
    "custom": _info("Custom", "main.py", "text/x-python", "POSIX shell (sh)", shutil.which("sh")),
}


def _write_project(root, files):
    for path, text in files.items():
        if (not isinstance(path, str) or "\\" in path or "\x00" in path
                or any(part in ("", ".", "..", ".night") for part in path.split("/"))
                or re.match(r"^[A-Za-z]:", path)):
            raise ValueError(f"Invalid project path {path!r}. Use a relative filename.")
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8") as stream:
            stream.write(text)


def _validate(value, kind):
    if kind == "i":
        if type(value) is not int or not -(2**31) <= value < 2**31:
            raise ValueError("Expected a signed 32-bit integer.")
    elif isinstance(value, list):
        for item in value:
            _validate(item, "v" if kind == "m" else "i")
    else:
        raise ValueError("Expected an array.")


def _check_calls(calls, level, inherited=False):
    if not 0 <= level < len(HOOKS):
        raise ValueError("Unknown stage.")
    first = FLIGHT if level >= FLIGHT else 0
    available = {name: kinds for name, _, kinds, _ in HOOKS[first:level + 1]}
    if inherited:
        available['clean'] = 'v'
    for name, args in calls:
        if name not in available:
            raise ValueError(f"Unknown or locked function {name!r}.")
        for value, kind in zip(args, available[name], strict=True):
            _validate(value, kind)


def _execute(command, root, seconds, phase):
    # Keep draining the pipe after the console fills. A noisy but correct
    # solution should still get its answers back.
    env = os.environ.copy()
    env.update(GOPROXY="off", GOSUMDB="off", GOTOOLCHAIN="local", GOWORK="off")
    output = bytearray()
    clipped = False
    error = ""
    deadline = time.monotonic() + seconds
    with subprocess.Popen(command, cwd=root, env=env, start_new_session=True,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT) as process:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(process.stdout, selectors.EVENT_READ)
                while True:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0 or not selector.select(remaining):
                        raise subprocess.TimeoutExpired(command, seconds)
                    chunk = os.read(process.stdout.fileno(), 65536)
                    if not chunk:
                        break
                    room = LOG_LIMIT - len(output)
                    output.extend(chunk[:room])
                    clipped |= len(chunk) > room
                status = process.wait(timeout=max(0, deadline - time.monotonic()))
                if status:
                    if status > 0:
                        error = f"{phase} exited with status {status}."
                    else:
                        name = signal.Signals(-status).name
                        error = f"{phase} stopped by {name}." + SIGNAL_HINTS.get(name, "")
        except subprocess.TimeoutExpired:
            status = None
            error = f"{phase} timed out after {seconds:g} seconds." + (
                " Look for a loop that never ends, or work that grows too fast for the largest calls."
                if phase == "Program" else "")
        finally:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
    log = output.decode("utf-8", "replace").replace(str(root) + "/", "")
    if clipped:
        log += "\n[console output truncated]\n"
    if error and log.strip():
        # Keep the original output last and intact. The browser finds it there.
        error += (" The compiler's messages show what to fix." if phase == "Build"
                  else " The program's output shows where it stopped.")
        error += "\n" + log.strip()[-4096:]
    elif error and status and status > 0 and phase == "Program":
        error += " It printed nothing first. Look for a call that exits the program early."
    return log, error, status


def _read_answers(root, calls):
    path = root / ".night/answers"
    if not path.is_file() or path.is_symlink():
        raise ValueError("The program ended before returning its answers. "
                         "Look for code that exits early, such as a call to exit at the top level.")
    with path.open("rb") as f:
        data = f.read(ANSWER_LIMIT + 1)
    if len(data) > ANSWER_LIMIT:
        raise ValueError("Answers exceed 2 MB. Return only the requested numbers.")
    lines = data.splitlines()
    if len(lines) != len(calls):
        raise ValueError(f"Expected {len(calls)} results, one per call, but received {len(lines)}.")
    answers = []
    for (name, _), line in zip(calls, lines):
        try:
            answer = json.loads(line)
            _validate(answer, "i" if isinstance(answer, int) else "v")
            answers.append(answer)
        except (ValueError, RecursionError) as exc:
            text = line.decode("utf-8", "replace")
            text = text if len(text) <= 80 else text[:79] + "…"
            raise ValueError(f"{name} returned an invalid result: {text}. "
                             "Use integers or arrays of integers that fit in 32 bits.") from exc
    return answers


def _failed_index(root, calls):
    """Count the answers a crashed program finished. None if it never reached
    the first call (for example, an error at module level)."""
    path = root / ".night/answers"
    if not path.is_file() or path.is_symlink():
        return None
    with path.open("rb") as f:
        done = f.read(ANSWER_LIMIT + 1).count(b"\n")
    return done if done < len(calls) else None


class _Session:
    """One private project copy. A session dispatches every opened hook; a
    single run (`single`) builds dispatch only for the hooks it calls, so a
    project may define just those."""

    def __init__(self, lang, files, level, single=False, inherited=False):
        self.inherited = inherited
        self.lang, self.files, self.level, self.single = lang, files, level, single
        self.temp = self.root = self.command = None
        self.broken = None  # A project or build failure, returned by every batch.
        self.build_log = ""
        self.closed = False

    def close(self):
        self.closed = True
        if self.temp:
            self.temp.cleanup()
            self.temp = None

    def _check_project(self):
        if self.lang not in LANGUAGES:
            raise ValueError(f"Unknown language {self.lang!r}.")
        info = LANGUAGES[self.lang]
        if not info["available"]:
            raise ValueError(f"Install {info['requires']} and restart the launcher.")
        if info["main"] not in self.files and not (self.lang == "custom" and "run.sh" in self.files):
            raise ValueError(f"Restore {info['main']} in your project before running.")

    def _clean(self, message):
        return message.replace(str(self.root) + "/", "") if self.root else message

    def _setup(self, calls):
        self.temp = tempfile.TemporaryDirectory(prefix="farside-")
        self.root = Path(self.temp.name)
        (self.root / ".night").mkdir()
        _write_project(self.root, self.files)
        if self.lang in COMPILED:
            if self.single:
                names = {name for name, _ in calls}
            else:
                first = FLIGHT if self.level >= FLIGHT else 0
                names = {hook[0] for hook in HOOKS[first:self.level + 1]}
                if self.inherited:
                    names.add('clean')
            build, self.command = compiled.prepare(
                self.lang, self.root, LANGUAGES[self.lang]["main"], self.files, names)
            self.build_log, error, _ = _execute(build, self.root, COMPILE_SECONDS, "Build")
            if error:
                self.broken = dict(answers=[], log=self.build_log, error=error)

    def _run(self, calls):
        root, main = self.root, LANGUAGES[self.lang]["main"]
        (root / ".night/answers").unlink(missing_ok=True)
        if self.lang in COMPILED:
            compiled.write_input(root, calls)
            command = self.command
        else:
            if main in self.files:
                # Drop the previous batch's appended calls.
                (root / main).write_text(self.files[main], encoding="utf-8")
            command = interpreted.prepare(self.lang, root, main, self.files, calls, self.level)
        result = {"answers": [], "log": "", "error": ""}
        result["log"], result["error"], status = _execute(command, root, RUN_SECONDS, "Program")
        if not result["error"]:
            try:
                result["answers"] = _read_answers(root, calls)
            except ValueError as exc:
                result["error"] = str(exc)
        elif status and status > 0 and (
                self.lang in FAILED_INDEX or (self.lang == "custom" and "run.sh" not in self.files)):
            index = _failed_index(root, calls)
            if index is not None:
                result["failed_index"] = index
        return result

    def __call__(self, calls: list[tuple[str, list]]) -> dict:
        result = {"answers": [], "log": "", "error": ""}
        try:
            if self.closed:
                raise ValueError("This session has ended.")
            if self.broken:
                return {**self.broken, "answers": []}
            self._check_project()
            _check_calls(calls, self.level, self.inherited)
            if not calls:
                return result
            first = self.temp is None
            if first:
                try:
                    self._setup(calls)
                except (OSError, ValueError, TypeError) as exc:
                    self.broken = dict(answers=[], log="", error=self._clean(str(exc)))
                if self.broken:
                    return {**self.broken, "answers": []}
            result = self._run(calls)
            if first:
                result["log"] = self.build_log + result["log"]
        except (OSError, ValueError, TypeError) as exc:
            result = {"answers": [], "log": result["log"], "error": self._clean(str(exc))}
        return result


@contextmanager
def session(lang: str, files: dict[str, str], opened: int, *, inherited=False):
    """Yield batch(calls) -> result for hooks 0..opened. Every one of those
    hooks must exist in the project. See the module docstring."""
    state = _Session(lang, files, opened, inherited=inherited)
    try:
        yield state
    finally:
        state.close()


def run(lang: str, files: dict[str, str], calls: list[tuple[str, list]], level: int) -> dict:
    """Compile once, then run all calls in order. Player code has full local access."""
    state = _Session(lang, files, level, single=True)
    try:
        return state(calls)
    finally:
        state.close()
