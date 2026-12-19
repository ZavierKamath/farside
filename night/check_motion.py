"""Check the paper theatre's joins and the lens registration in the shipped game."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

CHECK = """() => {
  const canvas = document.createElement('canvas');
  canvas.width = 960; canvas.height = 700;
  const c = canvas.getContext('2d', {willReadFrequently: true});
  const issues = [];
  let joins = 0;
  const pose = {age:20, motion:true, wins:[0,1,2], look:0, tap:20, fire:20,
                select:20, beep:20, lift:0, index:-1, aim:0};
  function check(name, at, render) {
    const frame = time => {
      c.clearRect(0,0,960,700);
      c.save(); render(time); c.restore();
      return c.getImageData(0,0,960,700).data;
    };
    const a=frame(at-1e-6), b=frame(at+1e-6);
    let changed=0;
    for(let i=0;i<a.length;i+=4) if(Math.abs(a[i]-b[i])>24) changed++;
    if(changed>64) issues.push({name,at,changed});
    joins++;
  }
  for(const at of [8,17,29,38,21.1,22.53,44.9,46.33])
    check('train and comet',at,time=>lunar.backdrop(c,960,700,time,[120,238,96],1,0));
  for(const at of [14.49,33.33,16.7,17.5,37.9,75.8])
    check('glance and bird',at,time=>lunar.actors(c,time,pose));
  for(const at of [.103,.165,.3,.48])
    check('recoil',at,fire=>lunar.actors(c,9,{...pose,fire}));
  for(const at of [.12,.31,.52,.63,.79])
    check('boots',at,age=>lunar.actors(c,9,{...pose,age,win:true}));
  for(const aim of [-2.3,-1.4,-.7,0,.035]) {
    const [x,y]=lunar.actors(c,12,{...pose,aim});
    const expected=[480+172*Math.cos(aim)+88*Math.sin(aim),330+172*Math.sin(aim)-88*Math.cos(aim)];
    if(!(Math.hypot(x-expected[0],y-expected[1])<.001)) throw Error('Unregistered lens');
  }
  for(const [job,cases] of book.sets.entries()) {
    for(const test of [cases[0],book.practice[job]].filter(Boolean)) {
      for(const r of [null,{answer:test.expected,pass:true}]) {
        check('sky '+job, 4.5, time=>{
          const targets=sight(c,940,42,200,test,job,r,{...pose,time});
          if(!targets.length || targets.some(m=>!Number.isFinite(m.x+m.y))) throw Error('Bad sight '+job);
        });
      }
    }
  }
  return {joins, issues};
}"""


def check(package):
    with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
        server = subprocess.Popen(
            [sys.executable, str(package), "--no-browser", "--home", home],
            stdout=subprocess.PIPE,
            text=True,
        )
        try:
            server.stdout.readline()
            url = server.stdout.readline().strip()
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--disable-gpu"])
            page = browser.new_page()
            page.add_init_script("window.FILM=true")
            page.goto(url)
            page.evaluate("ready")
            result = page.evaluate(CHECK)
            browser.close()
            print(f"{result['joins']} joins checked; {len(result['issues'])} discontinuities")
            assert not result["issues"], result["issues"][:5]
        finally:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "Far-Side.pyz")
