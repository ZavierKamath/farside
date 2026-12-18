"""Exercise the real interface on laptop, tall split, phone and desktop viewports."""

from pathlib import Path
import sys, json, tempfile, subprocess, shutil
from playwright.sync_api import sync_playwright
from flight.examples import project, GREEDY, PILOT
from game import Project

ROOT = Path(__file__).resolve().parents[1]
SIZES = [
    (1920, 1080),
    (1366, 768),
    (1280, 800),
    (1024, 768),
    (880, 1000),
    (680, 900),
    (390, 844),
    (3440, 1440),
]
MEASURE = """() => {
 const results={scroll:document.querySelector('main').scrollTop};
 if(info&&!external&&!document.querySelector('#bench').hidden){const {top,bottom}=editor.cursorCoords(null,'window');results.cursor=[top,bottom,document.querySelector('footer').getBoundingClientRect().top]}
 for(const sel of ['#fileMenu','#call','#run','#next','#tabs','#bar','#vim','#chapters','#output','#sound','#pause','#cases','#gust','#replay','#brief','#mode','#mission','#project','#codeBack','#desk','#monitor','#inspect','#message','#editor','.CodeMirror','#log','#error','#sky','#bench','#start','#line','dialog']){
 const e=document.querySelector(sel),b=e.getBoundingClientRect();if(!b.width||!b.height)continue;
 results[sel]=[b.x,b.y,b.width,b.height,parseFloat(getComputedStyle(e).fontSize),e.scrollWidth-e.clientWidth,e.scrollHeight-e.clientHeight].map(Math.round);
 }
 return results
}"""


def check(out):
    out.mkdir(parents=True, exist_ok=True)
    data = {}
    errors = []
    with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
        game = Project(home, "py", True)

        def act(op, **kw):
            return game.act(dict(op=op, rev=game.info()["rev"], **kw))

        for i in range(7):
            if i:
                act("move", level=i)
            for name, text in project(i).items():
                act("save", name=name, text=text)
            act("full")
            assert act("run")["pass"]
        code = project(6)["main.py"]
        act("save", name="main.py", text=code.replace(PILOT, GREEDY))
        srv = subprocess.Popen(
            [
                sys.executable,
                str(ROOT / "Far-Side.pyz"),
                "--home",
                home,
                "--no-browser",
            ],
            stdout=subprocess.PIPE,
            text=True,
        )
        try:
            srv.stdout.readline()
            url = srv.stdout.readline().strip()
            browser = pw.chromium.launch(
                executable_path=shutil.which("chromium"), args=["--disable-gpu"]
            )
            p = browser.new_page(
                viewport={"width": 1366, "height": 768},
                record_video_dir=out,
                record_video_size={"width": 1366, "height": 768},
            )
            p.set_default_timeout(4500)
            p.on("pageerror", lambda e: errors.append(str(e)))
            ev = p.evaluate
            click = p.click
            wait = p.wait_for_timeout

            def size(w, h):
                p.set_viewport_size({"width": w, "height": h})
                wait(100)

            def snap(name):
                wait(245)
                data[name] = ev(MEASURE)
                p.screenshot(path=out / (name + ".jpg"), quality=91)
                print(name, flush=True)
                assert not errors, errors

            def series(name):
                for w, h in SIZES:
                    size(w, h)
                    if w <= 720:
                        ev("$('main').scrollTop=0")
                    snap(f"{name}-{w}")
                    if name == "flight-open" and w == 1024:
                        assert ev(
                            "editor.getOption('lineWrapping') && !$('#tabs').hidden"
                        )
                        assert ev("$('#tabs').scrollWidth<=$('#tabs').clientWidth+1")
                    if name == "flight-open" and w in (390, 680):
                        click("#jump")
                        wait(500)
                        snap(f"code-{w}")
                        top, bottom, footer = data[f"code-{w}"]["cursor"]
                        assert 0 <= top < bottom <= footer, (top, bottom, footer)
                        if p.is_visible("#fileMenu"):
                            p.select_option("#fileMenu", "survey.py")
                            wait(250)
                            assert ev("active") == "survey.py"
                            p.select_option("#fileMenu", "main.py")
                        click("#jump")
                        wait(500)
                        if w == 390:
                            click("#columns button:nth-child(5)")
                            snap("phone-scrub")
                            assert ev("paused && drawFlight.log.here===4")
                            assert ev(
                                "$('#columns button').getBoundingClientRect().height>=44"
                            )
                        click("#zoom")
                        snap(f"zoom-{w}")
                        assert ev(
                            """()=>{const port=$('#magnified'),x=$('#sky').clientWidth*drawFlight.log.x-port.scrollLeft;return x>=0&&x<port.clientWidth}"""
                        )
                        if w == 390:
                            click("#pan button:last-child")
                            wait(450)
                            assert ev("$('#magnified').scrollLeft>300")
                        click("#close")
                        wait(200)
                size(1366, 768)

            def run():
                click("#run")
                p.wait_for_selector("#run:enabled")
                wait(140)

            p.goto(url)
            ev("ready")
            snap("moon")
            size(390, 844)
            snap("small-title")
            size(1366, 768)
            click("#begin")
            snap("trust")
            click("#trust")
            snap("moon-open")
            click("#codeBack")
            wait(480)
            p.keyboard.press("Control+Shift+E")
            wait(500)
            assert ev("!external&&editor.hasFocus()")
            click("#vim")
            p.keyboard.press("F6")
            assert ev("document.activeElement===$('#rules')")
            p.keyboard.press("F6")
            assert ev("editor.hasFocus()")
            original = ev("editor.getValue()")
            for width, height in [(390, 844), (680, 900)]:
                size(width, height)
                ev("jumpToCode(true)")
                wait(400)
                ev("editor.setValue('def clean(')")
                p.keyboard.press("Control+Enter")
                p.wait_for_selector("#error:visible")
                snap(f"error-{width}")
                assert ev(
                    "$('#error').getBoundingClientRect().bottom <= $('footer').getBoundingClientRect().top+1"
                )
                ev("s=>editor.setValue(s)", original)
            size(1366, 768)
            run()
            click("#output")
            series("moon-output")
            ev("editor.focus()")
            p.keyboard.press("g")
            p.keyboard.press("g")
            p.keyboard.press("j")
            p.keyboard.press("Shift+KeyA")
            p.keyboard.insert_text("  # test")
            assert ev("editor.getValue().includes('# test') && vimMode==='insert'")
            snap("vim-edit")
            assert "Last run" in p.inner_text("#log")
            for key in ["Escape", "Shift+Semicolon", "w", "Enter"]:
                p.keyboard.press(key)
            p.wait_for_function("()=>!busy&&!dirty")
            assert p.is_visible("#log")
            snap("vim-save")
            click("#closeLog")
            click("#rules")
            snap("rules")
            click("#close")
            click("#project")
            snap("project")
            click("#external")
            series("moon-closed")
            click("#codeBack")
            wait(350)
            assert ev("editor.hasFocus()")
            click("#chapters")
            snap("chapters")
            click("#switchChapter")
            p.wait_for_url("**/?chapter=2#*")
            ev("ready")
            wait(2300)
            snap("arrival")
            click("#begin")
            click("#trust")
            run()
            wait(3900)
            snap("gust")
            click("#cases")
            snap("debug")
            click("#close")
            click("#gust")
            wait(500)
            click("#gust")
            series("flight-open")
            click("#output")
            snap("output")
            click("#project")
            click("#external")
            p.wait_for_selector("#run:enabled")
            size(760, 1000)
            wait(380)
            snap("side")
            folder = Path(home) / "flight/py"
            (folder / "main.py").write_text("def pilot(a,b")
            ev("sync()")
            p.wait_for_selector("#error")
            snap("syntax")
            assert p.is_visible("#log")
            assert ev(
                "$('#error').getBoundingClientRect().bottom <= $('footer').getBoundingClientRect().top+1"
            )
            assert "SyntaxError" in p.inner_text("#error")
            (folder / "main.py").write_text(code)
            ev("sync()")
            p.wait_for_selector("#next:visible")
            snap("recovered")
            assert p.is_visible("#log")
            click("#closeLog")
            click("#cases")
            snap("branches")
            click("#branches button:first-child")
            wait(1770)
            snap("branch1")
            assert ev("branchIndex===0")
            series("flight-closed")
            click("#codeBack")
            wait(320)
            snap("back")
            assert ev("editor.hasFocus()")
            click("#cases")
            p.select_option("#sample", "1")
            click("#again")
            p.wait_for_selector("#run:enabled")
            snap("focused")
            assert ev("visibleResult().case===1")
            click("#cases")
            p.select_option("#sample", "0")
            click("#again")
            p.wait_for_selector("#run:enabled")
            click("#vim")
            click("#vim")
            click("#hint")
            snap("hint")
            p.keyboard.press("Escape")
            click("#add")
            snap("newfile")
            p.keyboard.press("Escape")
            click("#tabs button:nth-child(2)")
            snap("module")
            click("#tabs button:first-child")
            click("#rules")
            size(390, 844)
            snap("small-dialog")
            click("#close")
            size(1366, 768)
            (folder / "camera.py").write_text(
                project(6)["camera.py"] + "\ndef basin(image): return []\n"
            )
            ev("sync()")
            run()
            wait(3500)
            snap("degraded")
            click("#cases")
            snap("sensor")
            click("#close")
            (folder / "camera.py").write_text(project(6)["camera.py"])
            ev("sync()")
            ev("move(2)")
            ev(
                'editor.setValue(editor.getValue()+"\\ndef route(start,wind,gates): return [0]*len(wind)\\n")'
            )
            run()
            wait(4300)
            snap("storm")
            click("#replay")
            wait(1000)
            p.locator("#sky").click(
                position={
                    "x": round(p.locator("#sky").bounding_box()["width"] * 0.25),
                    "y": round(p.locator("#sky").bounding_box()["height"] * 0.89),
                }
            )
            snap("scrub")
            stamp = ev("performance.timeOrigin")
            click("#chapters")
            click("#switchChapter")
            p.wait_for_function("()=>!flight&&!changing")
            snap("return")
            assert ev("!trusted && !info && performance.timeOrigin") == stamp
            click("#begin")
            click("#trust")
            wait(290)
            assert ev(
                "editor.getValue().includes('# test') && !editor.getValue().includes('def route')"
            )
            p.emulate_media(reduced_motion="reduce")
            click("#vim")
            assert ev("!vim")
            ev(
                "editor.setValue('def clean(readings):\\n    return 12\\n');editor.focus()"
            )
            p.keyboard.press("Control+Enter")
            p.wait_for_selector("#next:visible")
            p.keyboard.press("F6")
            assert ev("document.activeElement===$('#next')")
            snap("keyboard")
            p.keyboard.press("Enter")
            p.wait_for_function("()=>!busy&&!info.practice")
            assert ev("editor.getValue().includes('    return 12')")
            p.close()
            p.video.save_as(out / "ui.webm")
            p.video.delete()
            browser.close()
        finally:
            (out / "layout.json").write_text(json.dumps(data, indent=1))
            srv.terminate()
            srv.wait()


if __name__ == "__main__":
    check(Path(sys.argv[1]))
