"""Exercise long files, real floating editors and the output drawer in the package."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check(out):
    out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
        server = subprocess.Popen(
            [
                sys.executable,
                str(ROOT / "Far-Side.pyz"),
                "--no-browser",
                "--home",
                home,
            ],
            stdout=subprocess.PIPE,
            text=True,
        )
        try:
            server.stdout.readline()
            url = server.stdout.readline().strip()
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
            errors = []
            for chapter in (1, 2):
                p = browser.new_page(viewport={"width": 1366, "height": 768}, reduced_motion="reduce")
                p.set_default_timeout(4800)
                p.on("pageerror", lambda exc: errors.append(str(exc)))
                p.goto(url if chapter == 1 else url.replace("/#", "/?chapter=2#"))
                ev = p.evaluate
                click = p.click
                wait = p.wait_for_timeout
                key = p.keyboard.press
                ev("ready")
                click("#begin")
                click("#trust")
                ev("document.fonts.ready")
                path = Path(ev("info.path"))

                def snap(title):
                    wait(100)
                    p.screenshot(path=out / f"{chapter}-{title}.jpg", quality=92)
                    print(chapter, title, flush=True)
                    assert not errors, errors

                def caret():
                    wait(100)
                    sides = ev(
                        """()=>{const cm=currentEditor(),r=cm.getWrapperElement().getBoundingClientRect(), c=cm.cursorCoords(null,'window');return [c.top-r.top, r.bottom-c.bottom, c.left-r.left, r.right-c.right]}"""
                    )
                    assert min(sides) >= -1, sides
                    return sides

                def run():
                    key("Control+Enter")
                    p.wait_for_function("()=>!busy&&!dirty&&latest?.pass")
                    wait(80)

                def drag(selector, dx, dy):
                    rect = p.locator(selector).bounding_box()
                    x = rect["x"] + rect["width"] / 2
                    y = rect["y"] + rect["height"] / 2
                    p.mouse.move(x, y)
                    p.mouse.down()
                    p.mouse.move(x + dx, y + dy, steps=6)
                    p.mouse.up()
                    wait(100)

                def add(name):
                    click("#add")
                    p.fill("#filename", name)
                    click("#create")
                    p.wait_for_selector("dialog", state="hidden")
                    wait(100)

                code = (
                    "def clean(readings):\n    return 12"
                    if chapter == 1
                    else "def trim(lane, command, wind):\n    return 2"
                )
                ev(
                    "editor.setValue(Array.from({length:240},(_,i)=>'    answer = '+i+' + 32').join('\\n'));editor.focus();editor.execCommand('goDocEnd')"
                )
                p.keyboard.insert_text("x" * 313)
                assert caret()[1] > 35
                p.keyboard.insert_text(" + 2" * 275)
                assert caret()[1] > 35
                snap("long-line")
                top = ev("editor.getScrollInfo().top")
                p.mouse.move(1050, 420)
                p.mouse.wheel(0, -600)
                wait(220)
                assert ev("editor.getScrollInfo().top") < top - 400
                key("Control+End")
                caret()
                click("#wrap")
                key("End")
                p.keyboard.insert_text("x")
                assert caret()[3] >= 24
                snap("nowrap")
                click("#wrap")
                caret()
                ev("s=>editor.setValue(s)", code + "\n")
                key("Control+End")
                p.keyboard.insert_text('print(*range(160),sep="\\n")\n')
                run()
                click("#output")
                wait(300)
                assert ev(
                    "$('#print').clientHeight>innerHeight*.36 && $('#print').scrollHeight>$('#print').clientHeight"
                )
                snap("output")
                click("#expandLog")
                assert ev("$('#print').clientHeight>innerHeight*.58")
                snap("expanded")
                click("#expandLog")
                drag("#sizeLog", 0, -56)
                assert ev("$('#log').clientHeight>innerHeight*.54")
                click("#closeLog")
                click("#rules")
                snap("rules")
                click("#jumpExample")
                snap("example")
                click("#close")
                ev("editor.setSelection({line:1,ch:4},{line:1,ch:10})")
                click("#popFile")
                assert ev("currentEditor().getSelection()==='return'")
                snap("single")
                assert ev("panes.size===1&&!active")
                main = '.fileWindow[aria-label="main.py"]'
                start = p.locator(main).bounding_box()
                # The paper desk starts at the right edge. Drag into open space.
                drag(main + " .handle", -68, 42)
                after = p.locator(main).bounding_box()
                assert after["x"] < start["x"] - 40 and after["y"] > start["y"] + 30, (
                    start,
                    after,
                )
                drag(main + " .handle", 68, -42)
                drag(main + " .grip", -165, -115)
                assert p.locator(main).bounding_box()["width"] < start["width"] - 120
                add("tools.py")
                p.keyboard.insert_text("a = 1\n")
                click("#popFile")
                assert ev("panes.size===2")
                tool = '.fileWindow[aria-label="tools.py"]'
                ev("bringToFront(panes.get('main.py').cm)")
                drag(main + " .handle", -62, -26)
                ev("bringToFront(panes.get('tools.py').cm)")
                assert ev(
                    "panes.get('main.py').el.getBoundingClientRect().right <= panes.get('tools.py').el.getBoundingClientRect().left"
                )
                snap("two")
                key("F8")
                wait(180)
                assert ev(
                    "!$('#log').hidden && panes.get('main.py').el.getBoundingClientRect().bottom <= $('#log').getBoundingClientRect().top"
                )
                snap("two-output")
                key("F8")
                for name in ("main.py", "tools.py"):
                    ev("n=>bringToFront(panes.get(n).cm)", name)
                    key("Control+End")
                    p.keyboard.insert_text("# simultaneous edit " + name + "\n")
                run()
                assert all(
                    "simultaneous edit " + n in (path / n).read_text() for n in ["main.py", "tools.py"]
                )
                click(tool + " .maximize")
                p.keyboard.insert_text("# temporary")
                key("Control+z")
                assert ev("!currentEditor().getValue().includes('temporary')")
                snap("max")
                click(tool + " .maximize")
                click(tool + " .minimize")
                p.wait_for_selector(tool, state="hidden")
                click("#tabs button:nth-child(2)")
                p.wait_for_selector(tool, state="visible")
                click(tool + " .dock")
                assert ev("active==='tools.py' && panes.size===1")
                snap("docked")
                click("#vim")
                ev("bringToFront(panes.get('main.py').cm)")
                key("g")
                key("g")
                key("Shift+KeyA")
                p.keyboard.insert_text("  # Vim")
                key("Escape")
                for k in ["Shift+Semicolon", "w", "Enter"]:
                    key(k)
                p.wait_for_function("()=>!busy&&!dirty")
                assert "# Vim" in (path / "main.py").read_text()
                click("#vim")
                ev("editor.focus()")
                key("Control+End")
                p.keyboard.insert_text("# local tool\n")
                ev("bringToFront(panes.get('main.py').cm)")
                key("Control+End")
                p.keyboard.insert_text("# local main\n")
                (path / "tools.py").write_text("# external edit\n")
                ev("flush()")
                click("#disk")
                p.wait_for_function("()=>!conflict&&!saving")
                wait(200)
                assert (path / "tools.py").read_text() == "# external edit\n" and "# local main" in (
                    path / "main.py"
                ).read_text()
                (path / "main.py").write_text(code + "\n# fresh\n")
                ev("sync()")
                assert ev("panes.get('main.py').cm.getValue().includes('fresh')")
                click("#codeBack")
                p.wait_for_selector(main, state="hidden")
                click("#codeBack")
                p.wait_for_selector(main, state="visible")
                run()
                click("#next")
                p.wait_for_function("()=>!info.practice && !busy")
                assert ev("panes.size===1")
                snap("full")
                p.set_viewport_size({"width": 390, "height": 844})
                wait(360)
                snap("phone")
                assert ev(
                    "Array.from(document.querySelectorAll('.fileWindow')).every(w=>w.getBoundingClientRect().right<=innerWidth)"
                )
                click(main + " .dock")
                assert ev("!panes.size && active==='main.py'")
                p.set_viewport_size({"width": 1366, "height": 768})
                wait(250)
                click("#popFile")
                click("#dockAll")
                assert ev("!panes.size && active==='main.py'")
                click("#popFile")
                click("#chapters")
                click("#switchChapter")
                p.wait_for_function("()=>!info && !changing")
                assert ev("!panes.size")
                p.close()
            browser.close()
            assert not errors, errors
        finally:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    check(Path(sys.argv[1]))
