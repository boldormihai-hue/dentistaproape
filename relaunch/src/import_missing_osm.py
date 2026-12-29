import json,time,urllib.request,urllib.parse,unicodedata,re
from pathlib import Path
from importlib.util import spec_from_file_location
CITIES={'București':(44.35,25.95,44.55,26.25),'Iași':(47.10,27.50,47.23,27.68),'Timișoara':(45.69,21.15,45.82,21.32),'Brașov':(45.60,25.53,45.71,25.70),'Constanța':(44.12,28.54,44.25,28.72),'Craiova':(44.27,23.72,44.36,23.87),'Pitești':(44.80,24.81,44.92,24.95)}
q='[out:json][timeout:90];('+''.join('nwr["'+k+'"="dentist"]["name"]('+','.join(map(str,box))+');' for box in CITIES.values() for k in ['amenity','healthcare'])+');out center;'
data=None
for host in ('https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter'):
    try:
        req=urllib.request.Request(host+'?'+urllib.parse.urlencode({'data':q}),headers={'User-Agent':'DentistAproape/1.0 (dentistaproape.com; public data research)'})
        with urllib.request.urlopen(req,timeout=125) as resp:data=json.load(resp)
        break
    except Exception as e:print(host,str(e),flush=True)
if not data:raise SystemExit('No source response; no fallback fabrication')
records=[];seen=set()
for e in data.get('elements',[]):
    t=e.get('tags',{});p=e.get('center',e);lat=p.get('lat');lon=p.get('lon');name=t.get('name','').strip()
    if not name or not isinstance(lat,(int,float)) or not isinstance(lon,(int,float)):continue
    city=next((c for c,(a,b,d,f) in CITIES.items() if a<=lat<=d and b<=lon<=f),None)
    if not city:continue
    ident=f"{e['type']}/{e['id']}"
    if ident in seen:continue
    seen.add(ident)
    address=' '.join(filter(None,[t.get('addr:street'),t.get('addr:housenumber')]))
    website=t.get('contact:website') or t.get('website') or ''
    if not website.startswith(('https://','http://')):website=''
    records.append({'id':'osm-'+ident.replace('/','-'),'name':name,'city':city,'city_note':'Arie aproximativă: confirmați localitatea','address':address,'lat':lat,'lon':lon,'website':website,'source':'https://www.openstreetmap.org/'+ident,'source_type':'osm','status':'needs_review','license':'ODbL 1.0','attribution':'© OpenStreetMap contributors','checked':time.strftime('%Y-%m-%d')})
out=Path('review');out.mkdir(exist_ok=True)
(out/'osm-missing-candidates.json').write_text(json.dumps({'attribution':'© OpenStreetMap contributors','license':'https://www.openstreetmap.org/copyright','notice':'Review only, no automatic publication.','records':records},ensure_ascii=False,indent=2))
for c in CITIES:print(c,sum(r['city']==c for r in records))
print('TOTAL CANDIDATES:',len(records))
if not records:raise SystemExit('No usable records')
