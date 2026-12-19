"""Bundle the browser assets and a portable Python zip application, with licenses."""

import base64
import json
import zipfile
from pathlib import Path

src = Path(__file__).resolve().parent
out = src.parent / "Far-Side.pyz"
film = src.parent / "film"
cm = film / "node_modules/codemirror"


def data(path, mime):
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def build():
    licenses = [(cm / "LICENSE").read_text()]
    css = ""
    for name, family, weight in [
        ("Text", "source-sans-3", 400),
        ("Text", "source-sans-3", 600),
        ("Code", "ibm-plex-mono", 400),
    ]:
        base = cm.parent / "@fontsource" / family
        if weight == 400:
            licenses.append((base / "LICENSE").read_text())
        font = data(base / f"files/{family}-latin-{weight}-normal.woff2", "font/woff2")
        css += f'@font-face{{font-family:{name};src:url({font}) format("woff2");font-weight:{weight}}}\n'
    css += (cm / "lib/codemirror.css").read_text() + (cm / "addon/dialog/dialog.css").read_text()
    for name in ("style", "workspace", "diagrams", "output"):
        css += (src / f"{name}.css").read_text()
    flight_art = src / "flight/art"
    images = {
        f.stem: data(f, "image/webp")
        for f in [
            film / "moon-flare.webp",
            film / "moon-puddle.webp",
            *sorted((src / "art").glob("dawn-*.webp")),
            *(
                plate
                for series in ("airship", "passage", "terrain", "return")
                for plate in sorted(flight_art.glob(f"{series}-*.webp"))
            ),
        ]
    }
    css += (src / "toy/workshop.css").read_text()
    for f in sorted((src / "toy/art").glob("*.webp")):
        images["toy-" + f.stem] = data(f, "image/webp")
    js = [
        "const moonVoice=" + (src / "voice.json").read_text(),
        "const flightVoice=" + (src / "flight/voice.json").read_text(),
        'let flight=location.search==="?chapter=2", voice=flight?flightVoice:moonVoice',
        "const images=" + json.dumps(images),
    ]
    libs = [
        "lib/codemirror",
        "addon/mode/simple",
        *[f"mode/{name}/{name}" for name in "javascript python clike rust go lua ruby".split()],
        "addon/dialog/dialog",
        "addon/search/searchcursor",
        "addon/comment/comment",
        "addon/edit/matchbrackets",
        "keymap/vim",
    ]
    js += [(cm / (name + ".js")).read_text() for name in libs]
    js.append("const cuts=" + (src / "toy/cuts.json").read_text())
    js += [(src / "toy" / file).read_text() for file in ("stage.js", "scope.js", "workshop.js")]
    js += [
        path.read_text()
        for path in [
            src / "art/dawn.js",
            flight_art / "airship.js",
            flight_art / "passage.js",
            flight_art / "return.js",
            src / "flight/navigation.js",
            src / "flight/scene.js",
            src / "sky.js",
            src / "workspace.js",
            src / "diagrams.js",
            src / "app.js",
            src / "output.js",
        ]
    ]
    page = (
        (src / "index.html")
        .read_text()
        .replace("/*css*/", css)
        .replace("/*js*/", "\n;\n".join(js).replace("</script", "<\\/script"))
    )
    (src / "game.html").write_text(page)
    # The portable game is checked in. Don't embed the checkout's mtimes
    # or permission bits: a second build should produce the same bytes.
    with zipfile.ZipFile(out, "w") as z:

        def add(name, content):
            z.writestr(zipfile.ZipInfo(name), content, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)

        add("__main__.py", "from play import main\nmain()\n")
        add("game.html", page)
        for f in [src / f for f in ["play.py", "game.py", "observations.py"]] + sorted(
            (src / "engines").glob("*.py")
        ):
            add(f.relative_to(src).as_posix(), f.read_bytes())
        for name in ["__init__", "cases", "judge"]:
            add(f"flight/{name}.py", (src / f"flight/{name}.py").read_bytes())
        add("LICENSES.txt", "\n".join(licenses))
    print(out, out.stat().st_size)


if __name__ == "__main__":
    build()
