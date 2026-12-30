"""Read-only public audit, candidate queue and versioned backup. No paid API or deploy."""
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen
import concurrent.futures
import json
import os
import shutil
import unicodedata
import re
import xml.etree.ElementTree as ET

BASE = "https://dentistaproape.com/"
OUT = Path("audit-output")
SNAP = OUT / "public_html"
ASSETS = ["assets/analytics.css", "assets/analytics.js", "assets/cnas-directory.js",
          "assets/map-directory.js", "assets/map-visual.js", "assets/site.css", "assets/site.js",
          "assets/national-directory.js"]
EXTRAS = ["adauga-cabinet.html", "admin.html", "despre.html", "harta.html", "orase.html", "cabinete.html",
          "politica-confidentialitate.html", "politica-de-confidentialitate.html",
          "termeni-si-conditii.html"]
DATA = ["data/dentisti.json", "data/openstreetmap-dentisti.json",
        "data/cnas-furnizori-20260331.json"]

def fetch(path):
    if path.startswith("/") or ".." in Path(path).parts:
        raise ValueError(f"Unsafe snapshot path: {path}")
    request = Request(BASE + path, headers={"User-Agent": "DentistAproape public archive"})
    with urlopen(request, timeout=30) as response:
        if not response.url.startswith(BASE):
            raise ValueError(f"Unexpected redirect: {path}")
        payload = response.read(8 * 1024 * 1024 + 1)
    if len(payload) > 8 * 1024 * 1024:
        raise ValueError(f"Oversize response: {path}")
    target = SNAP / (path or "index.html")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)
    return payload

def norm(value):
    text = unicodedata.normalize("NFKD", str(value or "").casefold())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in text if not unicodedata.combining(c))).strip()

def main():
    OUT.mkdir(exist_ok=True)
    dentists_data = json.loads(fetch(DATA[0]))
    assert dentists_data["schema_version"] == 2, "Directory schema mismatch"
    dentists = dentists_data["dentisti"]
    assert dentists, "Directory empty"
    osm = json.loads(fetch(DATA[1]))
    cnas = json.loads(fetch(DATA[2]))
    sitemap = ET.fromstring(fetch("sitemap.xml"))
    urls = {node.text for node in sitemap.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
    assert BASE in urls, "Homepage absent"
    assert b"Sitemap:" in fetch("robots.txt"), "robots.txt has no sitemap"
    errors = []
    ids, paths, cities = Counter(), Counter(), Counter()
    identities = set()
    counties = Counter(row.get("county") for row in dentists)
    osm_counties = {row.get("county") for row in osm["records"]}
    cas_counties = {row.get("county") for row in cnas["records"]}
    if len(osm_counties) != 42 or osm_counties != cas_counties or set(counties) != osm_counties:
        errors.append("Incomplete national county coverage or inconsistent jurisdiction names")
    if len({row.get("id") for row in osm["records"]}) != len(osm["records"]):
        errors.append("Duplicate OSM object ID")
    if len({row.get("record_id") for row in cnas["records"]}) != len(cnas["records"]):
        errors.append("Missing or duplicate historical CAS record ID")
    for row in dentists:
        rid, name, city, address, path = (row.get(k) for k in ("id","name","city","address","path"))
        ids[rid] += 1
        paths[path] += 1
        cities[city] += 1
        identities.add((norm(name), norm(city)))
        source = urlparse(row.get("source") or "")
        if not all((rid,name,city,address,path,row.get("checked"))) or row.get("source_type") != "official" or source.scheme not in ("https","http") or not source.netloc:
            errors.append(f"Incomplete source record: {rid}")
        if BASE + str(path) not in urls:
            errors.append(f"Missing sitemap path: {rid}")
    for label, counts in [("ID",ids),("path",paths)]:
        errors += [f"Duplicate {label}: {rid}" for rid,n in counts.items() if n > 1]
    queue = []
    seen = set()
    for row in osm["records"]:
        key = (norm(row.get("name")),norm(row.get("city")))
        if not key[0]:
            continue
        duplicate = bool(row.get("official_path") or row.get("possible_overlap")) or key in identities or key in seen
        seen.add(key)
        queue.append({"candidate_id":row.get("id"),"name":row.get("name"),"city":row.get("city"),
                      "address":row.get("address"),"source":row.get("source"),
                      "county":row.get("county"),"osm_checked":row.get("checked"),"status":"matched_official_location" if row.get("official_path") else "possible_duplicate" if duplicate else "needs_official_source",
                      "priority":0 if duplicate else (2 if row.get("address") else 1)})
    queue.sort(key=lambda r:(-r["priority"], str(r["city"]), str(r["name"])))
    (OUT / "verification-queue.json").write_text(json.dumps({"notice":"OSM candidates only; never auto-published or verified. Check identity and source manually.","attribution":osm.get("attribution"),"license":osm.get("license"),"records":queue},ensure_ascii=False,indent=2),encoding="utf-8")
    # Capture only the explicitly public pages, static assets and open public datasets.
    files = sorted({url[len(BASE):] for url in urls if url.startswith(BASE)} | set(ASSETS) | set(EXTRAS)
                   | {f"judete/{norm(c).replace(' ','-')}.html" for c in osm_counties if c}
                   | {f"cas/{norm(c).replace(' ','-')}.html" for c in cas_counties if c})
    def capture(path):
        try:
            fetch(path)
            return None
        except Exception as exc:
            return f"Snapshot failure {path or 'index.html'}: {type(exc).__name__}"
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        errors.extend(item for item in executor.map(capture, files) if item)
    # PHP source is copied from the repository, never downloaded from public HTTP.
    for name in ("metric.php","request.php","profil.php"):
        source = Path("dentistaproape") / name
        if source.is_file():
            shutil.copyfile(source, SNAP / name)
        else:
            errors.append(f"Missing server source: {name}")
    lines = ["# Audit Dentist Aproape",f"- Profiluri documentate: {len(dentists)} (fără limită prestabilită)",
             f"- Localități documentate: {len(cities)}", f"- Jurisdicții acoperite: {len(counties)} / 42", f"- URL-uri sitemap: {len(urls)}",
             f"- Obiective OSM: {len(osm['records'])} (incluzând {sum(bool(r.get('official_path')) for r in osm['records'])} asocieri documentate)",
             f"- Locații cartografice suplimentare, neconfirmate: {sum(not r.get('official_path') for r in osm['records'])}",
             f"- Înregistrări istorice furnizor–CAS: {len(cnas['records'])} (nu locații, nu contracte active confirmate)",
             f"- Candidați OSM cu nume: {len(queue)}",f"- Erori: {len(errors)}",
             "", "## Orașe"] + [f"- {city}: {n}" for city,n in sorted(cities.items(),key=lambda x:str(x[0]))] + ["", "## Erori"] + errors
    summary = "\n".join(lines)+"\n"
    (OUT/"audit.md").write_text(summary,encoding="utf-8")
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"],"a",encoding="utf-8") as file:
            file.write(summary)
    print(summary)
    if errors:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
