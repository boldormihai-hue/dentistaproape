import json,re,unicodedata
from pathlib import Path
R=Path(__file__).resolve().parent
def slug(s): return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')
def get_path(d, paths):
    m=[p for p in paths if p.endswith('/'+d['slug']+'.html')]
    assert len(m)==1,(d['slug'],m)
    return m[0].removeprefix('public_html/')
raw=json.loads((R.parent/'recovery.json').read_text())
legacy=[{'id':d['slug'],'name':d['nume'].split(' – ')[0].split(' - ')[0], 'city':d['oras'], 'path':get_path(d,[p['path'] for p in raw['files']]),'status':'pending'} for d in raw['data']['dentisti']]
for d in legacy:
    if d['id'] in ['city-center-brasov-centru','clinica-orl-dr-daniela-ionescu-brasov-grivitei-aurel-vlaicu']: d['status']='excluded'
(R/'legacy.json').write_text(json.dumps(legacy,ensure_ascii=False,indent=2))
