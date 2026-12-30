#!/usr/bin/env python3
"""Import independently researched provider contact facts from a reviewed TSV.
No copied descriptions or automatic registry/medical assertions.
"""
import argparse,json
from pathlib import Path
from prepare_national import norm,slug,place,name_match,addr_match,phone,domain
ROOT=Path(__file__).parent
def run():
 p=argparse.ArgumentParser();p.add_argument('tsv',type=Path);p.add_argument('--checked',required=True);a=p.parse_args()
 file=ROOT/'curated.json';ds=json.loads(file.read_text());ids={d['id'] for d in ds};n=0
 for line in a.tsv.read_text().splitlines():
  if not line.strip():continue
  name,city,county,address,tel,source=line.split('\t')
  assert source.startswith('https://') and len(phone(tel))>=10 and address and county
  found=[d for d in ds if place(d['city'])==place(city) and (addr_match(d['address'],address) or norm(d['address'])==norm(address)) and (name_match(d['name'],name) or domain(d['website'])==domain(source) or phone(d['phone'])==phone(tel))]
  possible=[d for d in ds if place(d['city'])==place(city) and (name_match(d['name'],name) or domain(d['website'])==domain(source) or phone(d['phone'])==phone(tel))]
  if found:print('EXISTING',name,city,found[0]['name']);continue
  if possible: print('REVIEW DIFFERENT ADDRESS',name,city,'|',[(d['name'],d['address']) for d in possible])
  id_=slug(name+' '+city);base=id_;i=2
  while id_ in ids:id_=base+'-'+str(i);i+=1
  ds.append(dict(id=id_,name=name,city=city,county=county,address=address,phone=tel,website=source,source=source,source_type='official',checked=a.checked,services=[],status='sourced'));ids.add(id_);n+=1
 file.write_text(json.dumps(ds,ensure_ascii=False,indent=2)+'\n');print('Added',n,'total',len(ds))
if __name__=='__main__':run()
