"""Write the notes for a GitHub data release from the dataset itself.

Usage: python scripts/release_notes.py [TAG] [--out release-notes.md]

The notes summarize what the release contains (data year, NERC registry date, headline counts),
list the attached files with their SHA-256, and end with the latest CHANGELOG.md entry. Run it
after scripts/build_downloads.py so the files in dist/downloads/ exist.
"""
import argparse
import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = 'https://clontz-orso.github.io/US-Utility-Overview/'
REPO = 'https://github.com/Clontz-orso/US-Utility-Overview'
FILES = ['utilities.csv', 'utility_counties.csv', 'balancing_authorities.csv', 'reliability_coordinators.csv',
         'grid-data.json']


def size(n):
    return f'{n / 1024:,.0f} KB' if n < 1024 * 1024 else f'{n / 1024 / 1024:,.1f} MB'


def latest_changelog():
    text = (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8')
    sections = re.split(r'^## ', text, flags=re.M)
    if len(sections) < 2:
        return ''
    head, _, body = sections[1].strip().partition('\n')
    return f'### Latest changelog entry: {head.strip()}\n\n{body.strip()}'


def notes(tag):
    d = json.loads((ROOT / 'data' / 'grid-data.json').read_text(encoding='utf-8'))
    m = d['meta']
    year = m['year']
    rtos = [o for o in d['ops'] if o.get('t') == 'rto']
    ref = tag or 'main'

    lines = [
        f'Who runs the grid for each U.S. electric utility, built from **EIA-861 {year}** and the '
        f'**NERC Compliance Registry as of {m["ncr_asof"]}**. Dataset built {m["built"]}.',
        '',
        '### What is in it',
        '',
        f'- {m["n_utils"]:,} utilities serving {len(d["fips"]):,} counties',
        f'- {len(rtos)} RTOs, {len(d["bas"]):,} balancing authorities and '
        f'{sum(1 for r in d["rcs"] if r["k"] != "NONE")} Reliability Coordinators '
        f'({sum(1 for r in d["rcs"] if r.get("rto"))} of them RTOs; Alaska and Hawaii have none)',
        f'- {m["n_est"]:,} utilities report no balancing authority and are placed by their '
        f'neighbors (marked estimated); {m["n_est_partial"]:,} more are estimated in some states',
        f'- {m["n_ncr"]:,} utilities matched to a NERC Compliance Registry entry by name',
        f'- {m.get("n_flagdiff", 0):,} utilities report an RTO market outside their balancing area',
        '- Balancing authority to Reliability Coordinator mapping: ' + m['barc_src'],
        '',
        '### Files',
        '',
        '| File | Size | SHA-256 |',
        '|---|---|---|',
    ]
    for name in FILES:
        b = (ROOT / 'dist' / 'downloads' / name).read_bytes()
        lines.append(f'| `{name}` | {size(len(b))} | `{hashlib.sha256(b).hexdigest()}` |')
    lines += [
        '',
        f'Columns are defined in [docs/DATA.md]({REPO}/blob/{ref}/docs/DATA.md#downloads). '
        f'Checksums of the EIA and NERC input files are in '
        f'[data/sources.json]({REPO}/blob/{ref}/data/sources.json). '
        f'To cite this release, use [CITATION.cff]({REPO}/blob/{ref}/CITATION.cff)'
        + (f' and name `{tag}`.' if tag else '.'),
        '',
        f'Map: {SITE}',
    ]
    log = latest_changelog()
    if log:
        lines += ['', log]
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('tag', nargs='?', default='', help='release tag, e.g. data-2025')
    ap.add_argument('--out', default='release-notes.md')
    a = ap.parse_args()
    pathlib.Path(a.out).write_text(notes(a.tag), encoding='utf-8', newline='\n')
    print('wrote', a.out)


if __name__ == '__main__':
    main()
