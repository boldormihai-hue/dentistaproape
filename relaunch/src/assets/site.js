'use strict';
const normalize=s=>String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim().toLowerCase();
const q=document.querySelector('[data-filter="q"]'), city=document.querySelector('[data-filter="city"]'), service=document.querySelector('[data-filter="service"]');
const hours=document.querySelector('[data-filter="hours"]');
const cards=[...document.querySelectorAll('[data-clinic]')], count=document.querySelector('[data-count]'), empty=document.querySelector('[data-empty]');
if(q&&city&&service&&count){
 const p=new URLSearchParams(location.search);
 q.value=p.get('q')||''; if(hours&&p.get('hours')==='1')hours.value='1'; if([...city.options].some(o=>o.value===p.get('city')))city.value=p.get('city'); if([...service.options].some(o=>o.value===p.get('service')))service.value=p.get('service');
 function filter(){let n=0;for(const c of cards){const ok=normalize(c.dataset.search).includes(normalize(q.value))&&(!city.value||city.value===c.dataset.city)&&(!service.value||c.dataset.services.split('|').includes(service.value))&&(!hours||!hours.value||c.dataset.hours==='1');c.hidden=!ok;if(ok)n++;}count.textContent=n===1?'1 profil găsit':n+' profiluri găsite'; if(empty)empty.hidden=n!==0; const u=new URL(location.href); for(const [k,v] of [['q',q.value],['city',city.value],['service',service.value],['hours',hours?.value||'']])if(v)u.searchParams.set(k,v);else u.searchParams.delete(k);history.replaceState(null,'',u);}
 q.addEventListener('input',filter);city.addEventListener('change',filter);service.addEventListener('change',filter);if(hours)hours.addEventListener('change',filter);filter();
}
const partner=document.querySelector('[data-request-type]');
if(partner){const option=new URLSearchParams(location.search).get('tip');if([...partner.options].some(x=>x.value===option))partner.value=option;}
function eventCount(event){if(!['page','call','website','directions','partner'].includes(event))return;fetch('/metric.php',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({event}),keepalive:true}).catch(()=>{});}
if(location.protocol==='https:'){eventCount('page');document.addEventListener('click',e=>{const el=e.target.closest('[data-event]');if(el)eventCount(el.dataset.event);});}
const message=document.querySelector('[data-request-status]');
if(message){const s=new URLSearchParams(location.search).get('status');if(['ok','invalid','error'].includes(s)){message.hidden=false;message.textContent={ok:'Cererea a fost înregistrată pentru verificare editorială. Nu a fost inițiată nicio plată.',invalid:'Datele nu sunt valide. Introdu adresa publică a site-ului clinicii, fără parametri sau informații personale.',error:'Cererea nu a putut fi înregistrată. Te rugăm să revii mai târziu.'}[s];}}
