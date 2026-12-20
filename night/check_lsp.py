"""Exercise the packaged editor with a real rust-analyzer and a temporary Rust project."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
MAIN = '''mod sensor;
use sensor::calibrate;

fn clean(readings: Vec<i32>) -> i32 {
    let first = readings[0];
    calibrate(first)
}
'''
HELPER = 'pub fn calibrate(value: i32) -> i32 { value + 1 }\n'


def check(out):
    out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
        folder = Path(home) / 'rust'
        folder.mkdir()
        (folder/'main.rs').write_text(MAIN)
        (folder/'sensor.rs').write_text(HELPER)
        server = subprocess.Popen([sys.executable, str(ROOT/'Far-Side.pyz'), '--no-browser', '--home', home], stdout=subprocess.PIPE,text=True)
        try:
            server.stdout.readline()
            url = server.stdout.readline().strip()
            errors=[]
            browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
            p=browser.new_page(viewport={'width':1366,'height':768},reduced_motion='reduce')
            p.set_default_timeout(10000)
            p.on('pageerror', lambda e: (print('browser error:',e),errors.append(str(e))))
            p.on('console',lambda m: print(m.type,m.text[:170]) if m.type=='error' else None)
            p.on('response',lambda r: print('http',r.status, r.text()[:160]) if r.status>=400 else None)
            p.goto(url)
            ev=p.evaluate
            click=p.click
            key=p.keyboard.press
            def wait(cond):
                p.wait_for_function('()=>'+cond)
            def snap(name):
                p.screenshot(path=out/(name+'.jpg'),quality=93)
                print(name,ev('$("#languageTools").title'),flush=True)
                assert not errors, errors
            ev('ready')
            p.select_option('#language','rust')
            click('#begin')
            snap('trust')
            assert (folder/'Cargo.toml').exists()
            click('#trust')
            wait('$("#languageTools").dataset.state==="on"')
            assert ev('Object.keys(info.files).length')==2
            wait('!!$(".lsInlay")')
            snap('inlays')
            assert ev('editor.getValue()')==MAIN
            ev('editor.focus();editor.setCursor(5,7)')
            key('Alt+k')
            wait('$("#lsTip")?.textContent.includes("calibrate")')
            snap('hover')
            key('F12')
            wait('active==="sensor.rs"')
            assert ev('editor.getCursor().line')==0
            click('#popFile')
            ev('currentEditor().setValue("pub fn calibrate(value: i32) -> i32 { broken }\\n")')
            wait('!!$(".fileWindow .lsIssue")')
            snap('diagnostic')
            click('#languageTools')
            wait('$("#lsProblems").textContent.includes("sensor.rs:1:")')
            snap('panel')
            click('#lsProblems button')
            assert ev('currentEditor().state.file')=='sensor.rs'
            ev('currentEditor().undo()')
            wait('!$(".lsIssue") && !modified.size')
            assert (folder/'sensor.rs').read_text()==HELPER
            click('#dockAll')
            ev('selectFile("main.rs");editor.setCursor(5, 9);editor.replaceRange("",{line:5,ch:9},{line:5,ch:13});editor.setCursor(5, 9)')
            key('Control+Space')
            wait('$(".CodeMirror-hints")?.textContent.includes("calibrate")')
            snap('completion')
            key('Tab')
            assert ev('editor.getValue()')==MAIN, ev('editor.getValue()')
            click('#vim')
            ev('editor.setCursor(5,6)')
            key('F12')
            wait('active==="sensor.rs"')
            click('#output')
            ev('editor.focus()')
            key('Escape')
            assert ev('!$("#log").hidden')
            click('#closeLog')
            click('#languageTools')
            click('#lsInlays')
            click('#close')
            ev('selectFile("main.rs")')
            p.wait_for_timeout(650)
            assert not p.locator('.lsInlay').count()
            for w in (1024,390,360):
                p.set_viewport_size({'width':w,'height':800});p.wait_for_timeout(210)
                if w<500:ev('$("main").scrollTop=$("main").scrollHeight')
                assert ev('$("#bar").scrollWidth <= $("#bar").clientWidth+1')
                snap('width-'+str(w))
            p.set_viewport_size({'width':1366,'height':768})
            key('Control+Shift+e')
            wait('external')
            (folder/'sensor.rs').write_text(HELPER+'// external change\n')
            wait('!busy && info.files["sensor.rs"].includes("external change")')
            key('Control+Shift+e')
            wait('!external && $("#languageTools").dataset.state==="on"')
            click('#languageTools');click('#lsToggle')
            wait('$("#languageTools").dataset.state==="off"')
            click('#chapters');click('[data-book="3"]')
            wait('chapter===3 && !trusted')
            assert ev('!$(".lsInlay") && !$(".lsIssue")')
            assert not errors,errors
            browser.close()
        except Exception:
            p.screenshot(path=out/'error.jpg')
            print(ev('[document.querySelector("#languageTools").title,document.querySelector("#lsTip")?.innerText]'))
            raise
        finally:
            server.terminate();server.wait(timeout=6)


if __name__=='__main__':
    check(Path(sys.argv[1]))
