"""Play the two later chapters through the packaged launcher, using ordinary
external saves. Capture each job, exercise the instruments, scrub both endings,
and return to the original Moon project without granting it execution access.
"""

import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from lake import examples as lake
from playwright.sync_api import sync_playwright
from relay import examples as relay

ROOT = Path(__file__).resolve().parents[1]
SIZES = [(1366, 768), (1024, 768), (880, 1000), (390, 844), (3440, 1440)]
# Read the captions actually painted by the live instrument, including when
# testing incorrect answers. No hidden solution or test interface in the game.
LABELS = """()=>{
 const c=$('#sky').getContext('2d'),old=c.fillText,lines=[];
 c.fillText=function(...p){lines.push(String(p[0]));old.apply(this,p)};
 try { paint();return lines; } finally { c.fillText=old; }
}"""


def check(out):
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as name, sync_playwright() as pw:
        home = Path(name)
        package = home / "Far-Side.pyz"
        shutil.copy2(ROOT / "Far-Side.pyz", package)
        server = subprocess.Popen(
            [sys.executable, str(package), "--home", name, "--no-browser"], stdout=subprocess.PIPE, text=True
        )
        try:
            server.stdout.readline()
            url = server.stdout.readline().strip()
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--disable-gpu"])
            page = browser.new_page(viewport={"width": 1366, "height": 768})
            page.set_default_timeout(24000)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("requestfailed", lambda r: errors.append(str(r.failure)))
            ev = page.evaluate
            click = page.click
            key = page.keyboard.press
            page.goto(url)
            ev("ready")
            ev("paused=true")

            def wait(condition="true"):
                page.wait_for_function(f"()=>!busy&&!saving&&!changing&&({condition})")

            def snap(label, elapsed=6.2):
                ev("s=>{paused=true;t=epoch+s;paint()}", elapsed)
                page.screenshot(path=out / f"{ch}-{label}.jpg", quality=91, animations="disabled")
                assert not errors, errors
                print(ch, label, flush=True)

            def size(w, h):
                page.set_viewport_size({"width": w, "height": h})
                ev(
                    "()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>{resize();paint();done()})))"
                )

            def test_sizes(label):
                for w, h in SIZES:
                    size(w, h)
                    snap(f"{label}-{w}")
                    problems = ev("""()=>{
                      const errors=[];
                      for(const id of ['#run','#next','#cases','#chapters','#output','#rules','#sky']){
                        const item=$(id),b=item.getBoundingClientRect();
                        if(!b.width || b.left<-1 || b.right>innerWidth+1 || (innerWidth>=970&&b.bottom>innerHeight+1))errors.push([id,b.toJSON()]);
                      }
                      return errors;
                    }""")
                    assert not problems, (ch, w, problems)
                    if w == 390:
                        assert ev('$("#sky").clientWidth>=innerWidth-1')
                        click("#jump")
                        wait('$("main").scrollTop>60')
                        wait(
                            '$("#editor").getBoundingClientRect().bottom <= $("footer").getBoundingClientRect().top + 2'
                        )
                        snap(f"{label}-code-{w}")
                        click("#jump")
                        wait('$("main").scrollTop===0')
                size(*SIZES[0])

            def save(files, passes=True):
                for filename, code in files.items():
                    (folder / filename).write_text(code)
                ev("sync()")
                wait()
                if not ev("watch"):
                    click("#run")
                wait('latest || !$("#error").hidden')
                assert ev("!!latest?.pass") == passes, ev('[latest?.detail,$("#error").textContent]')

            def at(n):
                click("#cases")
                page.select_option("#sample", str(n))
                click("#again")
                wait(f"latest?.focus?.case==={n}" if n else "latest?.pass&&!latest?.focus")
                ev("paused=true;t=epoch+7;paint()")

            def tap(x, y):
                box = page.locator("#sky").bounding_box()
                page.mouse.click(box["x"] + box["width"] * x / 740, box["y"] + box["height"] * y / 500)
                assert not ev("dlg.open"), (x, y)
                return ev('$("#probe").textContent')

            def seek(canvas):
                assert ev(
                    """id=>{
                    const img=dt=>{t=epoch+dt;paint();return $(id).toDataURL()};
                    paused=true;
                    const a=img(1.32),b=img(6.13);
                    return a!==b && a===img(1.32);
                }""",
                    canvas,
                ), canvas

            click("#other")
            click('[data-book="3"]')
            for ch, examples in [(3, relay), (4, lake)]:
                wait(f"chapter==={ch} && !trusted && !info")
                assert page.url.endswith(f"?chapter={ch}#" + url.split("#")[1])
                ev("document.fonts.ready")
                snap("title", 3.2)
                seek("#movie")
                folder = home / ("relay" if ch == 3 else "lake") / "py"
                click("#begin")
                click("#trust")
                wait("info?.practice")
                ev("clearInterval(syncTimer)")
                for i in range(7):
                    wait(f"stage()==={i}&&info.practice")
                    snap(f"{i}-before")
                    click("#rules")
                    snap(f"{i}-warmup")
                    click("#close")
                    page.focus("#sky")
                    key("ArrowRight")
                    assert ev('$("#probe").textContent.length>0')
                    key("Escape")
                    if i == 0:
                        click("#run")
                        wait("latest && !latest.pass")
                        snap("starter")
                        click("#output")
                        click("#codeBack")
                        wait("watch&&external")
                        save({"main.py": "def bad(:\n"}, False)
                        assert ev('!$("#log").hidden && !$("#error").hidden')
                        save({"main.py": "print('ready')\n" + examples.project(i)["main.py"]})
                        assert ev('!$("#log").hidden && $("#print").textContent.includes("ready")')
                        click("#closeLog")
                        click("#codeBack")
                        wait("!external&&!watch")
                    elif i == 6:
                        files = examples.project(i)
                        files["main.py"] = files["main.py"].replace(
                            relay.DELIVER if ch == 3 else lake.GARDEN, examples.GREEDY
                        )
                        save(files)
                    else:
                        save(examples.project(i))
                    snap(f"{i}-warm-pass")
                    click("#next")
                    wait("!info.practice&&latest")
                    if i == 6:
                        assert not ev("latest.pass")
                        snap("greedy")
                        click("#cases")
                        assert ev('$("#reference").hidden')
                        click("#bestPlan")
                        snap("compare")
                        click("#close")
                        save(examples.project(i))
                    assert ev("latest.pass"), ev("latest.detail")
                    click("#rules")
                    snap(f"{i}-rules")
                    click("#close")
                    snap(f"{i}-win")
                    if ch == 3 and i == 4:
                        assert "Contact 0" in tap(517, 252)
                        click("#replay")
                        seek("#sky")
                    if ch == 3 and i == 5:
                        bad = examples.project(i)
                        bad["main.py"] += "\ndef reserve(n, links, deadline): return [2,-1,5]\n"
                        save(bad, False)
                        snap("invalid")
                        assert any("0 of 2" in line for line in ev(LABELS))
                        save(examples.project(i))
                    if ch == 4 and i == 3:
                        assert "Mark 2" in tap(279, 384)
                        assert "sill 6" in tap(337, 82)
                        assert "Mark 2" in ev(LABELS)
                        at(1)
                        assert ev("visibleResult().problem.caps[0]===0")
                        assert "depth 0" in tap(370, 208)
                        snap("dry")
                        at(0)
                    if i == 6:
                        assert ev("latest.trace.length===6")
                        if ch == 3:
                            assert any("Finished at tick 4" in s for s in ev(LABELS))
                            assert "Strip 0" in tap(660, 301)
                            at(4)
                            snap("parallel")
                            assert "Contact 0 " in tap(370, 64)
                            assert "Contact 7 " in tap(370, 360)
                            at(0)
                        else:
                            page.focus("#sky")
                            key("ArrowRight")
                            key("g")
                            snap("manual")
                            assert any("By hand" in line for line in ev(LABELS))
                            assert ev('$("#message").classList.contains("submittedPlan")')
                            click("#replay")
                            assert not ev('$("#message").classList.contains("submittedPlan")')
                        at(ev("book.sets[6].length-1"))
                        snap("ledger")
                        page.focus("#sky")
                        key("PageDown")
                        snap("ledger-2")
                        assert any("7 to 12" in s for s in ev(LABELS))
                        at(0)
                        click("#replay")
                        seek("#sky")
                        test_sizes("won")
                        click("#cases")
                        click("summary")
                        ev("dlg.scrollTop=dlg.scrollHeight")
                        snap("trace")
                        click("#close")
                        if ch == 4:
                            assert ev("latest.trace[0].sample.args[1]===48")
                    click("#next")
                wait('ended==="discovery"')
                seek("#movie")
                snap("photo", 11.5)
                click("#begin")
                wait('ended==="dawn"')
                seek("#movie")
                snap("end", 10)
                if ch == 3:
                    click("#other")
            click("#other")
            click('[data-book="1"]')
            wait("chapter===1&&!trusted&&!info")
            for ch in [2, 3, 4]:
                click("#other")
                click(f'[data-book="{ch}"]')
                wait(f"chapter==={ch}&&!trusted&&!info")
                if ch == 2:
                    continue
                click("#begin")
                click("#trust")
                wait("info?.wins.length===7")
                snap("restored")
                if ch == 3:
                    click("#chapters")
                    click('[data-book="1"]')
                    wait("chapter===1&&!trusted&&!info")
            assert not errors, errors
            browser.close()
        finally:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    check(Path(sys.argv[1]))
