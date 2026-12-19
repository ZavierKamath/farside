"""Record real play in the two later chapters. Run from night/:
python field_record.py /path/to/reels --proof  (then omit --proof to encode).
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import record as camera
from game import Project
from lake import examples as lake
from relay import examples as relay
from terminal import Terminal


def setup(home, i):
    game = Project(home, "py", chapter=chapter)

    def act(op, **kw):
        return game.act(dict(op=op, rev=game.info()["rev"], **kw))

    for j in range(i):
        for name, code in examples.project(j).items():
            act("save", name=name, text=code)
        assert act("run")["pass"]
        act("move", level=j + 1)
    return game.root


class FieldTake(camera.Take):
    def read(self, selector, seconds, example=False):
        self.click("#" + selector)
        self.hold(seconds)
        self.shot(selector)
        if example and self.page.is_visible("#jumpExample"):
            self.click("#jumpExample")
            self.hold(4.6)
            self.shot("example")
        self.key("Escape")

    def tap(self, x, y):
        box = self.page.locator("#sky").bounding_box()
        x = box["x"] + x * box["width"] / 740
        y = box["y"] + y * box["height"] / 500
        for k in range(10):
            u = (1 - k / 9) ** 2
            self.page.mouse.move(x + 110 * u, y + 70 * u)
            self.frames(1)
        self.cue("click")
        self.page.mouse.click(x, y)
        self.frames(9)
        self.ev("$('#mouse').style.display='none'")
        self.hold(1.75)

    def function(self, name, code, speed):
        line = self.ev('n=>editor.getValue().split("\\n").findIndex(l=>l.startsWith("def "+n+"("))+1', name)
        assert line, name
        self.replace(code, speed, line)

    def move_code(self, name):
        # Extract an existing block into a real module with Vim's linewise
        # register, rather than retyping the functions between jobs.
        lines = examples.project(self.i)[name].rstrip().splitlines()
        start = self.ev('first=>editor.getValue().split("\\n").indexOf(first)+1', lines[0])
        assert start > 0
        self.motion(f"{start}G{len(lines)}yy")
        self.hold(0.52)
        self.file(name)
        self.motion("P")
        self.hold(1.52)
        self.shot("module")
        assert self.ev("editor.getValue()").strip() == examples.project(self.i)[name].strip()
        if self.page.is_visible("#fileMenu"):
            self.page.select_option("#fileMenu", "main.py")
            self.wait()
            self.hold(0.8)
        else:
            self.main()

    def neovim(self):
        self.click("#project")
        self.hold(3.7)
        self.click("#external")
        self.wait()
        self.ev("flush()")
        self.term = Terminal(self.folder)
        self.page.set_viewport_size({"width": 892, "height": 1080})
        self.ev("resize()")
        self.hold(2.8)
        hook, code = ("mend", relay.MEND) if chapter == 3 else ("soundings", lake.SOUNDINGS)
        self.term.send("/^def " + hook, True)
        self.hold(0.58)
        self.term.send("Enter")
        self.hold(0.55)
        self.term.send("dG")
        self.hold(0.46)
        self.term.send("Go")
        self.frames(4)
        self.type(code.rstrip(), 34, True)
        self.term.send("Escape")
        self.hold(1.65)
        self.shot("nvim")
        self.term.send(":w", True)
        self.hold(0.7)
        self.term.send("Enter")
        self.page.wait_for_timeout(130)
        self.ev("sync()")
        self.verify(True)
        self.hold(4.2)
        self.shot("saved")
        self.click("#next")
        self.verify(True)
        self.hold(5.2)
        self.shot("outside")
        self.term.close()
        self.term = None
        self.page.set_viewport_size({"width": 1920, "height": 1080})
        self.page.click("#codeBack")
        self.ev("resize()")

    def run(self):
        i = self.i
        home = chapter == 3
        code = examples.project(i)["main.py"]
        if not i:
            self.hold(8)
        self.k.press("Enter")
        self.page.wait_for_selector("#trust")
        self.page.click("#trust")
        self.page.wait_for_selector("#bench")
        if i:
            self.ev("()=>{toggleVim(true);editor.focus()}")
        assert self.ev("info.practice && stage()") == i
        self.cue("task")
        self.hold(5.8)
        self.shot("before")
        if not i:
            self.tap(*((422, 148) if home else (159, 166)))
            self.click("#run")
            self.verify(False)
            self.hold(3.6)
            self.shot("starter")
            self.read("cases", 3.2)
            self.click("#vim")
            self.hold(0.6)
            trial = (
                "def unroll(pulses):\n    a, x, b, y = pulses[:4]\n    print(a, x, b, y)\n    return [x] * a + [y] * b\n"
                if home
                else "def depth(floor, surface):\n    print(surface - floor)\n    return surface - floor\n"
            )
            self.replace(trial, 17)
            self.save()
            self.hold(4)
            self.shot("small")
            self.click("#next")
            self.verify(False)
            self.hold(4.9)
            self.shot("miss")
            self.click("#output")
            self.hold(2.6)
            self.shot("debug")
            self.click("#output")
            self.read("rules", 6.7, True)
            self.replace(code, 19)
            self.save()
        elif i == 1:
            self.read("rules", 6.3)
            if home:
                self.function("collate", relay.COLLATE, 24)
            else:
                self.function("gauge", lake.GAUGE, 26)
            self.save()
            self.hold(4.8)
            self.click("#next")
            self.verify(True)
            self.hold(2.6)
            self.tap(*((249, 119) if home else (329, 272)))
            self.shot("probe")
        elif i == 2:
            self.click("#skip")
            self.hold(3.7)
            self.read("rules", 7.3, True)
            if home:
                self.function("stitch", relay.STITCH, 31)
            else:
                self.move_code("water.py")
                self.replace(code, 36)
            self.save()
        elif i == 3:
            self.read("rules", 7)
            self.neovim()
        elif i == 4:
            self.read("rules", 6.1)
            self.move_code("image.py" if home else "basalt.py")
            self.replace(code, 31)
            self.save()
            self.hold(5.1)
            self.shot("practice")
            self.click("#next")
            self.verify(True)
            self.hold(5.5)
            if home:
                self.tap(517, 252)
        elif i == 5:
            if not home:
                self.tap(370, 147)
                self.tap(296, 259)
                self.shot("try")
            self.click("#skip")
            self.hold(4.7)
            self.read("rules", 8.4, True)
            self.read("hint", 6.3)
            if home:
                self.file("flow.py")
                self.replace(relay.FLOW, 45)
                self.hold(2.7)
                self.shot("flow")
                self.main()
            else:
                self.move_code("runway.py")
            self.replace(code, 34)
            self.save()
            self.hold(2)
        elif i == 6:
            if not home:
                self.move_code("gates.py")
            correct = relay.DELIVER if home else lake.GARDEN
            if home:
                self.function("deliver", examples.GREEDY, 32)
            else:
                self.replace(code.replace(correct, examples.GREEDY), 36)
            self.save()
            self.hold(6.4)
            self.shot("greedy")
            self.click("#next")
            self.verify(False)
            self.hold(7.65)
            self.shot("miss")
            self.read("cases", 5)
            self.read("rules", 8.6, True)
            self.read("hint", 6.1)
            self.function("deliver" if home else "garden", correct, 29 if home else 38)
            self.save()
            self.hold(6.8)
            self.shot("win")
            self.click("#cases")
            self.click("summary")
            self.hold(3.3)
            self.shot("trace")
            self.ev("dlg.scrollTop=dlg.scrollHeight")
            self.hold(3.5)
            self.shot("chain")
            self.key("Escape")
            self.click("#replay")
            if home:
                self.hold(5.8)
                self.tap(660, 301)
                self.shot("strip")
        self.hold([6, 4.3, 7.8, 4.2, 3.7, 7.9, 3.3 if home else 8.3][i])
        self.shot("done")
        self.click("#next")
        if i == 6:
            self.events.append([self.n - 4, "discovery"])
            self.frames(13 * 24 - 4)
            self.shot("discovery")
            self.k.press("Enter")
            self.cue("ending")
            self.hold(14)
            self.shot("ending")


def render(args):
    global examples, chapter
    out, chapter, i, proof = args
    examples = relay if chapter == 3 else lake
    camera.OUT = out / str(chapter)
    camera.OUT.mkdir(parents=True, exist_ok=True)
    print("Starting", chapter, i, flush=True)
    camera.render((i, proof), FieldTake, setup, chapter)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("folder", type=Path)
    cli.add_argument("--chapter", type=int, choices=(3, 4))
    cli.add_argument("--jobs", type=int, default=3)
    cli.add_argument("--proof", action="store_true")
    cli.add_argument("--parts", nargs="+", type=int)
    args = cli.parse_args()
    tasks = [
        (args.folder, c, i, args.proof)
        for i in args.parts or range(7)
        for c in ([args.chapter] if args.chapter else (3, 4))
    ]
    with ProcessPoolExecutor(args.jobs) as pool:
        list(pool.map(render, tasks))
