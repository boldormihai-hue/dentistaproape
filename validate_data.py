import json
from collections import Counter
from pathlib import Path

data = json.loads(Path("dentistaproape/data/dentisti.json").read_text(encoding="utf-8"))
rows = data["dentisti"]
errors = []
for field in ("id", "slug"):
    for value, count in Counter(r.get(field) for r in rows).items():
        if not value or count > 1:
            errors.append(f"Missing or duplicate {field}: {value}")
for r in rows:
    for field in ("nume", "oras", "adresa"):
        if not r.get(field):
            errors.append(f"{r.get('slug')}: missing {field}")
    if not r.get("nr_recenzii") and r.get("rating") is not None:
        errors.append(f"{r.get('slug')}: unverified rating")
print(f"Profiles: {len(rows)}")
for field in ("telefon", "website", "google_maps_url", "lat", "lng"):
    print(f"{field}: {sum(bool(r.get(field)) for r in rows)}/{len(rows)}")
for error in errors:
    print(error)
raise SystemExit(bool(errors))
