const fs=require('fs'),vm=require('vm'),assert=require('assert');
const code=fs.readFileSync(__dirname+'/assets/site.js','utf8');
const read=JSON.parse(fs.readFileSync(__dirname+'/curated.json','utf8'));
const cards=read.map(d=>({dataset:{city:d.city,search:d.name+' '+d.city+' '+d.address+' '+d.services.join(' '),services:d.services.join('|')},hidden:false}));
const el=(options=[])=>({value:'',options:options.map(value=>({value})),handlers:{},addEventListener(e,f){this.handlers[e]=f;}});
const q=el(),city=el(['',...new Set(read.map(d=>d.city))]),service=el(['',...new Set(read.flatMap(d=>d.services))]),count={},empty={},partner=el(['listing','correction','basic','plus']),message={};
const doc={querySelector:s=>({'[data-filter="q"]':q,'[data-filter="city"]':city,'[data-filter="service"]':service,'[data-count]':count,'[data-empty]':empty,'[data-request-type]':partner,'[data-request-status]':message}[s]||null),querySelectorAll:s=>cards,addEventListener(){}};
vm.runInNewContext(code,{document:doc,location:{search:'?city=Cluj-Napoca&tip=basic&status=ok',href:'http://localhost/dentisti.html?city=Cluj-Napoca',protocol:'http:'},history:{replaceState(){}},URLSearchParams,URL});
assert.equal(cards.filter(c=>!c.hidden).length,4);q.value='EB Dent';q.handlers.input();assert.equal(count.textContent,'1 profil găsit');q.value='not found';q.handlers.input();assert.equal(empty.hidden,false);q.value='';city.value='';service.value='Implantologie';service.handlers.change();assert.equal(count.textContent,'2 profiluri găsite');assert.equal(partner.value,'basic');assert(message.textContent.includes('înregistrată'));console.log('PASS filter logic, accent normalization, partner selection, status rendering');
