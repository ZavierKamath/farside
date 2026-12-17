"""Repeatable evidence and interaction test of the portable game. Requires Playwright, Chromium, FFmpeg."""
import tempfile,subprocess,sys,shutil,json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
CLEAN='''def clean(readings):
    best = []
    for lo in sorted(set(readings)):
        group = [x for x in readings
                 if lo <= x <= lo + 2]
        if len(group) > len(best):
            best = group
    print("cluster", best)
    return int(sum(best) / len(best) + .5)
'''


def proof(out):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
        srv=subprocess.Popen([sys.executable,str(ROOT/'Far-Side.pyz'),'--no-browser','--home',home],stdout=subprocess.PIPE,text=True)
        try:
            srv.stdout.readline();url=srv.stdout.readline().strip();print(url[:23])
            b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--disable-gpu'])
            p=b.new_page(viewport={'width':1366,'height':768},record_video_dir=out,record_video_size={'width':1366,'height':768})
            errors=[]
            p.on('pageerror',lambda e:errors.append(str(e)));p.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
            click=p.click;ev=p.evaluate;hold=p.wait_for_timeout
            def snap(name):
                hold(400);p.screenshot(path=out/(name+'.jpg'),quality=92);assert not errors,errors
            def run():
                click('#run');p.wait_for_selector('#run:enabled');hold(350)
            p.set_default_timeout(6000);p.goto(url);print(errors,ev('document.title'));ev('ready');snap('title');click('#begin');snap('task');click('#run');snap('trust');click('#trust');hold(650);snap('miss');click('#cases');snap('call');click('#close');click('#rules');snap('rules');click('#close');click('#vim')
            for k in ['g','g','Shift+KeyV','Shift+KeyG','c']:p.keyboard.press(k)
            for line in CLEAN.splitlines(True):p.keyboard.insert_text(line);hold(120)
            p.keyboard.press('Escape');run();print(ev('[latest?.pass,editor.getValue(),document.querySelector("#error").textContent]'));snap('solve');click('#output');snap('output');click('#next');snap('second');click('#add');p.fill('#filename','lens.py');click('#create');snap('newfile')
            p.set_viewport_size({'width':1920,'height':1080});ev('openFile(info.main,true)');snap('large');p.close();p.video.save_as(out/'motion.webm');p.video.delete();b.close()
        finally:srv.terminate();srv.wait()

if __name__=='__main__':proof(Path(sys.argv[1]))
