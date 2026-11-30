# Changelog

Data releases and notable changes to the published map.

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
