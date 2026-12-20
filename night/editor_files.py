"""Give standalone editors the same project roots, headers and dialects as the game."""

from pathlib import Path

from engines.compiled import _HEADER

# main.rs defines the player's functions. Only the runner supplies a main.
# Disable build.rs discovery: Far Side never runs Cargo build scripts.
CARGO = """[package]
name = "far_side"
version = "0.1.0"
edition = "2021"
publish = false
build = false
autobins = false
autoexamples = false
autotests = false
autobenches = false

[lib]
path = "main.rs"

[workspace]
"""
NODE = """{
  "compilerOptions": {
    "target": "ES2022", "module": "ESNext", "moduleResolution": "bundler",
    "noEmit": true, "allowImportingTsExtensions": true, "allowJs": true
  },
  "exclude": [".night", "node_modules"]
}
"""
TEMPLATES = {
    "rust": {"Cargo.toml": CARGO},
    "go": {"go.mod": "module night\n\ngo 1.18\n"},
    "c": {"night.h": _HEADER, "compile_flags.txt": "-xc\n-std=c17\n-I.\n"},
    "cpp": {"compile_flags.txt": "-xc++\n-std=c++17\n-I.\n"},
    "ts": {"tsconfig.json": NODE},
    "js": {"jsconfig.json": NODE},
    "py": {"pyrightconfig.json": '{"typeCheckingMode": "basic", "exclude": [".night", "**/__pycache__"]}\n'},
    "lua": {".luarc.json": '{"runtime": {"version": "Lua 5.3"}, "workspace": {"checkThirdParty": false}}\n'},
}


def prepare(root: Path, lang: str):
    """Only fill missing metadata. Never replace a user's file, even a dangling symlink."""
    if root.is_symlink() or root.resolve() != root or not root.is_dir():
        return []
    created = []
    for name, contents in TEMPLATES.get(lang, {}).items():
        if name == "jsconfig.json" and (root / "tsconfig.json").exists():
            continue
        if name == "compile_flags.txt" and (root / "compile_commands.json").exists():
            continue
        path = root / name
        try:
            with path.open("x", encoding="utf-8") as f:
                f.write(contents)
            created.append(path)
        except FileExistsError:
            continue
    return created
