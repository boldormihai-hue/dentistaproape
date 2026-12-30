from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlparse
import json,re,xml.etree.ElementTree as ET
root=Path(__file__).resolve().parent.parent/'site';source=root.parent/'src'
errors=[]
class Links(HTMLParser):
    def handle_starttag(self,tag,attrs):
        if tag not in ['a','link','script','form']:return
        for key in ['href','src','action']:
            v=dict(attrs).get(key,'')
            if v.startswith('/') and not v.startswith('//') and not (root/(urlparse(v).path.strip('/') or 'index.html')).is_file():errors.append((str(f),v))
for f in root.rglob('*.html'):p=Links();p.feed(f.read_text())
assert not errors,errors[:25]
legacy=json.loads((source/'legacy.json').read_text())
data=json.loads((root/'data/dentisti.json').read_text())['dentisti']
assert len(data)==len({d['id'] for d in data})==len({d['path'] for d in data})
assert len(data)==len({(d['name'].casefold(),d['city'],d['address'].casefold()) for d in data})
assert len({d['county'] for d in data})==42
assert all((root/d['path']).exists() for d in legacy)
assert all(d['source'].startswith('https://') and d['phone'] and d['address'] and d['status']=='sourced' for d in data)
for d in data:
    s=(root/d['path']).read_text();schema=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',s).group(1))
    assert schema['@type']=='Dentist' and 'aggregateRating' not in schema
for d in data:
    assert all(v.startswith('https://') and k in d['services'] for k,v in d.get('service_sources',{}).items())
    assert not d.get('price_source') or d['price_source'].startswith('https://')
    assert not d.get('hours_note') or d.get('hours_note_source','').startswith('https://')
    assert not d.get('emergency_phone') or len(re.sub(r'[^0-9]','',d['emergency_phone'])) in (10,11,12)
tree=ET.parse(root/'sitemap.xml')
locs=[n.text for n in tree.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
assert len(locs)==len(set(locs))
for url in locs:
    file=root/(urlparse(url).path.strip('/') or 'index.html')
    assert file.exists() and 'content="index,follow"' in file.read_text()
for f in root.glob('orase/*/*.html'):
    assert f.read_text().count('data-clinic ')>=3
assert (root/'tarife.html').is_file()
map_data=json.loads((root/'data/openstreetmap-dentisti.json').read_text()); records=map_data['records']
assert len(records)==len({r['id'] for r in records}) and len({r['city'] for r in records})>=10
assert all(re.fullmatch(r'https://www.openstreetmap.org/(node|way|relation)/[0-9]+',r['source']) and -90<=r['lat']<=90 and -180<=r['lon']<=180 for r in records)
assert 'ODbL' in map_data['license'] or 'odbl' in map_data['license']
cnas=json.loads((root/'data/cnas-furnizori-20260331.json').read_text())
assert cnas['snapshot']=='2026-03-31' and cnas['license']=='CC BY 4.0'
assert len(cnas['records'])==len({(r['name'].casefold(),r['county']) for r in cnas['records']})==3698
assert len({r['county'] for r in cnas['records']})==42
assert all(set(r)<= {'name','county','profile_path','record_id'} for r in cnas['records'])
assert len({r['record_id'] for r in cnas['records']})==len(cnas['records'])
assert all(re.fullmatch(r'cas-[a-f0-9]{16}',r['record_id']) for r in cnas['records'])
for r in cnas['records']:
    if r.get('profile_path'):assert (root/r['profile_path']).exists()
assert 'nu o listă de contracte active astăzi' in (root/'cnas.html').read_text()
assert len(list((root/'cas').glob('*.html')))==42
assert all('Situație istorică' in f.read_text() and 'CC BY 4.0' in f.read_text() for f in (root/'cas').glob('*.html'))
assert len({r['county'] for r in records})==42
assert len(list((root/'judete').glob('*.html')))==42
assert all(r['county'] for r in data)
for r in records:
    if r.get('official_path'):assert (root/r['official_path']).exists(),r
assert (root/'cabinete.html').is_file() and (root/'profil.php').is_file()
assert all('/profil.php' not in x for x in locs)
print('PASS: national coverage, 42 county pages, historical profile identifiers, verified redirects')
print('PASS: CNAS licensed snapshot, 42 jurisdictions, minimized fields')
print('PASS: internal links, source fields, deduplication, schema, sitemap and preserved URLs')
