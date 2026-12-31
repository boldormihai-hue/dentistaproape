#!/usr/bin/env python3
"""Normalize OSM national extract; conservative identity and physical-site dedup.

No OSM record is promoted to an official clinic without independent verification.
Preserve different branches; ambiguous matches remain in editorial audit.
"""
import argparse,collections,difflib,hashlib,json,math,re,unicodedata
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parent
COUNTY_BY_CITY={'cluj-napoca':'Cluj','bucuresti':'București','brasov':'Brașov','arad':'Arad','craiova':'Dolj','constanta':'Constanța','galati':'Galați','iasi':'Iași','oradea':'Bihor','pitesti':'Argeș','ploiesti':'Prahova','sibiu':'Sibiu','timisoara':'Timiș','targu-mures':'Mureș','bacau':'Bacău','bistrita':'Bistrița-Năsăud','baia-mare':'Maramureș','satu-mare':'Satu Mare','suceava':'Suceava','botosani':'Botoșani','targoviste':'Dâmbovița','buzau':'Buzău','braila':'Brăila','slatina':'Olt','ramnicu-valcea':'Vâlcea','pietra-neamt':'Neamț','piatra-neamt':'Neamț','focsani':'Vrancea','resita':'Caraș-Severin','deva':'Hunedoara','alba-iulia':'Alba','zalau':'Sălaj','sfantu-gheorghe':'Covasna','miercurea-ciuc':'Harghita','tulcea':'Tulcea','vaslui':'Vaslui','targu-jiu':'Gorj','drobeta-turnu-severin':'Mehedinți','calarasi':'Călărași','slobozia':'Ialomița','giurgiu':'Giurgiu','alexandria':'Teleorman'}
GENERIC={'dentist','dental','dent','stomatologie','cabinet stomatologic','clinica stomatologica','cabinet de stomatologie','medicina dentara','cabinet stomatologic fara denumire in osm','dental clinic','clinic dental','cabinet medical stomatologic'}
STRIP_NAME={'cabinet','stomatologic','stomatologica','stomatologie','clinica','clinic','medical','medic','dentist','srl','sc','cmi','s','r','l','prof','dr','doctor'}

def norm(s):return re.sub(r'[^a-z0-9]+',' ',unicodedata.normalize('NFKD',str(s or '')).encode('ascii','ignore').decode().lower()).strip()
def slug(s):return norm(s).replace(' ','-')
def canonical_city(city,county):
    # Straightforward source spelling errors/aliases; do not infer similarly named localities.
    aliases={('București','bucharest'):'București',('Cluj','cluj napocat'):'Cluj-Napoca',('Iași','iasi'):'Iași'}
    return aliases.get((county,norm(city)),city)
def place(s):return re.sub(r'^(municipiul|municipiu|orasul|oras|comuna|satul|sat)\s+','',norm(s))
def nz(s):return ''.join(w for w in norm(s).split() if w not in STRIP_NAME)
def informative(s):return norm(s) not in GENERIC and len(nz(s))>=4

def name_match(a,b):
    if not informative(a) or not informative(b):return False
    x,y=nz(a),nz(b)
    if x==y:return True
    if min(len(x),len(y))>=6 and (x in y or y in x) and min(len(x),len(y))/max(len(x),len(y))>=0.68:return True
    return min(len(x),len(y))>=7 and difflib.SequenceMatcher(None,x,y).ratio()>=.9

def address(s):
    a=norm(s);a=re.sub(r'\b(strada|str|bulevardul|bulevard|bd|calea|soseaua|sos|aleea|nr|numarul|numar)\b',' ',a)
    # Remove trailing apartment, building, reception descriptors; keep street & primary address.
    a=re.split(r'\b(?:bloc|bl|scara|sc|apartament|ap|etaj|et|parter|corp|spatiu|office|interfon|sector)\b',a,maxsplit=1)[0].strip()
    return ' '.join(a.split())
def addr_match(a,b):
    a,b=address(a),address(b)
    if not a or not b:return False
    if a==b:return bool(re.search(r'\d',a))
    aa,bb=re.findall(r'\b\d+[a-z]?\b',a),re.findall(r'\b\d+[a-z]?\b',b)
    if not aa or not bb or aa[-1]!=bb[-1]:return False
    return difflib.SequenceMatcher(None,a,b).ratio()>=.90

def domain(u):
    try:return (urlsplit(u).hostname or '').lower().removeprefix('www.')
    except ValueError:return ''
def phone(s):
    p=re.sub(r'\D','',s or '')
    if p.startswith('0040'):return '0'+p[4:]
    if p.startswith('40') and len(p)==11:return '0'+p[2:]
    return p

def dist(a,b):
    lat=(a['lat']+b['lat'])/2;return math.hypot((a['lat']-b['lat'])*111200,(a['lon']-b['lon'])*111200*math.cos(math.radians(lat)))
def samecontact(a,b):return ((len(phone(a.get('phone')))>6 and phone(a.get('phone'))==phone(b.get('phone'))) or (domain(a.get('website')) and domain(a.get('website'))==domain(b.get('website'))))
def osm_relation(a,b):
    if a['county']!=b['county'] or dist(a,b)>100:return False
    n=name_match(a['name'],b['name']);s=samecontact(a,b);ad=addr_match(a.get('address'),b.get('address'))
    # Exact shared business name at same mapped position, unless evidence of separate addresses.
    if a.get('address') and b.get('address') and not ad and dist(a,b)>12:return False
    if n and (dist(a,b)<=30 or ad or s):return True
    if s and (dist(a,b)<=12 or (ad and dist(a,b)<=50)):return True
    # Unnamed node and matching building area: only co-location + explicit matching contact.
    return False

def official_match(a,b):
    if place(a['city'])!=place(b['city']):return False
    n=name_match(a['name'],b['name']);ad=addr_match(a.get('address'),b.get('address'));s=samecontact(a,b)
    return bool(ad and (n or s))

def path_for(d,legacy):return legacy.get(d['id'],f"dentisti/{slug(d['city'])}/{slug(d['city'])}/{d['id']}.html")

def prepare(raw,official,legacy):
    # Ranking favors named, contacted, fully addressed records.
    score=lambda r:(informative(r['name']),bool(r.get('address')),bool(r.get('phone')),bool(r.get('website')),r['id'].startswith('osm-node-'))
    by_county=collections.defaultdict(list);dups=[];kept=[]
    for r0 in sorted(raw['records'],key=score,reverse=True):
        r=dict(r0);raw_city=r['city'];r['city']=canonical_city(raw_city,r['county']);
        if r['city']!=raw_city:r['city_original']=raw_city
        r['city']=re.sub(r'^(Municipiul|Orașul|Comuna|Satul)\s+','',r['city'],flags=re.I)
        candidates=[q for q in by_county[r['county']] if osm_relation(r,q)]
        if len(candidates)==1:
            q=candidates[0];dups.append({'removed':r['id'],'kept':q['id'],'reason':'same mapped point and matching identity/contact'});q.setdefault('aliases',[]).append(r['source']);continue
        kept.append(r);by_county[r['county']].append(r)
    links=[];ambiguous=[]
    manual_file=ROOT/'national_links.json';reviewed=json.loads(manual_file.read_text()) if manual_file.exists() else {}
    official_ids={d['id']:d for d in official}
    phone_counts=collections.Counter(phone(d.get('phone')) for d in official if phone(d.get('phone')))
    for r in kept:
        match=[d for d in official if official_match(r,d)]
        manual=reviewed.get(r['id'])
        if manual and manual['official_id'] in official_ids:
            chosen=official_ids[manual['official_id']]
            if place(chosen['city'])==place(r['city']):match=[chosen]
        # Unique branch-specific number, matching name/locality, and no contradictory address.
        if not match and not r.get('address') and phone_counts[phone(r.get('phone'))]==1 and len(phone(r.get('phone')))>=10:
            match=[d for d in official if place(d['city'])==place(r['city']) and phone(d.get('phone'))==phone(r.get('phone')) and name_match(d['name'],r['name'])]
        if len(match)==1:
            r['official_path']=path_for(match[0],legacy);links.append({'osm_id':r['id'],'official_id':match[0]['id']})
        else:
            possible=[d for d in official if place(d['city'])==place(r['city']) and (name_match(d['name'],r['name']) or samecontact(d,r))]
            if possible:r['possible_overlap']=True;ambiguous.append({'osm_id':r['id'],'possible_official_ids':[d['id'] for d in possible],'reason':'identity or contact similar but address not confirmed'})
    kept.sort(key=lambda r:(norm(r['county']),norm(r['city']),norm(r['name']),r['id']))
    out=dict(raw);out['records']=kept;out['stats']={**raw['stats'],'duplicate_osm_objects_removed':len(dups),'unique_mapped_objects':len(kept),'official_location_matches':len(links),'possible_official_location_matches':len(ambiguous)}
    report={'source':raw['source_details'],'stats':out['stats'],'duplicate_osm_objects':dups,'official_location_matches':links,'possible_official_location_matches':ambiguous,'county_counts':dict(collections.Counter(r['county'] for r in kept))}
    return out,report

def main():
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--output',type=Path,default=ROOT/'osm_map.json');p.add_argument('--audit',type=Path,default=ROOT.parent/'review/national/dedup-audit.json');a=p.parse_args()
 raw=json.loads(a.raw.read_text());official=json.loads((ROOT/'curated.json').read_text());legacy={d['id']:d['path'] for d in json.loads((ROOT/'legacy.json').read_text())}
 out,report=prepare(raw,official,legacy);a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2));a.audit.parent.mkdir(parents=True,exist_ok=True);a.audit.write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report['stats'],ensure_ascii=False));print('counties',len(report['county_counts']))
if __name__=='__main__':main()
