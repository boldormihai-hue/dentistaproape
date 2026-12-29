from review_queue import build
p=[{'id':'one','name':'Clinică A Smile','city':'Cluj-Napoca','address':'Strada Melodiei 2','website':'https://asmile.ro/contact'}]
c=[
   {'id':'o1','name':'A Smile','city':'Cluj-Napoca','website':'https://www.asmile.ro','address':'Strada Melodiei 2'},
   {'id':'o2','name':'Another Dental','city':'Iași','address':'','website':'https://example.com'},
   {'id':'o2','name':'Another Dental','city':'Iași','address':'Str. Exemplu 1','website':''}]
r=build(p,c)
assert r['candidate_objects']==2 and r['gap']==499
assert r['research_candidates']==1 and r['possible_duplicate_candidates']==1
assert r['tasks'][0]['candidate_id']=='o2'
assert r['tasks'][0]['candidate_address']=='Str. Exemplu 1'
assert 'same_domain' in r['tasks'][1]['possible_matches'][0]['reasons']
assert p==[{'id':'one','name':'Clinică A Smile','city':'Cluj-Napoca','address':'Strada Melodiei 2','website':'https://asmile.ro/contact'}]
print('PASS: editorial queue deduplication, source hints and no automatic publication')
