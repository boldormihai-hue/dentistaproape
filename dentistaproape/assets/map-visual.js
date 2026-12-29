'use strict';
// Load third-party map assets only after an explicit visitor action.
// OSM tiles are best effort; never prefetch or use map tiles offline.
(function(){
 const root=document.querySelector('[data-map-directory]');
 if(!root)return;
 const box=root.querySelector('[data-map-visual]'), button=root.querySelector('[data-map-open]'), status=root.querySelector('[data-map-visual-status]');
 if(!box||!button||!status)return;
 let map, layer, records=[], pending=false, timer;
 function asset(type,url,integrity){
   return new Promise((resolve,reject)=>{
     const el=document.createElement(type);
     if(type==='link'){el.rel='stylesheet';el.href=url;}else el.src=url;
     el.integrity=integrity;el.crossOrigin='anonymous';el.onload=resolve;el.onerror=()=>{el.remove();reject(new Error('asset'));};
     document.head.appendChild(el);
   });
 }
 function draw(){
   if(!map)return;
   layer.clearLayers();
   if(!records.length){status.textContent='Niciun obiectiv pentru selecția curentă.';return;}
   const points=[];
   for(const r of records){
     const point=[r.lat,r.lon];points.push(point);
     const marker=L.circleMarker(point,{radius:6,color:'#07565b',weight:2,fillColor:'#16a6a0',fillOpacity:.85});
     const panel=document.createElement('div'), title=document.createElement('strong'), address=document.createElement('p'), a=document.createElement('a');
     title.textContent=r.name;address.textContent=(r.address?r.address+' · ':'')+r.city+' · neconfirmat';a.textContent='Vezi sursa OpenStreetMap';a.href=r.source;a.rel='noopener';panel.append(title,address,a);
     marker.bindPopup(panel);marker.addTo(layer);
   }
   map.fitBounds(L.latLngBounds(points),{padding:[24,24],maxZoom:14,animate:false});
   status.textContent=records.length+(records.length===1?' obiectiv cartografiat.':' obiective cartografiate.')+' Selectează un punct pentru detalii.';
 }
 window.DentistMap={update(data){records=data.slice();if(map){clearTimeout(timer);timer=setTimeout(draw,350);}}};
 button.addEventListener('click',async()=>{
   if(map||pending)return;
   pending=true;button.disabled=true;status.textContent='Se încarcă harta…';
   try{
     if(!window.L){
       await asset('link','https://unpkg.com/leaflet@1.9.4/dist/leaflet.css','sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=');
       await asset('script','https://unpkg.com/leaflet@1.9.4/dist/leaflet.js','sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=');
     }
     box.hidden=false;
     map=L.map(box,{scrollWheelZoom:false, attributionControl:true}).setView([45.95,24.95],7);
     const tiles=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',detectRetina:false,updateWhenIdle:true});
     tiles.on('tileerror',()=>{status.textContent='Unele imagini de hartă nu sunt disponibile. Lista de cabinete rămâne funcțională.';});
     tiles.addTo(map);layer=L.layerGroup().addTo(map);
     draw();button.hidden=true;
   }catch(e){if(map){map.remove();map=null;}box.hidden=true;button.disabled=false;status.textContent='Harta nu a putut fi încărcată. Poți continua folosind lista sau încerca din nou.';}
   finally{pending=false;}
 });
})();
