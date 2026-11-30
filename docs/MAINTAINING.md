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

1. Download the new EIA-861 ZIP (`f861YYYY.zip`) from https://www.eia.gov/electricity/data/eia861/
   and the current NERC Compliance Registry matrix (Excel) from NERC's registration pages. Put
   them in `raw/` (git-ignored). Don't unzip or rename anything.
2. Set up once: `npm ci`, `python -m venv .venv`, activate it, `pip install -r requirements.txt`.
3. **Before changing any code**, if you still have the previous release's files, confirm the
   pipeline reproduces what is published (their checksums are in `data/sources.json`):
   `python scripts/build_data.py --eia raw/f861<last year>.zip --ncr raw/<old ncr>.xlsx --check`
4. Build the new year: `python scripts/build_data.py --eia raw/f861YYYY.zip --ncr raw/<ncr>.xlsx`.
   This rewrites `data/grid-data.json` and `data/sources.json`.
5. Read what it prints and act on it:
   - **unmatched county names**: add a rule to `match_county`;
   - **BAs without a name or Reliability Coordinator**: add them to `data/ba_rc.json`;
   - **new BAs**: consider a short name and map label in `data/display.json`;
   - **estimated counts** that jumped compared with the last release: look at a few by hand;
   - if EIA renamed a file, the script stops and names the file it could not find.
6. `python scripts/check_data.py`, `python scripts/build_html.py`, and read `git diff --stat data/`.
7. Remove any `joined_*` overrides in `data/ba_rc.json` that EIA's new year now reflects, and
   rebuild.
8. Redraw the social preview image: `npm install` (once, for the dev dependency), then
   `node scripts/make_og_image.mjs`. Commit `site/og.png`.
9. Spot-check the page: a large IOU, a small municipal, an Alaska system, a 2026 SPP joiner, and a
   county on an RTO border.
10. In `CITATION.cff`, set `version` to `data-<year>`, `date-released` to today, and the EIA year and
    NERC date in `references`.
11. Open a pull request titled `Data: EIA-861 <year>`, add a `CHANGELOG.md` entry with headline
    counts, merge, and confirm the deploy.
12. Tag the release: `git tag data-<year>` and `git push origin data-<year>`. The release workflow
    publishes a GitHub release with the CSV and JSON files. Its notes (data year, NERC date,
    counts, file checksums, then the top changelog entry) come from `scripts/release_notes.py`;
    preview them with `python scripts/release_notes.py data-<year>`.

## Changing the build code

Any change to `scripts/build_data.py` that is not meant to change the data must pass `--check`
against the current inputs (step 3 above). If it is meant to change the data, say in the pull
request what moved and why, with a few examples.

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

Every merge to `main` deploys. Data releases are tagged `data-<EIA year>` (step 12 above), so
earlier versions of the page and data can be rebuilt and cited. Corrections within a data year
can be tagged `data-<year>.1`, `data-<year>.2`, ...
