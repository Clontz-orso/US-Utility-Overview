"""Assemble the single-file site: site/template.html + JS libraries + county shapes + data -> dist/index.html.

Usage (from the repo root, after `npm ci`):
    python scripts/build_html.py [data/grid-data.json] [dist/index.html]

Standard library only. The output page makes no outside network calls.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
data_path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'data' / 'grid-data.json'
out_path = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'dist' / 'index.html'


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


tpl = read('site/template.html')
d3 = read('node_modules/d3/dist/d3.min.js')
topo = read('node_modules/topojson-client/dist/topojson-client.min.js')
atlas = read('node_modules/us-atlas/counties-10m.json')
# The committed data file is formatted one record per line for readable diffs; ship it minified.
data = json.dumps(json.loads(data_path.read_text(encoding='utf-8')), separators=(',', ':'))

for name, v in [('d3', d3), ('topojson', topo), ('atlas', atlas), ('data', data)]:
    assert '</script' not in v.lower(), f'{name} contains </script'
for ph in ('/*D3*/', '/*TOPO*/', '__ATLAS__', '__DATA__'):
    assert tpl.count(ph) == 1, f'template must contain {ph} exactly once'

html = (tpl.replace('/*D3*/', d3).replace('/*TOPO*/', topo)
        .replace('__ATLAS__', atlas).replace('__DATA__', data.replace('<', '\\u003c')))
# ISC asks for each bundled library's license notice in every copy: append them as a comment.
notices = []
for pkg in ('d3', 'topojson-client', 'us-atlas'):
    version = json.loads(read(f'node_modules/{pkg}/package.json'))['version']
    notices.append(f'{pkg} {version}\n\n' + read(f'node_modules/{pkg}/LICENSE').replace('\r', '').strip())
assert not any('--' in n for n in notices)
html = html.rstrip('\n') + '\n<!--\nThird-party notices\n\n' + '\n\n'.join(notices) + '\n-->\n'
out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(html, encoding='utf-8', newline='\n')
print(f'wrote {out_path.relative_to(ROOT) if out_path.is_relative_to(ROOT) else out_path} ({len(html):,} bytes)')

# Static files served next to the page: the social preview image (made by scripts/make_og_image.mjs)
for name in ('og.png',):
    src = ROOT / 'site' / name
    if src.is_file():
        (out_path.parent / name).write_bytes(src.read_bytes())
