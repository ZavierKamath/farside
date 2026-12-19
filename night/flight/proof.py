"""Play Above the Lake through the shipping launcher in a clean project."""

import shutil, subprocess, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from .examples import project, PILOT, GREEDY

ROOT = Path(__file__).resolve().parents[2]


def proof(out):
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
        server = subprocess.Popen(
            [
                sys.executable,
                str(ROOT / "Far-Side.pyz"),
                "--no-browser",
                "--home",
                home,
            ],
            text=True,
            stdout=subprocess.PIPE,
        )
        try:
            server.stdout.readline()
            url = server.stdout.readline().strip()
            b = pw.chromium.launch(
                executable_path=shutil.which("chromium"), args=["--disable-gpu"]
            )
            p = b.new_page(
                viewport={"width": 1366, "height": 768},
                record_video_dir=out,
                record_video_size={"width": 1366, "height": 768},
            )
            p.set_default_timeout(10000)
            errors = []
            p.on("pageerror", lambda e: errors.append(str(e)))
            ev = p.evaluate
            click = p.click
            hold = p.wait_for_timeout
            key = p.keyboard.press

            def snap(name, ms=280):
                hold(ms)
                p.screenshot(path=out / (name + ".jpg"), quality=93)
                assert not errors, errors
                print(name, flush=True)

            def wait():
                p.wait_for_selector("#run:enabled")
                hold(120)

            def run():
                click("#run")
                wait()

            def passed():
                assert ev("latest?.pass"), ev(
                    '[stage(),latest?.level,latest?.case,latest?.detail,$("#error").textContent]'
                )

            folder = Path(home) / "flight/py"

            def save(files):
                for name, text in files.items():
                    (folder / name).write_text(text)
                ev("sync()")
                wait()
                if not ev("watch"):
                    run()

            p.goto(url)
            ev("ready")
            click("#other")
            click('[data-book="2"]')
            p.wait_for_url("**/?chapter=2#*")
            ev("ready")
            snap("title", 3200)
            click("#begin")
            snap("trust")
            click("#trust")
            snap("task")
            run()
            snap("miss")
            click("#cases")
            snap("call")
            click("#close")
            click("#vim")
            ev("editor.focus()")
            key("j")
            key("Shift+KeyA")
            p.keyboard.insert_text(" + wind[lane + command]")
            key("Escape")
            key("Shift+Semicolon")
            key("w")
            key("Enter")
            wait()
            passed()
            snap("first", 3440)
            draft = ev("editor.getValue()")
            assert ev("editor.hasFocus()")
            key("F6")
            assert ev("document.activeElement===$('#next')")
            snap("continue")
            key("Enter")
            p.wait_for_function(
                '()=>!info.practice && !busy && (!!latest || !$("#error").hidden)'
            )
            assert not ev("latest?.pass")
            assert ev("editor.getValue()") == draft
            snap("wind")
            click("#rules")
            snap("rules")
            click("#close")
            for i in range(7):
                if i:
                    click("#next")
                    p.wait_for_function("i=>stage()===i", arg=i)
                    snap(f"practice{i}")
                    if i == 6:
                        files = project(i)
                        files["main.py"] = files["main.py"].replace(PILOT, GREEDY)
                        save(files)
                        passed()
                        snap("ordinary", 1400)
                    elif i in (1, 4):
                        click("#skip")
                        wait()
                    else:
                        save(project(i))
                        passed()
                    if ev("info.practice"):
                        click("#next")
                        p.wait_for_function(
                            '()=>!info.practice && !busy && (!!latest || !$("#error").hidden)'
                        )
                    if i == 6:
                        assert not ev("latest.pass")
                        snap("gust", 4230)
                        click("#gust")
                        snap("calm")
                        click("#gust")
                        click("#hint")
                        snap("hint")
                        click("#close")
                if i == 3:
                    click("#project")
                    click("#external")
                    p.set_viewport_size({"width": 880, "height": 1000})
                    wait()
                    click("#output")
                    for v in (1, 2):
                        files = project(i)
                        files["main.py"] += f'\nprint("readout {v}")\n'
                        save(files)
                        assert p.is_visible("#log") and f"readout {v}" in p.inner_text(
                            "#print"
                        )
                    snap("external")
                    click("#closeLog")
                    click("#codeBack")
                    p.set_viewport_size({"width": 1366, "height": 768})
                save(project(i))
                passed()
                snap(f"win{i}", [2650, 1200, 3900, 2040, 1500, 3600, 4350][i])
                if i == 0:
                    click("#output")
                    snap("output")
                    click("#closeLog")
                if i in [2, 5, 6]:
                    snap(f"finish{i}", 4900)
                    click("#replay")
                    hold(800)
                    click("#pause")
                    clock = ev("t")
                    hold(240)
                    assert ev("t") == clock
                    click("#pause")
            click("#cases")
            click("summary")
            snap("trace")
            click("#close")
            click("#next")
            hold(1650)
            snap("clouds")
            snap("photo", 7300)
            if ev("typeof drawSend") == "function":
                click("#begin")
                snap("end", 5700)
            p.close()
            p.video.save_as(out / "motion.webm")
            p.video.delete()
            b.close()
        finally:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    proof(Path(sys.argv[1]))
