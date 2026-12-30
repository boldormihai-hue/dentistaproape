import json
from pathlib import Path
from prepare_data import slug
rows=[]
def add(id,name,city,address,phone,url,services=()):
    rows.append({'id':id,'name':name,'city':city,'address':address,'phone':phone,'website':url,'source':url,'source_type':'official','checked':'2026-12-29','services':list(services),'status':'sourced'})
add('eb-dent-cluj-napoca','EB Dent','Cluj-Napoca','Str. Emil Isac 21','0753 755 881','https://ebdent.ro/clinica-stomatologica-eb-dent-cluj-napoca/',['Implantologie','Protetică','Endodonție'])
add('a-smile-implant-dentar-cluj','A Smile','Cluj-Napoca','Str. Melodiei 2','0730 618 888','https://asmile.ro/contact-clinica-dentara-cluj-stomatologie-zorilor-cluj/')
add('nest-dental-clinic-cluj-napoca','Nest Dental Clinic','Cluj-Napoca','Str. Scorțarilor 12','0748 151 225','https://nestdental.ro/',['Implantologie','Ortodonție','Albire dentară'])
add('life-dental-spa-cluj-napoca','Life Dental Spa','Cluj-Napoca','Str. Republicii 120','0318 282 274','https://www.lifedentalspa.ro/cluj/')
add('dental-elite-brasov-centrul-nou','Dental Elite – Mihai Viteazul','Brașov','Str. Mihai Viteazul 22','0368 800 999','https://www.dentalelite.ro/contact/')
add('dental-elite-brasov-coresi','Dental Elite – Coresi','Brașov','Str. Camil Petrescu 2','0753 018 400','https://www.dentalelite.ro/contact/')
add('dent-estet-brasov-brasov-centru-zona-cetate','DENT ESTET','Brașov','Str. Castelului 108','0757 08 98 68','https://dentestet.ro/locatii/brasov')
add('dental-premier-bucuresti-maria-rosetti-universitate','Dental Premier','București','Str. Maria Rosetti 26A','0748 882 647','https://www.dentalpremier.ro/contact/')
add('dent-estet-stomatologie-premium-si-estetica-dentara-bucuresti-aviatorilor-sector-1','DENT ESTET – Aviatorilor 15','București','Bd. Aviatorilor 15','0747 10 40 90','https://dentestet.ro/contact')
add('dent-estet-aviatorilor-98','DENT ESTET – Aviatorilor 98','București','Bd. Aviatorilor 98','0746 35 83 58','https://dentestet.ro/contact')
add('dent-estet-unirii','DENT ESTET – Unirii','București','Bd. Dimitrie Cantemir 1','0735 30 09 06','https://dentestet.ro/contact')
add('dental-elite-dorobanti','Dental Elite – Dorobanți','București','Str. Sergent Gheorghe Anghel 4','0731 000 900','https://www.dentalelite.ro/contact/')
add('dental-elite-afi','Dental Elite – AFI','București','Bd. Timișoara 4A','0752 021 215','https://www.dentalelite.ro/contact/')
for city,address,phone,url in [
('Sibiu','Str. Moldovei 1A','0756 100 911','https://dentestet.ro/locatii/sibiu'),
('Oradea','Str. Gheorghe Doja 57B','0757 573 757','https://dentestet.ro/locatii/oradea'),
('Craiova','Bd. Nicolae Titulescu 8','0747 150 909','https://dentestet.ro/locatii/craiova'),
('Ploiești','Str. Rahovei 32','0751 602 020','https://dentestet.ro/en/locations/ploiesti')]:
    add('dent-estet-'+slug(city),'DENT ESTET',city,address,phone,url)
add('dent-estet-kids-sibiu','DENT ESTET 4 KIDS','Sibiu','Str. Bahluiului 9','0754 200 011','https://dentestet.ro/locatii/sibiu',['Stomatologie copii'])
for city,address,url in [
('Iași','Str. Nicolae Gane 2','https://www.lifedentalspa.ro/iasi/'),
('Brașov','Str. Lungă 159','https://www.lifedentalspa.ro/'),
('Pitești','Str. Mihail Kogălniceanu 7, bl. EFI 1','https://www.lifedentalspa.ro/'),
('Craiova','Str. Sfântu Dumitru 8','https://www.lifedentalspa.ro/craiova/'),
('Arad','Str. Ceaikovski, colț cu Str. Ion Rusu Șirianu 6','https://www.lifedentalspa.ro/'),
('Constanța','Str. Farului 2B','https://www.lifedentalspa.ro/'),
('Timișoara','Str. Independenței 11','https://www.lifedentalspa.ro/'),
('Oradea','Str. Leagănului 13A','https://www.lifedentalspa.ro/oradea/')]:
    add('life-dental-spa-'+slug(city),'Life Dental Spa',city,address,'0318 282 274',url)
Path(__file__).with_name('curated.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
