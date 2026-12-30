'use strict';
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const script = fs.readFileSync(__dirname+'/assets/analytics.js','utf8');
const id = 'G-5S8SZ3NWS1';
function run({path='/',search='',hash='',referrer='',choice=null,expired=false,enabled=true}={}) {
  const handlers = {}, appended = [], cookies = [];
  let value = choice ? JSON.stringify({choice,until:Date.now()+(expired?-1000:10**8)}) : null;
  let reloads = 0;
  const node = (label) => ({hidden:true,textContent:'',addEventListener:(type,fn)=>{handlers[label]=fn;},setAttribute(){},querySelector:selector=>node(selector)});
  const panel = node('panel'), pref = node('pref'), status = node('status');
  const doc = {referrer, getElementById:()=>({textContent:JSON.stringify({enabled,measurement_id:id})}),
    querySelector:s=>({'[data-analytics-panel]':panel,'[data-analytics-preferences]':pref,'[data-analytics-status]':status}[s]),
    createElement:()=>({}),head:{appendChild:n=>appended.push(n)}};
  Object.defineProperty(doc,'cookie',{set:x=>cookies.push(x)});
  const context = {document:doc,window:{},location:{origin:'https://dentistaproape.com',pathname:path,search,hash,reload:()=>reloads++},
    localStorage:{getItem:()=>value,setItem:(k,v)=>{value=v;}},URL,Date,JSON,Number,Map,encodeURIComponent};
  vm.runInNewContext(script,context);
  return {appended,panel,handlers,cookies,context,get reloads(){return reloads;},
    get pref(){return JSON.parse(value||'null');},get calls(){return (context.window.dataLayer||[]).map(x=>Array.from(x));}};
}
let a = run();
assert.equal(a.appended.length,0); assert.equal(a.calls.length,0); assert.equal(a.panel.hidden,false);
a.handlers['[data-analytics-accept]']();
assert.equal(a.appended.length,1); assert.equal(a.appended[0].src,'https://www.googletagmanager.com/gtag/js?id='+id);
assert.equal(a.appended[0].referrerPolicy,'no-referrer'); assert.equal(a.pref.choice,'granted');
assert.equal(a.calls.filter(c=>c[0]==='event'&&c[1]==='page_view').length,1);
assert.equal(a.calls.find(c=>c[0]==='config')[2].send_page_view,false);
assert.equal(a.calls.find(c=>c[0]==='config')[2].allow_google_signals,false);
assert.equal(a.calls.find(c=>c[0]==='consent'&&c[1]==='update')[2].ad_storage,'denied');
a.handlers['[data-analytics-decline]']();
assert.equal(a.pref.choice,'denied'); assert.equal(a.reloads,1);
assert.equal(a.context.window['ga-disable-'+id],true); assert(a.cookies.length>0);
for (const opts of [{choice:'denied'},{choice:'granted',expired:true},{enabled:false,choice:'granted'},
  {choice:'granted',path:'/dentisti.html'},{choice:'granted',path:'/dentisti/cluj/dent.html'},
  {choice:'granted',path:'/orase/cluj-napoca/urgente-stomatologice.html'},
  {choice:'granted',path:'/harta.html'},{choice:'granted',path:'/cnas.html'},{choice:'granted',path:'/contact.html'},
  {choice:'granted',search:'?q=private'},{choice:'granted',hash:'#private'},
  {choice:'granted',referrer:'https://dentistaproape.com/dentisti.html?q=private'}]) {
  const x = run(opts); assert.equal(x.appended.length,0, JSON.stringify(opts)); assert.equal(x.calls.length,0);
}
let b=run({choice:'granted',referrer:'https://www.google.com/search?q=private'});
assert.equal(b.appended.length,1);
const page = b.calls.find(c=>c[0]==='event')[2];
assert.equal(page.page_referrer,'https://www.google.com/'); assert.equal(page.page_location,'https://dentistaproape.com/');
assert(!JSON.stringify(b.calls).includes('private'));
let d=run({path:'/contact.html'});
d.handlers['[data-analytics-accept]']();assert.equal(d.appended.length,0);
console.log('PASS: basic consent, one manual pageview, ad signals off, no clinical pages or query data, origin-only referrer, expiration and withdrawal');
