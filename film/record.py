"""Play actual Vim keystrokes and record the game, one deterministic take per puzzle.
python record.py --proof   # fast integration check + storyboards
python record.py           # 1080p24 silent reels + cue sheets for score.py
"""

import argparse
from base64 import b64decode
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import random
import shutil
import subprocess
import time
from playwright.sync_api import sync_playwright

SRC = Path(__file__).resolve().parent
GAME = SRC.parent / "the-far-lake.html"
OUT = SRC / "reels"
FPS = 24
PROGRAMS = json.loads(
    subprocess.check_output(["node", "-p", 'JSON.stringify(require("./takes.cjs"))'], cwd=SRC)
)


class Take:
    def __init__(self, page, index, proof):
        self.page = page
        self.ev = page.evaluate
        self.keys = page.keyboard
        self.index = index
        self.proof = proof
        self.rng = random.Random(432 + index)
        self.cdp = page.context.new_cdp_session(page)
        self.n = 0
        self.events = []
        self.errors = []
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("console", lambda msg: self.errors.append(msg.text) if msg.type == "error" else None)
        page.goto(GAME.as_uri() + "#record")
        self.ev("ready")
        # Browser screenshots omit OS pointers. Mirror the real mouse coordinates.
        self.ev("""()=>{
          const mouse=document.createElement('div');mouse.id='pointer';
          mouse.style.cssText='position:fixed;z-index:500;pointer-events:none;display:none;filter:drop-shadow(0 1px 3px #0009)';
          mouse.innerHTML='<svg style="width:30px;height:36px" viewBox="0 0 30 36"><path d="M2 2 L3 30 L10 23 L15 34 L21 31 L16 20 L27 20 Z" style="stroke:#111;stroke-width:1.5;fill:white"/></svg>';
          document.body.append(mouse);
          document.addEventListener('mousemove',e=>Object.assign(mouse.style,{left:e.clientX-2+'px',top:e.clientY-2+'px',display:'block'}));
        }""")
        if not proof:
            self.enc = subprocess.Popen(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-y",
                    "-f",
                    "image2pipe",
                    "-vcodec",
                    "mjpeg",
                    "-framerate",
                    str(FPS),
                    "-i",
                    "-",
                    "-an",
                    "-threads",
                    "3",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "16",
                    "-pix_fmt",
                    "yuv420p",
                    "-colorspace",
                    "bt709",
                    "-color_primaries",
                    "bt709",
                    "-color_trc",
                    "bt709",
                    "-vf",
                    "scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709",
                    "-g",
                    "96",
                    str(OUT / f"{index}.mp4"),
                ],
                stdin=subprocess.PIPE,
            )

    def cue(self, name):
        self.events.append([self.n, name])

    def snap(self, name):
        if self.proof:
            self.page.screenshot(path=str(OUT / f"{self.index}-{name}.jpg"), type="jpeg", quality=91)

    def frames(self, count):
        if not count:
            return
        if self.proof:
            self.n += count
            self.ev("(t)=>{time=t;paint()}", self.n / FPS)
            return
        for _ in range(count):
            self.ev("(t)=>{time=t;paint()}", self.n / FPS)
            data = self.cdp.send(
                "Page.captureScreenshot", {"format": "jpeg", "quality": 95, "optimizeForSpeed": True}
            )["data"]
            self.enc.stdin.write(b64decode(data))
            self.n += 1

    def hold(self, seconds):
        self.frames(round(seconds * FPS))

    def ready(self):
        start = time.monotonic()
        while self.ev("trial!==null"):
            if time.monotonic() - start > 4:
                raise RuntimeError("worker did not finish")
            self.page.wait_for_timeout(5)
        assert not self.ev("error"), self.ev("error")
        assert not self.errors, self.errors

    def click(self, button):
        box = self.page.locator("#" + button).bounding_box()
        x = box["x"] + box["width"] * 0.62
        y = box["y"] + box["height"] * 0.55
        for k in range(12):
            u = (1 - k / 11) ** 2
            self.page.mouse.move(x - 127 * u, y + min(68, 1078 - y) * u)
            self.frames(1)
        self.cue("click")
        self.page.mouse.click(x, y)
        self.ready()
        self.frames(6 if button != "next" else 0)
        self.ev("document.querySelector('#pointer').style.display='none'")
        self.page.mouse.move(1918, 1078)
        self.ev("document.querySelector('#pointer').style.display='none'")

    def key(self, key, n=3):
        self.cue("key")
        self.keys.press(key)
        self.frames(n)

    def type(self, text, rate):
        # Capture short bursts between frames, pausing on lines and blocks.
        pos = 0
        while pos < len(text):
            size = max(1, round(self.rng.uniform(0.53, 1.47) * rate / FPS))
            chunk = text[pos : pos + size]
            if "\n" in chunk:
                chunk = chunk[: chunk.index("\n") + 1]
            self.cue("type")
            self.keys.insert_text(chunk)
            pos += len(chunk)
            self.frames(1 + int(chunk.endswith("\n")) + int(chunk.endswith("{\n")))

    def body(self, code, rate):
        # Linewise change up to the final brace. Vim's c leaves the insert
        # cursor at the beginning of the following line.
        self.key("g", 1)
        self.key("g", 2)
        self.key("j", 3)
        self.key("Shift+KeyV", 2)
        self.key("Shift+KeyG", 3)
        self.key("k", 6)
        self.key("c", 2)
        assert self.ev("vimMode") == "insert"
        self.type(code.split("\n", 1)[1][:-1], rate)
        self.key("Escape", 5)
        actual = self.ev("editor.getValue()")
        assert actual == code, (actual, code)

    def save(self, should_win=True, colon=True):
        if colon:
            self.key("Shift+Semicolon", 5)
            self.key("w", 10)
            self.snap("write")
            self.keys.press("Enter")
        else:
            self.keys.press("Control+Enter")
        self.ready()
        self.cue("solve" if should_win else "miss")
        assert self.ev("result.pass") == should_win, (
            self.index,
            self.ev("result.score"),
            self.ev("editor.getValue()"),
        )

    def film(self):
        i = self.index
        if i in (0, 3, 6):
            if i == 0:
                self.cue("title")
                self.hold(4)
                self.snap("title")
                self.hold(5)
            self.ev("cut(" + str(2 * (i // 3) + 1) + ")")
            self.cue("intro")
            self.hold(4)
            self.snap("intro")
            self.hold(4)
            self.keys.press("Enter")
        else:
            self.ev("load(" + str(i) + ")")
        self.ready()
        self.cue("task")
        if i:
            self.ev("()=>{toggleVim(true);editor.focus()}")
        assert not self.ev("result.pass") and self.ev("index") == i
        self.hold(3.1)
        self.snap("task")
        self.hold(3.9 if i != 5 else 4.3)
        if i == 0:
            self.click("vim")
            self.hold(0.55)
            self.body(
                "function clean(readings) {\n  readings.sort((a, b) => a - b)\n  return readings[readings.length >> 1]\n}",
                29,
            )
            self.save(False)
            self.hold(2.3)
            self.snap("miss")
            self.click("rules")
            self.hold(7.5)
            self.snap("rules")
            self.keys.press("Escape")
            self.hold(0.45)
        if i in (3, 8):
            self.click("rules")
            self.hold(9.5)
            self.snap("rules")
            self.keys.press("Escape")
            self.hold(0.4)
        if i == 1:
            self.click("tests")
            self.hold(3.4)
            self.snap("tests")
            self.keys.press("Escape")
            self.hold(0.4)
        if i == 7:
            self.click("hint")
            self.hold(4.2)
            self.keys.press("Escape")
            self.hold(0.36)
        assert self.ev("memory.vim")
        self.ev("editor.focus()")
        code = PROGRAMS["end"][i]
        if i == 8:
            # Fastest-first looks right on the real fleet but fails a different
            # schedule. Inspect that pair, then sweep by the *later* arrival.
            self.body(PROGRAMS["greedy"], 46)
            self.hold(1.15)
            self.save(False)
            assert self.ev("result.score") == 19
            self.hold(4.1)
            self.snap("greedy")
            self.click("tests")
            self.hold(7.1)
            self.snap("counterexample")
            self.keys.press("Escape")
            self.hold(0.6)
            self.click("hint")
            self.hold(6.0)
            self.keys.press("Escape")
            self.ev("editor.focus()")
            self.hold(0.5)
            for k in ["2", "2", "Shift+KeyG", "Shift+KeyV", "Shift+KeyG", "k", "c"]:
                self.key(k, 4)
            self.type("\n".join(code.split("\n")[21:-1]) + "\n", 27)
            self.key("Escape", 4)
            assert self.ev("editor.getValue()") == code, self.ev("editor.getValue()")
        elif i == 0:
            self.key("3")
            self.key("Shift+KeyG")
            self.key("Shift+KeyC", 4)
            self.type("\n".join(code.split("\n")[2:-1]).lstrip(), 36)
            self.key("Escape", 4)
            assert self.ev("editor.getValue()") == code, self.ev("editor.getValue()")
        else:
            self.body(code, [35, 35, 52, 49, 55, 59, 39, 55, 54][i])
        self.snap("code")
        self.hold(0.85)
        self.save(colon=i in [0, 2, 3, 5, 7, 8])
        self.hold(3.5)
        self.snap("solve")
        self.hold([2, 1.6, 3.4, 3.1, 2.3, 3.4, 2.1, 2.2, 3.8][i])
        self.snap("last")
        if self.proof:
            print(i, "scroll", self.ev("editor.getScrollInfo()"))
        self.click("next")
        if i % 3 == 2:
            self.cue("outro")
            self.hold(3.8)
            self.snap("outro")
            self.hold(4.2 if i == 2 else 2.4)
            if i == 8:
                self.keys.press("Enter")
                self.cue("photo")
                self.hold(4.7)
                self.snap("photo")
                self.hold(5.8)
        self.ready()
        if not self.proof:
            self.enc.stdin.close()
            assert self.enc.wait() == 0
        print("Complete", i, self.n, round(self.n / FPS, 2), flush=True)
        (OUT / f"{i}.json").write_text(json.dumps(dict(frames=self.n, events=self.events)))


def take(args):
    i, proof = args
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=shutil.which("chromium"),
            args=["--disable-gpu", "--disable-dev-shm-usage", "--disable-background-timer-throttling"],
        )
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        Take(page, i, proof).film()
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--proof", action="store_true")
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("parts", nargs="*", type=int)
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(args.jobs) as pool:
        list(pool.map(take, [(i, args.proof) for i in args.parts or range(9)]))
