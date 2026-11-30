// Draw the social preview image (site/og.png, 1200x630) from the current data, the same way the page
// colors its national view. Rerun after a data refresh and commit the PNG:
//     npm install   (includes the dev dependency @resvg/resvg-js)
//     node scripts/make_og_image.mjs
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import * as d3 from 'd3';

const require = createRequire(import.meta.url);
const topojson = require('topojson-client');
const { Resvg } = require('@resvg/resvg-js');
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = (p) => JSON.parse(readFileSync(path.join(ROOT, p), 'utf8'));

const atlas = read('node_modules/us-atlas/counties-10m.json');
const D = read('data/grid-data.json');

// ---- same county coloring as the page's national view (site/template.html) ----
const OPC = { MISO: '#257de0', SPP: '#f2a600', PJM: '#00b894', ERCOT: '#ec4647', CAISO: '#008a17', NYISO: '#6a4ce2', ISONE: '#ee7fac', NR: '#d4d4d4' };
const STATE_AB = { '01': 'AL', '02': 'AK', '04': 'AZ', '05': 'AR', '06': 'CA', '08': 'CO', '09': 'CT', '10': 'DE', '11': 'DC', '12': 'FL', '13': 'GA', '15': 'HI', '16': 'ID', '17': 'IL', '18': 'IN', '19': 'IA', '20': 'KS', '21': 'KY', '22': 'LA', '23': 'ME', '24': 'MD', '25': 'MA', '26': 'MI', '27': 'MN', '28': 'MS', '29': 'MO', '30': 'MT', '31': 'NE', '32': 'NV', '33': 'NH', '34': 'NJ', '35': 'NM', '36': 'NY', '37': 'NC', '38': 'ND', '39': 'OH', '40': 'OK', '41': 'OR', '42': 'PA', '44': 'RI', '45': 'SC', '46': 'SD', '47': 'TN', '48': 'TX', '49': 'UT', '50': 'VT', '51': 'VA', '53': 'WA', '54': 'WV', '55': 'WI', '56': 'WY' };
const BA_RTO = { CISO: 'CAISO', ERCO: 'ERCOT', MISO: 'MISO', PJM: 'PJM', NYIS: 'NYISO', ISNE: 'ISONE', SWPP: 'SPP' };
for (const [b, m] of Object.entries(D.bas)) if (m.rto2026) BA_RTO[b] = m.rto2026;
const countyUtils = {};
for (const u of D.u) for (const c of u.c) (countyUtils[D.fips[c]] ||= []).push(u);
function areaKeysOf(u, f) {
  if (!u.s) return [];
  const ks = new Set((u.s[STATE_AB[f.slice(0, 2)]] || []).map((b) => BA_RTO[b] || 'BA:' + b));
  if (u.j === 2) ks.add('SPP');
  return [...ks];
}
const countyOp = {};
for (const [f, us] of Object.entries(countyUtils)) {
  const w = {};
  for (const u of us) {
    const ks = areaKeysOf(u, f);
    for (const k of ks) w[k] = (w[k] || 0) + (u.k || 1) / Math.max(1, u.c.length) / ks.length;
  }
  let best = null, bv = -1;
  for (const [k, v] of Object.entries(w)) if (v > bv) { bv = v; best = k; }
  countyOp[f] = best;
}
const fill = (id) => (countyOp[id] ? OPC[countyOp[id]] || OPC.NR : '#f1f2f3');

// ---- map ----
const W = 1200, H = 630;
const nation = topojson.feature(atlas, atlas.objects.nation);
const proj = d3.geoAlbersUsa().fitExtent([[470, 34], [1172, 600]], nation);
const geo = d3.geoPath(proj);
const counties = topojson.feature(atlas, atlas.objects.counties).features.filter((f) => proj(d3.geoCentroid(f)) || geo(f));
const p = (d) => (d ? d.replace(/(\d+\.\d{2})\d+/g, '$1') : '');
const countyPaths = counties.map((f) => `<path d="${p(geo(f))}" fill="${fill(f.id)}"/>`).join('');
const states = p(geo(topojson.mesh(atlas, atlas.objects.states, (a, b) => a !== b)));
const baLines = p(geo(topojson.mesh(atlas, atlas.objects.counties, (a, b) => a !== b && countyOp[a.id] !== countyOp[b.id]
  && (!OPC[countyOp[a.id]] || !OPC[countyOp[b.id]]) && countyOp[a.id] && countyOp[b.id])));

// ---- text and legend ----
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
const F = `font-family="Segoe UI, Helvetica Neue, Arial, sans-serif"`;
const legendItems = [['MISO', 'MISO'], ['SPP', 'SPP'], ['PJM', 'PJM'], ['ERCOT', 'ERCOT'], ['CAISO', 'CAISO'], ['NYISO', 'NYISO'], ['ISONE', 'ISO-NE'], ['NR', 'Outside RTOs']];
const legend = legendItems.map(([k, t], i) => {
  const x = 56 + (i % 2) * 170, y = 404 + Math.floor(i / 2) * 34;
  return `<rect x="${x}" y="${y - 15}" width="18" height="18" rx="4" fill="${OPC[k]}"/><text x="${x + 28}" y="${y}" ${F} font-size="20" fill="#191919">${esc(t)}</text>`;
}).join('');
const nU = D.meta.n_utils.toLocaleString('en-US');

const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
<rect width="${W}" height="${H}" fill="#ffffff"/>
<g stroke="#ffffff" stroke-width="0.25">${countyPaths}</g>
<path d="${states}" fill="none" stroke="#ffffff" stroke-width="1.1"/>
<path d="${baLines}" fill="none" stroke="#7d858e" stroke-width="0.8"/>
<path d="${p(geo(nation))}" fill="none" stroke="#9aa1a9" stroke-width="0.8"/>
<text x="56" y="86" ${F} font-size="17" font-weight="600" letter-spacing="1.5" fill="#5f6670">U.S. GRID OPERATOR &amp; UTILITY MAP</text>
<text x="54" y="164" ${F} font-size="66" font-weight="700" fill="#191919">Who runs</text>
<text x="54" y="238" ${F} font-size="66" font-weight="700" fill="#191919">the grid?</text>
<text x="56" y="292" ${F} font-size="23" fill="#5f6670">Every ISO/RTO and balancing authority,</text>
<text x="56" y="322" ${F} font-size="23" fill="#5f6670">and the ${nU} electric utilities</text>
<text x="56" y="352" ${F} font-size="23" fill="#5f6670">in their footprints.</text>
${legend}
<text x="56" y="588" ${F} font-size="18" fill="#1b64be" font-weight="600">clontz-orso.github.io/US-Utility-Overview</text>
<text x="1172" y="618" ${F} font-size="13" fill="#5f6670" text-anchor="end">EIA-861 ${D.meta.year} · NERC Compliance Registry ${esc(D.meta.ncr_asof)}</text>
</svg>`;

const png = new Resvg(svg, { fitTo: { mode: 'width', value: W }, font: { loadSystemFonts: true, defaultFontFamily: 'Arial' } }).render().asPng();
writeFileSync(path.join(ROOT, 'site', 'og.png'), png);
console.log(`wrote site/og.png (${png.length.toLocaleString('en-US')} bytes)`);
