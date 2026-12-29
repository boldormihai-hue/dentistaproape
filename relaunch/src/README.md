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
