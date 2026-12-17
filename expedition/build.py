"""Build a single, offline expedition.html from the sources in this directory."""
import base64
import json
from pathlib import Path

src = Path(__file__).resolve().parent
root = src.parent
assets = {p.stem: p for p in src.glob('*.webp')}
assets.update(rover=root/'chapters/dust/rover.webp', probe=root/'chapters/art/craft.webp')
urls = {k: 'data:image/webp;base64,'+base64.b64encode(p.read_bytes()).decode() for k,p in assets.items()}
voice = json.loads((src/'voice.json').read_text())
page = (src/'index.html').read_text()
page = page.replace('/*styles*/', (src/'style.css').read_text())
for name in ('engine','draw','controls'):
    page = page.replace('/*'+name+'*/', (src/(name+'.js')).read_text())
page = page.replace('/*voice*/[]', json.dumps(voice)).replace('/*assets*/{}', json.dumps(urls))
(root/'expedition.html').write_text(page)
