"""Play through the packaged game. Each reel starts from the previous solution.
--proof exercises real edits without encoding. See README for render dependencies.
"""

import argparse
import json
import random
import shutil
import subprocess
import sys
import tempfile
from base64 import b64decode
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
from pathlib import Path

from examples import CLEAN, CLOCK, FILTER, GREEDY, LENS, PLAN, WATCH, project
from game import Project
from PIL import Image
from playwright.sync_api import sync_playwright
from terminal import Terminal

SRC = Path(__file__).resolve().parent
OUT = SRC / "reels"
FPS = 24


def setup(home, i):
    game = Project(home, "py")
    for j in range(i):

        def action(op, **extra):
            return game.act({"op": op, "rev": game.info()["rev"], **extra})

        for name, code in project(j).items():
            action("save", name=name, text=code)
        assert action("run")["pass"]
        action("move", level=j + 1)
    return game.root


class Take:
    def __init__(self, page, i, proof, folder):
        self.page = page
        self.ev = page.evaluate
        self.k = page.keyboard
        self.cdp = page.context.new_cdp_session(page)
        self.n = 0
        self.i = i
        self.events = []
        self.rng = random.Random(874 + i)
        self.proof = proof
        self.term = None
        self.folder = folder
        self.ev("ready")
        # A CDP frame doesn't include the system pointer. Mirror its real path.
        self.ev("""()=>{
         const m=document.createElement('div');m.id='mouse';m.style.cssText='position:fixed;z-index:500;pointer-events:none;display:none;filter:drop-shadow(0 1px 3px #0009)';
         m.innerHTML='<svg style="width:30px;height:36px" viewBox="0 0 30 36"><path d="M2 2 L3 30 L10 23 L15 34 L21 31 L16 20 L27 20 Z" style="stroke:#111;stroke-width:1.5;fill:white"/></svg>';
         document.body.append(m);document.addEventListener('mousemove',e=>Object.assign(m.style,{left:e.clientX-2+'px',top:e.clientY-2+'px',display:'block'}));
        }""")
        if not proof:
            self.ff = subprocess.Popen(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-y",
                    "-f",
                    "image2pipe",
                    "-framerate",
                    "24",
                    "-vcodec",
                    "mjpeg",
                    "-i",
                    "-",
                    "-an",
                    "-vf",
                    "scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709",
                    "-pix_fmt",
                    "yuv420p",
                    "-color_primaries",
                    "bt709",
                    "-color_trc",
                    "bt709",
                    "-colorspace",
                    "bt709",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-threads",
                    "3",
                    "-crf",
                    "18",
                    "-g",
                    "72",
                    str(OUT / f"{i}.mp4"),
                ],
                stdin=subprocess.PIPE,
            )

    def cue(self, name):
        self.events.append([self.n, name])

    def frame(self):
        data = b64decode(
            self.cdp.send(
                "Page.captureScreenshot", {"format": "jpeg", "quality": 95, "optimizeForSpeed": True}
            )["data"]
        )
        if not self.term:
            return data
        buf = BytesIO()
        img = Image.new("RGB", (1920, 1080))
        img.paste(Image.open(BytesIO(data)), (0, 0))
        img.paste(self.term.capture(), (892, 0))
        img.save(buf, format="JPEG", quality=95, subsampling=0)
        return buf.getvalue()

    def frames(self, n):
        if self.proof:
            self.n += n
            self.ev("s=>{t=s;paint()}", self.n / FPS)
            return
        for _ in range(n):
            self.ev("s=>{t=s;paint()}", self.n / FPS)
            self.ff.stdin.write(self.frame())
            self.n += 1

    def hold(self, sec):
        self.frames(round(sec * FPS))

    def shot(self, name):
        if self.proof:
            (OUT / f"{self.i}-{name}.jpg").write_bytes(self.frame())

    def wait(self):
        for _ in range(500):
            if self.ev("!busy&&!saving"):
                return
            self.page.wait_for_timeout(10)
        raise TimeoutError("code still running")

    def click(self, sel):
        b = self.page.locator(sel).bounding_box()
        assert b, sel
        x = b["x"] + 0.56 * b["width"]
        y = b["y"] + 0.53 * b["height"]
        if not self.ev("dlg.open"):
            for j in range(10):
                u = (1 - j / 9) ** 2
                self.page.mouse.move(max(3, x - 152 * u), min(1077, y + 72 * u))
                self.frames(1)
        self.cue("click")
        self.page.mouse.click(x, y)
        self.wait()
        self.frames(4)
        self.page.mouse.move(1, 1)
        self.ev("$('#mouse').style.display='none'")

    def key(self, k, n=3):
        self.cue("key")
        self.k.press(k)
        self.frames(n)

    def motion(self, keys):
        self.ev("editor.focus()")
        for c in keys:
            self.key("Shift+Key" + c if c.isupper() else c)

    def type(self, text, rate, term=False):
        pos = 0
        while pos < len(text):
            count = max(1, round(rate / FPS * self.rng.uniform(0.51, 1.47)))
            chunk = text[pos : pos + count]
            if "\n" in chunk:
                chunk = chunk[: chunk.index("\n") + 1]
            self.cue("type")
            pos += len(chunk)
            if term:
                self.term.send(chunk, True)
            else:
                self.k.insert_text(chunk)
            self.frames(1 + int(chunk.endswith("\n")) + int(chunk.endswith(":\n")))

    def replace(self, text, rate=38, line=1):
        assert self.ev("vimMode") == "normal"
        self.motion(("gg" if line == 1 else str(line) + "G") + "VG")
        self.frames(4)
        self.key("c")
        self.type(text, rate)
        self.key("Escape", 6)
        assert self.ev("editor.getValue()").rstrip().endswith(text.rstrip()), self.ev(
            "editor.getValue()"
        )

    def file(self, name):
        self.click("#add")
        self.type(name, 20)
        self.key("Enter", 1)
        self.page.wait_for_selector("dialog", state="hidden")
        self.hold(0.4)
        assert self.ev("active") == name

    def main(self):
        self.click("#tabs button:first-child")
        self.hold(0.45)

    def verify(self, ok):
        self.wait()
        assert self.ev("latest?.pass") == ok, self.ev(
            '[active,editor.getValue(),latest?.level,latest?.case,$("#error").textContent]'
        )
        self.cue("solve" if ok else "miss")

    def save(self, ok=True):
        self.ev("editor.focus()")
        self.hold(0.48)
        self.key("Shift+Semicolon", 4)
        self.key("w", 9)
        self.k.press("Enter")
        self.verify(ok)

    def run(self):
        i = self.i
        self.k.press("Enter")
        self.page.wait_for_selector("#trust")
        self.page.click("#trust")
        self.page.wait_for_selector("#bench")
        if i:
            self.ev("()=>{toggleVim(true);editor.focus()}")
        assert self.ev("stage()") == i
        self.cue("task")
        self.hold(4.9)
        self.shot("before")
        if i == 0:
            self.click("#run")
            self.verify(False)
            self.hold(2.2)
            self.click("#cases")
            self.hold(3.4)
            self.shot("case")
            self.key("Escape")
            self.click("#vim")
            self.hold(0.6)
            self.motion("ggjI")
            self.type("readings = [x for x in readings if x < 90]\n    ", 23)
            self.key("Escape")
            self.save()
            self.hold(4.3)
            self.shot("smallwin")
            self.click("#next")
            self.verify(False)
            self.hold(5.2)
            self.shot("smaller")
            self.click("#rules")
            self.hold(9)
            self.key("Escape")
            self.click("#hint")
            self.hold(3.2)
            self.key("Escape")
            self.replace(CLEAN, 29)
            self.save()
            self.hold(2.1)
            self.click("#output")
            self.hold(2.7)
            self.shot("prints")
            self.click("#output")
        elif i == 1:
            # Yank the calibration function into its own module and remove the
            # diagnostic before the telescope starts calling it per pixel.
            self.motion("8Gddgg8yy")
            self.hold(0.6)
            self.file("lens.py")
            self.motion("P")
            self.hold(0.65)
            self.shot("yank")
            self.motion("Gi")
            self.type("\n\n" + LENS.split("\n\n\n")[1], 37)
            self.key("Escape")
            self.hold(0.6)
            self.shot("lens")
            self.main()
            self.replace(project(i)["main.py"], 25)
            self.save()
        elif i == 2:
            self.click("#cases")
            self.hold(3.9)
            self.key("Escape")
            self.replace(project(i)["main.py"], 32)
            self.save()
        elif i == 3:
            self.click("#skip")
            self.wait()
            self.hold(3.9)
            self.click("#rules")
            self.hold(8.4)
            self.key("Escape")
            self.file("sky.py")
            self.replace(project(i)["sky.py"], 52)
            self.hold(1.1)
            self.shot("class")
            self.main()
            self.replace(project(i)["main.py"], 33)
            self.save()
        elif i == 4:
            self.click("#project")
            self.hold(3.0)
            self.shot("folder")
            self.click("#external")
            self.wait()
            self.k.press("Escape")
            self.ev("flush()")
            self.term = Terminal(self.folder)
            self.page.set_viewport_size({"width": 892, "height": 1080})
            self.ev("resize()")
            self.hold(2.1)
            self.shot("split")
            self.term.send("G")
            self.frames(6)
            self.term.send("dd")
            self.frames(3)
            self.term.send("o")
            self.frames(3)
            self.type(CLOCK.split("\n", 1)[1].rstrip(), 35, term=True)
            self.term.send("Escape")
            self.hold(0.4)
            self.term.send(":w", True)
            self.hold(0.4)
            self.shot("write")
            self.term.send("Enter")
            self.page.wait_for_timeout(100)
            self.ev("sync()")
            self.verify(True)
            self.hold(4.1)
            self.shot("outside")
            self.click("#next")
            self.verify(True)
            self.hold(3.7)
            self.shot("clock")
            self.term.close()
            self.term = None
            self.page.set_viewport_size({"width": 1920, "height": 1080})
            self.page.click("#codeBack")
            self.ev("resize()")
        elif i == 5:
            self.click("#skip")
            self.wait()
            self.hold(3.3)
            self.click("#rules")
            self.hold(8)
            self.key("Escape")
            self.file("schedule.py")
            self.replace(PLAN, 42)
            self.hold(1.4)
            self.shot("schedule")
            self.main()
            self.motion("ggI")
            self.type("from schedule import plan\n", 26)
            self.key("Escape")
            self.motion("GkkdG")
            self.shot("entry")
            self.save()
        elif i == 6:
            self.click("#rules")
            self.hold(8)
            self.key("Escape")
            line = self.ev('editor.getValue().split("\\n").findIndex(l=>l.startsWith("def watch"))+1')
            assert line
            self.replace(GREEDY, 39, line)
            self.save()
            self.hold(5.7)
            self.shot("greedy")
            self.click("#next")
            self.verify(False)
            self.hold(5.4)
            self.shot("flare")
            self.click("#hint")
            self.hold(7.3)
            self.key("Escape")
            self.replace(WATCH[len(FILTER) + 1 :], 34, line + len(FILTER.splitlines()) + 1)
            self.save()
            self.hold(5.9)
            self.click("#cases")
            self.click("summary")
            self.hold(4.3)
            self.shot("trace")
            self.key("Escape")
        self.hold([1.5, 6.8, 5.6, 7.2, 2.5, 6.6, 2.2][i])
        self.shot("done")
        self.click("#next")
        if i == 6:
            self.cue("planet")
            self.hold(6)
            self.shot("planet")
            self.hold(2.1)
            self.k.press("Enter")
            self.cue("dawn")
            self.hold(7)
            self.shot("dawn")
            self.hold(6)

    def film(self):
        if self.i == 0:
            self.cue("title")
            self.hold(8)
            self.shot("title")
        try:
            self.run()
        finally:
            if self.term:
                self.term.close()
            if not self.proof:
                self.ff.stdin.close()
                assert self.ff.wait() == 0
        if not self.proof:
            (OUT / f"{self.i}.json").write_text(json.dumps({"frames": self.n, "events": self.events}))
        print("Done", self.i, self.n, round(self.n / FPS, 1), flush=True)


def render(args, take=Take, prepare=setup, chapter=1):
    i, proof = args
    with tempfile.TemporaryDirectory(prefix="observatory-") as home, sync_playwright() as pw:
        folder = prepare(home, i)
        # zipimport reopens the archive during a run. A rebuild must not
        # replace a reel's source halfway through an external save.
        package = Path(home) / 'Far-Side.pyz'
        shutil.copyfile(SRC.parent / 'Far-Side.pyz', package)
        proc = subprocess.Popen(
            [sys.executable, str(package), "--no-browser", "--home", home, "--chapter", str(chapter)],
            stdout=subprocess.PIPE,
            text=True,
        )
        try:
            proc.stdout.readline()
            url = proc.stdout.readline().strip()
            browser = pw.chromium.launch(
                executable_path=shutil.which("chromium"),
                args=["--disable-gpu", "--disable-dev-shm-usage"],
            )
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            page.set_default_timeout(6000)
            page.add_init_script("window.FILM=true")
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)
            try:
                take(page, i, proof, folder).film()
            except Exception:
                page.screenshot(path=str(OUT / f"{i}-error.jpg"))
                print("ERROR", i, errors, page.evaluate("editor.getValue()"), flush=True)
                raise
            assert not errors, errors
            browser.close()
        finally:
            proc.terminate()
            proc.wait()


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--proof", action="store_true")
    cli.add_argument("--jobs", type=int, default=3)
    cli.add_argument("parts", nargs="*", type=int)
    opts = cli.parse_args()
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(opts.jobs) as pool:
        list(pool.map(render, [(i, opts.proof) for i in opts.parts or range(7)]))
