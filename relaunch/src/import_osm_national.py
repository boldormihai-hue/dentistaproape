#!/usr/bin/env python3
"""Extract Romanian dental POIs and admin boundaries from a Geofabrik OSM PBF.

Public ODbL source. No contributor metadata, competitor data or geocoding API.
Usage: python -m pip install osmium shapely; python src/import_osm_national.py PBF --output review/national/osm-pois.json
"""
import argparse, datetime, json, math, re, sys
from pathlib import Path
from urllib.parse import urlsplit
import osmium
import shapely
from shapely import wkb
from shapely.geometry import Point
from shapely.strtree import STRtree

SOURCE='https://download.geofabrik.de/europe/romania.html'
COUNTIES={'AB':'Alba','AG':'Argeș','AR':'Arad','B':'București','BC':'Bacău','BH':'Bihor','BN':'Bistrița-Năsăud','BR':'Brăila','BT':'Botoșani','BV':'Brașov','BZ':'Buzău','CJ':'Cluj','CL':'Călărași','CS':'Caraș-Severin','CT':'Constanța','CV':'Covasna','DB':'Dâmbovița','DJ':'Dolj','GJ':'Gorj','GL':'Galați','GR':'Giurgiu','HD':'Hunedoara','HR':'Harghita','IF':'Ilfov','IL':'Ialomița','IS':'Iași','MH':'Mehedinți','MM':'Maramureș','MS':'Mureș','NT':'Neamț','OT':'Olt','PH':'Prahova','SB':'Sibiu','SJ':'Sălaj','SM':'Satu Mare','SV':'Suceava','TL':'Tulcea','TM':'Timiș','TR':'Teleorman','VL':'Vâlcea','VN':'Vrancea','VS':'Vaslui'}
FACTORY=osmium.geom.WKBFactory()

def dental(t):
    if t.get('disused')=='yes' or t.get('abandoned')=='yes':return False
    if t.get('amenity')=='dentist' or t.get('healthcare')=='dentist':return True
    special=set(re.split('[;,]',t.get('healthcare:speciality','').lower()))
    return bool(special & {'dentistry','orthodontics','endodontics','oral_surgery'}) and (t.get('healthcare') in ('clinic','doctor','doctors','specialist') or t.get('amenity') in ('clinic','doctors'))

def clean(x,m=250):
    return re.sub(r'\s+',' ',str(x or '')).strip()[:m]
def web(x):
    x=clean(x,400)
    if not x:return ''
    if x.startswith('www.'):x='https://'+x
    try:
        u=urlsplit(x)
        if u.scheme in ('https','http') and u.hostname and '.' in u.hostname and not u.username and not u.password and not any(c.isspace() for c in x):return x
    except ValueError:pass
    return ''
def telephone(x):
    # Professional contact tags only. Preserve one complete number, not partial strings.
    x=clean(x,90).split(';')[0].split('/')[0].strip()
    return x if re.fullmatch(r'[+0-9(). -]+',x or '') and 7<=len(re.sub(r'\D','',x))<=15 else ''

def record(t,kind,ident,lon,lat):
    row={'id':f'osm-{kind}-{ident}','name':clean(t.get('name:ro') or t.get('name')),'lat':round(lat,7),'lon':round(lon,7),'source':f'https://www.openstreetmap.org/{kind}/{ident}', 'address':' '.join(filter(None,[clean(t.get('addr:street') or t.get('addr:place')),clean(t.get('addr:housenumber'))])),'addr_city':clean(t.get('addr:city')),'website':web(t.get('contact:website') or t.get('website')),'phone':telephone(t.get('contact:phone') or t.get('phone')),'hours':clean(t.get('opening_hours'),150),'operator':clean(t.get('operator')), 'source_type':'osm','status':'mapped_unconfirmed'}
    if not row['name'] and row['operator']:row['name']=row['operator'];row['name_basis']='operator'
    row.pop('operator',None)
    return row

class Extract(osmium.SimpleHandler):
    def __init__(self):
        super().__init__();self.records={};self.counties=[];self.municipal=[];self.country=[];self.geom_errors=0;self.matched=set()
    def add(self,t,k,i,p):
        if p and not p.is_empty and math.isfinite(p.x) and math.isfinite(p.y):self.records[f'osm-{k}-{i}']=record(t,k,i,p.x,p.y)
    def node(self,n):
        if dental(n.tags):
            self.matched.add(('node',n.id))
            if n.location.valid():self.add(n.tags,'node',n.id,Point(n.location.lon,n.location.lat))
    def way(self,w):
        if dental(w.tags):
            self.matched.add(('way',w.id))
            coords=[(n.lon,n.lat) for n in w.nodes if n.location.valid()]
            if coords:self.add(w.tags,'way',w.id,Point(sum(c[0] for c in coords)/len(coords),sum(c[1] for c in coords)/len(coords)))
    def relation(self,r):
        if dental(r.tags):self.matched.add(('relation',r.id))
    def area(self,a):
        t=a.tags;kind='way' if a.from_way() else 'relation';ident=a.orig_id();d=dental(t)
        county=t.get('ISO3166-2','');is_county=t.get('boundary')=='administrative' and t.get('admin_level')=='4' and county.startswith('RO-') and county[3:] in COUNTIES
        is_country=t.get('boundary')=='administrative' and t.get('admin_level')=='2' and t.get('ISO3166-1')=='RO'
        is_muni=t.get('boundary')=='administrative' and t.get('admin_level')=='8' and bool(t.get('name:ro') or t.get('name'))
        if not (d or is_county or is_muni or is_country):return
        try:
            g=wkb.loads(FACTORY.create_multipolygon(a),hex=True)
            if not g.is_valid:g=shapely.make_valid(g)
            if g.is_empty:return
        except Exception:
            self.geom_errors+=1;return
        if d:self.matched.add((kind,ident));self.add(t,kind,ident,g.representative_point())
        if is_county:self.counties.append((COUNTIES[county[3:]],g))
        if is_muni:self.municipal.append((clean(t.get('name:ro') or t.get('name')),g))
        if is_country:self.country.append(g)

def extract(args):
    print('Reading PBF',args.pbf,flush=True)
    reader=osmium.io.Reader(str(args.pbf));header=reader.header();stamp=header.get('osmosis_replication_timestamp') or header.get('timestamp') or '' ;reader.close()
    x=Extract();x.apply_file(str(args.pbf),locations=True,idx='flex_mem')
    print('Extracted',len(x.records),'POIs;',len(x.counties),'county geometries;',len(x.municipal),'local zones; geometry errors',x.geom_errors,flush=True)
    names=set(n for n,g in x.counties)
    if names!=set(COUNTIES.values()):raise SystemExit(f'Incomplete county boundaries: missing {set(COUNTIES.values())-names}')
    ctree=STRtree([g for n,g in x.counties]);mtree=STRtree([g for n,g in x.municipal]);results=[];outside=[];unlocated=[]
    for r in x.records.values():
        p=Point(r['lon'],r['lat']);indices=ctree.query(p,predicate='covered_by')
        if not len(indices):outside.append(r['id']);continue
        idx=min(indices,key=lambda i:x.counties[i][1].area);r['county']=x.counties[idx][0]
        mi=mtree.query(p,predicate='covered_by');city=r.pop('addr_city')
        if city:r['city']=city;r['location_basis']='addr:city'
        elif r['county']=='București':r['city']='București';r['location_basis']='county_boundary'
        elif len(mi):r['city']=x.municipal[min(mi,key=lambda i:x.municipal[i][1].area)][0];r['location_basis']='municipal_boundary'
        else:r['city']=r['county'];r['location_basis']='county_only';unlocated.append(r['id'])
        if not r['name']:r['name']='Cabinet stomatologic fără denumire în OSM';r['name_basis']='generic'
        r['checked']=args.checked
        results.append(r)
    results.sort(key=lambda r:(r['county'],r['city'],r['name'],r['id']))
    out={'attribution':'© OpenStreetMap contributors','license':'ODbL 1.0','license_url':'https://opendatacommons.org/licenses/odbl/1-0/','source_details':SOURCE,'data_timestamp':stamp,'checked':args.checked,'notice':'Date cartografice comunitare de pe întreg teritoriul României; nicio confirmare individuală. Județ din delimitarea OSM; localitate din addr:city sau UAT aproximativă. Datele de contact sunt cele etichetate public în OSM.','county_boundaries':sorted(names),'stats':{'matched_objects':len(x.matched),'with_geometry':len(x.records),'country_pois':len(results),'without_geometry':len(x.matched)-len(x.records),'outside_counties':len(outside),'county_only':len(unlocated),'geometry_errors':x.geom_errors},'records':results}
    args.output.parent.mkdir(exist_ok=True,parents=True);args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(out['stats']),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('pbf',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--checked',default=datetime.date.today().isoformat());extract(p.parse_args())
