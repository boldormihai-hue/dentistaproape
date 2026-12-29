# Dentist Aproape – relansare
Build: `python src/build.py` from repository's relaunch directory. The generated folder `site/` contains the publishable site only. `node src/test.js` validates filters and partner navigation. Do not copy raw recovery files or private inquiry/analytics directories into the public web root.

- `curated.json`: official-source profiles; each records source URL, date and documented facts.
- `legacy.json`: original URL manifest; unsourced pages are noindex and omitted from directory.
- `import_osm.py`: review-only candidate import from OpenStreetMap. ODbL attribution preserved; not a clinic verification. Do not publish without deduplication / source validation. Does not use Google Places or a paid key.
- Pricing is pilot-only. No online payment or confirmed bookings. Requests contain public clinic URL only, in nonpublic hosting directory. Do not collect patient data.
- `metric.php` counts anonymous aggregate events; not unique users, not conversion attribution. Requests & counters are stored outside public_html by PHP. Check and clean old files routinely.
- Deployment: package contents of site/ at ZIP root. Keep original backup. Test PHP separately on hosting.

## OpenStreetMap section
The map directory uses a separate, deduplicated extract of 579 public mapped objects in 12 broad urban areas, not clinic-confirmed records. `osm_map.json` is published separately under Open Database License 1.0, with © OpenStreetMap contributors attribution and original object links. It is not merged into the official clinic database. Optional location calculation happens locally in browser after permission; displayed distance is straight-line, not travel time. `node src/test-map.js` validates data filtering and simulated permission/radius behavior. The user-facing section is `/harta.html`.

## Competitive improvements
Source-linked service metadata and clinic-published tariff links; local service pages require at least three documented matches. No copied competitor dataset, invented ratings or automatic CAS claims. The optional Leaflet 1.9.4 map loads CDN assets using SRI only after a click. OSM tile usage is best effort and must follow the OSM Foundation tile policy; no background prefetch. The map list functions without external tiles.

## National CNAS snapshot
Data source: https://data.gov.ro/dataset/lista-furnizori/resource/308000ab-0215-4c2a-b4c7-5ab718842437 (CNAS, Contracte STOM 31.03.2026.xls), CC BY 4.0. Extracted 3,698 distinct provider/CAS combinations in 42 jurisdictions. Do not treat it as current status, confirmed working addresses or unique clinic locations; the source has none of those fields. Only names and normalized CAS jurisdictions are published. One exact, independently identified legal-entity match is linked to an existing profile, not to a confirmed point of care. The original source includes tax and contract identifiers; do not copy them into the public dataset or repo.

## Editorial verification queue
Run `python src/review_queue.py` to prepare an OSM discovery queue without modifying the curated data or the published site. To add website hints from separate imports, pass `--candidate src/osm_map.json --candidate review/osm-candidates.json --candidate review/osm-missing-candidates.json`. Results are sorted by research priority, and possible matches against existing profiles go to a separate review group. Do not equate candidate records with verified clinics or automatically publish them. The default output is `review/editorial-queue.json`. Tests: `python src/test_review_queue.py`.

## GA4 pilot (consent-first)
`analytics_config.json` holds the public measurement ID and an explicit activation switch. Before enabling, verify the external GA4 stream's Enhanced Measurement is disabled and the site operator has authorized publication of their privacy contact. Build fails closed if either is missing. No Google script is embedded directly. `assets/analytics.js` starts the Google tag only after an affirmative 90-day local preference and only on the home, methodology and B2B pages without query/fragment; no Google tag is loaded in the directory, profiles, forms, CAS or map. Pageviews are manually sent with canonical generic paths, origin-only referrers and advertising signals off. The local aggregate metrics continue for directory interactions. The privacy panel can be opened in the footer and refusal disables tracking and removes first-party analytics cookies. It is not a full-site GA4 count. Check GA4 stream settings and privacy details before enabling and after any configuration change. To verify the setup without generating an actual analytics visit, run `node src/test_analytics.js`.
