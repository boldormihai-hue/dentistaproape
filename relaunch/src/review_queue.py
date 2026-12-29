"""Generate an editorial queue; NEVER publish candidates or change curated.json.

Use the OSM map extract by default, optionally supply review-only candidate files
from import_osm.py / import_missing_osm.py. The results are discovery hints,
not clinic evidence. Preserve ODbL attribution and manually verify every record.
"""
import argparse
import collections
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
GOAL = 500

def normalise(value):
    return ' '.join(re.findall(r'[a-z0-9]+', unicodedata.normalize('NFKD', value or '').encode('ascii', 'ignore').decode().lower()))

def host(url):
    h = (urlparse(url or '').hostname or '').removeprefix('www.')
    return h if h not in {'facebook.com', 'instagram.com', 'maps.google.com', 'google.com', 'linktr.ee', 'wixsite.com', 'wordpress.com'} else ''

def build(profiles, candidates):
    by_city = collections.defaultdict(list)
    for p in profiles:
        by_city[p['city']].append(p)
    city_count = collections.Counter(p['city'] for p in profiles)
    # Candidates can occur both in the public map and in a discovery extract.
    # Consolidate only by original OSM ID; do not merge on a similar name.
    unique = {}
    for c in candidates:
        if not c.get('id') or not c.get('name') or not c.get('city'):
            continue
        if c['id'] not in unique:
            unique[c['id']] = dict(c)
        else:
            for field in ('website','address'):
                if not unique[c['id']].get(field) and c.get(field):
                    unique[c['id']][field] = c[field]
    tasks = []
    for c in unique.values():
        n = normalise(c['name'])
        verified = by_city[c['city']]
        matches = []
        for p in verified:
            pn = normalise(p['name'])
            p_host, c_host = host(p.get('website')), host(c.get('website'))
            reasons = []
            if pn == n or (min(len(n),len(pn)) >= 8 and (n in pn or pn in n)):
                reasons.append('similar_name')
            if p_host and p_host == c_host:
                reasons.append('same_domain')
            a, pa = normalise(c.get('address')), normalise(p.get('address'))
            if a and a == pa:
                reasons.append('same_address')
            if reasons:
                matches.append({'profile_id':p['id'],'reasons':reasons})
        category = 'check_possible_duplicate' if matches else 'research_official_source'
        # Cluj is the agreed pilot. Favor source hints and under-covered cities.
        score = (20 if c['city']=='Cluj-Napoca' else 0) + (15 if host(c.get('website')) else 0) + (5 if c.get('address') else 0) + max(0,10-city_count[c['city']])
        tasks.append({
            'candidate_id':c['id'],'name':c['name'],'city':c['city'],
            'osm_object_url':c.get('source'),'candidate_address':c.get('address') or None,
            'website_hint':c.get('website') or None,'action':category,
            'possible_matches':matches,'priority':score,
            'search_query':f"{c['name']} {c['city']} contact cabinet stomatologic adresă telefon site oficial",
            'required_evidence':['official clinic source','public appointment phone','working location','dental specialty','duplicate review'],
        })
    tasks.sort(key=lambda t:(t['action']!='research_official_source',-t['priority'],t['city'],normalise(t['name'])))
    return {'attribution':'© OpenStreetMap contributors','license':'https://www.openstreetmap.org/copyright','notice':'Private editorial discovery queue. Never publish as verified data. Similar names/domains/addresses are only possible matches; chains can have multiple sites.','official_profiles':len(profiles),'goal':GOAL,'gap':max(0,GOAL-len(profiles)),'candidate_objects':len(tasks),'research_candidates':sum(t['action']=='research_official_source' for t in tasks),'possible_duplicate_candidates':sum(t['action']=='check_possible_duplicate' for t in tasks),'tasks':tasks}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profiles',type=Path,default=ROOT/'src/curated.json')
    parser.add_argument('--candidate',type=Path,action='append')
    parser.add_argument('--output',type=Path,default=ROOT/'review/editorial-queue.json')
    args=parser.parse_args()
    profiles=json.loads(args.profiles.read_text())
    candidates=[]
    for f in args.candidate or [ROOT/'src/osm_map.json']:
        data=json.loads(f.read_text())
        candidates.extend(data.get('records',[]))
    result=build(profiles,candidates)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='tasks'},ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
