"""Generate review-only candidates from OpenStreetMap; never publish automatically."""
import json,re,time,urllib.request,urllib.parse,unicodedata
from pathlib import Path
CITIES={
 'București':(44.35,25.95,44.55,26.25),'Cluj-Napoca':(46.70,23.48,46.84,23.70),
 'Iași':(47.10,27.50,47.23,27.68),'Timișoara':(45.69,21.15,45.82,21.32),
 'Brașov':(45.60,25.53,45.71,25.70),'Constanța':(44.12,28.54,44.25,28.72),
 'Craiova':(44.27,23.72,44.36,23.87),'Oradea':(46.99,21.86,47.12,22.00),
 'Sibiu':(45.75,24.08,45.86,24.22),'Ploiești':(44.90,25.94,44.99,26.09),
 'Arad':(46.13,21.23,46.23,21.39),'Pitești':(44.80,24.81,44.92,24.95)}
def norm(s):return re.sub(r'[^a-z0-9]+',' ',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip()
output=[];seen=set();names=set();errors=[]
for city,box in CITIES.items():
    area=','.join(map(str,box))
    q=f'[out:json][timeout:60];(nwr["amenity"="dentist"]["name"]({area});nwr["healthcare"="dentist"]["name"]({area}););out center;'
    for host in ['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter']:
        try:
            u=host+'?'+urllib.parse.urlencode({'data':q})
            req=urllib.request.Request(u,headers={'User-Agent':'DentistAproape/1.0 (dentistaproape.com; public data research)'})
            with urllib.request.urlopen(req,timeout=100) as resp: data=json.load(resp)
            break
        except Exception as e: print(city,host,str(e));data=None
    if data is None:errors.append(city);continue
    for d in data.get('elements',[]):
        t=d.get('tags',{});name=t.get('name','').strip()
        if not name or norm(name) in ('dentist','cabinet stomatologic','stomatologie'):continue
        pos=d.get('center',d);lat=pos.get('lat');lon=pos.get('lon')
        if not isinstance(lat,(int,float)) or not isinstance(lon,(int,float)):continue
        address=' '.join(filter(None,[t.get('addr:street'),t.get('addr:housenumber')]))
        key=(city,norm(name),norm(address) or (round(lat,3),round(lon,3)))
        ident=f"{d['type']}/{d['id']}"
        if key in names or ident in seen:continue
        names.add(key);seen.add(ident)
        web=t.get('contact:website') or t.get('website') or ''
        if not web.startswith(('https://','http://')):web=''
        output.append({'id':'osm-'+ident.replace('/','-'),'name':name,'city':city,'address':address,'lat':lat,'lon':lon,'website':web,'source':'https://www.openstreetmap.org/'+ident,'source_type':'osm','status':'needs_review','license':'ODbL 1.0','attribution':'© OpenStreetMap contributors','checked':time.strftime('%Y-%m-%d')})
    print(city,len([r for r in output if r['city']==city]),flush=True)
    time.sleep(2)
out=Path('review');out.mkdir(exist_ok=True)
(out/'osm-candidates.json').write_text(json.dumps({'attribution':'© OpenStreetMap contributors','license':'https://www.openstreetmap.org/copyright','notice':'Candidate listings only. Look up official website and confirm location, specialty, and duplicate matches before publishing.','failed_cities':errors,'records':output},ensure_ascii=False,indent=2))
print(f'TOTAL candidate records: {len(output)}; failed cities: {errors}')
if not output:raise SystemExit('No source data: do not publish or treat as success')
