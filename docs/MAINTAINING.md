# Maintaining the map

The goal is a resource one person can keep current in a few hours a year. Most of the year
nothing needs doing; the site is static and has no server, database or accounts to look after.

## Routine work

| When | Task | Effort |
|---|---|---|
| As issues arrive | Triage data corrections (see below) | Minutes each |
| When EIA posts a new EIA-861 year | Full data refresh | 2 to 4 hours |
| When NERC posts a new BA to RC mapping, or an RTO gains or loses members | Edit `data/ba_rc.json`, rebuild | Under an hour |
| Every few months, or with the EIA refresh | Refresh the NERC Compliance Registry file | Under an hour |
| Once a year | `npm update`, check the page still renders, bump libraries | Minutes |

## Full data refresh

> Blocked until `scripts/build_data.py` is brought back in sync with the published dataset.
> See "Phase 1" in [ROADMAP.md](ROADMAP.md).

1. Download the new EIA-861 ZIP from https://www.eia.gov/electricity/data/eia861/ and the current
   NERC Compliance Registry matrix (Excel) from NERC's registration pages.
2. Put them in `raw/` (git-ignored): `util.xlsx` (Utility_Data), `terr.xlsx` (Service_Territory),
   `sales.xlsx` (Sales_Ult_Cust), `ba.xlsx` (Balancing_Authority), `ncr.xlsx` (NERC matrix), plus
   the Short Form and Frame files once the script reads them.
3. Set up Python once: `python -m venv .venv`, activate it, `pip install -r requirements.txt`.
4. `npm ci`, then
   `python scripts/build_data.py raw/util.xlsx raw/terr.xlsx raw/ncr.xlsx raw/sales.xlsx raw/ba.xlsx out/data.json`
5. Read what it prints and act on it:
   - **unmatched county names**: add a rule to `match_county`;
   - **BAs without a Reliability Coordinator**: add them to `data/ba_rc.json`;
   - **estimated counts** that jumped compared with the last release: look at a few by hand.
6. Write the result to `data/grid-data.json` in the one-record-per-line format, then
   `python scripts/check_data.py` and `python scripts/build_html.py`.
7. Remove any `joined_*` overrides in `data/ba_rc.json` that EIA's new year now reflects.
8. Spot-check the page: a large IOU, a small municipal, an Alaska system, a 2026 SPP joiner, and a
   county on an RTO border.
9. Open a pull request titled `Data: EIA-861 <year>`, add a `CHANGELOG.md` entry with headline
   counts, merge, and confirm the deploy.

## Handling a data correction

1. **Is it an upstream error?** If EIA or NERC reported it wrong, the fix belongs with them. Label
   the issue `upstream`, tell the reporter, and leave the map matching the source unless it is
   clearly misleading.
2. **Is it a placement or estimation artifact?** (estimated BA, county shading, name match) Label
   it `method`. Fix it in the build logic if it generalizes, otherwise note it.
3. **Is it newer than the data year?** (merger, RTO move, BA change) Label it `post-data-year`.
   Add an override to `data/ba_rc.json` with a public source, or wait for EIA's next release.
4. Close with what changed and in which release.

## Labels

`data-correction`, `upstream`, `method`, `post-data-year`, `bug`, `enhancement`, `good first issue`.

## Releasing

Every merge to `main` deploys. Tag data releases (`data-2025`, `data-2026`, ...) so earlier
versions of the page can be rebuilt and cited.
