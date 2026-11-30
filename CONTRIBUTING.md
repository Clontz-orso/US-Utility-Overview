# Contributing

Thanks for helping keep this map accurate. Most useful contributions are corrections, not code.

## Report a data problem

Use the [data correction form](https://github.com/Clontz-orso/US-Utility-Overview/issues/new?template=data-correction.yml).
Please include:

- the utility or balancing authority (the EIA utility ID helps: it's in the page's address bar
  when you have that utility open),
- what the map shows and what you believe is right,
- a public source: the utility's website, a tariff, a state commission filing, an RTO membership
  list, or a NERC/EIA document.

Many differences come from the source data itself, or from EIA's data year lagging reality. Those
are still worth reporting: they get labeled and noted even when the map keeps matching the source.
See [docs/MAINTAINING.md](docs/MAINTAINING.md#handling-a-data-correction) for how they are triaged.

## Report a bug or suggest an improvement

Use the [bug report](https://github.com/Clontz-orso/US-Utility-Overview/issues/new?template=bug.yml)
form, or open a discussion in an issue first for anything larger than a small fix. Check
[docs/ROADMAP.md](docs/ROADMAP.md), including "Not planned", before proposing a feature.

## Pull requests

1. Fork, branch from `main`, keep the change focused.
2. Run the checks and build locally:
   ```sh
   npm ci
   python scripts/check_data.py
   python scripts/build_html.py
   python scripts/build_downloads.py
   python scripts/check_page.py
   python -m http.server 8000 --directory dist
   ```
3. Changes to `data/ba_rc.json` or `data/grid-data.json` must cite a public source in the PR.
4. Don't commit `dist/`, `raw/` or `node_modules/`. GitHub Actions builds the site.

The page has no build tooling on purpose: `site/template.html` is plain HTML, CSS and JavaScript.
Keep it that way, and keep the page free of outside network requests.

## Conduct

Be kind and assume good faith. Utility staff, researchers, students and the curious are all welcome.
