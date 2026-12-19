"""Play with both paper stages and switch chapters in the portable game."""

from pathlib import Path
import shutil
import sys
import tempfile
import subprocess
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]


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
            p = browser.new_page(viewport={"width": 1366, "height": 768})
            p.set_default_timeout(6000)
            errors = []
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.goto(url)
            ev = p.evaluate
            click = p.click
            wait = p.wait_for_timeout
            ev("ready")

            def snap(label):
                p.screenshot(path=out / (label + ".jpg"), quality=94)
                assert not errors, errors
                print(label, flush=True)

            snap("intro")
            click("#begin")
            click("#trust")
            p.wait_for_selector("#bar")
            wait(600)
            snap("bench")
            p.mouse.click(209, 318)
            wait(230)
            snap("pencil")
            p.mouse.click(511, 393)
            wait(230)
            snap("wing")
            p.mouse.move(454, 249)
            p.mouse.down()
            p.mouse.move(115, 161, steps=18)
            p.mouse.up()
            wait(610)
            assert "Reading 1 of 7" in p.text_content("#probe"), p.text_content("#probe")
            snap("sight")
            p.keyboard.press("ArrowRight")
            wait(350)
            assert "Reading 2 of 7" in p.text_content("#probe")
            p.mouse.click(290, 121)
            wait(600)
            snap("flare")
            assert "240" in p.text_content("#probe")
            click("#run")
            p.wait_for_function("()=>!busy&&latest?.pass===false")
            wait(335)
            snap("miss")
            assert p.is_visible("#message") and "56" in p.text_content("#call")
            click("#flip")
            assert p.is_visible("#brief")
            click("#flip")
            assert p.is_visible("#message")
            click("#output")
            assert p.inner_text("#print").strip() == "56"
            click("#expandLog")
            snap("log")
            click("#closeLog")
            click("#popFile")
            p.wait_for_selector(".fileWindow")
            snap("floating")
            ev("""()=>{const cm=currentEditor();cm.focus();cm.setCursor(1,0)}""")
            p.keyboard.insert_text("    readings = [n for n in readings if n < 90]\n")
            p.keyboard.press("Control+Enter")
            p.wait_for_function("()=>!busy&&latest?.pass")
            click(".dock")
            wait(260)
            snap("hop")
            assert p.is_visible("#next")
            click("#codeBack")
            wait(570)
            snap("outside")
            click("#codeBack")
            wait(610)
            ev("clearInterval(syncTimer)")
            for w, h in [
                (1366, 768),
                (1280, 720),
                (1024, 768),
                (1920, 1080),
                (3440, 1440),
                (880, 1000),
                (390, 844),
                (1366, 768),
            ]:
                p.set_viewport_size(dict(width=w, height=h))
                wait(200)
                assert ev(
                    """()=>{const box=$('#sky').getBoundingClientRect();return box.width>200&&box.height>140&&$('main').scrollWidth<=innerWidth+1}"""
                )
                if ev('document.body.classList.contains("cabinet")'):
                    assert ev(
                        "$('#sky').getBoundingClientRect().top === 0 && $('#mission').getBoundingClientRect().bottom <= innerHeight"
                    )
                snap(f"width-{w}")
                if w < 970:
                    continue
                bad = ev("""()=>{const bad=[],state=info; for(let i=0;i<7;i++)for(const practice of [true,false]){
                  if(practice&&!voice.practice[i])continue;
                  loadLevel({...state,level:i,practice});
                  for(const name of ['#mission','nav','#brief','#bar','footer','#strip']){
                    const node=$(name);if(node.scrollWidth>node.clientWidth+2)bad.push([i,name,node.scrollWidth-node.clientWidth]);
                  }
                  latest={level:i,case:0,pass:true,checked:1,problem:tests(i)[0],answer:tests(i)[0].expected};workshop.fire();workshop.receive(latest);hud();paint();
                  for(const name of ['#mission','#inspect','footer','#strip']){
                    const node=$(name);if(node.scrollWidth>node.clientWidth+2)bad.push([i,name,node.scrollWidth-node.clientWidth]);
                  }
                }loadLevel(state);return bad}""")
                assert not bad, (w, bad)
            click("#chapters")
            click("#switchChapter")
            p.wait_for_function("()=>flight&&!changing")
            click("#begin")
            click("#trust")
            p.wait_for_selector("#editor")
            wait(260)
            assert p.is_visible("#brief") and p.is_visible("#signal") and p.is_visible("#routeLights")
            snap("flight")
            sky = p.locator("#sky")
            box = sky.bounding_box()

            def tap(x, y):
                p.mouse.click(box["x"] + box["width"] * x / 1200, box["y"] + box["height"] * y / 960)
                assert not p.is_visible("dialog")

            tap(338, 190)
            p.wait_for_function("()=>drawFlight.balloon.y>155")
            assert ev("!latest && drawFlight.test.args[1]===1")
            snap("vent")
            tap(904, 359)
            assert "Lane 1" in p.text_content("#probe")
            p.keyboard.press("ArrowDown")
            assert "Lane 2" in p.text_content("#probe")
            click("#pause")
            # These are display fixtures. A live disk sync would correctly
            # restore the actual first job partway through the clicks.
            ev("clearInterval(syncTimer); window.originalFlight=info")
            for level, label in [(1, "Column 2"), (3, "Beat 2"), (4, "= 22")]:
                ev("i=>{loadLevel({...originalFlight,level:i,practice:false});paint()}", level)
                x, y = ev(
                    "()=>{const g=drawFlight.grid;return [g.x+g.dx*(g.rows>1?4.5:2.5),g.y+g.dy*(g.rows>1?2.5:.5)]}"
                )
                tap(x, y)
                assert label in p.text_content("#probe"), p.text_content("#probe")
                snap(f"instrument-{level}")
            ev("()=>{loadLevel(originalFlight);paint()}")
            if ev("paused"):
                click("#pause")
            click("#chapters")
            click("#switchChapter")
            p.wait_for_function("()=>!flight&&!changing")
            click("#begin")
            click("#trust")
            p.wait_for_selector("#bar")
            wait(250)
            assert p.is_visible("#brief") and p.is_visible("#signal") and p.is_visible("#routeLights")
            snap("return")
            browser.close()
        finally:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    check(Path(sys.argv[1]))
