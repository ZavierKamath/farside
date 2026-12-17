"""Run one batch in a private copy of a trusted, local telescope project."""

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
from .starters import HOOKS, starter

__all__ = ["LANGUAGES", "starter", "run"]

COMPILE_SECONDS = 30
RUN_SECONDS = 5
LOG_LIMIT = 32_768
ANSWER_LIMIT = 2_000_000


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


def _check_calls(calls, level):
    if not 0 <= level < len(HOOKS):
        raise ValueError("Unknown stage.")
    available = {name: kinds for name, _, kinds, _ in HOOKS[:level + 1]}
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
                    error = f"{phase} exited with status {status}." if status > 0 else (
                        f"{phase} stopped by {signal.Signals(-status).name}.")
        except subprocess.TimeoutExpired:
            error = f"{phase} timed out after {seconds:g} seconds."
        finally:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
    log = output.decode("utf-8", "replace").replace(str(root) + "/", "")
    if clipped:
        log += "\n[console output truncated]\n"
    if error and log.strip():
        error += "\n" + log.strip()[-4096:]
    return log, error


def _read_answers(root, calls):
    path = root / ".night/answers"
    if not path.is_file() or path.is_symlink():
        raise ValueError("The program ended before returning its answers.")
    with path.open("rb") as f:
        data = f.read(ANSWER_LIMIT + 1)
    if len(data) > ANSWER_LIMIT:
        raise ValueError("Answers exceed 2 MB. Return only the requested numbers.")
    lines = data.splitlines()
    if len(lines) != len(calls):
        raise ValueError(f"Expected {len(calls)} results, received {len(lines)}.")
    answers = []
    for (name, _), line in zip(calls, lines):
        try:
            answer = json.loads(line)
            _validate(answer, "i" if isinstance(answer, int) else "v")
            answers.append(answer)
        except (ValueError, RecursionError) as exc:
            raise ValueError(f"{name} returned an invalid result. Use integers or arrays of integers.") from exc
    return answers


def run(lang: str, files: dict[str, str], calls: list[tuple[str, list]], level: int) -> dict:
    """Compile once, then run all calls in order. Player code has full local access."""
    result = {"answers": [], "log": "", "error": ""}
    root = None
    try:
        if lang not in LANGUAGES:
            raise ValueError(f"Unknown language {lang!r}.")
        info = LANGUAGES[lang]
        main = info["main"]
        if not info["available"]:
            raise ValueError(f"Install {info['requires']} and restart the launcher.")
        if main not in files and not (lang == "custom" and "run.sh" in files):
            raise ValueError(f"Restore {main} in your project before running.")
        _check_calls(calls, level)
        if not calls:
            return result
        with tempfile.TemporaryDirectory(prefix="farside-") as temp:
            root = Path(temp)
            (root / ".night").mkdir()
            _write_project(root, files)
            if lang in ("c", "cpp", "rust", "go", "java"):
                build, command = compiled.prepare(lang, root, main, files, calls)
                result["log"], result["error"] = _execute(build, root, COMPILE_SECONDS, "Build")
                if result["error"]:
                    return result
            else:
                command = interpreted.prepare(lang, root, main, files, calls, level)
            log, result["error"] = _execute(command, root, RUN_SECONDS, "Program")
            result["log"] += log
            if not result["error"]:
                result["answers"] = _read_answers(root, calls)
    except (OSError, ValueError, TypeError) as exc:
        result["error"] = str(exc).replace(str(root) + "/", "") if root else str(exc)
    return result
