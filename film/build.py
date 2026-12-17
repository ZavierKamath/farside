"""Make the playable single-file edition. npm ci provides the editor and type."""

import base64
import json
import re
import subprocess
from pathlib import Path

home = Path(__file__).resolve().parent
modules = home / "node_modules"
cm = modules / "codemirror"


def embed(path, mime):
    return "data:" + mime + ";base64," + base64.b64encode(path.read_bytes()).decode()


def build():
    data = json.loads(subprocess.check_output(["node", "cases.cjs"], cwd=home))
    for p, case in zip(json.loads((home / "problems.json").read_text()), data, strict=True):
        case.update(p)
    voice = json.loads((home / "voice.json").read_text())
    licenses = [(cm / "LICENSE").read_text()]
    styles = ""
    for face, family, weight in [
        ("Text", "source-sans-3", 400),
        ("Text", "source-sans-3", 600),
        ("Code", "ibm-plex-mono", 400),
    ]:
        root = modules / "@fontsource" / family
        if weight == 400:
            licenses.append((root / "LICENSE").read_text())
        font = embed(root / f"files/{family}-latin-{weight}-normal.woff2", "font/woff2")
        styles += (
            f'@font-face{{font-family:{face};src:url({font}) format("woff2");font-weight:{weight}}}\n'
        )
    for path in [cm / "lib/codemirror.css", cm / "addon/dialog/dialog.css", home / "app.css"]:
        rules = path.read_text()
        # Scale our 1920-unit stage through rem, not CSS transforms. CodeMirror
        # needs its measured glyph and gutter sizes to equal physical CSS pixels.
        if path.name == "app.css":
            rules = re.sub(
                r"(?<![.\d])(\d+(?:\.\d+)?)px", lambda m: str(float(m[1]) / 16) + "rem", rules
            )
        styles += rules + "\n"
    js = [
        "const pack=" + json.dumps(data) + ";",
        "const voice=" + json.dumps(voice) + ";",
        "const images="
        + json.dumps({p.stem: embed(p, "image/webp") for p in sorted(home.glob("*.webp"))})
        + ";",
    ]
    for file in [
        "lib/codemirror",
        "mode/javascript/javascript",
        "addon/dialog/dialog",
        "addon/search/searchcursor",
        "addon/edit/matchbrackets",
        "addon/comment/comment",
        "keymap/vim",
    ]:
        js.append((cm / (file + ".js")).read_text())
    for file in ("judge.js", "fleet.js", "winds.js", "scenes.js", "app.js"):
        js.append((home / file).read_text())
    page = (
        (home / "index.html")
        .read_text()
        .replace("/*css*/", styles)
        .replace("/*js*/", "\n;\n".join(js).replace("</script", "<\\/script"))
    )
    (home.parent / "the-far-lake.html").write_text(
        re.sub(r"[ \t]+$", "", page, flags=re.M) + "\n<!--\n" + "\n".join(licenses).replace("-->", "-- >") + "\n-->\n"
    )


if __name__ == "__main__":
    build()
