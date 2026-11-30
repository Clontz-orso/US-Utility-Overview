# Roadmap

**Goal:** a trustworthy, free public reference for "who runs the grid, and which utilities are in it",
that one maintainer can keep current in a few hours a year.

## Principles

- **Static and self-contained.** One HTML page, no server, no database, no third-party requests,
  no cookies, no analytics. Hosting is free and nothing can break at 2 a.m.
- **Public data, cited.** Every fact traces to EIA, NERC or a named public source. Hand edits
  live in `data/` with a citation, never buried in code.
- **Honest about estimates.** Anything inferred is labeled on the page and explained in
  [DATA.md](DATA.md).
- **Reproducible.** Anyone with the raw files can rebuild the exact published page.
- **Small surface.** Add a feature only if it keeps maintenance flat.

## Phase 0: Foundation (done in the first commit)

- [x] Repository with page template, published dataset and hand-maintained overrides
- [x] Build that reproduces the published page from the committed data (verified byte-identical)
- [x] Consistency checks (`scripts/check_data.py`) on every pull request
- [x] GitHub Pages deploy on every push to `main`
- [x] Data notes, maintenance runbook, contribution guide, issue forms
- [x] Third-party license notices in the repo and in the built page

## Phase 1: Reproducible data pipeline (done)

- [x] `build_data.py` reads the EIA Short Form and Frame files and emits every field the page
      uses (`ops[].kc`, `bas[].s/.reg/.k`, `u[].sf`); name-based ownership guessing removed
- [x] Fixed a Windows-only bug that dropped Doña Ana County, NM (county shapes read without UTF-8)
- [x] Verified: rebuilding from the 2025 EIA ZIP and the Nov 3, 2026 NERC registry reproduces the
      published dataset byte for byte
- [x] `--check` regression mode; raw-input checksums recorded in `data/sources.json`
- [x] Reads the EIA ZIP (or its extracted folder) directly; no renaming
- [x] Writes the one-record-per-line layout itself; `check_data.py` enforces it
- [x] BA short names, map labels and RC short names moved to `data/display.json`; dead `u.oe`
      template paths removed (page verified unchanged across 18 views)

`RTO_STATES` and the region tables are build logic rather than display text, so they stay in the
script. Move them only if they start needing regular edits.

## Phase 2: Public launch polish

- [x] Turn on GitHub Pages (Settings → Pages → Source: GitHub Actions); live since 2026-11-30
- [x] Open Graph / Twitter card tags, canonical URL, a 1200×630 preview image drawn from the data
      (`scripts/make_og_image.mjs`) and an inline favicon
- [x] "Report a correction" link on every utility, operator and county page, opening the issue
      form with the page's name, ID and deep link filled in
- [x] Downloads published with the site: utilities, utility–county pairs and balancing authorities
      as CSV, plus the JSON; linked from "About the data"; `data-*` tags publish a GitHub release
      with them attached
- [x] `CITATION.cff` (validated against CFF 1.2.0) and a "Cite as" line in "About the data"
- [x] Accessibility and mobile pass: no unnamed controls or unlabelled inputs, ordered headings,
      skip link and keyboard order checked; fixed the page scrolling past the window on desktop,
      a half-empty map on phones, map labels too small to read (a CSS rule overrode their size, so
      they also grew when zooming), and phones staying scrolled down after picking a utility
- [x] `scripts/check_page.py` in CI: the page loads nothing from other sites and every file it
      links to on its own site was built
- [ ] Optional: custom domain (owner's call)

## Phase 3: Sustain

- [ ] Annual EIA-861 refresh following [MAINTAINING.md](MAINTAINING.md); tag `data-<year>`
- [ ] Track post-data-year changes (RTO membership, BA mergers, new RC mappings) in
      `data/ba_rc.json`, and drop each override when EIA catches up
- [ ] Monthly grouped Dependabot updates for GitHub Actions only (the JS libraries are stable;
      update them yearly by hand)
- [ ] Short "what changed" note per data release in `CHANGELOG.md`

## Done since launch

- [x] "Color the map by" Reliability Coordinator or Balancing Authority, with a sortable, filterable
      list of all 14 RCs and 59 BAs (customers, share, utilities, counties, states); RTO pages
      name their RC; `reliability_coordinators.csv` download
- [x] Release notes written from the dataset (`scripts/release_notes.py`)

## Ideas parked for later

Only worth doing if people ask for them and they keep the site static:

- Compare two data years (which utilities moved operators)
- Filter by ownership type or NERC function across the whole map
- Generation, transmission or wholesale-market layers (much larger data, more upkeep)

## Not planned

- Address-level service lookup (EIA data is county-level; this would mislead)
- Rates, outages or real-time grid data
- Accounts, comments or anything needing a server

## Open decisions for the owner

| Decision | Default taken | Notes |
|---|---|---|
| Code license | MIT | Change `LICENSE` if you prefer another |
| Commit raw EIA/NERC files? | No, link and checksum them | EIA is public domain; NERC's redistribution terms are unclear and the files are large |
| Page weight (1.7 MB, about half county shapes) | Keep the single file | Splitting into cached files saves repeat-visit bandwidth but loses the save-and-use-offline page |
| Name | Repo `US-Utility-Overview`, page "U.S. Grid Operator & Utility Map" | Pick one name before announcing it |
| Custom domain | None (`clontz-orso.github.io/US-Utility-Overview`) | |
