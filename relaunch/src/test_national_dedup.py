from prepare_national import *
from copy import deepcopy
base={'id':'osm-node-1','name':'Example Dent','county':'Cluj','city':'Cluj-Napoca','address':'Strada Exemplu 10','lat':46.76,'lon':23.59,'phone':'0755 123 000','website':'https://exampledent.ro','source':'https://www.openstreetmap.org/node/1'}
other={**base,'id':'osm-way-2','source':'https://www.openstreetmap.org/way/2','lat':46.76005}
branch={**base,'id':'osm-node-3','source':'https://www.openstreetmap.org/node/3','address':'Strada Exemplu 11','lat':46.7606}
assert osm_relation(base,other)
assert not osm_relation(base,branch)
official={'id':'example-dent','name':'Example Dent','city':'Cluj-Napoca','address':'Str. Exemplu nr. 10','phone':'+40 755123000','website':'https://exampledent.ro/contact'}
assert official_match(base,official)
assert not official_match(branch,official)
raw={'records':[base,other,branch],'stats':{},'source_details':'test'}
out,audit=prepare(raw,[official],{})
assert len(out['records'])==2 and len(audit['duplicate_osm_objects'])==1 and len(audit['official_location_matches'])==1
assert len(audit['possible_official_location_matches'])==1
print('PASS: location dedup, branch preservation, verified profile link, ambiguous separate')
