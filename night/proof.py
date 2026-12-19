"""Repeatable evidence and interaction test of the portable game. Requires Playwright, Chromium, FFmpeg."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
CLEAN = """def clean(readings):
    best = []
    for lo in sorted(set(readings)):
        group = [x for x in readings
                 if lo <= x <= lo + 2]
        if len(group) > len(best):
            best = group
    print("cluster", best)
    return int(sum(best) / len(best) + .5)
"""


def proof(out):
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
        srv = subprocess.Popen(
            [sys.executable, str(ROOT / "Far-Side.pyz"), "--no-browser", "--home", home],
            stdout=subprocess.PIPE,
            text=True,
        )
        try:
            srv.stdout.readline()
            url = srv.stdout.readline().strip()
            print(url[:23])
            b = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--disable-gpu"])
            p = b.new_page(
                viewport={"width": 1366, "height": 768},
                record_video_dir=out,
                record_video_size={"width": 1366, "height": 768},
            )
            errors = []
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            click = p.click
            ev = p.evaluate
            hold = p.wait_for_timeout

            def snap(name):
                hold(400)
                p.screenshot(path=out / (name + ".jpg"), quality=92)
                assert not errors, errors

            def run():
                click("#run")
                p.wait_for_selector("#run:enabled")
                hold(350)

            p.set_default_timeout(6000)
            p.goto(url)
            print(errors, ev("document.title"))
            ev("ready")
            snap("title")
            click("#begin")
            snap("trust")
            click("#trust")
            snap("task")
            run()
            hold(650)
            snap("miss")
            click("#cases")
            snap("call")
            click("#close")
            click("#rules")
            snap("rules")
            click("#close")
            click("#vim")
            for k in ["g", "g", "j", "Shift+KeyI"]:
                p.keyboard.press(k)
            p.keyboard.insert_text("readings = [x for x in readings if x < 90]\n    ")
            p.keyboard.press("Escape")
            run()
            snap("firstlight")
            click("#next")
            hold(500)
            snap("faint")
            ev("editor.focus()")
            for k in ["g", "g", "Shift+KeyV", "Shift+KeyG", "c"]:
                p.keyboard.press(k)
            for line in CLEAN.splitlines(True):
                p.keyboard.insert_text(line)
                hold(120)
            p.keyboard.press("Escape")
            run()
            print(ev('[latest?.pass,editor.getValue(),document.querySelector("#error").textContent]'))
            snap("solve")
            click("#output")
            snap("output")
            ev("editor.focus()")
            for key in ["i", "Escape", "Shift+Semicolon", "w", "Enter"]:
                p.keyboard.press(key)
            p.wait_for_selector("#run:enabled")
            assert p.is_visible("#log") and "cluster" in p.inner_text("#print")
            click("#cases")
            p.select_option("#sample", "1")
            click("#again")
            p.wait_for_selector("#run:enabled")
            assert ev("latest.focus.answer===10&&latest.answer===12")
            assert p.is_visible("#log") and "9, 10, 10, 11" in p.inner_text("#print")
            click("#closeLog")
            click("#cases")
            assert "9, 10, 10, 11" in p.inner_text("#result")
            snap("focus")
            click("#close")
            click("#next")
            snap("second")
            click("#add")
            p.fill("#filename", "lens.py")
            click("#create")
            snap("newfile")
            p.set_viewport_size({"width": 1920, "height": 1080})
            ev("openFile(info.main,true)")
            snap("large")
            p.set_viewport_size({"width": 1366, "height": 768})
            from examples import GREEDY, WATCH, project

            folder = Path(home) / "py"

            def external(files):
                for name, text in files.items():
                    (folder / name).write_text(text)
                ev("sync()")
                hold(280)
                run()

            # Exercise the same file on disk and in the editor before debounce.
            ev('openFile("lens.py"); editor.setValue("# recover me")')
            (folder / "lens.py").write_text("# on disk")
            ev("flush()")
            p.wait_for_selector("#local")
            # Chromium logs the deliberate rejected save as a network error.
            assert all("409 (Conflict)" in message for message in errors), errors
            errors.clear()
            click("#local")
            hold(350)
            assert (folder / "lens.py").read_text() == "# recover me"
            for i in range(1, 7):
                if i > 1:
                    click("#next")
                    hold(180)
                if i in (3, 4, 5):
                    snap("practice" + str(i))
                    click("#skip")
                    # Skipping starts a real run. Don't replace its files while
                    # the judge still holds the previous project revision.
                    p.wait_for_function("()=>!info.practice && !busy && !saving")
                if i == 4:
                    click("#project")
                    click("#external")
                    p.set_viewport_size({"width": 845, "height": 940})
                    p.wait_for_selector("#run:enabled")
                    click("#output")
                    (folder / "main.py").write_text("def broken(")
                    p.wait_for_selector("#error:visible")
                    assert "SyntaxError" in p.inner_text("#error")
                    assert p.is_visible("#log")
                    snap("syntax")
                    for text in ["first save", "second save"]:
                        script = project(i)["main.py"].replace(
                            "def period(dips):", f'def period(dips):\n    print("{text}")'
                        )
                        (folder / "main.py").write_text(script)
                        p.wait_for_function(
                            's => document.querySelector("#print").textContent.includes(s)', arg=text
                        )
                        assert p.is_visible("#log")
                    p.wait_for_selector("#next:visible")
                    snap("telescope")
                    click("#closeLog")
                    click("#codeBack")
                    p.set_viewport_size({"width": 1366, "height": 768})
                if i == 6:
                    files = project(i)
                    files["main.py"] = files["main.py"].replace(WATCH, GREEDY)
                    external(files)
                    assert ev("latest.pass")
                    snap("beforeflare")
                    click("#next")
                    p.wait_for_function("()=>!info.practice && !busy && latest !== null")
                    assert not ev("latest.pass")
                    snap("flare")
                external(project(i))
                assert ev("latest?.pass"), ev(
                    '[stage(),latest?.level,latest?.case,$("#error").textContent]'
                )
                assert not p.is_visible("#log")
                snap("win" + str(i))
            click("#cases")
            click("summary")
            snap("trace")
            click("#close")
            click("#next")
            hold(1800)
            snap("planet")
            click("#begin")
            hold(3000)
            snap("end")
            p.close()
            p.video.save_as(out / "motion.webm")
            p.video.delete()
            b.close()
        finally:
            srv.terminate()
            srv.wait()


if __name__ == "__main__":
    proof(Path(sys.argv[1]))
