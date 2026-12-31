#!/usr/bin/env python3
"""Apply reviewed additions and conservative first-party metadata; full coverage audit."""
import argparse,collections,copy,hashlib,json,re
from pathlib import Path
from prepare_national import norm,slug,place,domain,addr_match,name_match,dist,address,phone,COUNTY_BY_CITY
ROOT=Path(__file__).parent
def read(p):return json.loads(Path(p).read_text())
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('enrichment',type=Path);p.add_argument('raw',type=Path);p.add_argument('--audit',type=Path,required=True);a=p.parse_args()
 manual=read(ROOT/'completion_manual.json');data=read(ROOT/'curated.json');report=read(a.enrichment);checked=report['checked'];by={d['id']:d for d in data};res={r['id']:r for r in report['records']};old_ids=set(by)
 assert old_ids<=set(res)|{x['id'] for x in manual['new']},'Incomplete crawl'
 # Preserve original source facts; attach supplementary provenance, never rewrite from generic site data.
 for r in data:
  o=res.get(r['id'])
  if not o:continue
  r['review_date']=checked;r['review_status']=o['status'];pags=[v for v in o['pages'] if v['branch']]
  schema=[s for p in pags for s in p['schema']]
  h={s['hours']:s['source'] for s in schema if s.get('hours')}
  if not r.get('hours') and len(h)==1:
   r['hours'],r['hours_source']=next(iter(h.items()))
  # Text-hours candidates generally need manual branch review; only structured schedule is auto-applied.
  geo={(round(s['geo']['lat'],7),round(s['geo']['lon'],7)):s['source'] for s in schema if s.get('geo')}
  if len(geo)==1:
   (lat,lon),src=next(iter(geo.items()));r['geo']={'lat':lat,'lon':lon,'source':src}
  links={};where={}
  for pg in pags:
   facts=pg['links']
   for key,val in facts.items():
    if key=='service_links':
     for s,u in val.items():
      if u.startswith('https://') and domain(u)==domain(pg['url']):links[s]=u
    elif key in ('price_source','booking_source','services_directory') and val.startswith('https://') and domain(val)==domain(pg['url']) and val!=pg['url'] and len(val)<500:
     target='site_price_link' if key=='price_source' else key
     if target not in r:r[target]=val;where[target]=pg['url']
  if links:r['site_service_links']=links
  if where:r['supplementary_sources']={**r.get('supplementary_sources',{}),**where}
 for key,update in manual['updates'].items():
  r=by[key]
  for k,v in update.items():
   if k=='services':r[k]=list(dict.fromkeys(r[k]+v))
   elif k=='service_sources':r[k]={**r.get(k,{}),**v}
   else:r[k]=v
  r['review_date']=checked;r['review_status']='manual_source_checked'
 for x in manual['new']:
  if x['id'] in by:continue
  row={**x,'source_type':'official','status':'sourced','checked':checked,'review_date':checked,'review_status':'manual_source_checked','website':x['source']}
  if row.get('email'):row.setdefault('contact_source',row['source'])
  if row.get('hours'):row.setdefault('hours_source',row['source'])
  assert row['address'] and len(phone(row['phone'])) in (7,10) and row['source'].startswith('https://')
  if any(place(d['city'])==place(row['city']) and addr_match(d['address'],row['address']) and name_match(d['name'],row['name']) for d in data):raise ValueError('duplicate '+row['id'])
  data.append(row);by[row['id']]=row
 for r in data:r['county']=r.get('county') or COUNTY_BY_CITY[slug(r['city'])]
 write(ROOT/'curated.json',data)
 # Maintain reverse links only when the exact historical name and county match a documented entity.
 cnas=read(ROOT/'cnas_snapshot.json')
 for d in data:
  cs=d.get('cas_snapshot')
  if not cs:continue
  matches=[r for r in cnas['records'] if r['name']==cs['provider'] and r['county']==cs['county']]
  assert len(matches)==1 and matches[0].get('profile_id') in (None,d['id'])
  assert cs['date']=='2026-03-31' and cs['entity_source'].startswith('https://')
  matches[0]['profile_id']=d['id']
 write(ROOT/'cnas_snapshot.json',cnas)
 # Normalize city spellings only where the source county confirms the mapping.
 raw=read(a.raw);legacy={d['id']:d['path'] for d in read(ROOT/'legacy.json')}
 mapped_before=read(ROOT/'osm_map.json')['records'];links=read(ROOT/'national_links.json')
 links.update(manual['confirmed_links'])
 from prepare_national import canonical_city,prepare,path_for
 for r in raw['records']:
  city=canonical_city(r['city'],r['county'])
  # Preserve original tag as provenance in the licensed dataset.
  if city!=r['city']:r['city_original']=r['city'];r['city']=city
  # Only direct first-party location coordinates + name, same county/locality, and no contradictory address.
  if r['id'] not in links:
   candidates=[d for d in data if d.get('geo') and d['county']==r['county'] and place(d['city'])==place(r['city']) and name_match(d['name'],r['name']) and dist(r,{'lat':d['geo']['lat'],'lon':d['geo']['lon']})<=65 and (not r.get('address') or addr_match(r['address'],d['address']))]
   if len(candidates)==1:
    d=candidates[0];links[r['id']]={'official_id':d['id'],'evidence':f"Unique name/locality and first-party coordinate within 65 m: {d['geo']['source']}"}
 write(ROOT/'national_links.json',links)
 out,dedup=prepare(raw,data,legacy)
 for r in out['records']:
  c=manual['conflicts'].get(r['id'])
  if c and not r.get('official_path'):
   r['source_conflict']={'note':c['note'],'source':c['source'],'profile_path':path_for(by[c['profile_id']],legacy)}
   r['possible_overlap']=True
 # Retain previously published matched links and public IDs where normalization does not contradict.
 oldmap={r['id']:r for r in mapped_before}
 for r in out['records']:
  if r['id'] in oldmap and oldmap[r['id']].get('official_path') and not r.get('official_path') and not r.get('source_conflict'):
   r['official_path']=oldmap[r['id']]['official_path'];r.pop('possible_overlap',None)
  if r['id'] in oldmap and oldmap[r['id']].get('source_annotation') and not r.get('official_path'):
   r['source_annotation']=oldmap[r['id']]['source_annotation']
 out['stats']['official_location_matches']=sum(bool(r.get('official_path')) for r in out['records'])
 out['stats']['possible_official_location_matches']=sum(bool(r.get('possible_overlap')) for r in out['records'])
 write(ROOT/'osm_map.json',out)
 # Every record receives a status in the internal auditable work queue; legal entities have no point-of-care data.
 fields=('name','city','county','address','phone','website','hours','services','email','booking_source','price_source','geo')
 audit={'date':checked,'records':[]}
 for d in data:
  states={k:('documented' if d.get(k) else 'not_confirmed') for k in fields}
  audit['records'].append({'id':d['id'],'type':'official','source':d['source'],'review_status':d.get('review_status'),'fields':states})
 supplements=read(ROOT/'map_verified_details.json') if (ROOT/'map_verified_details.json').exists() else {}
 for r in out['records']:
  states={k:('mapped_unconfirmed' if r.get(k) else 'not_available_in_source') for k in fields}
  states['geo']='mapped_unconfirmed'
  if r.get('name_basis')=='generic':states['name']='not_available_in_source'
  entry={'id':r['id'],'type':'osm_linked' if r.get('official_path') else 'osm','source':r['source'],'fields':states,'possible_overlap':bool(r.get('possible_overlap'))}
  if r['id'] in supplements:
   assert not r.get('official_path'), 'Supplement must stay separate from the documented dentist directory'
   detail=supplements[r['id']]
   for key in ('name','address','phone','hours','email','services','booking_source','price_source'):
    if detail.get(key):states[key]='first_party_documented'
   states['website']='first_party_documented'
   entry['supplement_source']=detail['source']; entry['review_status']='radiology_official_details'
  audit['records'].append(entry)
 for r in read(ROOT/'cnas_snapshot.json')['records']:
  rid='cas-'+hashlib.sha256((r['county']+'\0'+r['name'].casefold()).encode()).hexdigest()[:16]
  audit['records'].append({'id':rid,'type':'cas','fields':{k:('historical_documented' if k in ('name','county') else 'not_in_registry') for k in fields},'current_contract':'not_confirmed'})
 audit['counts']=dict(collections.Counter(r['type'] for r in audit['records']));write(a.audit,audit)
 print('counts',audit['counts'],'dedup',out['stats'])
 print('official fields',dict(collections.Counter(k for d in data for k in fields if d.get(k))))
 print('new',len(data)-len(old_ids),'normalized',sum(bool(r.get('city_original')) for r in out['records']))
if __name__=='__main__':main()
