#!/usr/bin/env python3
"""Read-only, repeatable coverage audit for the source layers; no external calls or deployment."""
import collections,hashlib,json,re,xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse
ROOT=Path(__file__).parent
PROJECT=ROOT.parent
SITE=PROJECT/'site'
REVIEW=PROJECT/'review/completion'
REVIEW.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(Path(p).read_text())
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
rows=read(ROOT/'curated.json')
m=read(ROOT/'osm_map.json')
cnas=read(ROOT/'cnas_snapshot.json')
supp=read(ROOT/'map_verified_details.json') if (ROOT/'map_verified_details.json').exists() else {}
date=read(REVIEW/'summary.json')['audit_date']
fields=('name','city','county','address','phone','website','hours','services','email','booking_source','price_source','geo')
entries=[]
for d in rows:
 states={k:('documented' if d.get(k) else 'not_confirmed') for k in fields}
 entry={'id':d['id'],'type':'official','source':d['source'],'review_status':d['review_status'],'fields':states}
 if d.get('cas_snapshot'):entry['historical_entity_association']=d['cas_snapshot'];entry['current_contract']='not_confirmed'
 entries.append(entry)
for d in m['records']:
 states={k:('mapped_unconfirmed' if d.get(k) else 'not_available_in_source') for k in fields}
 states['geo']='mapped_unconfirmed'
 if d.get('name_basis')=='generic': states['name']='not_available_in_source'
 entry={'id':d['id'],'type':'osm_linked' if d.get('official_path') else 'osm','source':d['source'],'fields':states,'possible_overlap':bool(d.get('possible_overlap'))}
 if d['id'] in supp:
  s=supp[d['id']]
  assert entry['type']=='osm'
  for k in ('name','address','phone','hours','services','email','booking_source','price_source'):
   if s.get(k):states[k]='first_party_documented'
  states['website']='first_party_documented'
  entry['supplement_source']=s['source'];entry['review_status']='radiology_official_details'
 if d.get('source_annotation'):entry['source_annotation']=d['source_annotation']
 entries.append(entry)
for r in cnas['records']:
 rid='cas-'+hashlib.sha256((r['county']+'\0'+r['name'].casefold()).encode()).hexdigest()[:16]
 entries.append({'id':rid,'type':'cas','source':cnas['source'],'fields':{k:('historical_documented' if k in ('name','county') else 'not_in_registry') for k in fields},'current_contract':'not_confirmed',**({'profile_id':r['profile_id']} if r.get('profile_id') else {})})
counts=dict(collections.Counter(e['type'] for e in entries))
summary=read(REVIEW/'summary.json')
assert counts==summary['source_rows'],(counts, summary['source_rows'])
assert len(entries)==len(set(e['id'] for e in entries))
assert set(supp)<=set(d['id'] for d in m['records'])
assert summary['national_search_records']==counts['official']+counts['osm']+counts['cas']
assert summary['documented_profile_fields']=={k:sum(bool(d.get(k)) for d in rows) for k in fields}
assert summary['map_address_conflicts']==sum(bool(d.get('source_conflict')) for d in m['records'])
assert summary['map_possible_overlap']==sum(bool(d.get('possible_overlap')) for d in m['records'])
assert summary['map_radiology_first_party_details']==len(supp)
assert summary['map_source_annotations']==sum(bool(d.get('source_annotation')) for d in m['records'])
assert summary['historical_entity_links']==sum(bool(d.get('cas_snapshot')) for d in rows)==sum(bool(d.get('profile_id')) for d in cnas['records'])
profile_ids={d['id']:d for d in rows}
for rr in cnas['records']:
 if rr.get('profile_id'):
  assoc=profile_ids[rr['profile_id']]['cas_snapshot']
  assert (rr['name'],rr['county'])==(assoc['provider'],assoc['county'])
  assert assoc['date']=='2026-03-31' and assoc['entity_source'].startswith('https://')
for d in m['records']:
 if d.get('source_annotation'):
  assert not d.get('official_path') and d['source_annotation']['source'].startswith('https://') and d['source_annotation']['note']
review=[r for p in sorted(REVIEW.glob('recovery-round*-2026-12-31.json')) if int(p.name.split('-')[1].removeprefix('round'))>=5 for r in read(p).get('source_review',[])]
assert len(review)==summary['additional_source_searches']==len({r['id'] for r in review})
assert {r['id'] for r in review}<= {d['id'] for d in m['records']}
print('PASS: historic entity associations, scope annotations and',len(review),'additional source searches with editorial dispositions')
queue={'date':date,'records':[]}
for e in entries:
 item={'id':e['id'],'type':e['type'],'missing':[k for k,v in e['fields'].items() if v in ('not_confirmed','not_available_in_source','not_in_registry')]}
 for k in ('review_status','supplement_source','historical_entity_association','current_contract','profile_id','source_annotation'):
  if e.get(k):item[k]=e[k]
 if e.get('possible_overlap'):item['possible_overlap']=True
 queue['records'].append(item)
assert len(queue['records'])==len(entries)
write(REVIEW/'full-field-audit.json',{'date':date,'counts':counts,'records':entries})
write(REVIEW/'generated-field-queue.json',queue)
# Repo public_html is the previous validated snapshot; do not remove its profile paths or sitemap targets.
previous=PROJECT.parent/'public_html'
if (previous/'sitemap.xml').exists():
 old=ET.parse(previous/'sitemap.xml')
 oldpaths=[urlparse(n.text).path.strip('/') or 'index.html' for n in old.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
 assert all((SITE/p).is_file() for p in oldpaths), [p for p in oldpaths if not (SITE/p).is_file()]
 print('PASS: all',len(oldpaths),'previous sitemap URLs preserved')
if (previous/'data/dentisti.json').exists():
 oldrows=read(previous/'data/dentisti.json')['dentisti']
 assert all((SITE/d['path']).is_file() for d in oldrows)
 print('PASS: all',len(oldrows),'previous profile URLs preserved')
print('PASS: all',len(entries),'source rows audited; search records',summary['national_search_records'],'radiology supplements',len(supp))
