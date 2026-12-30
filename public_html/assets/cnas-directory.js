'use strict';
(function(){
 const root=document.querySelector('[data-cnas-directory]');if(!root)return;
 const $=s=>root.querySelector(s), query=$('[data-cnas-q]'), county=$('[data-cnas-county]'), count=$('[data-cnas-count]'), out=$('[data-cnas-results]'), more=$('[data-cnas-more]'), status=$('[data-cnas-status]');
 const norm=s=>String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim().toLowerCase();
 let rows=[],limit=60;
 function render(){
  const q=norm(query.value);const found=rows.filter(x=>(!county.value||x.county===county.value)&&norm(x.name).includes(q));
  count.textContent=found.length+(found.length===1?' înregistrare furnizor–CAS':' înregistrări furnizor–CAS');
  out.replaceChildren();
  for(const x of found.slice(0,limit)){
   const a=document.createElement('article'),title=document.createElement('h3'),desc=document.createElement('p'),badge=document.createElement('span');
   a.className='clinic';badge.className='tag';badge.textContent='Contract la 31.03.2026';title.textContent=x.name;desc.className='muted';desc.textContent='CAS '+x.county+' · adresă și telefon neincluse în registru';a.append(badge,title,desc);
   if(x.profile_path&&/^dentisti\/[a-z0-9/-]+\.html$/.test(x.profile_path)){
    const link=document.createElement('a');link.className='btn secondary';link.href='/'+x.profile_path;link.textContent='Profil asociat entității';const actions=document.createElement('div');actions.className='actions';actions.append(link);a.append(actions);
   }
   if(/^cas-[a-f0-9]{16}$/.test(x.record_id||'')){const detail=document.createElement('a');detail.className='btn secondary';detail.href='/profil.php?tip=cas&id='+encodeURIComponent(x.record_id);detail.textContent='Vezi înregistrarea';a.append(detail);}
   out.append(a);
  }
  more.hidden=found.length<=limit;if(!found.length){const p=document.createElement('p');p.className='notice';p.textContent='Nu am găsit furnizori pentru selecția ta. Încearcă denumirea juridică sau alt județ.';out.append(p);}
 }
 fetch('/data/cnas-furnizori-20260331.json').then(r=>{if(!r.ok)throw Error('load');return r.json();}).then(data=>{
   rows=data.records.filter(r=>typeof r.name==='string'&&typeof r.county==='string');
   for(const c of [...new Set(rows.map(r=>r.county))].sort((a,b)=>a.localeCompare(b,'ro'))){const o=document.createElement('option');o.value=o.textContent=c;county.append(o);}
   if(typeof location!=='undefined'){const p=new URLSearchParams(location.search);const c=p.get('county');if([...county.options].some(o=>o.value===c))county.value=c;query.value=p.get('q')||'';}
   status.textContent='Registru încărcat. Caută denumirea juridică sau selectează casa județeană.';
   render();
 }).catch(()=>{status.textContent='Registrul nu a putut fi încărcat. Descarcă documentul original de la CNAS.';});
 query.addEventListener('input',()=>{limit=60;render();});county.addEventListener('change',()=>{limit=60;render();});more.addEventListener('click',()=>{limit+=60;render();});
})();
