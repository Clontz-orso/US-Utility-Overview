# Data notes

How the map's dataset is put together, what is reported versus estimated, and the format of
`data/grid-data.json`.

## Sources

| Source | Used for | Refresh cadence |
|---|---|---|
| [EIA-861](https://www.eia.gov/electricity/data/eia861/) Utility Data | Ownership, NERC region, G/T/D activities, reported RTO participation | Yearly |
| EIA-861 Service Territory | Counties each utility serves | Yearly |
| EIA-861 Sales to Ultimate Customers | Balancing authority and retail customers by utility and state (long-form filers) | Yearly |
| EIA-861 Short Form | Ownership, balancing authority and retail customers for short-form filers | Yearly |
| EIA-861 Frame | Ownership fallback when neither form gives one (not needed for 2025) | Yearly |
| EIA-861 Balancing Authority | BA names | Yearly |
| NERC Compliance Registry matrix | Registered reliability functions (BA, TOP, TO, DP, ...) | NERC updates it often; refresh when convenient |
| NERC BA to Reliability Coordinator mapping | Which RC oversees each BA (each RTO is its own RC, except CAISO, under RC West) | When NERC publishes a new mapping |
| [us-atlas](https://github.com/topojson/us-atlas) `counties-10m` | County shapes (Census cartographic boundaries) | Rarely |

EIA publishes each year's final EIA-861 data the following year, so the map always lags reality.
Known changes since the EIA data year (currently SPP's April 1, 2026 western RTO expansion) are
applied by hand from `data/ba_rc.json` and marked "joined 2026" on the page.

## How utilities are placed

1. **By balancing authority, per state.** A utility goes where EIA says its load is balanced. A
   utility in an RTO's balancing area is shown in that RTO; otherwise it is shown under its BA, and
   the BA under its Reliability Coordinator.
2. **Estimated BAs.** When a utility reports no BA for a state, it takes the BA most neighboring
   utilities in its counties report (`e: 1` all states estimated, `e: 2` some states). Isolated
   Alaska and Hawaii systems with no BA are grouped as `AKX` / `HIX`.
3. **RTO participation can differ from placement.** Some utilities report trading in an RTO
   market whose balancing area their load is not in. That is kept as `f` and noted on their page.
4. **County shading.** A county takes the grid area serving most of its customers, assuming each
   utility's customers are spread evenly across its counties. It is approximate by design.
5. **NERC registrations are matched by normalized name**, only when the match is unique and the
   region is consistent. No match does not mean unregistered.
6. **Reliability Coordinator and Balancing Authority views** (`#by-rc`, `#by-ba`) cover the whole
   country, RTO areas included. A county takes the RC or BA serving most of its customers, weighted
   the same way as the operator view. Counts in their lists (utilities, counties, states) include
   every utility reporting load in that area, so neighboring areas share some counties. In the BA
   view colors are assigned so that neighboring BAs never share one; they carry no other meaning.

## `data/grid-data.json` format

Formatted one record per line so a data refresh produces a readable diff. The build minifies it.

### `meta`
| Key | Meaning |
|---|---|
| `year` | EIA-861 data year |
| `ncr_asof` | Date on the NERC Compliance Registry file |
| `built` | Date the dataset was generated |
| `n_utils`, `n_est`, `n_est_partial`, `n_ncr`, `n_flagdiff` | Counts shown in "About the data" |
| `barc_src` | Citation for the BA to RC mapping |

### `ops[]`: top-level operators
`k` key (`CAISO`, `ERCOT`, ...; `NR` = not in an RTO), `n` name, `t` `rto` or `group`,
`kc` retail customers in that RTO (the sum of its balancing authorities' `k`, including 2026 joiners).

### `rcs[]`: Reliability Coordinators
`k` key, `n` name, `bas` list of BA codes it oversees (RTO BAs included), `s` short name
(from `data/display.json`), `rto` the RTO key when the RC is that RTO (`MISO`, `PJM`, `NYISO`,
`ISONE`, `ERCOT`, `SPP`). CAISO's BA is under `RCW` (RC West); WAPA Rocky Mountain, which joined
SPP's RTO in 2026, stays under `SPPW`.

### `bas{code}`: balancing authorities
`n` registered name (EIA), `s` short display name (`data/display.json`, else `n`), `rc` RC key
(`NONE` for Alaska/Hawaii, `UNK` if not mapped), `reg` home-page list: `AKHI` when `rc` is `NONE`,
`W` under RC West or SPP West, otherwise `E`; `k` retail customers reported in that BA (all
Bundled and Delivery rows in Sales to Ultimate Customers plus Short Form rows); optional `m` map
label, `note`, `rto2026` (RTO it joined in 2026).

### `fips[]`
Sorted county FIPS codes. Utilities refer to counties by index into this list.

### `u[]`: utilities
| Key | Meaning |
|---|---|
| `i` | EIA utility ID |
| `n` | Name as reported to EIA |
| `o` | Ownership type |
| `p` | Placements: RTO key, `BA:<code>`, or `NR:none` (wholesale-only, no retail territory) |
| `c` | County indexes into `fips` |
| `s` | `{state: [BA codes]}` |
| `k` | Retail customers |
| `sf` | 1 = EIA short-form filer (ownership, BA and customers come from the Short Form) |
| `g` | NERC region (long-form filers) |
| `r` | Activities: `G` generation, `T` transmission, `D` distribution |
| `f` | RTO markets reported, where different from the BA-based placement |
| `e` | BA estimated: 1 all states, 2 some states |
| `j` | Joined SPP in 2026: 2 named participant, 1 via the WACM balancing area |
| `x` | NERC registry match: `id[]`, `name`, `fn[]` functions, `re[]` Regional Entities |

## Downloads

Built by `scripts/build_downloads.py` and published at
`https://clontz-orso.github.io/US-Utility-Overview/downloads/`. CSVs are UTF-8 with a byte-order
mark (so Excel reads accented names correctly); lists inside a cell are separated by `;`.

### `utilities.csv` (one row per utility)

| Column | Meaning |
|---|---|
| `eia_utility_id`, `name` | EIA utility ID and name |
| `ownership` | Ownership type |
| `states` | States where it reports serving counties |
| `grid_operator` | Where the map places it: RTO name, `BA short name (code)`, or wholesale-only |
| `rto` | RTOs whose balancing areas its load is in (including 2026 SPP joiners) |
| `balancing_authorities` | BA codes its load is in |
| `balancing_authority_by_state` | `ST:BA` pairs; `+` joins several BAs in one state |
| `reliability_coordinators` | RCs over its balancing authorities, RTO areas included |
| `retail_customers`, `county_count` | As reported to EIA; counties it serves |
| `nerc_region`, `activities` | Long-form filers only; activities are `G`, `T`, `D` |
| `eia_short_form` | `Y` if it files EIA's short form |
| `ba_estimated` | `no`, `all states` or `some states` |
| `rto_markets_reported` | RTO markets reported where they differ from the BA-based placement |
| `joined_spp_2026` | `Y` if it moved into SPP on April 1, 2026 |
| `nerc_registry_ids`, `nerc_registered_name`, `nerc_functions` | NERC Compliance Registry name match, if any |
| `map_url` | Link to the utility on the map |

### `utility_counties.csv` (one row per utility and county)
`eia_utility_id`, `utility_name`, `state`, `county_fips`, `county_name`.

### `balancing_authorities.csv` (one row per BA)
`ba_code`, `name`, `short_name`, `rto` (if the BA is an RTO's or joined one), `reliability_coordinator_code`
and `reliability_coordinator`, `region` (East, West, Alaska & Hawaii), `retail_customers`,
`utility_count` (utilities reporting load in it), `county_count` (counties where those utilities
serve in it), `note`, `map_url` (the RTO's page for RTO BAs).

### `reliability_coordinators.csv` (one row per Reliability Coordinator)
`rc_code`, `name`, `short_name`, `rto` (if the RC is an RTO), `balancing_authorities` (codes),
`ba_count`, `retail_customers` (sum over its BAs), `utility_count`, `county_count`, `states`,
`map_url`. Sorted by customers. `NONE` is Alaska and Hawaii, which have no NERC RC.

### `grid-data.json`
A copy of `data/grid-data.json`, in the format below.

## Hand-maintained files

### `data/ba_rc.json`

| Key | What to update it for |
|---|---|
| `rc_names` | A new Reliability Coordinator |
| `ba_rc` | NERC publishes a new BA to RC mapping, or a BA is created, merged or retired |
| `ba_notes` | A short note shown on a BA's page (mergers, partial moves) |
| `joined_spp_2026`, `joined_spp_2026_utilities` | RTO membership changes newer than EIA's data year. Remove once EIA's data catches up |
| `_source`, `_source_2026` | Citations for the above |

### `data/display.json`

| Key | What it controls |
|---|---|
| `ba_short` | BA name in lists and titles, where EIA's registered name is long or unclear |
| `ba_map_label` | Label drawn on the national map. Only listed BAs get one, and only the 16 largest by customers are drawn |
| `rc_short` | Reliability Coordinator name in lists, chips and map labels |

Edit either file, then rebuild with `scripts/build_data.py` to update the dataset. Changes to
`ba_rc.json` should cite a public source in the pull request.

### `data/sources.json`

Written by `scripts/build_data.py`: the EIA data year, NERC registry date, build date and SHA-256
checksums of every raw file used. The raw files are not committed.
