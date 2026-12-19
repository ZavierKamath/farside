"""Append calls to a scratch copy so even unexported functions are visible.

Python and JavaScript create .night/answers only after the player's module
code has run, then write one line per finished call. If the program then
exits with an error, the number of lines is the zero-based index of the call
that failed (see FAILED_INDEX in __init__). Python flushes as the `with` block
unwinds; Node appends synchronously.
"""

import json
import sys


_PY = """
import json as _night_json
with open(".night/answers", "w") as _night_file:
    def _night_emit(value):
        print(_night_json.dumps(value, allow_nan=False), file=_night_file)
    CALLS
"""

_JS = r"""
;import('node:fs').then(({ appendFileSync, writeFileSync }) => {
    writeFileSync(".night/answers", "");
    const _night_emit = value =>
        appendFileSync(".night/answers", JSON.stringify(value ?? null) + "\n");
    CALLS
});
"""

_RUBY = """
require "json"
File.open(".night/answers", "w") do |out|
    _night_emit = ->(value) { out.puts(JSON.generate(value)) }
    CALLS
end
"""

_LUA = r"""
local _night_file = assert(io.open(".night/answers", "w"))
local function _night_emit(value)
    if type(value) == "table" then
        _night_file:write("[", table.concat(value, ","), "]\n")
    elseif value == nil then
        _night_file:write("null\n")
    else
        _night_file:write(tostring(value), "\n")
    end
end
CALLS
_night_file:close()
"""


def prepare(lang, root, main, files, calls, level):
    if lang == "custom":
        if "run.sh" in files:
            from .starters import JOBS
            data = {"level": level % JOBS, "calls": calls}
            if level >= JOBS:
                data['chapter'] = level // JOBS + 1
            (root / ".night/calls.json").write_text(json.dumps(data))
            return ["sh", "run.sh", ".night/calls.json", ".night/answers"]
        lang = "py"
    command, template = {
        "py": ([sys.executable, "-u"], _PY),
        "js": (["node"], _JS),
        "ts": (["node", "--disable-warning=ExperimentalWarning"], _JS),
        "ruby": (["ruby", "-I."], _RUBY),
        "lua": (["lua"], _LUA),
    }[lang]
    lines = []
    for name, args in calls:
        literals = ", ".join(json.dumps(a) for a in args)
        if lang == "lua":
            literals = literals.replace("[", "{").replace("]", "}")
        emit = "_night_emit.call" if lang == "ruby" else "_night_emit"
        lines.append(f"{emit}({name}({literals}))")
    with (root / main).open("a", encoding="utf-8") as stream:
        stream.write("\n" + template.replace("CALLS", "\n    ".join(lines)))
    return [*command, main]
