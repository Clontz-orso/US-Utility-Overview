"""Write the downloadable files published next to the page, from data/grid-data.json.

Usage (from the repo root, after `npm ci`):
    python scripts/build_downloads.py [dist/downloads]

Writes utilities.csv, utility_counties.csv, balancing_authorities.csv, reliability_coordinators.csv,
grid-data.json and README.md.
Standard library only. Column definitions are in docs/DATA.md ("Downloads").
"""
import csv
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'dist' / 'downloads'
SITE = 'https://clontz-orso.github.io/US-Utility-Overview/'

D = json.loads((ROOT / 'data' / 'grid-data.json').read_text(encoding='utf-8'))
atlas = json.loads((ROOT / 'node_modules' / 'us-atlas' / 'counties-10m.json').read_text(encoding='utf-8'))
COUNTY = {g['id']: g['properties']['name'] for g in atlas['objects']['counties']['geometries']}
STATE = {'01': 'AL', '02': 'AK', '04': 'AZ', '05': 'AR', '06': 'CA', '08': 'CO', '09': 'CT', '10': 'DE', '11': 'DC',
         '12': 'FL', '13': 'GA', '15': 'HI', '16': 'ID', '17': 'IL', '18': 'IN', '19': 'IA', '20': 'KS', '21': 'KY',
         '22': 'LA', '23': 'ME', '24': 'MD', '25': 'MA', '26': 'MI', '27': 'MN', '28': 'MS', '29': 'MO', '30': 'MT',
         '31': 'NE', '32': 'NV', '33': 'NH', '34': 'NJ', '35': 'NM', '36': 'NY', '37': 'NC', '38': 'ND', '39': 'OH',
         '40': 'OK', '41': 'OR', '42': 'PA', '44': 'RI', '45': 'SC', '46': 'SD', '47': 'TN', '48': 'TX', '49': 'UT',
         '50': 'VT', '51': 'VA', '53': 'WA', '54': 'WV', '55': 'WI', '56': 'WY'}

meta, BAS, FIPS = D['meta'], D['bas'], D['fips']
RTO_NAME = {o['k']: o['n'] for o in D['ops'] if o['t'] == 'rto'}
RC_NAME = {r['k']: r['n'] for r in D['rcs']}
BA_RTO = {'CISO': 'CAISO', 'ERCO': 'ERCOT', 'MISO': 'MISO', 'PJM': 'PJM', 'NYIS': 'NYISO', 'ISNE': 'ISONE', 'SWPP': 'SPP'}
BA_RTO.update({b: m['rto2026'] for b, m in BAS.items() if m.get('rto2026')})
REGION = {'E': 'East', 'W': 'West', 'AKHI': 'Alaska & Hawaii'}
EST = {1: 'all states', 2: 'some states'}


def placement(p):
    if p in RTO_NAME:
        return RTO_NAME[p]
    if p.startswith('BA:'):
        return f'{BAS[p[3:]]["s"]} ({p[3:]})'
    return 'Wholesale-only, not in an RTO'


def yn(v):
    return 'Y' if v else 'N'


def write_csv(name, header, rows):
    with open(OUT / name, 'w', encoding='utf-8-sig', newline='') as f:  # BOM so Excel reads UTF-8
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)
    return len(rows)


OUT.mkdir(parents=True, exist_ok=True)
counts = {}

rows = []
for u in D['u']:
    fips = [FIPS[c] for c in u['c']]
    bas = sorted({b for v in u.get('s', {}).values() for b in v})
    rcs = sorted({BAS[b]['rc'] for b in bas if BAS[b]['rc'] not in ('NONE', 'UNK')})
    x = u.get('x', {})
    rows.append([
        u['i'], u['n'], u['o'],
        ';'.join(sorted({STATE[f[:2]] for f in fips})),
        ';'.join(placement(p) for p in u['p']),
        ';'.join(sorted({BA_RTO[b] for b in bas if b in BA_RTO} | ({'SPP'} if u.get('j') == 2 else set()))),
        ';'.join(bas),
        ';'.join(f'{st}:{"+".join(v)}' for st, v in sorted(u.get('s', {}).items())),
        ';'.join(RC_NAME.get(r, r) for r in rcs),
        u.get('k', ''), len(fips),
        u.get('g', ''), u.get('r', ''),
        yn(u.get('sf')), EST.get(u.get('e'), 'no'),
        ';'.join(u.get('f', [])), yn(u.get('j')),
        ';'.join(x.get('id', [])), x.get('name', ''), ';'.join(x.get('fn', [])),
        f'{SITE}#u-{u["i"]}',
    ])
counts['utilities.csv'] = write_csv('utilities.csv', [
    'eia_utility_id', 'name', 'ownership', 'states', 'grid_operator', 'rto', 'balancing_authorities',
    'balancing_authority_by_state', 'reliability_coordinators', 'retail_customers', 'county_count',
    'nerc_region', 'activities', 'eia_short_form', 'ba_estimated', 'rto_markets_reported', 'joined_spp_2026',
    'nerc_registry_ids', 'nerc_registered_name', 'nerc_functions', 'map_url'], rows)

rows = []
for u in D['u']:
    for c in u['c']:
        f = FIPS[c]
        rows.append([u['i'], u['n'], STATE.get(f[:2], ''), f, COUNTY.get(f, '')])
counts['utility_counties.csv'] = write_csv('utility_counties.csv', [
    'eia_utility_id', 'utility_name', 'state', 'county_fips', 'county_name'], rows)

ba_utils, ba_fips = {}, {}  # BA -> utility IDs with load in it; counties where they serve in it
for u in D['u']:
    s = u.get('s', {})
    for b in {b for v in s.values() for b in v}:
        ba_utils.setdefault(b, set()).add(u['i'])
    for c in u['c']:
        for b in s.get(STATE.get(FIPS[c][:2], ''), []):
            ba_fips.setdefault(b, set()).add(FIPS[c])


def ba_url(b):
    return f'{SITE}#op-{BA_RTO[b]}' if b in BA_RTO else f'{SITE}#op-BA-{b}'


def rc_url(r):
    if r.get('rto') and all(BA_RTO.get(b) == r['rto'] for b in r['bas']):
        return f'{SITE}#op-{r["rto"]}'  # an RTO that is only its own RC: its RTO page
    return f'{SITE}#op-RC-{r["k"]}'


rows = [[b, m['n'], m['s'], RTO_NAME.get(BA_RTO.get(b), ''),
         '' if m['rc'] in ('NONE', 'UNK') else m['rc'],
         '' if m['rc'] in ('NONE', 'UNK') else RC_NAME.get(m['rc'], ''),
         REGION[m['reg']], m['k'], len(ba_utils.get(b, ())), len(ba_fips.get(b, ())), m.get('note', ''), ba_url(b)]
        for b, m in sorted(BAS.items())]
counts['balancing_authorities.csv'] = write_csv('balancing_authorities.csv', [
    'ba_code', 'name', 'short_name', 'rto', 'reliability_coordinator_code', 'reliability_coordinator',
    'region', 'retail_customers', 'utility_count', 'county_count', 'note', 'map_url'], rows)

rows = []
for r in sorted(D['rcs'], key=lambda r: -sum(BAS[b]['k'] for b in r['bas'])):
    us = set().union(*(ba_utils.get(b, set()) for b in r['bas']))
    fs = set().union(*(ba_fips.get(b, set()) for b in r['bas']))
    rows.append([r['k'], r['n'], r.get('s', r['n']), RTO_NAME.get(r.get('rto'), ''), ';'.join(r['bas']), len(r['bas']),
                 sum(BAS[b]['k'] for b in r['bas']), len(us), len(fs),
                 ';'.join(sorted({STATE[f[:2]] for f in fs if f[:2] in STATE})), rc_url(r)])
counts['reliability_coordinators.csv'] = write_csv('reliability_coordinators.csv', [
    'rc_code', 'name', 'short_name', 'rto', 'balancing_authorities', 'ba_count', 'retail_customers',
    'utility_count', 'county_count', 'states', 'map_url'], rows)

shutil.copyfile(ROOT / 'data' / 'grid-data.json', OUT / 'grid-data.json')

(OUT / 'README.md').write_text(f"""# U.S. Grid Operator & Utility Map: data files

EIA-861 {meta['year']} data, NERC Compliance Registry as of {meta['ncr_asof']}, built {meta['built']}.
Map: {SITE}

| File | Rows | One row per |
|---|---|---|
| utilities.csv | {counts['utilities.csv']:,} | utility |
| utility_counties.csv | {counts['utility_counties.csv']:,} | utility and county it reports serving |
| balancing_authorities.csv | {counts['balancing_authorities.csv']:,} | balancing authority |
| reliability_coordinators.csv | {counts['reliability_coordinators.csv']:,} | reliability coordinator |
| grid-data.json | | the dataset behind the map (format in docs/DATA.md) |

Lists inside a cell are separated by `;`. Column definitions, methods and known limitations:
https://github.com/Clontz-orso/US-Utility-Overview/blob/main/docs/DATA.md

Sources: U.S. Energy Information Administration, Form EIA-861 (public domain); NERC Compliance
Registry and NERC Balancing Authority to Reliability Coordinator mapping. Footprints are county-level
approximations and some balancing authorities are estimated (see `ba_estimated`). Not for
operational, compliance or emergency use.
""", encoding='utf-8', newline='\n')

print('wrote', ', '.join(f'{k} ({v:,} rows)' for k, v in counts.items()), 'to', OUT)
