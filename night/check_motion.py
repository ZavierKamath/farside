"""Render the portable game's idle loops just before and after each turn."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

# Keep the wall clock fixed across each pair to isolate the scan from ambient
# twinkling, breathing and blinking. Measure both shaft travel and real pixels:
# an invisible reset of the chart must not hide a jump in the machinery.
CHECK = """() => {
  const canvas = document.createElement('canvas');
  canvas.width = 1200;
  canvas.height = 960;
  const c = canvas.getContext('2d', {willReadFrequently: true});
  const dome = drawDome;
  let shaft;
  drawDome = function(ctx, time, aim, ...rest) {
    shaft = aim;
    dome(ctx, time, aim, ...rest);
  };
  const issues = [];
  let joins = 0;
  const epsilon = 0.00001;
  try {
    book.sets.forEach((cases, i) => {
      const turns = [3.4, 6.5, 6.5, 6.5, 6.5, 9, 9][i];
      const tests = [cases[0], book.practice[i]].filter(Boolean);
      if (i >= 5) tests.push(cases.at(-1));
      for (const test of tests) {
        for (const answer of [null, test.expected]) {
          const render = age => {
            optics(c, 17, age, i, test, answer, answer !== null);
            if (!Number.isFinite(shaft)) throw Error(`Invalid aim at ${i}:${age}`);
            return shaft;
          };
          const pixels = () => c.getImageData(0, 0, 1200, 960).data;
          for (const at of [turns, turns * 2]) {
            const before = render(at - epsilon), a = pixels();
            const after = render(at + epsilon), b = pixels();
            let changed = 0;
            for (let n = 0; n < a.length; n += 4) {
              if (Math.abs(a[n] - b[n]) > 24) changed++;
            }
            if (Math.abs(after - before) > 0.0001 || changed > 64)
              issues.push({i, at, before, after, changed});
            joins++;
          }
          if (answer === null && [0,1,3,4].includes(i) &&
              Math.abs(render(0) - render(turns * 0.9)) < .3)
            throw Error(`Sweep stopped on observation ${i}`);
        }
      }
    });
  } finally {
    drawDome = dome;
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
