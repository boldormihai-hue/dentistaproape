const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
class E{
 constructor(){this.value='';this.children=[];this.handlers={};this.hidden=false;this.dataset={};}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(){this.children=[];this.value=''}
 addEventListener(e,fn){this.handlers[e]=fn}
 get options(){return this.children}
}
const keys=['q','county','city','tier','results','count','more','status'];
const el=Object.fromEntries(keys.map(k=>['[data-national-'+k+']',new E()]));
for(const k of ['county','city']){const blank=new E();el['[data-national-'+k+']'].append(blank)}
const tier=el['[data-national-tier]'];tier.value='locations';
const q=el['[data-national-q]'],county=el['[data-national-county]'],city=el['[data-national-city]'],results=el['[data-national-results]'],count=el['[data-national-count]'];
const doc={querySelector:s=>({querySelector:k=>el[k]}),createElement:()=>new E()};
const site=path.join(__dirname,'../site');
const datasets=Object.fromEntries(['/data/dentisti.json','/data/openstreetmap-dentisti.json','/data/cnas-furnizori-20260331.json'].map(p=>[p,JSON.parse(fs.readFileSync(site+p))]));
const loc={search:'',href:'https://dentistaproape.com/cabinete.html'};
const updated=[];
vm.runInNewContext(fs.readFileSync(__dirname+'/assets/national-directory.js','utf8'),{document:doc,location:loc,history:{replaceState(a,b,u){updated.push(String(u))}},URL,URLSearchParams,fetch:p=>Promise.resolve({ok:true,json:()=>Promise.resolve(datasets[p])})});
setImmediate(()=>{
 const docs=datasets['/data/dentisti.json'].dentisti,osm=datasets['/data/openstreetmap-dentisti.json'].records.filter(r=>!r.official_path),cas=datasets['/data/cnas-furnizori-20260331.json'].records;
 assert(count.textContent.startsWith((docs.length+osm.length)+' rezultate'));
 assert.equal(county.options.length,43);assert.equal(results.children.length,48);
 el['[data-national-more]'].handlers.click();assert.equal(results.children.length,96);
 county.value='Cluj';county.handlers.change();
 assert(city.options.some(x=>x.value==='Cluj-Napoca'));
 city.value='Cluj-Napoca';city.handlers.change();q.value='offident';q.handlers.input();
 assert(results.children[0].children[1].children[0].textContent.includes('Offident'));
 q.value='';tier.value='cas';tier.handlers.change();assert.equal(city.value,'');
 assert(count.textContent.startsWith(cas.filter(x=>x.county==='Cluj').length+' rezultate'));
 assert(results.children[0].children[1].children[0].href.startsWith('/profil.php?tip=cas&id=cas-'));
 county.value='';county.handlers.change();tier.value='osm';tier.handlers.change();
 assert(count.textContent.startsWith(osm.length+' rezultate'));
 assert(results.children[0].children[1].children[0].href.startsWith('/profil.php?tip=osm&id=osm-'));
 assert(updated.length>5);console.log('PASS national directory: actual 42-jurisdiction data, tier counts, filters, pagination, links, history');
});
