"""Build map data from EIA-861 (Utility Data, Service Territory, Sales to Ultimate Customers, Balancing Authority),
the NERC Compliance Registry matrix, and NERC's Balancing Authority to Reliability Coordinator mapping (ba_rc.json).

Usage (from the repo root):
    python scripts/build_data.py raw/util.xlsx raw/terr.xlsx raw/ncr.xlsx raw/sales.xlsx raw/ba.xlsx out/data.json

KNOWN GAP: this script predates the published data/grid-data.json. The live page also uses fields this
script does not yet produce (ops[].kc, bas[].s/.reg/.k, u[].sf) and reads two more EIA-861 files
(Short Form and Frame). Bring it back in sync before the next data refresh: see docs/ROADMAP.md.
"""
import json, re, sys, collections, datetime, pathlib, unicodedata
import pandas as pd

UTIL, TERR, NCR, SALES, BAF, OUT = sys.argv[1:7]
ROOT = pathlib.Path(__file__).resolve().parent.parent
ATLAS = ROOT / 'node_modules' / 'us-atlas' / 'counties-10m.json'

RTOS = ['CAISO', 'ERCOT', 'PJM', 'NYISO', 'SPP', 'MISO', 'ISONE']
RTO_NAMES = {
    'CAISO': 'California ISO (CAISO)', 'ERCOT': 'ERCOT', 'PJM': 'PJM Interconnection',
    'NYISO': 'New York ISO (NYISO)', 'SPP': 'Southwest Power Pool (SPP)', 'MISO': 'MISO',
    'ISONE': 'ISO New England (ISO-NE)'}
REGION_FIX = {'RF': 'RFC', 'ERCOT': 'TRE', 'HICC': 'HI', 'NY': 'NPCC', 'FRCC, SERC': 'FRCC'}
REGION_NAMES = {
    'SERC': 'SERC', 'WECC': 'WECC', 'RFC': 'ReliabilityFirst (RF)', 'MRO': 'MRO', 'NPCC': 'NPCC',
    'TRE': 'Texas RE', 'FRCC': 'FRCC (now part of SERC)', 'SPP': 'SPP region (legacy label)',
    'AK': 'Alaska', 'HI': 'Hawaii', 'UNK': 'Region not reported'}
OWN_SHORT = {
    'Investor Owned': 'Investor-owned', 'Cooperative': 'Cooperative', 'Municipal': 'Municipal',
    'Political Subdivision': 'Political subdivision', 'State': 'State', 'Federal': 'Federal',
    'Municipal Mktg Authority': 'Municipal marketing authority', 'Transmission': 'Transmission',
    'Community Choice Aggregator': 'Community choice aggregator',
    'Wholesale Power Marketer': 'Wholesale power marketer'}
EXCLUDE_NO_TERR = {'Retail Power Marketer', 'Wholesale Power Marketer', 'Behind the Meter'}

# ---------- utility characteristics (long-form filers) ----------
u = pd.read_excel(UTIL, sheet_name='States', header=1, dtype=str).fillna('')
u.columns = ['year', 'uid', 'name', 'state', 'own', 'nerc', 'n_TRE', 'n_FRCC', 'n_MRO', 'n_NPCC', 'n_RFC',
             'n_SERC', 'n_SPP', 'n_WECC'] + RTOS[:4] + ['SPP', 'MISO', 'ISONE', 'Other'] + \
            ['gen', 'tx', 'buytx', 'dist', 'buydist', 'whmkt', 'retmkt', 'bundled', 'afv', 'afv2']
u = u[u.uid != '88888']  # "Withheld" placeholder rows
year = int(u.year.iloc[0])

# ---------- territories ----------
t = pd.read_excel(TERR, sheet_name='Counties_States', dtype=str).fillna('')
t.columns = ['year', 'uid', 'name', 'short', 'state', 'county']
t = t[t.uid != '88888']

# ---------- county matching ----------
atlas = json.load(open(ATLAS))
STATE_FIPS = {'AL': '01', 'AK': '02', 'AZ': '04', 'AR': '05', 'CA': '06', 'CO': '08', 'CT': '09', 'DE': '10',
              'DC': '11', 'FL': '12', 'GA': '13', 'HI': '15', 'ID': '16', 'IL': '17', 'IN': '18', 'IA': '19',
              'KS': '20', 'KY': '21', 'LA': '22', 'ME': '23', 'MD': '24', 'MA': '25', 'MI': '26', 'MN': '27',
              'MS': '28', 'MO': '29', 'MT': '30', 'NE': '31', 'NV': '32', 'NH': '33', 'NJ': '34', 'NM': '35',
              'NY': '36', 'NC': '37', 'ND': '38', 'OH': '39', 'OK': '40', 'OR': '41', 'PA': '42', 'RI': '44',
              'SC': '45', 'SD': '46', 'TN': '47', 'TX': '48', 'UT': '49', 'VT': '50', 'VA': '51', 'WA': '53',
              'WV': '54', 'WI': '55', 'WY': '56'}


def key(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower().replace('&', 'and')
    s = re.sub(r'\bsaint\b', 'st', s)
    s = re.sub(r'\bste\b', 'st', s)
    s = re.sub(r'\b(county|parish|borough|census area|municipality|city and borough)\b', '', s)
    return re.sub(r'[^a-z0-9]', '', s)


idx = collections.defaultdict(list)  # (statefips, key) -> [(fips, name)]
for g in atlas['objects']['counties']['geometries']:
    idx[(g['id'][:2], key(g['properties']['name']))].append(g['id'])

AK_MANUAL = {'skagwayhoonahangoon': ['02230', '02105'], 'wrangellpetersburg': ['02275', '02195'],
             'princeofwalesketchikan': ['02198'], 'matanuskasusitna': ['02170']}
INDEP_CITY_STATES = {'VA', 'MD', 'MO'}


def match_county(st, name):
    sf = STATE_FIPS.get(st)
    if not sf:
        return []
    k = key(name)
    if st == 'AK' and k in AK_MANUAL:
        return AK_MANUAL[k]
    if st == 'VA' and k == 'bedfordcity':  # merged into Bedford County in 2013
        return ['51019']
    if st in INDEP_CITY_STATES and re.search(r'\bcity$', name.strip(), re.I):
        base = key(re.sub(r'\bcity$', '', name.strip(), flags=re.I))
        cands = [f for f in idx.get((sf, base), []) if int(f[2:]) >= 500]
        if cands:
            return cands[:1]
        cands = idx.get((sf, k), [])  # e.g. "Charles City" county
        if cands:
            return cands[:1]
    cands = idx.get((sf, k), [])
    if len(cands) > 1:  # county and same-named independent city: prefer the county
        cands = sorted(cands, key=lambda f: int(f[2:]) >= 500)
    return cands[:1]


unmatched = collections.Counter()
terr = collections.defaultdict(set)
for r in t.itertuples():
    if r.county.strip().lower() in ('not applicable', ''):
        continue
    f = match_county(r.state, r.county)
    if not f:
        unmatched[(r.state, r.county)] += 1
    for x in f:
        terr[r.uid].add(x)
names_from_terr = t.drop_duplicates('uid').set_index('uid').name.to_dict()

# ---------- operator membership ----------
ulong = u.drop_duplicates('uid').set_index('uid')


def region_of(v):
    v = REGION_FIX.get(v, v)
    return v if v in REGION_NAMES else 'UNK'


# States each RTO's footprint touches. An RTO flag only counts where the utility serves
# a state the RTO covers (EIA flags can reflect market activity outside a utility's territory).
RTO_STATES = {
    'CAISO': {'CA', 'NV'}, 'ERCOT': {'TX'}, 'NYISO': {'NY'},
    'ISONE': {'CT', 'ME', 'MA', 'NH', 'RI', 'VT'},
    'PJM': {'DE', 'IL', 'IN', 'KY', 'MD', 'MI', 'NJ', 'NC', 'OH', 'PA', 'TN', 'VA', 'WV', 'DC'},
    'MISO': {'AR', 'IL', 'IN', 'IA', 'KY', 'LA', 'MI', 'MN', 'MS', 'MO', 'MT', 'ND', 'SD', 'TX', 'WI'},
    'SPP': {'AR', 'IA', 'KS', 'LA', 'MN', 'MO', 'MT', 'NE', 'NM', 'ND', 'OK', 'SD', 'TX', 'WY', 'CO', 'UT', 'AZ'}}
FIPS_STATE = {v: k for k, v in STATE_FIPS.items()}
dropped_flags = []
member = {}  # uid -> set of op keys, e.g. 'ERCOT' or 'NR:SERC'
for uid, r in ulong.iterrows():
    sts = {FIPS_STATE[c[:2]] for c in terr.get(uid, ())} or {r['state']}
    ops = set()
    for k in RTOS:
        if r[k] == 'Y':
            if sts & RTO_STATES[k]:
                ops.add(k)
            else:
                dropped_flags.append((r['name'], k))
    if r['Other'] == 'Y' or not ops:
        ops.add('NR:' + region_of(r['nerc']))
    member[uid] = ops

# county -> long-form members, used to estimate short-form utilities
county_ops = collections.defaultdict(collections.Counter)
state_ops = collections.defaultdict(collections.Counter)
for uid, ops in member.items():
    for c in terr.get(uid, ()):
        for o in ops:
            county_ops[c][o] += 1
            state_ops[c[:2]][o] += 1

estimated = set()
all_uids = set(terr) | set(ulong.index)
for uid in all_uids:
    if uid in member:
        continue
    cnt = collections.Counter()
    for c in terr.get(uid, ()):
        cnt.update(county_ops.get(c, {}))
    if not cnt:
        for c in terr.get(uid, ()):
            cnt.update(state_ops.get(c[:2], {}))
    if not cnt:
        continue
    top = max(cnt.values())
    member[uid] = {o for o, v in cnt.items() if v == top}
    estimated.add(uid)


# ---------- balancing authorities (EIA-861 Sales to Ultimate Customers + BA list) ----------
BARC = json.load(open(ROOT / 'data' / 'ba_rc.json', encoding='utf-8'))
BA_TO_RTO = {'CISO': 'CAISO', 'ERCO': 'ERCOT', 'MISO': 'MISO', 'PJM': 'PJM', 'NYIS': 'NYISO', 'ISNE': 'ISONE',
             'SWPP': 'SPP'}
for b_ in BARC.get('joined_spp_2026', []):
    BA_TO_RTO[b_] = 'SPP'
EXTRA_RC = {'NBSO': 'NBPC', 'AMPL': 'NONE', 'CEA': 'NONE', 'HECO': 'NONE', 'AKX': 'NONE', 'HIX': 'NONE'}
RC_NAMES = dict(BARC['rc_names'], NBPC='New Brunswick Power', NONE='No NERC Reliability Coordinator (Alaska & Hawaii)')
bal = pd.read_excel(BAF, dtype=str).fillna('')
BA_NAME = {'AKX': 'Isolated Alaska systems (no balancing authority reported)',
           'HIX': 'Other Hawaii island systems (no balancing authority reported)'}
for r in bal.itertuples(index=False):
    BA_NAME.setdefault(r[2], r[4])
sales = pd.read_excel(SALES, sheet_name='States', header=2, dtype=str).fillna('')
sales.columns = ['year', 'uid', 'name', 'part', 'stype', 'dtype', 'state', 'own', 'ba'] + [f'c{i}' for i in range(15)]
sales = sales[sales.stype.isin(['Bundled', 'Delivery']) & ~sales.ba.isin(['', 'NA'])]


def num(x):
    try:
        return float(x)
    except ValueError:
        return 0.0


sb = collections.defaultdict(lambda: collections.defaultdict(set))  # uid -> state -> {BA}
customers = collections.Counter()
for r in sales.itertuples(index=False):
    sb[r.uid][r.state].add(r.ba)
    customers[r.uid] += num(r.c14)

# county -> BA counts from utilities whose BA is reported, used to estimate the rest
county_ba = collections.defaultdict(collections.Counter)
for uid, states in sb.items():
    for c in terr.get(uid, ()):
        for b_ in states.get(FIPS_STATE[c[:2]], ()):
            county_ba[c][b_] += 1

state_ba = collections.defaultdict(collections.Counter)
for c_, cnt_ in county_ba.items():
    state_ba[FIPS_STATE[c_[:2]]].update(cnt_)
ba_est = {}  # uid -> 'all' | 'partial'
for uid in set(terr):
    states_needed = {FIPS_STATE[c[:2]] for c in terr[uid]}
    have = sb.get(uid, {})
    missing = [st for st in states_needed if not have.get(st)]
    if not missing:
        continue
    known = set().union(*have.values()) if have else set()
    for st in missing:
        if len(known) == 1:  # same utility, one BA elsewhere: assume the same
            sb[uid][st] = set(known)
            continue
        cnt = collections.Counter()
        for c in terr[uid]:
            if FIPS_STATE[c[:2]] == st:
                cnt.update(county_ba.get(c, {}))
        if not cnt:  # no neighbor with a reported BA: use the state's most common BA
            cnt = state_ba.get(st, collections.Counter()) if st not in ('AK', 'HI') else collections.Counter()
        if cnt:
            top = max(cnt.values())
            sb[uid][st] = {b_ for b_, v in cnt.items() if v == top}
        elif st in ('AK', 'HI'):
            sb[uid][st] = {st + 'X'}  # isolated system, no balancing authority reported
    ba_est[uid] = 'all' if not have else 'partial'


def op_of_ba(b_):
    return BA_TO_RTO.get(b_) or 'BA:' + b_


def rc_of_ba(b_):
    return BARC['ba_rc'].get(b_) or EXTRA_RC.get(b_) or 'UNK'


def guess_owner(name):
    n = name.lower()
    if re.search(r'co-?op|cooperative|\bemc\b|\brec\b|electric membership|electric assn|power assn|rural electric', n):
        return 'Cooperative'
    if re.search(r'^(city|town|village|borough|township) of|municipal|utilities comm|utility comm|board of public|public works|light (and|&) power|light & water|power board|public utilit|plant board|city light|electric dept|light dept|electric system|water (and|&) light', n):
        return 'Municipal'
    if re.search(r'\bpud\b|public utility district|power district|irrigation district|authority', n):
        return 'Political Subdivision'
    return ''


# ---------- NERC registry name matching ----------
ncr = pd.read_excel(NCR, sheet_name=0, header=3, dtype=str)
ncr = ncr[ncr['NCR ID'].fillna('').str.startswith('NCR')]
asof = 'November 3, 2026'
try:
    hdr = pd.read_excel(NCR, sheet_name=0, header=None, nrows=3, dtype=str)
    m = re.search(r'as of (.+)$', str(hdr.iloc[2, 0]))
    asof = m.group(1).strip() if m else asof
except Exception:
    pass
FN_COLS = ['BA', 'DP', 'GO Category 1', 'GO Category 2', 'GOP Category 1', 'GOP Category 2', 'PCPA', 'RC', 'RP',
           'RSG', 'TO', 'TOP', 'TP', 'TSP']
FN_LABEL = {'BA': 'BA', 'DP': 'DP', 'GO Category 1': 'GO', 'GO Category 2': 'GO (Cat. 2)', 'GOP Category 1': 'GOP',
            'GOP Category 2': 'GOP (Cat. 2)', 'PCPA': 'PC/PA', 'RC': 'RC', 'RP': 'RP', 'RSG': 'RSG', 'TO': 'TO',
            'TOP': 'TOP', 'TP': 'TP', 'TSP': 'TSP'}
ABBR = {'coop': 'cooperative', 'co op': 'cooperative', 'elec': 'electric', 'el': 'electric', 'pwr': 'power',
        'assn': 'association', 'comm': 'commission', 'util': 'utilities', 'utils': 'utilities', 'mun': 'municipal',
        'dept': 'department', 'pub': 'public', 'svc': 'service', 'svcs': 'services', 'mgmt': 'management',
        'auth': 'authority', 'dist': 'district', 'gen': 'generation', 'trans': 'transmission', 'mem': 'membership',
        'corp': '', 'corporation': '', 'inc': '', 'llc': '', 'lp': '', 'co': '', 'company': '', 'the': '',
        'ltd': '', 'incorporated': ''}


def nkey(s):
    s = s.lower().replace('&', ' and ')
    s = re.sub(r'\(.*?\)', ' ', s)
    s = re.sub(r'\bco[\s-]+op\b', 'coop', s)
    toks = re.findall(r'[a-z0-9]+', s)
    out = []
    for tk in toks:
        tk = ABBR.get(tk, tk)
        if tk:
            out.append(tk)
    return ' '.join(out)


reg = {}
reg_dupe = set()
fn_pos = {c: ncr.columns.get_loc(c) for c in FN_COLS}
for r in ncr.itertuples(index=False):
    rid, nm, region = r[0], r[1], r[3]
    fns = [FN_LABEL[c] for c, p in fn_pos.items() if isinstance(r[p], str) and r[p].strip()]
    parts = [nm]
    mm = re.split(r'\bd/?b/?a\b|\bdoing business as\b', nm, flags=re.I)
    if len(mm) > 1:
        parts += [p for p in mm if p.strip()]
    for p in parts:
        k = nkey(p)
        if not k:
            continue
        e = reg.setdefault(k, {'ids': set(), 'names': set(), 'fn': set(), 're': set()})
        e['ids'].add(rid); e['names'].add(nm); e['fn'].update(fns); e['re'].add(str(region))


def ekey(name):
    return nkey(re.sub(r'\s*-\s*\([A-Z]{2}\)\s*$', '', name))


# EIA region label -> NERC Regional Entity labels used in the registry
EIA_TO_RE = {'SERC': {'SERC'}, 'FRCC': {'SERC'}, 'RFC': {'RF'}, 'MRO': {'MRO'}, 'NPCC': {'NPCC'},
             'TRE': {'Texas RE'}, 'WECC': {'WECC'}, 'SPP': {'MRO', 'WECC', 'SERC'}}
STATE_RE = {}
for st_, res_ in {'WECC': 'WA OR CA NV ID UT AZ MT WY CO NM TX SD NE AK HI',
                  'MRO': 'ND SD NE KS OK MN IA WI MI MO AR LA NM TX MT IL',
                  'RF': 'PA NJ MD DE DC OH IN MI WV VA IL KY TN WI',
                  'NPCC': 'NY CT ME MA NH RI VT',
                  'SERC': 'AL GA FL SC NC TN MS KY VA MO IL AR LA TX OK IA',
                  'Texas RE': 'TX'}.items():
    for x in res_.split():
        STATE_RE.setdefault(x, set()).add(st_)
ekey_count = collections.Counter(ekey(n) for n in set(ulong.name) | set(names_from_terr.values()))


def ncr_for(name, region=None, states=()):
    k = ekey(name)
    e = reg.get(k)
    if not e or len(e['names']) > 1 or ekey_count[k] > 1:
        return None
    allowed = EIA_TO_RE.get(region) if region and region != 'UNK' else None
    if allowed is None and states:
        allowed = set().union(*(STATE_RE.get(x, set()) for x in states))
    if allowed and not (allowed & e['re']):
        return None
    order = ['BA', 'RC', 'PC/PA', 'TOP', 'TO', 'TP', 'TSP', 'RP', 'RSG', 'GOP', 'GOP (Cat. 2)', 'GO', 'GO (Cat. 2)', 'DP']
    return {'id': sorted(e['ids']), 'name': next(iter(e['names'])),
            'fn': [f for f in order if f in e['fn']], 're': sorted(e['re'])}


# ---------- assemble ----------
fips_list = sorted({c for s_ in terr.values() for c in s_})
fidx = {f: i for i, f in enumerate(fips_list)}
utils = []
ncr_hits = 0
for uid in sorted(set(terr) | set(ulong.index), key=lambda x: int(x)):
    states = sb.get(uid, {})
    bas = sorted(set().union(*states.values())) if states else []
    if uid in ulong.index:
        r = ulong.loc[uid]
        own, name, region = r['own'], r['name'], region_of(r['nerc'])
        if own in EXCLUDE_NO_TERR and uid not in terr:
            continue
        roles = ''.join(c for c, col in (('G', 'gen'), ('T', 'tx'), ('D', 'dist')) if r[col] == 'Y')
        own_est = False
        flags = sorted(o for o in member.get(uid, ()) if not o.startswith('NR:'))
    else:
        name = names_from_terr.get(uid, '')
        own = guess_owner(name)
        own_est = True
        region, roles, flags = '', '', []
    if bas:
        p = sorted({op_of_ba(b_) for b_ in bas})
    elif uid in terr:
        continue  # no BA could be reported or estimated (should not happen)
    else:  # no retail territory (e.g. G&T co-ops, transmission companies): fall back to reported RTO flags
        p = flags or ['NR:none']
    joined = name in BARC.get('joined_spp_2026_utilities', []) or any(b_ in BARC.get('joined_spp_2026', []) for b_ in bas)
    if name in BARC.get('joined_spp_2026_utilities', []):
        p = sorted((set(p) - {'NR:none'}) | {'SPP'})
    rec = {'i': int(uid), 'n': name, 'o': OWN_SHORT.get(own, own) or 'Not reported', 'p': p,
           'c': sorted(fidx[c] for c in terr.get(uid, ()))}
    if states:
        rec['s'] = {st: sorted(v) for st, v in sorted(states.items())}
    if flags and set(flags) != {BA_TO_RTO.get(b_) for b_ in bas if b_ in BA_TO_RTO}:
        rec['f'] = flags  # RTO market participation as reported, where it differs from the BA-based placement
    if joined:  # 2 = named joiner (all territory moves to SPP); 1 = joined through its WACM balancing area only
        rec['j'] = 2 if name in BARC.get('joined_spp_2026_utilities', []) else 1
    if customers.get(uid):
        rec['k'] = int(customers[uid])
    if own_est:
        rec['oe'] = 1
    if uid in ba_est:
        rec['e'] = 1 if ba_est[uid] == 'all' else 2
    if region:
        rec['g'] = REGION_NAMES[region]
    if roles:
        rec['r'] = roles
    nr = ncr_for(name, region, sorted({FIPS_STATE[c[:2]] for c in terr.get(uid, ())}))
    if nr:
        rec['x'] = nr
        ncr_hits += 1
    utils.append(rec)

used_bas = sorted({b_ for x in utils for v in x.get('s', {}).values() for b_ in v})
bas_meta = {b_: {'n': BA_NAME.get(b_, b_), 'rc': rc_of_ba(b_)} for b_ in used_bas}
for b_, note in BARC.get('ba_notes', {}).items():
    if b_ in bas_meta:
        bas_meta[b_]['note'] = note
for b_ in BARC.get('joined_spp_2026', []):
    if b_ in bas_meta:
        bas_meta[b_]['rto2026'] = 'SPP'
rcs = {}
for b_, m_ in bas_meta.items():
    if b_ in BA_TO_RTO:
        continue
    rcs.setdefault(m_['rc'], []).append(b_)
rc_list = [{'k': k, 'n': RC_NAMES.get(k, 'Reliability Coordinator not identified'), 'bas': sorted(v)}
           for k, v in rcs.items()]
ops = [{'k': k, 'n': RTO_NAMES[k], 't': 'rto'} for k in RTOS]
ops.append({'k': 'NR', 'n': 'Not in an RTO', 't': 'group'})

n_est = sum(1 for x in utils if x.get('e') == 1)
data = {'meta': {'year': year, 'ncr_asof': asof, 'built': datetime.date.today().isoformat(),
                 'n_utils': len(utils), 'n_est': n_est, 'n_est_partial': sum(1 for x in utils if x.get('e') == 2),
                 'n_ncr': ncr_hits, 'n_flagdiff': sum(1 for x in utils if x.get('f')),
                 'barc_src': BARC['_source']},
        'ops': ops, 'rcs': rc_list, 'bas': bas_meta, 'fips': fips_list, 'u': utils}
json.dump(data, open(OUT, 'w'), separators=(',', ':'))

print('utilities', len(utils), 'BA estimated (all/partial)', n_est, data['meta']['n_est_partial'], 'ncr matches', ncr_hits)
print('counties matched', len(fips_list), 'unmatched names', sum(unmatched.values()))
print('RTO flag differs from BA placement', data['meta']['n_flagdiff'])
print('op counts', collections.Counter(o for x in utils for o in x['p'] if not o.startswith('BA:')).most_common())
print('non-RTO BAs', collections.Counter(o for x in utils for o in x['p'] if o.startswith('BA:')).most_common())
print('RCs', [(r['k'], r['n'], r['bas']) for r in rc_list])
print('BAs w/o name', [b_ for b_ in used_bas if b_ not in BA_NAME])
