# Dentist Aproape – relansare
Build: `python src/build.py` from repository's relaunch directory. The generated folder `site/` contains the publishable site only. `node src/test.js` validates filters and partner navigation. Do not copy raw recovery files or private inquiry/analytics directories into the public web root.

- `curated.json`: official-source profiles; each records source URL, date and documented facts.
- `legacy.json`: original URL manifest; unsourced pages are noindex and omitted from directory.
- `import_osm.py`: review-only candidate import from OpenStreetMap. ODbL attribution preserved; not a clinic verification. Do not publish without deduplication / source validation. Does not use Google Places or a paid key.
- Pricing is pilot-only. No online payment or confirmed bookings. Requests contain public clinic URL only, in nonpublic hosting directory. Do not collect patient data.
- `metric.php` counts anonymous aggregate events; not unique users, not conversion attribution. Requests & counters are stored outside public_html by PHP. Check and clean old files routinely.
- Deployment: package contents of site/ at ZIP root. Keep original backup. Test PHP separately on hosting.
