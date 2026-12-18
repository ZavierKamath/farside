"""Exercise the shipped flight player against every navigation case, including backward seeks."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

from .cases import SETS, PRACTICE, simulate
from .examples import project
from .judge import fly

CHECK = """records => {
  const canvas = document.createElement('canvas');
  canvas.width = 1200; canvas.height = 960;
  const c = canvas.getContext('2d', {willReadFrequently: true});
  let count = 0, knots = 0, seeks = 0;
  for (const result of records) {
    const {problem, level} = result;
    for (const gust of (result.flight.recovery.length ? [false,true] : [true])) {
      const sheet = flightSheet(problem, result, gust);
      for (const beat of sheet.beats) {
        ++count;
        for (const {at,lane} of beat.knots) {
          ++knots;
          const [x,y] = flightPoint(beat, (at-beat.at)/beat.duration);
          if (!Number.isFinite(x+y) || Math.abs(y-lane)>1e-6) throw Error('missed physical event');
        }
        if (beat.j) {
          const previous = flightPoint(sheet.beats[beat.j-1],1);
          const next = flightPoint(beat,0);
          if (Math.hypot(next[0]-previous[0], next[1]-previous[1])>1e-6)throw Error('jump at '+beat.j);
        }
      }
      if (!result.capture) continue;
      const render = age => {
        drawFlight(c, 12.77, age, level, problem, result, gust, art);
        return c.getImageData(0,0,canvas.width,canvas.height).data;
      };
      const mid = sheet.beats[Math.floor(sheet.beats.length/2)].at + .55;
      const before = render(mid);render(200);
      const after = render(mid);
      if (before.some((v,i)=>v!==after[i])) throw Error('seek changed frame for '+level);
      ++seeks;
    }
  }
  return {count,knots,seeks};
}"""


def main():
    records = []
    for i in (2, 5, 6):
        for case in [PRACTICE[i], *SETS[i]]:
            records.append(
                dict(
                    level=i,
                    problem=case,
                    answer=case["expected"],
                    flight=simulate(i, case, case["expected"]),
                    capture=case is SETS[i][-1] or case is PRACTICE[i],
                )
            )
    final = fly("py", project(6), 6, 6, 0)
    for branch in final["flight"]["branches"]:
        records.append(
            {**final, "flight": {**final["flight"], **branch}, "capture": True}
        )
    package = Path(__file__).resolve().parents[2] / "Far-Side.pyz"
    with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
        proc = subprocess.Popen(
            [
                sys.executable,
                str(package),
                "--no-browser",
                "--home",
                home,
                "--chapter",
                "2",
            ],
            stdout=subprocess.PIPE,
            text=True,
        )
        try:
            proc.stdout.readline()
            browser = pw.chromium.launch(
                executable_path=shutil.which("chromium"), args=["--disable-gpu"]
            )
            p = browser.new_page()
            p.add_init_script("window.FILM=true")
            p.goto(proc.stdout.readline().strip())
            p.evaluate("ready")
            print(p.evaluate(CHECK, records))
            browser.close()
        finally:
            proc.terminate()
            proc.wait()


if __name__ == "__main__":
    main()
