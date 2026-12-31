#!/usr/bin/env python3
"""Check all known provider-controlled URLs, preserve branch scope and provenance.
Output factual candidates; never copy descriptions, rating data, or infer current CAS contracts."""
import argparse, concurrent.futures, json, re, time, collections, urllib.robotparser
from pathlib import Path
from urllib.parse import urljoin,urlsplit
import httpx
from lxml import html
import verify_osm_websites as w
from prepare_national import norm,place,addr_match,address,phone,domain,name_match
ROOT=Path(__file__).parent
# These first-party chains are already independently documented.
w.DENY -= {'reginamaria.ro','dentestet.ro','lifedentalspa.ro'}
LABELS={'Implantologie':r'implantologie|implant dentar|implanturi dentare','Ortodonție':r'ortodontie|aparate dentare|aparat dentar','Stomatologie copii':r'pedodontie|stomatologie pediatric|stomatologie copii|stomatologie pentru copii','Endodonție':r'endodontie|tratament de canal','Protetică':r'protetica|proteze dentare','Chirurgie dentară':r'chirurgie dentara|chirurgie orala|chirurgie oro maxilo','Parodontologie':r'parodontologie','Igienizare dentară':r'igienizare dentara|detartraj','Tratament carii':r'tratament carii|odontoterapie|obturatii dentare','Albire dentară':r'albire dentara|albirea dintilor','Radiologie dentară':r'radiologie dentara|radiografii dentare','Urgențe stomatologice':r'urgente stomatologice|urgente dentare'}
DAYS={'Monday':'Luni','Tuesday':'Marți','Wednesday':'Miercuri','Thursday':'Joi','Friday':'Vineri','Saturday':'Sâmbătă','Sunday':'Duminică'}
def clean(s):return re.sub(r'\s+',' ',str(s or '')).strip()
def matches_addr(txt,r):
 a=address(r.get('address',''));m=re.match(r'^(.*?)(\d+[a-z]?)$',a)
 if not m or len(m.group(1).strip())<3:return False
 return bool(re.search(r'\b'+re.escape(m.group(1).strip())+r'\s+(?:(?:nr|numar|numarul)\s+)?'+m.group(2)+r'\b',norm(txt)))
def schedule(schema):
 s=schema.get('openingHoursSpecification',[]);s=[s] if isinstance(s,dict) else s
 if not isinstance(s,list):return ''
 out=[]
 for x in s:
  if not isinstance(x,dict):continue
  ds=x.get('dayOfWeek',[]);ds=[ds] if isinstance(ds,str) else ds
  days=[DAYS.get(str(y).rsplit('/',1)[-1]) for y in ds]
  a=str(x.get('opens',''))[:5];b=str(x.get('closes',''))[:5]
  if days and all(days) and re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',a) and re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',b) and a!=b:out.append(', '.join(days)+' '+a+'–'+b)
 return '; '.join(dict.fromkeys(out))
def schemas(doc):
 for raw in doc.xpath('//script[@type="application/ld+json"]/text()'):
  try:yield from w.all_json(json.loads(raw))
  except Exception:continue
def service_links(doc,u,base):
 out={};extras={}
 for a in doc.xpath('//a[@href]'):
  v=w.clean_url(urljoin(u,a.get('href','')));label=norm(clean(a.text_content()));p=norm(urlsplit(v).path);full=label+' '+p
  if not w.allowed(v,base) or not v.startswith('https://') or not label or len(label)>100 or re.search(r'\b(blog|articole|stiri|news|cariere|politica|termeni)\b',p):continue
  for s,pattern in LABELS.items():
   if re.fullmatch(r'(?:servicii\s+)?(?:'+pattern+r')(?:\s+(?:dentara|dentare|cluj|bucuresti|brasov|iasi))?',label):out.setdefault(s,v)
  if re.fullmatch(r'(?:lista de )?(?:preturi|tarife|preturi si tarife|lista preturi|lista de preturi|lista tarife|tarife stomatologice)',label):extras.setdefault('price_source',v)
  if re.fullmatch(r'(?:programari(?: online)?|programeaza(?: te| acum| o consultatie)?|fa o programare|rezerva o programare)',label) and v!=u and urlsplit(v).path not in ('','/'):extras.setdefault('booking_source',v)
  if re.fullmatch(r'(?:servicii(?: stomatologice| dentare)?|tratamente(?: dentare)?|specialitati)',label) and v!=u:extras.setdefault('services_directory',v)
 return out,extras
def extract(doc,u,base,rs):
 output={r['id']:{'links':{},'branch':False,'schema':[]} for r in rs}
 links,extras=service_links(doc,u,base)
 # structured data with exact locality + street and matching name or phone
 for d in schemas(doc):
  ad=d.get('address');name=clean(d.get('name'));tel=w.telefon(d.get('telephone'))
  if not isinstance(ad,dict):continue
  city=clean(ad.get('addressLocality'));street=clean(ad.get('streetAddress'))
  for r in rs:
   if place(city)!=place(r['city']) or not addr_match(street,r['address']) or not (name_match(name,r['name']) or (tel and tel==w.telefon(r['phone']))):continue
   v={'source':u}
   if (hs:=schedule(d)):v['hours']=hs
   geo=d.get('geo')
   if isinstance(geo,dict):
    try:
     lat,lon=float(geo['latitude']),float(geo['longitude'])
     if 43.5<=lat<=48.4 and 20<=lon<=30:v['geo']={'lat':lat,'lon':lon}
    except (ValueError,TypeError,KeyError):pass
   legal=clean(d.get('legalName'))
   if legal and len(legal)<150:v['legal_name']=legal
   output[r['id']]['schema'].append(v)
 for e in doc.xpath('//script|//style|//noscript|//template'):e.drop_tree()
 txt=clean(doc.text_content());plain=norm(txt)
 for r in rs:
  o=output[r['id']]
  o['branch']=bool(matches_addr(txt,r) and w.number_in_text(r['phone'],txt) and re.search(r'\b'+re.escape(place(r['city']))+r'\b',plain)) or bool(o['schema'])
  if o['branch']:
   o['links']={**extras,'service_links':links,'source':u}
   # Explicit schedules within a small exact-contact block; never treat header clocks as branch hours.
   hrs=[]
   if not r.get('hours') and not o['schema']:
    for e in doc.xpath('//div|//section|//address|//li|//p'):
     t=clean(e.text_content())
     if not 25<=len(t)<=550 or not matches_addr(t,r) or not w.number_in_text(r['phone'],t):continue
     for m in re.finditer(r'(?i)\b(luni\s*[-–—]\s*vineri|luni\s*[-–—]\s*duminic[ăa]|luni\s*[-–—]\s*s[âa]mb[ăa]t[ăa]|s[âa]mb[ăa]t[ăa]|duminic[ăa])\s*[:–-]?\s*(\d{1,2}[:.]\d{2})\s*[-–—]\s*(\d{1,2}[:.]\d{2})',t):
      hrs.append(m.group(1).capitalize()+' '+m.group(2).replace('.',':')+'–'+m.group(3).replace('.',':'))
   if hrs:o['text_hours']=list(dict.fromkeys(hrs))
 return output
def worker(pair):
 host,rows=pair;base=rows[0]['source'];out={r['id']:{'id':r['id'],'status':'unavailable','pages':[]} for r in rows}
 if not w.allowed(base):return list(out.values())
 try:
  with httpx.Client(timeout=httpx.Timeout(9,connect=6),headers={'User-Agent':w.AGENT,'Accept':'text/html,application/xhtml+xml,text/plain'},follow_redirects=False) as c:
   rp=w.robot_policy(c,base)
   queue=list(dict.fromkeys(w.clean_url(r['source']) for r in rows));seen=set();cap=min(12,len(queue)+4);checked=0
   while queue and checked<cap:
    u=queue.pop(0)
    if u in seen or not rp.can_fetch(w.AGENT,u) or not w.allowed(u,base):continue
    seen.add(u);checked+=1
    try:
     status,v,raw,ctype=w.get(c,u,base)
     if status!=200 or not v.startswith('https://') or 'html' not in ctype:continue
     doc=html.fromstring(raw);found=extract(doc,v,base,rows)
     for r in rows:
      x=found[r['id']];o=out[r['id']];o['status']='source_accessible';o['pages'].append({'url':v,**x})
     d=html.fromstring(raw)
     for a in d.xpath('//a[@href]'):
      label=norm(a.text_content());link=w.clean_url(urljoin(v,a.get('href','')))
      if re.fullmatch(r'contact(?:eaza ne|ati ne|eaza|ati)?|locatii|clinici|contact si programari',label) and link not in seen and link not in queue and w.allowed(link,base): queue.append(link)
     if v!=base and base not in seen and base not in queue:queue.append(base)
    except Exception:continue
   for o in out.values():
    if any(p['branch'] for p in o['pages']):o['status']='branch_matched'
 except Exception as e:
  for o in out.values():o['reason']=str(e)[:160]
 return list(out.values())
def main():
 a=argparse.ArgumentParser();a.add_argument('--output',type=Path,required=True);a.add_argument('--checked',required=True);args=a.parse_args()
 rows=json.loads((ROOT/'curated.json').read_text());g=collections.defaultdict(list)
 for r in rows:g[w.registered(domain(r['source']))].append(r)
 results=[];print('checking',len(rows),'profiles',len(g),'domains',flush=True)
 with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
  fs=[ex.submit(worker,kv) for kv in g.items()]
  for i,f in enumerate(concurrent.futures.as_completed(fs),1):
   results+=f.result()
   if i%10==0 or i==len(fs):
    args.output.write_text(json.dumps({'checked':args.checked,'records':results},ensure_ascii=False,indent=2))
    print(i,'/',len(g),dict(collections.Counter(r['status'] for r in results)),flush=True)
if __name__=='__main__':main()
