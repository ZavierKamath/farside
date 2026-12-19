"""Read every task in the portable game, including the optional warm-ups.

Run with the same Chromium / Playwright environment as check_ui.py. Synthetic
page changes here are display fixtures, not progress: proof.py and flight.proof
exercise actual unlocks, failing code, passing code and changes on disk.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
SIZES = [(1366, 768), (1024, 768), (880, 1000), (680, 900), (390, 844), (360, 740)]

MEASURE = """() => {
  const rect = sel => $(sel).getBoundingClientRect();
  const clipped = selectors => [...document.querySelectorAll(selectors)].filter(el =>
    el.clientWidth && el.scrollWidth > el.clientWidth + 2).map(el => el.id || el.tagName);
  // The editor toggle deliberately extends into the heading's right padding.
  const checkWidth = () => clipped('#mission,h1,#brief,#message,footer,#strip,nav,main');
  const result = {overflow: checkWidth()};
  if (!$('#story').hidden) {
    result.controls = rect('#start').bottom;
    result.top = rect('#line').top;
    result.overflow.push(...clipped('#line,#start,#intro'));
    return result;
  }
  const items=[];
  const base = info;
  for (const [i,level] of voice.levels.entries()) {
    for (const practice of [true,false]) {
      if(practice && !voice.practice[i]) continue;
      loadLevel({...base,level:i,practice});
      const test = tests(i)[0];
      latest = {level:i,pass:true,case:0,checked:1,problem:test,answer:test.expected};
      hud();
      const overflow = checkWidth();
      const editorHeight = rect('#editor').height;
      const bottom = rect('footer').bottom;
      const msg = rect('#message').bottom;
      const id = book.hooks[i]+(practice?'-warmup':'');
      $('#rules').click();
      const article = $('article');
      const errors = clipped('dialog,header,article,article p,article li');
      if (!$('#jumpExample').hidden) {
        $('#jumpExample').click();
        const top = rect('.example').top;
        if (top < rect('header').bottom || top >= rect('dialog').bottom) errors.push('jump');
        $('#jumpExample').click();
        if (dlg.scrollTop !== 0) errors.push('return');
      }
      const figure = article.querySelector('.rule-figure svg[role="img"][aria-label]');
      if (!figure || figure.clientWidth<200 || !article.querySelector('figcaption') ||
          figure.getBoundingClientRect().right > rect('dialog').right) errors.push('diagram');
      const formatted = !!article.querySelector('.example code') && !article.textContent.includes('`')
                        && !article.textContent.includes('## ');
      dlg.scrollTop=dlg.scrollHeight;
      const lastVisible = article.lastElementChild.getBoundingClientRect().bottom <= rect('dialog').bottom+1;
      dlg.close();
      $('#hint').click();
      if (!$('#jumpExample').hidden) errors.push('hint');
      errors.push(...clipped('dialog,article,article p'));
      dlg.close();
      items.push({id,overflow,editorHeight,bottom,msg,errors,formatted,lastVisible});
    }
  }
  return items;
}"""


def check(out):
    out.mkdir(parents=True, exist_ok=True)
    measurements = {}
    errors = []
    with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
        srv = subprocess.Popen(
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
            srv.stdout.readline()
            url = srv.stdout.readline().strip()
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
            page = browser.new_page(reduced_motion="reduce")
            page.set_default_timeout(7000)
            page.on("pageerror", lambda e: errors.append(str(e)))
            ev = page.evaluate
            for number in range(1,5):
                page.goto(url if number == 1 else url.replace("/#", f"/?chapter={number}#"))
                ev("ready")
                ev("document.fonts.ready")
                for w, h in SIZES:
                    page.set_viewport_size(dict(width=w, height=h))
                    label = f"{number}-title-{w}"
                    title = ev(MEASURE)
                    measurements[label] = title
                    if title["overflow"] or title["controls"] > h or title["top"] < 0:
                        errors.append((label, title))
                    page.screenshot(path=out / f"{label}.jpg", quality=90)
                page.click("#begin")
                page.click("#trust")
                ev("clearInterval(syncTimer)")
                for w, h in SIZES:
                    page.set_viewport_size(dict(width=w, height=h))
                    label = f"{number}-tasks-{w}"
                    items = ev(MEASURE)
                    measurements[label] = items
                    for item in items:
                        if (
                            item["overflow"]
                            or item["errors"]
                            or not item["lastVisible"]
                            or not item["formatted"]
                            or item["editorHeight"] < 135
                            or (w >= 971 and item["bottom"] > h + 1)
                        ):
                            errors.append((label, item))
                    if w in (390, 1366):
                        page.click("#rules")
                        page.screenshot(path=out / f"{label}-rules.jpg", quality=90)
                        ev("dlg.scrollTop=dlg.scrollHeight")
                        page.screenshot(path=out / f"{label}-example.jpg", quality=90)
                        page.click("#close")
                for scene in ("discovery", "dawn"):
                    ev(
                        "s => { ending(s); paused = true; t = epoch + 10; paint() }",
                        scene,
                    )
                    for w, h in SIZES:
                        page.set_viewport_size(dict(width=w, height=h))
                        label = f"{number}-{scene}-{w}"
                        end = ev(MEASURE)
                        measurements[label] = end
                        if end["overflow"] or end["controls"] > h or end["top"] < 0:
                            errors.append((label, end))
                        if w in (390, 1366):
                            page.screenshot(path=out / f"{label}.jpg", quality=90)
            browser.close()
        finally:
            srv.terminate()
            srv.wait()
    (out / "layout.json").write_text(json.dumps(measurements, indent=2))
    if errors:
        raise AssertionError(errors)
    print(f"Checked four openings, all tasks and examples at {len(SIZES)} sizes.")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
