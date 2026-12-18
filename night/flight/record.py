"""From night/, run python -m flight.record [--proof] [0 ... 6]."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import record as camera
from game import Project
from terminal import Terminal
from .examples import project, TRIM, FORECAST, SHUTTER, BASIN, SURVEY, GREEDY, PILOT

camera.OUT = Path(__file__).resolve().parent / "reels"


def setup(home, i):
    game = Project(home, "py", True)

    def act(op, **payload):
        return game.act(dict(op=op, rev=game.info()["rev"], **payload))

    for j in range(i):
        for name, text in project(j).items():
            act("save", name=name, text=text)
        assert act("run")["pass"]
        act("move", level=j + 1)
    return game.root


class FlightTake(camera.Take):
    def look(self, selector, sec):
        self.click("#" + selector)
        self.hold(sec)
        self.shot(selector)
        self.key("Escape")

    def insert(self, where, text, rate=33):
        self.motion(where)
        self.type(text, rate)
        self.key("Escape", 5)

    def into_module(self, module, code):
        self.file(module)
        self.replace(code, 39)
        self.hold(2.3)
        self.shot(module)
        self.main()
        self.insert("ggI", project(self.i)["main.py"].splitlines()[0] + "\n", 28)
        self.motion("GkkdG")
        self.hold(1.3)

    def ex(self, cmd):
        self.term.send(":" + cmd, True)
        self.hold(0.46)
        self.term.send("Enter")
        self.hold(0.58)

    def basin(self):
        self.click("#project")
        self.hold(3.1)
        self.click("#external")
        self.wait()
        self.ev("flush()")
        self.term = Terminal(self.folder)
        self.page.set_viewport_size({"width": 892, "height": 1080})
        self.ev("resize()")
        self.hold(2.5)
        self.term.send("GkkdG")
        self.hold(0.8)
        self.term.send("ggA")
        self.type(", basin", 12, True)
        self.term.send("Escape")
        self.hold(0.6)
        self.ex("w")
        self.ex("e camera.py")
        self.shot("outside")
        self.term.send("Go")
        self.frames(4)
        self.type("\n\n" + BASIN.rstrip(), 36, True)
        self.term.send("Escape")
        self.hold(1.1)
        self.shot("basin")
        self.ex("w")
        self.page.wait_for_timeout(140)
        self.ev("sync()")
        self.verify(True)
        self.hold(4.6)
        self.shot("write")
        self.click("#next")
        self.verify(True)
        self.hold(5.7)
        self.shot("external")
        self.term.close()
        self.term = None
        self.page.set_viewport_size({"width": 1920, "height": 1080})
        self.page.click("#codeBack")
        self.ev("resize()")

    def run(self):
        i = self.i
        self.k.press("Enter")
        self.page.wait_for_selector("#trust")
        self.page.click("#trust")
        self.page.wait_for_selector("#bench")
        if i:
            self.ev("()=>{toggleVim(true);editor.focus()}")
        assert self.ev("flight && info.practice && stage()") == i
        self.cue("task")
        self.hold(5.3)
        self.shot("before")
        if i == 0:
            self.click("#run")
            self.verify(False)
            self.hold(3.4)
            self.look("cases", 3.4)
            self.click("#vim")
            self.hold(0.57)
            self.insert("ggjA", " + wind[lane + command]", 13)
            self.save()
            self.hold(5.9)
            self.shot("vent")
            self.click("#next")
            self.wait()
            assert self.ev('!latest?.pass && !$("#error").hidden')
            self.cue("miss")
            self.hold(4.8)
            self.shot("wind")
            self.look("rules", 9.3)
            self.replace(TRIM, 25)
            self.save()
            self.hold(3.9)
            self.click("#output")
            self.hold(3.5)
            self.shot("prints")
            self.click("#output")
        elif i == 1:
            self.motion("7Gddgg8yy")
            self.hold(0.73)
            self.file("air.py")
            self.motion("P")
            self.hold(1.2)
            self.shot("yank")
            self.insert("Gi", "\n\n" + FORECAST, 28)
            self.hold(1.6)
            self.main()
            self.replace(project(i)["main.py"], 19)
            self.save()
            self.hold(5.2)
            self.click("#next")
            self.verify(True)
        elif i == 2:
            self.look("cases", 4.6)
            self.look("rules", 7.9)
            self.replace(project(i)["main.py"], 30)
            self.save()
            self.hold(6.3)
            self.click("#next")
            self.verify(True)
        elif i == 3:
            self.click("#skip")
            self.hold(4.4)
            self.look("rules", 8)
            self.into_module("camera.py", SHUTTER)
            self.save()
        elif i == 4:
            self.look("rules", 7)
            self.basin()
        elif i == 5:
            self.click("#skip")
            self.hold(3.9)
            self.look("rules", 9)
            self.into_module("survey.py", SURVEY)
            self.save()
        elif i == 6:
            line = self.ev(
                'editor.getValue().split("\\n").findIndex(l=>l.startsWith("def pilot"))+1'
            )
            assert line
            self.replace(GREEDY, 23, line)
            self.save()
            self.hold(9.2)
            self.shot("ordinary")
            self.click("#next")
            self.verify(False)
            self.hold(5.2)
            self.shot("gust")
            self.hold(4.7)
            self.click("#gust")
            self.hold(8.9)
            self.shot("calm")
            self.look("rules", 11.5)
            self.look("hint", 6.9)
            self.replace(PILOT, 32, line)
            self.save()
            self.hold(9.5)
            self.click("#output")
            self.hold(3.1)
            self.shot("minimum")
            self.click("#output")
            self.click("#cases")
            self.click("summary")
            self.hold(4.9)
            self.shot("trace")
            self.click("#branches button:first-child")
            self.hold(8.5)
            self.shot("early-gust")
            self.click("#cases")
            self.click("#branches button:nth-child(2)")
        self.hold([2.5, 7.7, 10.1, 7.8, 2.8, 10.3, 9.6][i])
        self.shot("done")
        self.click("#next")
        if i == 6:
            # click() includes four captured frames after actuation.
            self.events.append([self.n - 4, "photo"])
            self.frames(14 * 24 - 4)
            self.shot("photo")
            self.k.press("Enter")
            self.cue("send")
            self.hold(9)
            self.shot("send")


def render(args):
    camera.render(args, FlightTake, setup, 2)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--proof", action="store_true")
    cli.add_argument("--jobs", type=int, default=3)
    cli.add_argument("parts", nargs="*", type=int)
    opts = cli.parse_args()
    camera.OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(opts.jobs) as pool:
        list(pool.map(render, [(i, opts.proof) for i in opts.parts or range(7)]))
