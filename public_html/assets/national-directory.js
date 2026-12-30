'use strict';
(function(){
 const root=document.querySelector('[data-national-directory]');if(!root)return;
 const $=s=>root.querySelector(s), query=$('[data-national-q]'), county=$('[data-national-county]'), city=$('[data-national-city]'), tier=$('[data-national-tier]'), out=$('[data-national-results]'), count=$('[data-national-count]'), more=$('[data-national-more]'), status=$('[data-national-status]');
 const norm=s=>String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim().toLowerCase();
 const validPath=p=>typeof p==='string'&&/^dentisti\/[a-z0-9/-]+\.html$/.test(p);
 const validMapId=p=>/^osm-(node|way|relation)-\d+$/.test(p);
 const validRegistryId=p=>/^cas-[a-f0-9]{16}$/.test(p);
 let rows=[],limit=48;
 const params=new URLSearchParams(location.search);
 const typeOrder={official:0,osm:1,cas:2};
 const labels={official:'Date din site-ul clinicii',osm:'Date OpenStreetMap · neconfirmate',cas:'Registru CAS · 31.03.2026'};
 function make(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text)e.textContent=text;return e;}
 function option(select,value){const o=make('option','',value);o.value=value;select.append(o);}
 function resetCities(){const old=city.value;city.replaceChildren();const blank=make('option','','Toate localitățile');blank.value='';city.append(blank);for(const c of [...new Set(rows.filter(r=>r.kind!=='cas'&&(!county.value||r.county===county.value)).map(r=>r.city).filter(Boolean))].sort((a,b)=>a.localeCompare(b,'ro')))option(city,c);if([...city.options].some(o=>o.value===old))city.value=old;}
 function render(){
  const q=norm(query.value);const found=rows.filter(r=>(!county.value||r.county===county.value)&&(!city.value||r.city===city.value)&&(!q||norm(r.name+' '+r.city+' '+r.county+' '+r.address).includes(q))&&(tier.value==='all'||(tier.value==='locations'?r.kind!=='cas':r.kind===tier.value)));
  const counts={official:0,osm:0,cas:0};found.forEach(r=>counts[r.kind]++);
  count.textContent=`${found.length} rezultate · ${counts.official} documentate · ${counts.osm} cartografice · ${counts.cas} înregistrări CAS`;
  out.replaceChildren();
  for(const r of found.slice(0,limit)){
   const card=make('article','clinic');const label=make('span','tag national-'+r.kind,labels[r.kind]);const title=make('h3','','');const titleLink=make('a','',r.name);titleLink.href=r.href;title.append(titleLink);
   const loc=make('p','muted',r.kind==='cas'?'CAS '+r.county+' · nu indică locația':(r.city?r.city+' · ':'')+r.county+(r.address?' · '+r.address:''));
   const note=make('p','small',r.kind==='osm'?(r.possible_overlap?'Posibilă suprapunere cu un profil existent; verifică locația.':'Sursă comunitară; confirmă locația și disponibilitatea.'):r.kind==='cas'?'Înregistrare istorică, nu contract activ confirmat.':(r.hours_note?r.hours_note:r.hours?'Program publicat: '+r.hours:'Contact și sursă oficială în profil.'));
   const actions=make('div','actions');const link=make('a','btn secondary',r.kind==='cas'?'Vezi înregistrarea':'Vezi profilul');link.href=r.href;actions.append(link);
   if(r.kind==='official'&&/^\+?[\d\s().-]{7,20}$/.test(r.phone||'')){const call=make('a','btn','Sună');call.href='tel:'+r.phone.replace(/[^\d+]/g,'');call.dataset.event='call';actions.append(call);}
   card.append(label,title,loc,note,actions);out.append(card);
  }
  more.hidden=found.length<=limit;if(!found.length)out.append(make('p','notice','Nu am găsit rezultate. Încearcă alt județ sau elimină un filtru.'));
  const u=new URL(location.href);for(const [k,v] of [['q',query.value],['county',county.value],['city',city.value],['tier',tier.value]]){if(v&&!(k==='tier'&&v==='locations'))u.searchParams.set(k,v);else u.searchParams.delete(k);}history.replaceState(null,'',u);
 }
 const fetchJson=path=>fetch(path).then(r=>{if(!r.ok)throw Error(path);return r.json();});
 Promise.allSettled([fetchJson('/data/dentisti.json'),fetchJson('/data/openstreetmap-dentisti.json'),fetchJson('/data/cnas-furnizori-20260331.json')]).then(data=>{
  const errors=data.filter(d=>d.status==='rejected').length;
  if(data[0].status==='fulfilled')rows.push(...data[0].value.dentisti.filter(r=>validPath(r.path)).map(r=>({...r,kind:'official',href:'/'+r.path})));
  if(data[1].status==='fulfilled')rows.push(...data[1].value.records.filter(r=>validMapId(r.id)&&!validPath(r.official_path)).map(r=>({...r,kind:'osm',href:'/profil.php?tip=osm&id='+encodeURIComponent(r.id)})));
  // Registry providers are a separate historical entity class, never counted as locations.
  if(data[2].status==='fulfilled')rows.push(...data[2].value.records.filter(r=>validRegistryId(r.record_id)).map(r=>({...r,city:'',address:'',kind:'cas',href:'/profil.php?tip=cas&id='+encodeURIComponent(r.record_id)})));
  rows.sort((a,b)=>typeOrder[a.kind]-typeOrder[b.kind]||a.county.localeCompare(b.county,'ro')||a.city.localeCompare(b.city,'ro')||a.name.localeCompare(b.name,'ro'));
  for(const c of [...new Set(rows.map(r=>r.county).filter(Boolean))].sort((a,b)=>a.localeCompare(b,'ro')))option(county,c);
  if([...county.options].some(o=>o.value===params.get('county')))county.value=params.get('county');resetCities();
  if([...city.options].some(o=>o.value===params.get('city')))city.value=params.get('city');query.value=params.get('q')||'';
  if(['all','locations','official','osm','cas'].includes(params.get('tier')))tier.value=params.get('tier');if(tier.value==='cas')city.value='';
  status.textContent=errors?`${errors} surse nu au putut fi încărcate; rezultatele afișate sunt parțiale.`:'Date încărcate. Selectează un județ sau caută după nume.';render();
 });
 query.addEventListener('input',()=>{limit=48;render();});county.addEventListener('change',()=>{limit=48;resetCities();render();});city.addEventListener('change',()=>{limit=48;render();});tier.addEventListener('change',()=>{limit=48;if(tier.value==='cas')city.value='';render();});more.addEventListener('click',()=>{limit+=48;render();});
})();
