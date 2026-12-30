const fs=require('fs'),vm=require('vm'),assert=require('assert');
let initialized=0,markers=0,fit=0;
class E{constructor(){this.handlers={};this.hidden=true;this.children=[];}addEventListener(e,fn){this.handlers[e]=fn;}append(...xs){this.children.push(...xs);}remove(){}}
const box=new E(),button=new E(),status=new E();let assets=0;
const root={querySelector:s=>({'[data-map-visual]':box,'[data-map-open]':button,'[data-map-visual-status]':status}[s])};
const L={map:()=>{initialized++;return {setView(){return this},fitBounds(){fit++},remove(){}}},tileLayer:()=>({on(){},addTo(){}}),layerGroup:()=>({addTo(){return this},clearLayers(){markers=0}}),circleMarker:()=>({bindPopup(){},addTo(){markers++}}),latLngBounds:x=>x};
const win={L};const doc={querySelector:()=>root,createElement:()=>new E(),head:{appendChild(el){assets++;el.onload();}}};
vm.runInNewContext(fs.readFileSync(__dirname+'/assets/map-visual.js','utf8'),{window:win,document:doc,L,clearTimeout,setTimeout});
assert.equal(initialized,0);assert.equal(assets,0);
win.DentistMap.update([{name:'Cabinet',address:'Strada X',city:'Cluj-Napoca',lat:46.77,lon:23.59,source:'https://www.openstreetmap.org/node/1'}]);
assert.equal(initialized,0);
Promise.resolve(button.handlers.click()).then(()=>{assert.equal(markers,1);assert.equal(fit,1);assert.equal(initialized,1);assert(!box.hidden);assert(button.hidden);assert(status.textContent.includes('1 obiectiv cartografiat'));console.log('PASS interactive map is opt-in and renders filtered markers');}).catch(e=>{console.error(e);process.exit(1)});
