"""Sanity checks on the published data file. Runs in CI on every pull request.

Usage: python scripts/check_data.py [data/grid-data.json]

Standard library only. Exits non-zero and lists every problem found.
It checks internal consistency, not whether the facts are right: that still needs a human.
"""
import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
from jsonfmt import format_records  # noqa: E402

path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'data' / 'grid-data.json'
raw = path.read_text(encoding='utf-8')
D = json.loads(raw)
errors, warnings = [], []
if raw != format_records(D):
    errors.append(f'{path.name} is not in the one-record-per-line layout: rewrite it with scripts/jsonfmt.py')


def err(msg):
    errors.append(msg)


for k in ('meta', 'ops', 'rcs', 'bas', 'fips', 'u'):
    if k not in D:
        err(f'missing top-level key "{k}"')
if errors:
    sys.exit('\n'.join(errors))

meta, ops, rcs, bas, fips, U = D['meta'], D['ops'], D['rcs'], D['bas'], D['fips'], D['u']
rto_keys = {o['k'] for o in ops if o.get('t') == 'rto'}

# counties
if fips != sorted(set(fips)):
    err('fips list must be sorted and unique')
bad_fips = [f for f in fips if not (len(f) == 5 and f.isdigit())]
if bad_fips:
    err(f'{len(bad_fips)} malformed county FIPS codes, e.g. {bad_fips[:3]}')

# balancing authorities
for code, b in bas.items():
    if not b.get('n'):
        err(f'BA {code} has no name')
    if b.get('rc') == 'UNK':
        warnings.append(f'BA {code} has no Reliability Coordinator: add it to data/ba_rc.json')
rc_keys = {r['k'] for r in rcs}
for r in rcs:
    if r.get('rto') and r['rto'] not in rto_keys:
        err(f'Reliability Coordinator {r["k"]} names unknown RTO {r["rto"]}')
    for code in r['bas']:
        if code not in bas:
            err(f'Reliability Coordinator {r["k"]} lists unknown BA {code}')
        elif bas[code].get('rc') != r['k']:
            err(f'Reliability Coordinator {r["k"]} lists BA {code}, whose rc is {bas[code].get("rc")}')
for code, b in bas.items():
    if b.get('rc') not in rc_keys:
        err(f'BA {code} has Reliability Coordinator {b.get("rc")}, which is not in rcs')

# utilities
seen = collections.Counter(u.get('i') for u in U)
dupes = [i for i, n in seen.items() if n > 1]
if dupes:
    err(f'duplicate EIA utility IDs: {dupes[:10]}')
for u in U:
    who = f'utility {u.get("i")} ({u.get("n", "?")})'
    if not u.get('n'):
        err(f'{who}: no name')
    if not u.get('p'):
        err(f'{who}: no grid operator placement')
    for p in u.get('p', []):
        if p.startswith('BA:'):
            if p[3:] not in bas:
                err(f'{who}: placed in unknown BA {p[3:]}')
        elif p.startswith('NR:'):
            pass
        elif p not in rto_keys:
            err(f'{who}: placed in unknown operator {p}')
    for c in u.get('c', []):
        if not (isinstance(c, int) and 0 <= c < len(fips)):
            err(f'{who}: county index {c} out of range')
    for st, codes in u.get('s', {}).items():
        for code in codes:
            if code not in bas:
                err(f'{who}: {st} balancing authority {code} not in bas')

# meta counts
if meta.get('n_utils') != len(U):
    err(f'meta.n_utils is {meta.get("n_utils")} but there are {len(U)} utilities')
n_est = sum(1 for u in U if u.get('e') == 1)
if meta.get('n_est') != n_est:
    err(f'meta.n_est is {meta.get("n_est")} but {n_est} utilities are marked fully estimated')

for w in warnings:
    print('warning:', w)
if errors:
    print(f'{len(errors)} problem(s) in {path.name}:')
    for e in errors[:200]:
        print(' -', e)
    sys.exit(1)
print(f'ok: {len(U):,} utilities, {len(bas)} balancing authorities, {len(rcs)} reliability coordinators, '
      f'{len(fips):,} counties (EIA {meta.get("year")}, NERC registry as of {meta.get("ncr_asof")})')
