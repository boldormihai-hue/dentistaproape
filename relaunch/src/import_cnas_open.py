#!/usr/bin/env python3
"""Reproduce the licensed March 2026 CNAS snapshot. Source file stays private.
Download from the data.gov.ro resource listed below; install xlrd.
"""
import argparse,json,unicodedata
from pathlib import Path
import xlrd
ROOT=Path(__file__).parent
LABELS={'AB':'Alba','AG':'Argeș','AR':'Arad','B':'București','BC':'Bacău','BH':'Bihor','BN':'Bistrița-Năsăud','BR':'Brăila','BT':'Botoșani','BV':'Brașov','BZ':'Buzău','CJ':'Cluj','CL':'Călărași','CS':'Caraș-Severin','CT':'Constanța','CV':'Covasna','DB':'Dâmbovița','DJ':'Dolj','GJ':'Gorj','GL':'Galați','GR':'Giurgiu','HD':'Hunedoara','HR':'Harghita','IF':'Ilfov','IL':'Ialomița','IS':'Iași','MH':'Mehedinți','MM':'Maramureș','MS':'Mureș','NT':'Neamț','OT':'Olt','PH':'Prahova','SB':'Sibiu','SJ':'Sălaj','SM':'Satu Mare','SV':'Suceava','TL':'Tulcea','TM':'Timiș','TR':'Teleorman','VL':'Vâlcea','VN':'Vrancea','VS':'Vaslui'}
SOURCE='https://data.gov.ro/dataset/lista-furnizori/resource/308000ab-0215-4c2a-b4c7-5ab718842437'
def sortkey(s):return unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().casefold()
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True,help='Output reviewed snapshot separately; do not overwrite public data automatically.');a=p.parse_args()
 sheet=xlrd.open_workbook(str(a.source)).sheet_by_index(0)
 assert sheet.row_values(0)==['Numar contract','Cod fiscal furnizor','Tip furnizor','Nume furnizor','Cod CAS','Nume CAS']
 records=[];seen=set()
 # Preserve the independently verified legal identity association from reviewed curated data.
 links={(d['cas_snapshot']['provider'].casefold(),d['cas_snapshot']['county']):d['id'] for d in json.loads((ROOT/'curated.json').read_text()) if d.get('cas_snapshot',{}).get('date')=='2026-03-31'}
 for i in range(1,sheet.nrows):
  kind,name,cas=sheet.cell_value(i,2),sheet.cell_value(i,3),sheet.cell_value(i,4)
  assert kind=='Stomatologie' and cas.startswith('CAS-') and cas[4:] in LABELS
  name=' '.join(name.split());county=LABELS[cas[4:]];key=(name.casefold(),county)
  if key in seen:continue
  seen.add(key);r={'name':name,'county':county}
  if key in links:r['profile_id']=links[key]
  records.append(r)
 records.sort(key=lambda r:(sortkey(r['county']),sortkey(r['name'])))
 assert len(records)==3698 and len({r['county'] for r in records})==42
 data={'publisher':'Casa Națională de Asigurări de Sănătate','source':SOURCE,'title':'Contracte STOM 31.03.2026.xls','snapshot':'2026-03-31','license':'CC BY 4.0','license_url':'https://creativecommons.org/licenses/by/4.0/','transformation':'Extracted provider names and contracting CAS jurisdiction only; normalized whitespace; no fiscal or contract identifiers; no current-status inference. One row per provider/CAS combination.','records':records}
 a.output.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
 print(len(records),'provider/CAS rows in',len({r['county'] for r in records}),'jurisdictions')
if __name__=='__main__':main()
