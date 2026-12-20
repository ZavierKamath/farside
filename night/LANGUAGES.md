# Writing code for Far Side

Run `python3 night/play.py --languages` from the repository to see which tools the launcher found. With the portable build, use `python3 Far-Side.pyz --languages`. Restart the launcher after installing a toolchain. Python 3.11 or newer runs the launcher. The runners use POSIX process groups on Linux and macOS.

Open your language's project folder in any editor. The default for Python is `~/FarSide/Observatory/py/`. Save your changes and press **Run** in the game, or check the current observation from a terminal with `python3 Far-Side.pyz --check py`. Replace `py` with your language's key. For the balloon, use `~/FarSide/Observatory/flight/py/` and `python3 Far-Side.pyz --chapter 2 --check py`. On its first launch in a language, the flight takes a private copy of the winning Moon project if you finished that chapter in that language. In that case, keep `clean` available for the camera. A fresh flight needs no Moon files.

Chapters 3 and 4 start fresh projects. For Python, open `~/FarSide/Observatory/relay/py/main.py` or `~/FarSide/Observatory/lake/py/main.py`. Run `python3 Far-Side.pyz --chapter 3 --check py` for the fleet or `python3 Far-Side.pyz --chapter 4 --check py` for the lake. Change `py` to your language key in both the path and the command.

Keep the named functions visible from the main file, either defined there or imported from your own modules. The game appends one when you open each new job. It supplies the entry point and calls your functions, so leave out your own `main()` and any example calls. Print values normally. The game shows standard output and standard error in the console. **Return** the answer from each function.

| Key | Main file | Local tools | Using a helper |
| --- | --- | --- | --- |
| `py` | `main.py` | Python 3.11+ | `from optics import Scan` loads `optics.py`. |
| `js` | `main.js` | Node.js 22.18+ | `import { Scan } from "./optics.js";` |
| `ts` | `main.ts` | Node.js 22.18+ | `import { Scan } from "./optics.ts";` Use erasable types. Node runs the code without checking types. |
| `rust` | `main.rs` | Rust 1.58+, edition 2021 | `mod optics;` loads `optics.rs` or `optics/mod.rs`. Mark shared items `pub`. The runner uses `rustc` directly. |
| `c` | `main.c` | C17 with `cc` | Include your header. The build links all project `.c` files and the math library. |
| `cpp` | `main.cpp` | C++17 with `c++` | Include your class declaration from `optics.hpp`. The build links all `.cpp`, `.cc` and `.cxx` files. |
| `go` | `main.go` | Go 1.18+ | Use `package main` in sibling files or `import "night/optics"` for a subpackage. The runner supplies module `night` unless you provide `go.mod`. |
| `lua` | `main.lua` | Lua 5.3+ | `local optics = require("tools.optics")` loads `tools/optics.lua`. |
| `ruby` | `main.rb` | Ruby 2.4+ | `require_relative "optics"` loads `optics.rb`. |
| `java` | `Main.java` | JDK 25+ | Use compact source syntax in `Main.java`. Define ordinary classes in other files such as `Scan.java`. The runner compiles all `.java` files with `javac`. |
| `custom` | `main.py` or `run.sh` | POSIX shell and your local tools | Add `run.sh` to handle a batch in another language. See below. |

## Splitting up a project

For example, add a class in `optics.py` to keep computations on a single scan together.

```python
class Scan:
    def __init__(self, readings):
        self.values = sorted(readings)

    def spread(self):
        return self.values[-1] - self.values[0]
```

Then you can inspect each scan in `main.py` while you work on the first observation.

```python
from optics import Scan

def clean(readings):
    scan = Scan(readings)
    print("spread", scan.spread())
    return int(sum(scan.values) / len(scan.values))
```

The same pattern works in JavaScript. Put this class in `optics.js`.

```js
export class Scan {
  constructor(readings) {
    this.values = [...readings].sort((a, b) => a - b);
  }

  spread() {
    return this.values.at(-1) - this.values[0];
  }
}
```

Import it at the top of `main.js` with `import { Scan } from "./optics.js";`. Inside `clean`, try `console.log(new Scan(readings).spread());`.

## Data and function calls

Numbers are signed 32-bit integers. A vector is an array of integers. A matrix is an array of vectors whose rows can differ in length. Return positions and indices counted from zero, including in Lua where table access starts at one.

| Function | Arguments in order | Return |
| --- | --- | --- |
| `clean` | readings (vector) | integer |
| `stars` | pixels (matrix) | vector |
| `align` | base, shot (vectors) | integer |
| `track` | base (vector), frames (matrix) | vector |
| `period` | dips (vector) | vector |
| `plan` | slots (matrix), budget (integer) | vector |
| `watch` | base (vector), frames (matrix), dips (vector), slots (matrix), budget (integer) | vector |
| `trim` | lane, command (integers), wind (vector) | integer |
| `forecast` | n (integer), fronts (matrix) | vector |
| `route` | start (integer), wind (matrix), gates (vector) | vector |
| `shutter` | offsets (vector), limit (integer) | vector |
| `basin` | image (matrix) | vector |
| `survey` | start (integer), wind, light (matrices), fuel (integer) | vector |
| `pilot` | start (integer), wind, light (matrices), fuel (integer), gust (vector) | vector |
| `unroll` | pulses (vector) | vector |
| `collate` | n (integer), slips (matrix) | vector |
| `stitch` | left, right (vectors) | vector |
| `mend` | strip (vector), sums (matrix) | vector |
| `arrival` | n (integer), links (matrix) | integer |
| `reserve` | n (integer), links (matrix), deadline (integer) | vector |
| `deliver` | n (integer), links (matrix), strips (integer) | vector |
| `depth` | floor, surface (integers) | integer |
| `gauge` | profile (vector), water (integer) | integer |
| `sill` | ground (matrix) | vector |
| `soundings` | ground (matrix), marks (vector) | vector |
| `landing` | depths (matrix), minimum (integer) | vector |
| `terrace` | parent, cost, gain (vectors), budget (integer) | vector |
| `garden` | parent, cost, gain (vectors), budget, crews (integers) | vector |

Inputs and results fit 32 bits. Some intermediate sums do not. When measuring water, use a 64-bit accumulator such as Rust’s `i64` or Java’s `long`. Widen the operands before multiplying.

For C, the build provides `#include "night.h"`. A `Vec` contains `int len` and `int *data`. A `Matrix` contains `int len` and `Vec *data`. Read an element with `pixels.data[y].data[x]`. Use `Vec result = vec(n);` for a zero-filled vector, `vec(0)` for an empty vector, or `pair(x, step)` for two values. Keep returned storage alive until the runner reads it. The process releases it on exit.

## Language servers

The built-in editor can show types, errors and suggestions from a language server, the same tool Neovim, VS Code and Zed use. When you trust a project, leave **Start a local language server** checked. The **LSP** button beside **Vim** shows whether the server is running and lists its errors. Point at a name or press Alt + K to see its type. Press Ctrl + Space for completions. Press F12 or Ctrl-click a name to jump to its definition. Faint labels such as `: i32` are inlay hints. Turn them off in the **LSP** panel.

These suggestions come from your local tools, not the game’s tests. A clean editor doesn’t mean your answer is right. The game looks for these servers in `~/.local/share/nvim/mason/bin`, then on your `PATH`:

| Key | Server |
| --- | --- |
| `py` | `basedpyright-langserver`, `pyright-langserver` or `pylsp` |
| `js`, `ts` | `vtsls` or `typescript-language-server` |
| `rust` | `rust-analyzer` (needs `cargo` on your `PATH`) |
| `c`, `cpp` | `clangd` |
| `go` | `gopls` |
| `lua` | `lua-language-server` |
| `ruby` | `ruby-lsp` or `solargraph` |
| `java` | `jdtls` |

To use a different command, set `FAR_SIDE_LSP_<KEY>` before starting the game, for example `FAR_SIDE_LSP_PY="pylsp -v"`. The game runs it without a shell. **Custom** projects only use a server you set this way.

### Your own editor

Language servers need to know where a project starts. Far Side builds Rust with `rustc` and Go with its own module name, so the game adds a few small settings files the first time it opens each project folder:

| Key | Added files |
| --- | --- |
| `rust` | `Cargo.toml`, with `main.rs` as a library |
| `go` | `go.mod` for module `night` |
| `c` | `night.h` and `compile_flags.txt` |
| `cpp` | `compile_flags.txt` |
| `py` | `pyrightconfig.json` |
| `js`, `ts` | `jsconfig.json` or `tsconfig.json` |
| `lua` | `.luarc.json` for Lua 5.3 |

The game never replaces a file you already have. These files don’t count as your code in snapshots unless you change them. Without `Cargo.toml`, rust-analyzer attaches in Neovim but shows no types, errors or hints. To add the files to existing projects without opening the game, run `python3 Far-Side.pyz --editor-files`.

The game still ignores `[dependencies]` in `Cargo.toml`, so crates won’t build yet. Rust-analyzer will warn that your functions are unused because the game, not your code, calls them. Add `#![allow(dead_code)]` at the top of `main.rs` if that bothers you.

## Using another local language

Select **Custom**. The project starts with working Python stubs. Keep `main.py` for the new function signatures. Once you add `run.sh`, the launcher calls `sh run.sh INPUT OUTPUT` instead of running the Python stubs. Both arguments are paths relative to the temporary project directory. Your script can invoke any installed compiler or interpreter. For example, a Swift project can use the following `run.sh`.

```sh
exec swift main.swift "$1" "$2"
```

The input file contains one JSON object. Each call has a function name followed by an array of positional arguments. The level is the highest unlocked stage, starting at zero in each chapter. The first chapter omits `chapter`. The others include `"chapter":2` for the balloon, `"chapter":3` for the fleet or `"chapter":4` for the lake. A batch can exercise an earlier function by itself, including the inherited `clean`.

```json
{"level":2,"calls":[["clean",[[11,12,13]]],["align",[[1,2],[2,3]]]]}
```

Write one JSON value per line to the output file in the same order. For the example above, the output file would contain these two lines.

```text
12
-1
```

Print diagnostics to stdout or stderr. Exit with a nonzero status to report an error. The custom script has the same five-second runtime allowance as the other runners, including any compilation it does.

## How runs work

Each batch runs in a fresh temporary copy of the saved sources. Several tests can share one process. Avoid carrying state from one call to another. Keep helpers in the project and use local libraries. The launcher skips hidden files, dependency directories such as `node_modules`, and build outputs. It never installs packages. The native adapters get up to 30 seconds to build and five seconds to run. The runner keeps the first 32 KiB of console output per process and accepts up to 2 MB of answers per batch.

**Run only projects you trust.** The temporary copy keeps compiler outputs out of your project. Your code runs with your account's permissions and has access to your computer.
