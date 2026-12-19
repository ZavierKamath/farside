"""Seven signatures per chapter. Each unlock appends one complete function."""

# v = vector, m = matrix, i = integer
HOOKS = (
    ("clean",  "readings",                     "v",     "i"),
    ("stars",  "pixels",                       "m",     "v"),
    ("align",  "base shot",                    "vv",    "i"),
    ("track",  "base frames",                  "vm",    "v"),
    ("period", "dips",                         "v",     "v"),
    ("plan",   "slots budget",                 "mi",    "v"),
    ("watch",  "base frames dips slots budget", "vmvmi", "v"),
    ("trim", "lane command wind", "iiv", "i"),
    ("forecast", "n fronts", "im", "v"),
    ("route", "start wind gates", "imv", "v"),
    ("shutter", "offsets limit", "vi", "v"),
    ("basin", "image", "m", "v"),
    ("survey", "start wind light fuel", "immi", "v"),
    ("pilot", "start wind light fuel gust", "immiv", "v"),
    ("unroll", "pulses", "v", "v"),
    ("collate", "n slips", "im", "v"),
    ("stitch", "left right", "vv", "v"),
    ("mend", "strip sums", "vm", "v"),
    ("arrival", "n links", "im", "i"),
    ("reserve", "n links deadline", "imi", "v"),
    ("deliver", "n links strips", "imi", "v"),
    ("depth", "floor surface", "ii", "i"),
    ("gauge", "profile water", "vi", "i"),
    ("sill", "ground", "m", "v"),
    ("soundings", "ground marks", "mv", "v"),
    ("landing", "depths minimum", "mi", "v"),
    ("terrace", "parent cost gain budget", "vvvi", "v"),
    ("garden", "parent cost gain budget crews", "vvvii", "v"),
)
JOBS = 7
FLIGHT = JOBS

# A standalone flight gets its own imports. When inheriting a Moon snapshot
# the project already has a preamble, so only append the new function.
FLIGHT_HEADERS = {
    'c': '#include <stdio.h>\n#include "night.h"\n',
    'cpp': '#include <iostream>\n#include <vector>\nusing std::vector;\n',
    'go': 'package main\n',
}

_FIRST = {
    "py": """def clean(readings):
    mean = int(sum(readings) / len(readings))
    print(mean)
    return mean
""",
    "js": """function clean(readings) {
  const total = readings.reduce((sum, x) => sum + x, 0);
  const mean = Math.trunc(total / readings.length);
  console.log(mean);
  return mean;
}
""",
    "rust": """fn clean(readings: Vec<i32>) -> i32 {
    let total: i64 = readings.iter().map(|&x| i64::from(x)).sum();
    let mean = (total / readings.len() as i64) as i32;
    println!("{mean}");
    mean
}
""",
    "c": r"""#include <stdio.h>
#include "night.h"

int clean(Vec readings) {
    long long total = 0;
    for (int i = 0; i < readings.len; i++)
        total += readings.data[i];
    int mean = total / readings.len;
    printf("%d\n", mean);
    return mean;
}
""",
    "cpp": r"""#include <iostream>
#include <numeric>
#include <vector>
using std::vector;

int clean(vector<int> readings) {
    auto total = std::accumulate(readings.begin(), readings.end(), 0LL);
    int mean = total / int(readings.size());
    std::cout << mean << '\n';
    return mean;
}
""",
    "go": """package main

import "fmt"

func clean(readings []int) int {
    total := 0
    for _, x := range readings {
        total += x
    }
    mean := total / len(readings)
    fmt.Println(mean)
    return mean
}
""",
    "lua": """function clean(readings)
    local total = 0
    for _, x in ipairs(readings) do
        total = total + x
    end
    local mean = math.modf(total / #readings)
    print(mean)
    return mean
end
""",
    "ruby": """def clean(readings)
  mean = readings.sum.fdiv(readings.size).truncate
  puts mean
  mean
end
""",
    "java": """int clean(int[] readings) {
    long total = 0;
    for (int x : readings) total += x;
    int mean = (int) (total / readings.length);
    System.out.println(mean);
    return mean;
}
""",
}
_FIRST["ts"] = _FIRST["js"].replace("clean(readings)", "clean(readings: number[]): number")

# Signature, parameter declaration, types (i/v/m), empty vector, zero pair, period pair
_STYLE = {
    "py": ("def {name}({args}):\n    return {body}", "{}", (), "[]", "[0, 0]", "[0, 1]"),
    "js": ("function {name}({args}) {{\n  return {body};\n}}", "{}", (), "[]", "[0, 0]", "[0, 1]"),
    "ts": ("function {name}({args}): {ret} {{\n  return {body};\n}}", "{}: {}",
           ("number", "number[]", "number[][]"), "[]", "[0, 0]", "[0, 1]"),
    "rust": ("fn {name}({args}) -> {ret} {{\n    {body}\n}}", "{}: {}",
             ("i32", "Vec<i32>", "Vec<Vec<i32>>"), "vec![]", "vec![0, 0]", "vec![0, 1]"),
    "c": ("{ret} {name}({args}) {{\n    return {body};\n}}", "{1} {0}",
          ("int", "Vec", "Matrix"), "vec(0)", "vec(2)", "pair(0, 1)"),
    "cpp": ("{ret} {name}({args}) {{\n    return {body};\n}}", "{1} {0}",
            ("int", "vector<int>", "vector<vector<int>>"), "{}", "{0, 0}", "{0, 1}"),
    "go": ("func {name}({args}) {ret} {{\n    return {body}\n}}", "{} {}",
           ("int", "[]int", "[][]int"), "[]int{}", "[]int{0, 0}", "[]int{0, 1}"),
    "lua": ("function {name}({args})\n    return {body}\nend", "{}", (), "{}", "{0, 0}", "{0, 1}"),
    "ruby": ("def {name}({args})\n  {body}\nend", "{}", (), "[]", "[0, 0]", "[0, 1]"),
    "java": ("{ret} {name}({args}) {{\n    return {body};\n}}", "{1} {0}",
             ("int", "int[]", "int[][]"), "new int[0]", "new int[]{0, 0}", "new int[]{0, 1}"),
}


def starter(lang: str, i: int) -> str:
    if lang == "custom":
        lang = "py"
    if not 0 <= i < len(HOOKS):
        raise ValueError("Unknown stage")
    if i == 0:
        return _FIRST[lang]
    name, params, kinds, result = HOOKS[i]
    template, declaration, types, empty, zeros, period = _STYLE[lang]
    types = dict(zip("ivm", types))
    args = ", ".join(declaration.format(p, types.get(k)) for p, k in zip(params.split(), kinds))
    body = {"align": "0", "track": zeros, "period": period,
            "trim": "lane + command", "shutter": zeros,
            "unroll": "pulses", "depth": "surface"}.get(name, "0" if result == "i" else empty)
    gap = "\n\n" if lang == "py" else "\n"
    return gap + template.format(name=name, args=args, ret=types.get(result), body=body) + "\n"
