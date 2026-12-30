#!/usr/bin/env python3
"""Promote candidates only after editorial review. Run on a reviewed explicit ID list.
Keeps OSM data separate; only facts confirmed in clinic pages enter curated.json.
"""
import argparse,json
from pathlib import Path
from prepare_national import slug,place,name_match,addr_match,phone,domain
ROOT=Path(__file__).parent
def run():
 p=argparse.ArgumentParser();p.add_argument('results',type=Path);p.add_argument('decisions',type=Path);a=p.parse_args()
 results=json.loads(a.results.read_text());decisions=json.loads(a.decisions.read_text())
 mapped={r['id']:r for r in json.loads((ROOT/'osm_map.json').read_text())['records']}
 path=ROOT/'curated.json';curated=json.loads(path.read_text());ids={d['id'] for d in curated};added=[]
 for r0 in results['records']:
  if r0['status']!='documented_candidate' or r0['osm_id'] not in decisions:continue
  decision=decisions[r0['osm_id']];m=mapped[r0['osm_id']]
  if decision.get('decision')!='add':continue
  r={**r0,**decision.get('overrides',{})};city=m['city']
  if not (r['source'].startswith('https://') and r.get('address') and len(phone(r.get('phone')))>=10):raise ValueError(r)
  if any(place(d['city'])==place(city) and name_match(d['name'],r['name']) and (addr_match(d['address'],r['address']) or (phone(d.get('phone'))==phone(r['phone']) and domain(d['website'])==domain(r['source']) and not m.get('address'))) for d in curated):continue
  base=slug(r['name']+' '+city);id_=base;idx=2
  while id_ in ids:id_=base+'-'+str(idx);idx+=1
  d={**{k:r[k] for k in ('name','address','phone','source')},'id':id_,'city':city,'county':m['county'],'website':r['source'],'source_type':'official','checked':results['checked'],'services':[],'status':'sourced'}
  curated.append(d);ids.add(id_);added.append(id_)
 path.write_text(json.dumps(curated,ensure_ascii=False,indent=2)+'\n');print('Added',len(added),'total',len(curated))
if __name__=='__main__':run()
