"""Offline playthrough of the release file, including reloads and failed runs."""

import json
from pathlib import Path
import shutil
import subprocess
from playwright.sync_api import sync_playwright

src = Path(__file__).resolve().parent
url = (src.parent / "the-far-lake.html").as_uri()
takes = json.loads(
    subprocess.check_output(["node", "-p", 'JSON.stringify(require("./takes.cjs"))'], cwd=src)
)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--disable-gpu"])
    page = b.new_page(viewport={"width": 1366, "height": 768}, offline=True)
    ev = page.evaluate
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    click = page.click
    key = page.keyboard.press

    def ready():
        for _ in range(200):
            if ev("trial===null"):
                break
            page.wait_for_timeout(25)
        else:
            raise TimeoutError("worker still running")
        assert not errors, errors

    def submit(code):
        ev(
            "s=>{editor.replaceRange(s,{line:0,ch:0},{line:editor.lineCount(),ch:0});editor.focus()}",
            code,
        )
        key("Control+Enter")
        ready()

    def reload():
        page.goto(url)
        ev("ready")
        ready()

    reload()
    assert ev("story") == 0
    click("#continue")
    key("Enter")
    ready()
    click("#where")
    assert page.locator("button.entry[disabled]").count() == 8
    key("Escape")
    click("#pause")
    assert ev("paused")
    click("#pause")
    click("#vim")
    key("i")
    assert ev("vimMode") == "insert"
    page.keyboard.insert_text("// draft\n")
    key("Escape")
    assert ev("vimMode") == "normal"
    page.reload()
    ev("ready")
    ready()
    assert ev('editor.getOption("keyMap")==="vim" && editor.getValue().startsWith("// draft")')
    click("#vim")
    assert ev('editor.getOption("keyMap")') == "default"
    click("#reset")
    click("#confirm")
    assert ev("editor.getValue()") == takes["start"][0]
    for code in [
        "function clean(",
        'function clean(){throw Error("broken")}',
        "function clean(){while(true){}}",
    ]:
        submit(code)
        assert ev('error && !result.pass && document.querySelector("#next").hidden'), ev("error")
    submit("function clean(){return 12}")
    assert ev('result.verdicts[0] && !result.pass && document.querySelector("#next").hidden')
    click("#tests")
    assert ev('document.querySelector("select").value') == "1"
    key("Escape")
    click("#vim")
    solved = 0
    for i, code in enumerate(takes["end"]):
        ready()
        assert ev("index") == i
        assert ev("!result.pass && memory.vim && !error")
        if i == 8:
            submit(takes["greedy"])
            assert ev("result.score") == 19
            click("#tests")
            assert "9 > 5" in page.locator("#output").inner_text()
            key("Escape")
        fn = code.split("(")[0]
        submit(fn + "(){return [{toString:null}, {toString:null}]}")
        assert ev("!error && !result.pass")
        submit(code)
        assert ev('result.pass && !error && !document.querySelector("#next").hidden'), ev(
            "[result.score,error]"
        )
        solved += ev("result.score")
        if i in (1, 5, 8):
            page.reload()
            ev("ready")
            ready()
            assert ev("result.pass && memory.vim && index") == i
        click("#next")
        if i % 3 == 2:
            assert ev("story") == 2 * (i // 3 + 1)
            key("Enter")
            assert ev("story") == 2 * (i // 3 + 1) + 1
            if i < 8:
                key("Enter")
    assert ev("story===7 && memory.wins.length===9")
    page.reload()
    ev("ready")
    assert ev("story") == 7
    click("#continue")
    assert page.locator("button.entry:not([disabled])").count() == 9
    click('[data-i="0"]')
    ready()
    assert ev("result.pass && index===0")
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(150)
    assert ev("document.documentElement.scrollWidth<=innerWidth")
    ready()
    print("All", solved, "cases passed. Vim, drafts, recovery, chapter locks and replay passed.")
    b.close()
