from pathlib import Path
import base64,json
base=Path(__file__).resolve().parent
urls={p.stem:'data:image/webp;base64,'+base64.b64encode(p.read_bytes()).decode() for p in base.glob('*.webp')}
html=(base/'live.html').read_text().replace('/*assets*/{}',json.dumps(urls))
(base.parent/'launch-yard.html').write_text(html.replace('/*standalone*/',':root{background:#18191b}body{padding:clamp(10px,2.5vw,28px) 12px}'))
Path('/tmp/live-yard.html').write_text(html.replace('/*standalone*/',':root{color-scheme:light dark;--fg:var(--foreground);--hint:color-mix(in srgb,var(--foreground) 76%,var(--background));--accent:light-dark(#9d4c14,#ffcd80);--line:var(--border);--well:var(--code-background)}'))
