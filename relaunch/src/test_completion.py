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

# First-party radiology documentation remains a separate source layer.
supp_path=ROOT/'map_verified_details.json'
if supp_path.is_file():
 supp=json.loads(supp_path.read_text())
 assert supp==json.loads((ROOT.parent/'site/data/map-verified-details.json').read_text())
 byosm={r['id']:r for r in m['records']}
 for oid,d in supp.items():
  assert oid in byosm and not byosm[oid].get('official_path')
  for key in ('name','kind','address','phone','source','services','checked','identity_evidence'): assert d.get(key),(oid,key)
  for key in ('source','service_source','hours_source','price_source','booking_source'): assert not d.get(key) or d[key].startswith('https://'),(oid,key)
  assert d['checked']>='2026-12-31'
 assert 'map-verified-details.json' in (ROOT.parent/'site/profil.php').read_text()
 print('PASS: independent provider documentation for radiology remains outside the dentist profile dataset')

# Historical legal-entity associations are intentionally not current CAS contracts.
byid={r['id']:r for r in rows}
for r in cnas:
 if r.get('profile_id'):
  cs=byid[r['profile_id']]['cas_snapshot']
  assert (r['name'],r['county'])==(cs['provider'],cs['county'])
  assert cs['date']=='2026-03-31' and cs['entity_source'].startswith('https://')
for r in m['records']:
 if 'source_annotation' in r:
  a=r['source_annotation']
  assert not r.get('official_path') and a['label'] and a['note'] and a['source'].startswith('https://')
  assert a['checked']=='2026-12-31'
assert 'source_annotation' in (ROOT.parent/'site/profil.php').read_text()
print('PASS: exact historical entity references and map scope notices')
