# Changelog

Data releases and notable changes to the published map.

## 2026-11-30: downloads, corrections and sharing

- Download the data as CSV (utilities, utility–county pairs, balancing authorities) or JSON from
  "About the data". Tagged data releases publish the same files as a GitHub release.
- Every page has a "Report a correction" link that opens a prefilled GitHub issue.
- Link previews when shared (title, description, map image), a favicon, and a citation file.
- Fixes: the page no longer scrolls past the window on desktop; on phones the map fills its space,
  map labels are readable, and choosing a utility scrolls back up to it.

## 2026-11-30: reproducible data pipeline

- `scripts/build_data.py` now rebuilds the published dataset exactly from the EIA-861 2025 ZIP and
  the NERC registry. No change to what the page shows.
- Display text (BA short names, map labels, RC short names) moved to `data/display.json`.

## 2026-11-29: first public version

- Data: EIA-861 2025 (3,083 utilities, 59 balancing authorities, 3,139 counties); NERC Compliance
  Registry as of November 3, 2026 (243 utilities matched); NERC BA to RC mapping (Feb 2025) with
  SPP's April 1, 2026 RTO West expansion applied.
- 82 utilities have a fully estimated balancing authority and 12 partly estimated; 186 report RTO
  market participation that differs from their BA-based placement.
