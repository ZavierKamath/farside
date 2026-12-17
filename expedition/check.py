"""Offline smoke test. Requires Python Playwright and Chromium."""
import shutil
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

PAGE = Path(__file__).resolve().parent.parent / 'expedition.html'


def check(page):
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda msg: errors.append(msg.text) if msg.type == 'error' else None)
    page.set_default_timeout(15000)
    page.goto(PAGE.as_uri())

    # The local page blocks eval. Use the debugger rather than injecting a
    # string predicate into wait_for_function, which requires unsafe-eval.
    def wait(condition):
        start = time.monotonic()
        while not page.evaluate(condition):
            assert time.monotonic()-start < 15, (condition, errors, page.text_content('#error'))
            page.wait_for_timeout(45)

    wait('g && !simulations[level].checking')
    for chapter in (1, 0):
        page.click('#chapters')
        page.click(f'[data-id="{chapter}"]')
        wait('!simulations[level].checking')
        # Drive the same clock and actual player workers for five simulated
        # minutes. No starter should solve a chapter unattended.
        stats = page.evaluate('''async () => {
          paused=true;
          const sim=simulations[level];
          let collisions=0;
          for(let step=0;step<300*60;step++){
            const start=g.time;
            sim.advance(1/60);
            if(g.time===start)await new Promise(done=>setTimeout(done,2));
            const busy=g.fleet.filter(v=>v.phase==='dig').map(v=>v.target);
            if(busy.length!==new Set(busy).size)collisions++;
          }
          paused=false;
          return {elapsed:g.time,best:g.best,collisions,won:g.won};
        }''')
        print('Starter', chapter+1, stats)
        assert stats['won'] is None and stats['collisions'] == 0 and stats['elapsed'] > 285

    page.click('#speed')
    page.click('#speed')

    def attempt(code):
        page.fill('#source', code)
        page.press('#source', 'Control+Enter')
        page.wait_for_selector('#error', state='visible')

    for bad in ['function pick(sites) {', 'function pick(x) { return "ice" }',
                'function pick(x) { while(true) {} }']:
        attempt(bad)
        assert page.evaluate('g.program===starter[level]')

    def example(button):
        page.click(button)
        page.click('#contents .primary')
        page.click('#contents .primary')
        page.click('#run')
        wait('g.program===voice[level].example')

    example('#hint')
    wait('g.loads.length===1')
    attempt('bad js edit...')
    assert page.evaluate('g.program===voice[0].example')
    page.click('#next')
    wait('level===1')
    example('#guide')
    wait('g.won!==null && games[0].flights>=2')
    page.click('#next')
    page.fill('#source', 'draft goes here')
    page.reload()
    wait('g && g.won!==null && !simulations[level].checking')
    assert page.evaluate('g.draft==="draft goes here" && g.program===voice[1].example && g.ack')
    page.click('#trace')
    page.press('#close', 'Escape')
    page.click('#reset')
    page.click('#contents .primary')
    wait('g.won===null')
    assert not errors, errors
    print('Both chapters passed.')


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        check(browser.new_page(viewport={'width': 1366, 'height': 768}))
        browser.close()
