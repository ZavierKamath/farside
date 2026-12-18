"""Run with python3 night/test_engines.py. No game assets or downloads needed."""

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import engines
from engines import LANGUAGES, run, session, starter

READINGS = [12, 11, 240, 13, 12, 90, 14]
CALLS = [
    ("clean", [READINGS]),
    ("stars", [[[1], [2, 3], []]]),
    ("align", [[-5, 1], [10, 3]]),
    ("track", [[1], [[2, 3], []]]),
    ("period", [[1, 3, 5]]),
    ("plan", [[[7, 2, 1, 4]], 4]),
    ("watch", [[-2], [[], [4, -6]], [10, 12], [[1, 2, 3, 14]], 16]),
    ("clean", [[-8, 1]]),
    ("clean", [[2147483647, 2147483647]]),
]
ANSWERS = [56, [], 0, [0, 0], [0, 1], [], [], -3, 2147483647]

# Real helper modules, including class methods. Pick one distinguishable
# value from each watch argument so stub returns can't hide wire errors.
PROJECTS = {
    "py": {
        "tools/sky.py": "class Sky:\n    x = 11",
        "main.py": """from tools.sky import Sky

def watch(a,b,c,d,e):
    return [Sky.x, a[0], b[1][1], c[1], d[0][3], e]
""",
    },
    "js": {
        "tools/sky.js": "export class Sky { static x = 11 }",
        "main.js": """import { Sky } from "./tools/sky.js"
function watch(a,b,c,d,e) {
  return [Sky.x, a[0], b[1][1], c[1], d[0][3], e]
}
""",
    },
    "ts": {
        "tools/sky.ts": "export class Sky { static x: number = 11 }",
        "main.ts": """import { Sky } from "./tools/sky.ts"
function watch(a: number[], b: number[][], c: number[], d: number[][], e: number) {
  return [Sky.x, a[0], b[1][1], c[1], d[0][3], e]
}
""",
    },
    "c": {
        "tools/sky.c": '#include "sky.h"\nint sky(void) { return 11; }',
        "tools/sky.h": "int sky(void);",
        "main.c": """#include "night.h"
#include "tools/sky.h"
Vec watch(Vec a, Matrix b, Vec c, Matrix d, int e) {
    Vec v = vec(6);
    v.data[0] = sky();
    v.data[1] = a.data[0];
    v.data[2] = b.data[1].data[1];
    v.data[3] = c.data[1];
    v.data[4] = d.data[0].data[3];
    v.data[5] = e;
    return v;
}
""",
    },
    "cpp": {
        "tools/sky.hpp": "class Sky { public: static int x(); };",
        "tools/sky.cc": '#include "sky.hpp"\nint Sky::x() { return 11; }',
        "main.cpp": """#include "tools/sky.hpp"
#include <vector>
using std::vector;
vector<int> watch(vector<int> a, vector<vector<int>> b, vector<int> c,
                  vector<vector<int>> d, int e) {
    return {Sky::x(), a[0], b[1][1], c[1], d[0][3], e};
}
""",
    },
    "rust": {
        "tools/mod.rs": "pub struct Sky; impl Sky { pub const X: i32 = 11; }",
        "main.rs": """mod tools;
fn watch(a: Vec<i32>, b: Vec<Vec<i32>>, c: Vec<i32>, d: Vec<Vec<i32>>, e: i32) -> Vec<i32> {
    vec![tools::Sky::X, a[0], b[1][1], c[1], d[0][3], e]
}
""",
    },
    "go": {
        "tools/sky.go": "package tools\nconst X = 11",
        "main.go": """package main
import "night/tools"
func watch(a []int, b [][]int, c []int, d [][]int, e int) []int {
    return []int{tools.X, a[0], b[1][1], c[1], d[0][3], e}
}
""",
    },
    "lua": {
        "tools/sky.lua": "return { x = 11 }",
        "main.lua": """local sky = require('tools.sky')
local function watch(a,b,c,d,e)
    return {sky.x, a[1], b[2][2], c[2], d[1][4], e}
end
""",
    },
    "ruby": {
        "tools/sky.rb": "class Sky; X = 11; end",
        "main.rb": """require_relative 'tools/sky'
def watch(a,b,c,d,e)
  [Sky::X, a[0], b[1][1], c[1], d[0][3], e]
end
""",
    },
    "java": {
        "tools/Sky.java": "package tools; public class Sky { public static int x() { return 11; } }",
        "Main.java": """import tools.Sky;
int[] watch(int[] a, int[][] b, int[] c, int[][] d, int e) {
    return new int[]{Sky.x(), a[0], b[1][1], c[1], d[0][3], e};
}
""",
    },
}


class Languages(unittest.TestCase):
    def check_language(self, lang):
        info = LANGUAGES[lang]
        if not info["available"]:
            self.skipTest(info["requires"])
        main = info["main"]
        with self.subTest("first observation"):
            result = run(lang, {main: starter(lang, 0)}, CALLS[:1], 0)
            self.assertEqual(result["error"], "")
            self.assertEqual(result["answers"], [56])
            self.assertEqual(result["log"].strip(), "56")
        with self.subTest("all stages"):
            pieces = [starter(lang, i) for i in range(7)]
            self.assertTrue(all(s.startswith("\n") for s in pieces[1:]))
            files = {main: "".join(pieces)}
            result = run(lang, files, CALLS, 6)
            self.assertEqual(result["error"], "")
            self.assertEqual(result["answers"], ANSWERS)
            self.assertEqual(result["log"].splitlines(), ["56", "-3", "2147483647"])
        with self.subTest("helper files and five positional arguments"):
            result = run(lang, PROJECTS[lang], CALLS[6:7], 6)
            self.assertEqual(result["error"], "")
            self.assertEqual(result["answers"], [[11, -2, -6, 12, 14, 16]])
        with self.subTest("syntax error"):
            result = run(lang, {main: "??? bad syntax !!!"}, CALLS[:1], 0)
            self.assertIn(main, result["error"])
            self.assertNotIn("/farside-", result["error"])
        with self.subTest("session"):
            files = {main: "".join(starter(lang, i) for i in range(7))}
            with patch.object(engines, "_execute", wraps=engines._execute) as execute:
                with session(lang, files, 6) as batch:
                    first = batch(CALLS[:1])
                    empty = batch([])
                    every = batch(CALLS)
                    last = batch(CALLS[7:])
            phases = [c.args[3] for c in execute.call_args_list]
            compiled = lang in engines.COMPILED
            self.assertEqual(phases, ["Build"] * compiled + ["Program"] * 3)
            self.assertEqual(empty, dict(answers=[], log="", error=""))
            for result, answers in ((first, [56]), (every, ANSWERS), (last, ANSWERS[7:])):
                self.assertEqual(result["error"], "")
                self.assertEqual(result["answers"], answers)
            # Only the first batch carries the build log (warnings, if any).
            self.assertEqual(first["log"].splitlines()[-1:], ["56"])
            self.assertEqual(every["log"].splitlines(), ["56", "-3", "2147483647"])
            self.assertEqual(last["log"].splitlines(), ["-3", "2147483647"])
        with self.subTest("session syntax error"):
            with patch.object(engines, "_execute", wraps=engines._execute) as execute:
                with session(lang, {main: "??? bad syntax !!!"}, 0) as batch:
                    results = [batch(CALLS[:1]), batch(CALLS[:1])]
            for result in results:
                self.assertIn(main, result["error"])
                self.assertNotIn("/farside-", result["error"])
                self.assertNotIn("failed_index", result)
            self.assertEqual(execute.call_count, 1 if compiled else 2)


for slug in PROJECTS:
    setattr(Languages, "test_" + slug, lambda self, lang=slug: self.check_language(lang))


class Sessions(unittest.TestCase):
    def test_batches_are_new_processes(self):
        counter = """n = 0
def clean(r):
    global n
    n += 1
    print(n)
    return n
"""
        with session("py", {"main.py": counter}, 0) as batch:
            self.assertEqual(batch(CALLS[:1] * 3), dict(answers=[1, 2, 3], log="1\n2\n3\n", error=""))
            self.assertEqual(batch(CALLS[:1] * 2), dict(answers=[1, 2], log="1\n2\n", error=""))
            self.assertIn("locked", batch(CALLS[1:2])["error"])
            self.assertEqual(batch(CALLS[:1])["answers"], [1])

    def test_one_temporary_copy_removed_at_exit(self):
        files = {"main.py": "import os\ndef clean(r):\n    return len(os.getcwd())"}
        with session("py", files, 0) as batch:
            self.assertEqual(batch(CALLS[:1])["answers"], batch(CALLS[:1])["answers"])
            root = batch.root
            self.assertTrue(root.is_dir())
        self.assertFalse(root.exists())
        self.assertIn("ended", batch(CALLS[:1])["error"])

    def test_project_errors_repeat(self):
        with session("py", {"main.py": "", "../x.py": ""}, 0) as batch:
            self.assertEqual(batch([]), dict(answers=[], log="", error=""))
            for _ in range(2):
                self.assertIn("Invalid project path", batch(CALLS[:1])["error"])
        with session("nope", {}, 0) as batch:
            self.assertIn("Unknown language", batch(CALLS[:1])["error"])

    def test_native_build_runs_once_for_all_opened_hooks(self):
        if not LANGUAGES["cpp"]["available"]:
            self.skipTest(LANGUAGES["cpp"]["requires"])
        files = {"main.cpp": "".join(starter("cpp", i) for i in range(3))}
        with patch.object(engines, "_execute", wraps=engines._execute) as execute:
            with session("cpp", files, 2) as batch:
                self.assertEqual(batch(CALLS[2:3])["answers"], [0])
                self.assertEqual(batch(CALLS[:2])["answers"], [56, []])
        self.assertEqual([c.args[3] for c in execute.call_args_list], ["Build", "Program", "Program"])
        # A hook that's opened but missing is a build error, reported each time.
        with session("cpp", {"main.cpp": starter("cpp", 0)}, 1) as batch:
            for _ in range(2):
                result = batch(CALLS[:1])
                self.assertIn("Build exited", result["error"])
                self.assertIn("stars", result["error"])

    @patch.object(engines, "RUN_SECONDS", 0.5)
    def test_timeout_then_next_batch(self):
        code = "def clean(r):\n    while r[0] == 0: pass\n    return r[0]"
        with session("py", {"main.py": code}, 0) as batch:
            self.assertIn("timed out", batch([("clean", [[0]])])["error"])
            self.assertEqual(batch([("clean", [[4]])]), dict(answers=[4], log="", error=""))


class FailedIndex(unittest.TestCase):
    CODE = {
        "py": "def clean(r):\n    if r[0] == 37: raise ValueError('bad scan')\n    return r[0]\n",
        "js": "function clean(r) {\n  if (r[0] === 37) throw new Error('bad scan');\n  return r[0];\n}\n",
        "ts": "function clean(r: number[]): number {\n  if (r[0] === 37) throw new Error('bad scan');\n  return r[0];\n}\n",
    }

    def check(self, lang):
        if not LANGUAGES[lang]["available"]:
            self.skipTest(LANGUAGES[lang]["requires"])
        main = LANGUAGES[lang]["main"]
        calls = [("clean", [[n]]) for n in range(500)]
        with session(lang, {main: self.CODE[lang]}, 0) as batch:
            result = batch(calls)
            self.assertIn("bad scan", result["error"])
            self.assertEqual(result["failed_index"], 37)
            self.assertEqual(result["answers"], [])
            result = batch(calls[38:])
            self.assertEqual(result["answers"], list(range(38, 500)))
            self.assertNotIn("failed_index", result)
            self.assertEqual(batch(calls[37:38])["failed_index"], 0)
        # An error before the first call isn't blamed on any input.
        loading = run(lang, {main: self.CODE[lang] + "\nthrow_now();\n"}, calls, 0)
        self.assertTrue(loading["error"])
        self.assertNotIn("failed_index", loading)

    def test_py(self):
        self.check("py")

    def test_js(self):
        self.check("js")

    def test_ts(self):
        self.check("ts")

    @patch.object(engines, "RUN_SECONDS", 0.5)
    def test_not_for_native_or_timeouts(self):
        result = run("py", {"main.py": "def clean(r):\n    while r[0]: pass\n    return 0"},
                     [("clean", [[0]]), ("clean", [[1]])], 0)
        self.assertIn("timed out", result["error"])
        self.assertNotIn("failed_index", result)
        if LANGUAGES["c"]["available"]:
            code = starter("c", 0).replace("long long total", "if (readings.len == 1) exit(3);\n    long long total")
            result = run("c", {"main.c": code}, [("clean", [[1, 2]]), ("clean", [[5]])], 0)
            self.assertIn("status 3", result["error"])
            self.assertNotIn("failed_index", result)


class Runner(unittest.TestCase):
    def python(self, code):
        return run("py", {"main.py": code}, CALLS[:1], 6)

    def test_duplicate_calls_use_one_process(self):
        result = run("py", {"main.py": """n = 0
def clean(r):
    global n
    n += 1
    return n
"""}, CALLS[:1] * 20, 6)
        self.assertEqual(result["answers"], list(range(1, 21)))

    def test_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "outside.py"
            for path in (str(target), "../outside.py", "a/../../outside.py",
                         ".night/answers", "a/../main.py", r"..\outside", "C:/outside"):
                with self.subTest(path):
                    result = run("py", {"main.py": starter("py", 0), path: ""}, CALLS[:1], 0)
                    self.assertIn("Invalid project path", result["error"])
                    self.assertFalse(target.exists())

    def test_invalid_calls(self):
        files = {"main.py": starter("py", 0)}
        for calls in ([("clean", [[True]])], [("clean", [["text"]])], CALLS[1:2],
                      [("clean", [[2**31]])], [("clean", [])], [("x();", [])]):
            self.assertTrue(run("py", files, calls, 0)["error"])

    def test_diagnostics(self):
        result = self.python("def clean(x):\n    raise ValueError('oops')")
        self.assertIn("ValueError: oops", result["error"])
        self.assertIn("main.py", result["error"])
        self.assertIn("before returning", self.python("raise SystemExit")["error"])
        quiet = self.python("import sys\nsys.exit(4)")["error"]
        self.assertIn("status 4", quiet)
        self.assertIn("printed nothing", quiet)
        self.assertTrue(result["error"].endswith(result["log"].strip()))
        self.assertIn("main.py", run("py", {}, CALLS[:1], 0)["error"])

    def test_logs(self):
        result = self.python("""import sys
def clean(x):
    print('[1,2,3]')
    print('stderr', file=sys.stderr)
    print('a' * 500000)
    return 123
""")
        self.assertEqual(result["answers"], [123])
        self.assertTrue(result["log"].startswith("[1,2,3]\nstderr\n"))
        self.assertIn("truncated", result["log"])
        self.assertLess(len(result["log"]), engines.LOG_LIMIT + 100)

    @patch.object(engines, "RUN_SECONDS", 0.35)
    def test_timeout(self):
        result = self.python("""import subprocess, sys
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(10)"])
print(child.pid)
while True: pass
""")
        self.assertIn("timed out", result["error"])
        if sys.platform.startswith("linux"):
            # killpg sends SIGKILL asynchronously. Reaping the group leader
            # doesn't guarantee the kernel has scheduled the child to exit yet.
            stat = Path("/proc") / result["log"].strip() / "stat"
            deadline = time.monotonic() + 1
            while True:
                try:
                    state = stat.read_text().split()[2]
                except (FileNotFoundError, ProcessLookupError):
                    break
                if state in ("Z", "X"):
                    break
                self.assertLess(time.monotonic(), deadline, f"child still alive: {state}")
                time.sleep(0.01)
        self.assertEqual(self.python(starter("py", 0))["answers"], [56])

    @patch.object(engines, "COMPILE_SECONDS", 0.05)
    def test_build_timeout(self):
        with tempfile.TemporaryDirectory() as temp:
            cc = Path(temp) / "cc"
            cc.write_text("#!/bin/sh\nsleep 10\n")
            cc.chmod(0o700)
            with patch.dict(os.environ, PATH=temp + os.pathsep + os.environ["PATH"]), \
                    patch.dict(LANGUAGES["c"], available=True):
                result = run("c", {"main.c": starter("c", 0)}, CALLS[:1], 0)
            self.assertIn("Build timed out", result["error"])

    def test_custom(self):
        files = {
            "run.sh": 'exec "' + sys.executable + '" local.py "$@"',
            "local.py": """import json, sys
with open(sys.argv[1]) as f:
    data = json.load(f)
assert data["level"] == 6
with open(sys.argv[2], "w") as out:
    for name, args in data["calls"]:
        print(name)
        print(json.dumps([len(args)]), file=out)
""",
        }
        result = run("custom", files, CALLS[5:7], 6)
        self.assertEqual(result, dict(log="plan\nwatch\n", answers=[[2], [5]], error=""))
        self.assertEqual(run("custom", {"main.py": starter("custom", 0)}, CALLS[:1], 0)["answers"], [56])
        invalid = run("custom", {"run.sh": 'echo invalid > "$2"'}, CALLS[:1], 0)
        self.assertIn("invalid result", invalid["error"])
        self.assertIn("invalid result: invalid.", invalid["error"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
