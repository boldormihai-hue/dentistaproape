#!/usr/bin/env python3
"""Conservative official-site verification from OSM-provided professional URLs.
Only facts supported by a clinic-controlled source qualify. No search-engine scraping,
no competitor directory, no review/profile descriptions, no attempts to bypass access controls.
Output is a candidate review file, not a publication action.
"""
import argparse, concurrent.futures, datetime, ipaddress, json, re, time, urllib.robotparser
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urljoin,urlsplit,urlunsplit
import httpx
from lxml import html
from prepare_national import norm,slug,place,informative,name_match,addr_match,address,phone,domain
ROOT=Path(__file__).resolve().parent
AGENT='DentistAproape/2.0 (+https://dentistaproape.com; public business contact verification)'
DENY={'facebook.com','instagram.com','google.com','google.ro','maps.app.goo.gl','goo.gl','youtube.com','tiktok.com','linkedin.com','dentalmap.ro','cautdentistbun.ro','cylex.ro','denthub.ro','atlasdentar.ro','whatclinic.com','cautadoctor.ro','business.site','waze.com','foursquare.com','yelp.com','doctorbun.ro','romedic.ro','reginamaria.ro','dentestet.ro','lifedentalspa.ro'}

def registered(host):
 h=host.removeprefix('www.');p=h.split('.')
 return '.'.join(p[-3:]) if len(p)>=3 and '.'.join(p[-2:]) in {'com.ro','org.ro','co.uk','com.au'} else '.'.join(p[-2:])
def allowed(u,base=None):
 try:
  x=urlsplit(u);h=(x.hostname or '').lower()
  if x.scheme not in {'http','https'} or not h or '.' not in h or h.endswith(('.local','.internal','.localhost')) or x.username or x.password or x.port not in (None,80,443):return False
  try:ipaddress.ip_address(h);return False
  except ValueError:pass
  if any(h==s or h.endswith('.'+s) for s in DENY):return False
  if base and registered(h)!=registered(urlsplit(base).hostname or ''):return False
  return True
 except ValueError:return False

def clean_url(u):
 p=urlsplit(u);return urlunsplit((p.scheme,p.netloc,p.path or '/', '', ''))
def get(client,u,base,max_bytes=2_000_000):
 for _ in range(4):
  if not allowed(u,base):raise ValueError('redirect_to_unapproved_domain')
  with client.stream('GET',u) as r:
   if r.status_code in {301,302,303,307,308}:
    u=urljoin(u,r.headers.get('location',''));continue
   if r.status_code!=200:return (r.status_code,u,'',r.headers.get('content-type',''))
   b=bytearray()
   for chunk in r.iter_bytes():
    b.extend(chunk)
    if len(b)>max_bytes:raise ValueError('page_too_large')
   return (200,u,bytes(b),r.headers.get('content-type',''))
 raise ValueError('redirect_loop')

def robot_policy(client,base):
 p=urlsplit(base);u=urlunsplit((p.scheme,p.netloc,'/robots.txt','',''));s,_,raw,_=get(client,u,base,128000);rp=urllib.robotparser.RobotFileParser()
 if s==200:rp.parse(raw.decode('utf-8','replace').splitlines())
 elif s in (404,410):rp.parse([])
 else:raise ValueError(f'robots_status_{s}')
 return rp

def text_clean(s):return re.sub(r'\s+',' ',str(s or '')).strip()
def telefon(s):
 p=phone(str(s or ''))
 return p if re.fullmatch(r'0[237][0-9]{8}',p) else ''

def all_json(obj):
 if isinstance(obj,dict):
  yield obj
  for v in obj.values():yield from all_json(v)
 elif isinstance(obj,list):
  for v in obj:yield from all_json(v)

def candidate_from_schema(doc,r,url):
 found=[];osm_name=r['name']
 for raw in doc.xpath('//script[@type="application/ld+json"]/text()'):
  try:obj=json.loads(raw)
  except Exception:continue
  for item in all_json(obj):
   types=item.get('@type',[]);types=[types] if isinstance(types,str) else types
   if not isinstance(types,list) or not any(str(t).rsplit('/',1)[-1] in {'Dentist','MedicalClinic','MedicalBusiness','LocalBusiness','Organization','ProfessionalService'} for t in types):continue
   name=text_clean(item.get('name'));a=item.get('address');tel=telefon(item.get('telephone'))
   if not isinstance(a,dict) or not name or not tel:continue
   city=text_clean(a.get('addressLocality'));street=text_clean(a.get('streetAddress'))
   if place(city)!=place(r['city']) or not street or not re.search(r'\d',street) or not name_match(osm_name,name):continue
   if r.get('address') and not addr_match(street,r['address']):continue
   if not r.get('address') and not (r.get('phone') and tel==telefon(r['phone'])):continue
   found.append({'name':name,'city':city,'address':street,'phone':tel,'source':url,'method':'clinic JSON-LD matched name/locality and address or phone'})
 unique={(norm(d['name']),norm(d['address']),d['phone']):d for d in found}
 return next(iter(unique.values())) if len(unique)==1 else None

def number_in_text(p,txt):
 n=telefon(p)
 if not n:return False
 # Romanian domestic and international forms, with formatting separators.
 seq=[n, '40'+n[1:], '0040'+n[1:]]
 return any(re.search(r'(?<!\d)'+r'[\s().\-]*'.join(x)+r'(?!\d)',txt) for x in seq)

def candidate_from_text(doc,r,url):
 if not informative(r['name']) or not r.get('address'):return None
 # Only visible text and contact links; never use HTML comments, scripts or reviews.
 for e in doc.xpath('//script|//style|//noscript|//template'):e.drop_tree()
 text=text_clean(doc.text_content());plain=norm(text);name=r['name'];n=norm(name);city=place(r['city']);a=address(r['address'])
 if len(n)<4 or n not in plain or not re.search(r'\b'+re.escape(city)+r'\b',plain) or not re.search(r'\d',a):return None
 # Require the mapped street and exact number to be present in official source text.
 # Permit only common punctuation/nr variation, not unrelated occurrences of a number.
 m=re.search(r'^(.*?)(\d+[a-z]?)$',a)
 if not m or len(m.group(1).strip())<3:return None
 street=m.group(1).strip();num=m.group(2)
 if not re.search(r'\b'+re.escape(street)+r'\s+(?:(?:nr|numar|numarul)\s+)?'+re.escape(num)+r'\b',plain):return None
 # Avoid promoting directory/other site based solely on a mention. Require brand match in headings/title.
 identity=norm(' '.join(doc.xpath('//title/text()|//h1//text()|//meta[@property="og:site_name"]/@content')[:10]))
 if n not in identity and not name_match(name,identity):return None
 links=sorted(set(t for v in doc.xpath('//a[starts-with(@href,"tel:")]/@href') if (t:=telefon(v[4:]))))
 p=telefon(r.get('phone'))
 if p and (p in links or number_in_text(p,text)):tel=p
 elif len(links)==1:tel=links[0]
 else:return None
 return {'name':name,'city':r['city'],'address':r['address'],'phone':tel,'source':url,'method':'clinic page explicitly matched name, locality, street and number, phone'}

def verify_domain(group):
 base=group[0]['website'];results=[]
 if not allowed(base):return [{'osm_id':r['id'],'status':'unsupported_url'} for r in group]
 try:
  with httpx.Client(timeout=httpx.Timeout(9,connect=6),headers={'User-Agent':AGENT,'Accept':'text/html,application/xhtml+xml,text/plain'},follow_redirects=False) as client:
   rp=robot_policy(client,base);pages=[];urls=[]
   for r in group:
    u=clean_url(r['website']);
    if u not in urls:urls.append(u)
   seen=set();scanned=0
   while urls and scanned<4:
    u=urls.pop(0)
    if u in seen or not allowed(u,base) or not rp.can_fetch(AGENT,u):continue
    seen.add(u)
    try:
     status,url,raw,ctype=get(client,u,base)
     scanned+=1
     if status!=200 or not url.startswith('https://') or ('html' not in ctype and not raw.startswith(b'<!')):continue
     doc=html.fromstring(raw);pages.append((url,raw))
     # Follow first-party contact links only, deduplicated and bounded.
     for a in doc.xpath('//a[@href]'):
      href=a.get('href','');label=norm(a.text_content()+' '+href)
      if re.search(r'\b(contact|contacteaza|contactati|programari|contactare|locatii)\b',label):
       v=clean_url(urljoin(url,href));
       if allowed(v,base) and v not in seen and v not in urls:urls.insert(0,v)
    except (httpx.HTTPError,ValueError,TypeError) as e:continue
    if urls:time.sleep(.45)
   for r in group:
    candidates=[]
    for url,raw in pages:
     try:
      doc=html.fromstring(raw);a=candidate_from_schema(doc,r,url) or candidate_from_text(doc,r,url)
      if a:candidates.append(a)
     except Exception:continue
    uniq={ (place(x['city']),address(x['address']),x['phone']):x for x in candidates }
    if len(uniq)==1:results.append({'osm_id':r['id'],'status':'documented_candidate',**next(iter(uniq.values()))})
    else:results.append({'osm_id':r['id'],'status':'ambiguous_facts' if uniq else 'insufficient_confirmation','pages_checked':[x[0] for x in pages]})
 except Exception as e:results=[{'osm_id':r['id'],'status':'unavailable','reason':str(e)[:160]} for r in group]
 return results

def main():
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=ROOT/'osm_map.json');p.add_argument('--output',type=Path,default=ROOT.parent/'review/national/official-web-results.json');p.add_argument('--workers',type=int,default=8);a=p.parse_args()
 rows=json.loads(a.input.read_text())['records'];groups=defaultdict(list)
 for r in rows:
  if r.get('website') and not r.get('official_path'):
   groups[registered(domain(r['website']))].append(r)
 print(len(groups),'domains,',sum(map(len,groups.values())),'mapped records',flush=True)
 results=[];a.output.parent.mkdir(exist_ok=True,parents=True)
 with concurrent.futures.ThreadPoolExecutor(max_workers=min(a.workers,10)) as ex:
  fs=[ex.submit(verify_domain,g) for g in groups.values()]
  for i,future in enumerate(concurrent.futures.as_completed(fs),1):
   results+=future.result()
   if i%10==0 or i==len(fs):
    print(i,'/',len(fs),dict(Counter(r['status'] for r in results)),flush=True)
    a.output.write_text(json.dumps({'checked':datetime.date.today().isoformat(),'records':results},ensure_ascii=False,indent=2))
 print('Finished',dict(Counter(r['status'] for r in results)),flush=True)
if __name__=='__main__':main()
