# U.S. Grid Operator & Utility Map

**Who runs the grid where you are?** An interactive map that starts with each U.S. grid operator
(the seven ISO/RTOs, plus the balancing authorities that run the grid outside organized markets)
and lets you click down to the electric utilities in its footprint and the counties they serve.

**Live site:** https://clontz-orso.github.io/US-Utility-Overview/

The whole site is a single static HTML page. It makes no outside network calls, sets no cookies
and has no tracking. You can save the page and use it offline.

## What it shows

| Level | What you see |
|---|---|
| Grid operator | ISO/RTOs (CAISO, ERCOT, ISO-NE, MISO, NYISO, PJM, SPP) and, outside them, each Balancing Authority with its Reliability Coordinator |
| Reliability Coordinator, Balancing Authority | The whole country colored by RC (14) or BA (59), each with a sortable list: customers, share, utilities, counties, states |
| Utility | Ownership type, retail customers, states and counties served, balancing authority per state, NERC region, G/T/D activities, NERC-registered functions where a name match was found |
| County | Every utility reporting service there, and which operator each one's load sits in |

Current data: **EIA-861 for 2025** (3,083 utilities), NERC Compliance Registry as of
**November 3, 2026**, and SPP's April 1, 2026 RTO West expansion.

## Sources

- **U.S. Energy Information Administration, [Form EIA-861](https://www.eia.gov/electricity/data/eia861/)**: Utility Data, Service Territory, Sales to Ultimate Customers, Short Form, Frame and Balancing Authority files. Public domain.
- **NERC Compliance Registry matrix** (registered reliability functions by entity).
- **NERC Balancing Authority to Reliability Coordinator mapping** (NERC Real Time Operating Subcommittee), kept by hand in [`data/ba_rc.json`](data/ba_rc.json).
- **County boundaries**: U.S. Census Bureau cartographic boundaries via [us-atlas](https://github.com/topojson/us-atlas).

How each field is derived, and where it is estimated, is in [docs/DATA.md](docs/DATA.md).

> This is an independent reference built from public data. It shows organizational relationships
> for power delivery, not electrical topology, rates or service availability at an address. It is
> not affiliated with EIA, NERC or any grid operator. Check with the utility for anything that matters.

## Download and cite the data

| File | One row per |
|---|---|
| [utilities.csv](https://clontz-orso.github.io/US-Utility-Overview/downloads/utilities.csv) | utility: ownership, grid operator, balancing authority by state, Reliability Coordinator, customers, NERC registration |
| [utility_counties.csv](https://clontz-orso.github.io/US-Utility-Overview/downloads/utility_counties.csv) | utility and county it reports serving (FIPS and name) |
| [balancing_authorities.csv](https://clontz-orso.github.io/US-Utility-Overview/downloads/balancing_authorities.csv) | balancing authority: RTO, Reliability Coordinator, region, customers, utilities, counties |
| [reliability_coordinators.csv](https://clontz-orso.github.io/US-Utility-Overview/downloads/reliability_coordinators.csv) | Reliability Coordinator: its balancing authorities, customers, utilities, counties, states |
| [grid-data.json](https://clontz-orso.github.io/US-Utility-Overview/downloads/grid-data.json) | the full dataset behind the map |

Columns are defined in [docs/DATA.md](docs/DATA.md#downloads). Each data release is also published
as a [GitHub release](https://github.com/Clontz-orso/US-Utility-Overview/releases) with these files
attached. To cite a release, use [CITATION.cff](CITATION.cff) (GitHub's "Cite this repository"
button) and name the data year.

## Found something wrong?

[Open a data correction](https://github.com/Clontz-orso/US-Utility-Overview/issues/new?template=data-correction.yml).
A utility's own website, tariff or regulatory filing is the most useful evidence. Every page of
the map has a "Report a correction" link that opens this form with that page filled in. See
[CONTRIBUTING.md](CONTRIBUTING.md) for how corrections are handled.

## Build it yourself

You need Node.js 20+ and Python 3.10+. Building the page needs no Python packages.

```sh
npm ci                              # d3, topojson-client, us-atlas county shapes
python scripts/check_data.py        # consistency checks on data/grid-data.json
python scripts/build_html.py        # writes dist/index.html and dist/og.png
python scripts/build_downloads.py   # writes dist/downloads/ (CSV, JSON)
python scripts/check_page.py        # page is self-contained; linked files exist
python -m http.server 8000 --directory dist
```

Every push to `main` rebuilds and publishes the site through GitHub Actions
([`.github/workflows/site.yml`](.github/workflows/site.yml)). Pull requests run the same checks
without publishing. Pushing a `data-<year>` tag publishes a GitHub release with the download files
([`.github/workflows/release.yml`](.github/workflows/release.yml)).

Refreshing the data from a new EIA or NERC release is a separate, occasional step that needs
`pip install -r requirements.txt`:

```sh
python scripts/build_data.py --eia path/to/f861YYYY.zip --ncr path/to/nerc_registry.xlsx
```

See [docs/MAINTAINING.md](docs/MAINTAINING.md) for the full checklist.

## Repository layout

```
site/template.html      The page: HTML, CSS and JS, with placeholders for libraries and data
site/og.png             Social preview image (made by scripts/make_og_image.mjs)
data/grid-data.json     The published dataset (one record per line so changes are reviewable)
data/ba_rc.json         Hand-maintained: BA -> Reliability Coordinator, BA notes, 2026 RTO changes
data/display.json       Hand-maintained: short BA and RC names, map labels
data/sources.json       Checksums of the raw files the dataset was built from
scripts/build_data.py   EIA-861 ZIP + NERC registry + data/*.json -> data/grid-data.json
scripts/build_html.py   template + libraries + data -> dist/index.html
scripts/build_downloads.py  data -> dist/downloads/ (CSV and JSON)
scripts/check_data.py   Consistency checks on the dataset, run in CI
scripts/check_page.py   Checks on the built site, run in CI
scripts/release_notes.py    Notes for a tagged data release (run by the release workflow)
scripts/make_og_image.mjs   Redraws site/og.png from the data (needs `npm install`, run by hand)
scripts/jsonfmt.py      The one-record-per-line JSON layout
docs/                   Data notes, maintenance runbook, roadmap
CITATION.cff            How to cite the map and data
```

## License

Code is under the [MIT License](LICENSE). EIA data is in the public domain; NERC material remains
NERC's, used here for reference with attribution. The page bundles d3, topojson-client and
us-atlas (all ISC-licensed); their license texts are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
