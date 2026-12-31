import json,re
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).parent
rows=json.loads((ROOT/'curated.json').read_text())
m=json.loads((ROOT/'osm_map.json').read_text())
cnas=json.loads((ROOT/'cnas_snapshot.json').read_text())['records']
public=json.loads((ROOT.parent/'site/data/dentisti.json').read_text())['dentisti']
assert len(rows)==len(public)==len({r['id'] for r in rows})
for r in public:
 for f in ('name','address','phone','website','city','county','source','checked'):assert r.get(f),(r['id'],f)
 assert r['review_date']>='2026-12-31'
 page=(ROOT.parent/'site'/r['path']).read_text()
 for label in ('E-mail','Programare','Program','Tarife','Contract CAS','Servicii documentate','Data documentării inițiale','Ultima evaluare editorială'):
  assert label in page,(r['id'],label)
 for f in ('contact_source','hours_source','booking_source','services_directory','site_price_link'):
  assert not r.get(f) or r[f].startswith('https://'),(r['id'],f)
 if r.get('email'):assert r.get('contact_source') and re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',r['email'])
 if r.get('geo'):assert r['geo']['source'].startswith('https://')
 assert 'aggregateRating' not in page
for r in m['records']:
 assert not (r['city'] in {'Cluj-Napocat','Bucharest','Iasi'})
 if r.get('source_conflict'):
  assert r['possible_overlap'] and not r.get('official_path')
  assert (ROOT.parent/'site'/r['source_conflict']['profile_path']).exists()
assert len(cnas)==3698
print('PASS: all source classes, explicit contact/availability fields, source links, corrected locality aliases and conflict links, no fabricated ratings')
