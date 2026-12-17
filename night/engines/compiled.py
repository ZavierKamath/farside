"""Native runners read a stream of length-prefixed integer arrays.

The amount of generated source depends on the signatures, never on the number
or size of the observations. Arguments are read *before* the call since C and
C++ don't guarantee a left-to-right argument evaluation order.
"""

from .starters import HOOKS

_HEADER = """#pragma once
#include <stdlib.h>

typedef struct { int len; int *data; } Vec;
typedef struct { int len; Vec *data; } Matrix;

static inline Vec vec(int n) {
    return (Vec){n, calloc(n, sizeof(int))};
}
static inline Vec pair(int a, int b) {
    Vec v = vec(2);
    v.data[0] = a;
    v.data[1] = b;
    return v;
}
"""

_C = r"""
#include <stdio.h>
#include "night.h"

static FILE *night_in, *night_out;
static int night_i(void) {
    int x;
    if (fscanf(night_in, "%d", &x) != 1) exit(1);
    return x;
}
static Vec night_v(void) {
    Vec v = vec(night_i());
    for (int j = 0; j < v.len; j++) v.data[j] = night_i();
    return v;
}
static Matrix night_m(void) {
    int n = night_i();
    Matrix m = {n, calloc(n, sizeof(Vec))};
    for (int j = 0; j < n; j++) m.data[j] = night_v();
    return m;
}
static void night_put_i(int x) { fprintf(night_out, "%d\n", x); }
static void night_put_v(Vec v) {
    fputc('[', night_out);
    for (int j = 0; j < v.len; j++)
        fprintf(night_out, "%s%d", j ? "," : "", v.data[j]);
    fputs("]\n", night_out);
}
int main(void) {
    night_in = fopen(".night/input", "r");
    night_out = fopen(".night/answers", "w");
    for (int n = night_i(); n > 0; n--) {
        int id = night_i();
        DISPATCH
    }
}
"""

_CPP = r"""
#include <fstream>
#include <vector>
namespace {
std::ifstream night_in(".night/input");
std::ofstream night_out(".night/answers");
int night_i() { int x; night_in >> x; return x; }
std::vector<int> night_v() {
    std::vector<int> v(night_i());
    for (auto& x : v) x = night_i();
    return v;
}
std::vector<std::vector<int>> night_m() {
    std::vector<std::vector<int>> m(night_i());
    for (auto& v : m) v = night_v();
    return m;
}
void night_put_i(int x) { night_out << x << '\n'; }
void night_put_v(const std::vector<int>& v) {
    night_out << '[';
    for (size_t j = 0; j < v.size(); j++)
        night_out << (j ? "," : "") << v[j];
    night_out << "]\n";
}
}
int main() {
    for (int n = night_i(); n > 0; n--) {
        int id = night_i();
        DISPATCH
    }
}
"""

_RUST = """
fn main() {
    use std::io::Write;
    struct Input<'a>(std::str::SplitWhitespace<'a>);
    impl Input<'_> {
        fn i(&mut self) -> i32 { self.0.next().unwrap().parse().unwrap() }
        fn v(&mut self) -> Vec<i32> { (0..self.i()).map(|_| self.i()).collect() }
        fn m(&mut self) -> Vec<Vec<i32>> { (0..self.i()).map(|_| self.v()).collect() }
    }
    let text = std::fs::read_to_string(".night/input").unwrap();
    let mut input = Input(text.split_whitespace());
    let mut out = std::fs::File::create(".night/answers").unwrap();
    for _ in 0..input.i() {
        let id = input.i();
        DISPATCH
    }
}
"""

_GO = """package main
import (
    "bufio"
    "fmt"
    "os"
    "encoding/json"
)

func main() {
    f, err := os.Open(".night/input")
    if err != nil { panic(err) }
    input := bufio.NewReader(f)
    file, err := os.Create(".night/answers")
    if err != nil { panic(err) }
    out := json.NewEncoder(file)
    readI := func() int {
        var x int
        if _, err := fmt.Fscan(input, &x); err != nil { panic(err) }
        return x
    }
    readV := func() []int {
        v := make([]int, readI())
        for j := range v { v[j] = readI() }
        return v
    }
    readM := func() [][]int {
        m := make([][]int, readI())
        for j := range m { m[j] = readV() }
        return m
    }
    _ = readM
    for n := readI(); n > 0; n-- {
        id := readI()
        DISPATCH
    }
}
"""

_JAVA = """
int[] nightV(java.util.Scanner in) {
    int[] v = new int[in.nextInt()];
    for (int j = 0; j < v.length; j++) v[j] = in.nextInt();
    return v;
}
int[][] nightM(java.util.Scanner in) {
    int[][] m = new int[in.nextInt()][];
    for (int j = 0; j < m.length; j++) m[j] = nightV(in);
    return m;
}
void main() throws Exception {
    try (var in = new java.util.Scanner(new java.io.File(".night/input"));
         var out = new java.io.PrintWriter(".night/answers")) {
        for (int n = in.nextInt(); n > 0; n--) {
            int id = in.nextInt();
            DISPATCH
        }
    }
}
"""


def _dispatch(lang, names):
    lines = []
    for index, (name, _, kinds, result) in enumerate(HOOKS):
        if name not in names:
            continue
        args = ", ".join(f"a{j}" for j in range(len(kinds)))
        call = f"{name}({args})"
        if lang in ("c", "cpp"):
            types = dict(i="int", v="Vec", m="Matrix")
            lines.append(f"if (id == {index}) {{")
            for j, kind in enumerate(kinds):
                tag = types[kind] if lang == "c" else "auto"
                lines.append(f"    {tag} a{j} = night_{kind}();")
            lines.append(f"    night_put_{result}({call});")
        elif lang == "rust":
            lines.append(f"if id == {index} {{")
            for j, kind in enumerate(kinds):
                lines.append(f"    let a{j} = input.{kind}();")
            lines.append(f'    writeln!(out, "{{:?}}", {call}).unwrap();')
        elif lang == "go":
            lines.append(f"if id == {index} {{")
            for j, kind in enumerate(kinds):
                lines.append(f"    a{j} := read{kind.upper()}()")
            if result == "v":
                lines.append(f"    v := {call}")
                lines.append("    if v == nil { v = []int{} }")
                call = "v"
            lines.append(f"    out.Encode({call})")
        else:
            lines.append(f"if (id == {index}) {{")
            for j, kind in enumerate(kinds):
                expr = "in.nextInt()" if kind == "i" else f"night{kind.upper()}(in)"
                lines.append(f"    var a{j} = {expr};")
            if result == "v":
                call = f"java.util.Arrays.toString({call})"
            lines.append(f"    out.println({call});")
        lines.append("}")
    return "\n        ".join(lines)


def _numbers(value):
    if isinstance(value, int):
        yield str(value)
    else:
        yield str(len(value))
        for item in value:
            yield from _numbers(item)


def write_input(root, calls):
    """Replace .night/input with one batch. The built runner reads it fresh on
    every start, so a session can build once and then run many batches."""
    ids = {hook[0]: i for i, hook in enumerate(HOOKS)}
    with (root / ".night/input").open("w") as stream:
        print(len(calls), file=stream)
        for name, args in calls:
            print(ids[name], *(" ".join(_numbers(a)) for a in args), file=stream)


def prepare(lang, root, main, files, names):
    """Append a runner that dispatches every hook in `names` and return the
    (build, run) commands. Only these hooks need to exist in the project."""
    templates = {"c": _C, "cpp": _CPP, "rust": _RUST, "go": _GO, "java": _JAVA}
    source = templates[lang].replace("DISPATCH", _dispatch(lang, set(names)))
    binary = ".night/run"
    if lang == "go":
        if "go.mod" not in files:
            (root / "go.mod").write_text("module night\n\ngo 1.18\n")
        with (root / "night_runner.go").open("x") as f:
            f.write(source)
        return ["go", "build", "-o", binary, "."], [binary]

    with (root / main).open("a", encoding="utf-8") as f:
        f.write("\n" + source)
    if lang == "rust":
        return ["rustc", "--edition=2021", "-Aunused", main, "-o", binary], [binary]
    if lang == "java":
        sources = ["./" + path for path in files if path.endswith(".java")]
        return ["javac", "-d", ".night", *sources], ["java", "-cp", ".night", "Main"]
    if lang == "c":
        (root / ".night/night.h").write_text(_HEADER)
        command, extensions = ["cc", "-std=c17", "-I.night"], (".c",)
    else:
        command, extensions = ["c++", "-std=c++17"], (".cpp", ".cc", ".cxx")
    sources = ["./" + path for path in files if path.endswith(extensions)]
    return [*command, "-I.", *sources, "-lm", "-o", binary], [binary]
