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
assert all((root/d['path']).exists() for d in legacy)
assert all(d['source'].startswith('https://') and d['phone'] and d['address'] and d['status']=='sourced' for d in data)
for d in data:
    s=(root/d['path']).read_text();schema=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',s).group(1))
    assert schema['@type']=='Dentist' and 'aggregateRating' not in schema
ET.parse(root/'sitemap.xml')
print('PASS: internal links, source fields, deduplication, schema, sitemap and preserved URLs')
