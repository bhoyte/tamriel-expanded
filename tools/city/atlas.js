const P=data.buildings, byId=Object.fromEntries(P.map(b=>[b.id,b]));
const sites=[...P,...[
 [1,'West Gate',[185,142],'The western climb crosses the ravine twice. The familiar drawbridge runs south before the last turn to the east.'],
 [5,'Marketplace',[477,144],'The market sets the local origin. Awnings occupy the perimeter, close to the routes from the inn and south gate.'],
 [14,'Gildergreen',[484,327],'The public stair divides around the tree. The bridge to Dragonsreach begins beyond the upper landing.']
].map(([num,title,xy,note])=>({num,title,xy,note,phase:5}))];
const layers=[
 ['Surveyed bluff','1.40 m per survey unit','A larger hill','The same multiplier applies east, north and up. Open the ledger to compare six sizes with the same room, access and service rules.',[116,193,460],'Find the ravine'],
 ['Watercourses','7 open channels','Water under the bridge','The high court spills toward two lower forks. Pavement and water have separate levels. Switch to crossings to inspect the gaps.',[489,341,370],'Follow the rill'],
 ['Walls & terraces','205 sites reviewed','Ground below the gate','Roads and level thresholds shape the hill. Compare the unworked bluff to these benches. Exposed shoulders still need retaining sections.',[123,227,348],'Look west'],
 ['Streets & spans','26 water crossings','The long way round','The eastern freight climb holds to 8% or less. The final rise to the market is for lighter loads. Select a street to read its grade and width.',[635,-107,475],'Trace the climb'],
 ['The familiar city','26 landmarks','From keel to crown','Find Jorrvaskr by its curved roof. Across the court, the water stair turns toward Dragonsreach. The three windmills occupy separate farms and ridges.',[568,377,356],'Visit Jorrvaskr'],
 ['Trades & services','53 conduit houses','A city before its homes','Public water, ovens, fuel stores and collection yards take frontage first. Select a conduit house to inspect its catchment and trace the proposed feeder.',[419,163,230],'Inspect the shops'],
 ['Households','2,000 occupied homes','Who lives outside?','5,200 people live inside the curtain in this trial. Another 4,800 live below. Select a roof to trace real walks to the nearest water, oven or waste court.',[326,91,187],'Walk from Breezehome'],
 ['The wider hold','10,000 residents · scenario','The hidden arches','The first surprise lies beneath the street inside the gate. Choose Climb to Dragonsreach to follow the rise, or select a building for a section through its foundations.',[220,142,167],'Above the hollow']
];
let route=[],label='',picked=null;
const publicSites=sites.filter(b=>b.num).sort((a,b)=>a.num-b.num);
function places(){
 const groups=[['Whiterun',publicSites],['Beyond the walls & undercroft',P.filter(b=>b.ref&&!b.num)],['Civic buildings',P.filter(b=>b.phase===6&&!b.ref&&!b.mixed).sort((a,b)=>a.title.localeCompare(b.title))]];
 $('places').innerHTML='<option value="">Find a place</option>'+groups.map(([g,items])=>'<optgroup label="'+g+'">'+items.map(b=>'<option value="'+sites.indexOf(b)+'">'+(b.num?full(b.num)+' · ':'')+b.title+(b.phase===6?' / '+b.street:'')+'</option>').join('')+'</optgroup>').join('')
}
function panel(top,title,html){
 const d=$('inspect');d.hidden=false;d.innerHTML='<button aria-label="Close" class="close">×</button><small>'+top+'</small><h2>'+title+'</h2>'+html;
 d.querySelector('button').onclick=closeFocus;d.scrollTop=0
}
function endSection(){insert.hidden=true;main.classList.remove("climbing")}
function closeFocus(){endSection();focus=picked=null;route=[];label='';$('inspect').hidden=true;$('places').value='';overlay()}
// Fit the map in the area left by the inspector. Narrow screens reserve the lower half.
function framed(x,y,width,height,minSpan){
 const w=main.clientWidth,h=main.clientHeight,side=w>680?350:0,bottom=side?0:h*.52;
 const zoom=Math.min(8,Math.min(w,h)/minSpan,(w-side-65)/Math.max(1,width),(h-bottom-140)/Math.max(1,height));
 const z=Math.max(.2,zoom);
 fly([x-side/(2*z),y-bottom/(2*z),Math.min(w,h)/z]);
}
function routeView(ps){
 route=ps;let x=ps.map(p=>p[0]),y=ps.map(p=>p[1]),w=Math.max(...x)-Math.min(...x),h=Math.max(...y)-Math.min(...y);
 framed((Math.max(...x)+Math.min(...x))/2,(Math.max(...y)+Math.min(...y))/2,w*1.1,h*1.1,115);overlay()
}
function profile(via){
 let z=via.map(n=>data.nodes[n][2]),lo=Math.min(...z),hi=Math.max(...z),d=[0];
 for(let i=1;i<via.length;i++){
   const [x,y,u]=data.nodes[via[i-1]],[a,b,v]=data.nodes[via[i]];
   d.push(d.at(-1)+Math.hypot((a-x)*data.scale,(b-y)*data.scale,u-v))
 }
 const points=z.map((h,i)=>[5+272*d[i]/Math.max(1,d.at(-1)),48-39*(h-lo)/Math.max(2,hi-lo)].join(',')).join(' ');
 return '<svg viewBox="0 0 282 56" width="100%" aria-label="Elevation along route"><path fill="#e8c68a28" stroke="none" d="M5 50 L'+points+' L277 50Z"/><polyline points="'+points+'" fill="none" stroke="#eed4a4" stroke-width="1.8"/><path d="M5 50H277" stroke="#ffffff50"/></svg><p>Street profile · '+lo.toFixed(1)+'–'+hi.toFixed(1)+' m above datum</p>'
}
function tour(i){
 closeFocus();if(compare)$('compare').click();change(8);$('overlay').value='';
 let t=data.meal[i];label='Grain · '+(i+1)+' / 4';routeView(t.via.map(n=>data.nodes[n]));
 panel(label,t.title,'<p>'+['The cart takes grain west to east along the farm road. Only a fraction of the hold’s farmland fits in this frame.','The short path up the escarpment has steps. The wagon crosses the creek and uses the long eastern climb to reach the south gate.','Porters or pack animals take the sacks to a shared bakehouse. The steep road excludes loaded carts in this model.','The last walk brings bread to the inn. These lengths measure the street between entrance stations.'][i]+'</p><h3>'+t.length+' m · '+t.rise+' m ascent</h3>'+profile(t.via)+'<button class="next">'+(i===3?'Find the inn':data.meal[i+1].title)+' →</button>');
 $('inspect').querySelector('.next').onclick=()=>i<3?tour(i+1):house(publicSites[5])
}
$('journey').onclick=()=>tour(0);
function house(t){
 endSection();
 if(layer<t.phase)change(t.phase);
 if(compare)$('compare').click();
 route=[];picked=t;focus=t.xy;label='';overlay();framed(...focus,0,0,t.num===26?245:151);
 $('places').value=sites.indexOf(t);if($('places').selectedIndex<0)$('places').selectedIndex=0;
 if(t.note){panel('Landmark '+full(t.num),t.title,'<p>'+t.note+'</p>');return}
 let desc=t.num?data.facts[t.num-1]:t.mixed?'Street trade takes the entire ground floor. Only the upper floor area contributes homes.':t.use==='house'?'A narrow frontage preserves space for neighbours. A separate threshold links the door to the public way.':t.use==='cistern'?'A covered service reservoir with a public draw point. A series of vented chambers breaks the fall from the summit. Winter delivery still needs testing.':t.use==='collection court'?'Covered containers leave by hand where steps interrupt the haul. The transfer yard needs a final disposal agreement.':t.use==='windmill'?'This mill follows its own survey pivot. Its sails and clear wind exposure need a separate study.':t.use==='bakehouse'?'A shared oven serves homes by walking distance. Fuel and flour need separate deliveries.':'A dedicated '+t.use+' plot. Its full floor area is reserved from the housing estimate.';
 let links=['water','bread','waste'].map(k=>'<button data-trip="'+k+'">'+({water:'Water',bread:'Oven',waste:'Waste'})[k]+' '+Math.round(t[k].walk)+' m</button>').join('');
 let more=t.feed?'<p>'+t.litresPerDay.toLocaleString()+' L/day · '+t.storage_m3+' m³ storage · '+t.outlets+' outlets. Unrelieved head '+t.feed.staticHead+' m · '+t.feed.tanks.length+' pressure breaks.</p><button data-trip="feed">Trace feeder ↗</button>':t.haul?'<p>'+t.haul.dailyKg+' kg/day · '+(t.haul.steps?'includes steps':'step-free route')+'</p><button data-trip="haul">Follow collection ↗</button>':'';
 panel(t.ward+' · '+t.id,t.title,'<p>'+desc+'</p><h3>'+t.w+' × '+t.d+' m · '+t.f+' storey'+(t.f>1?'s':'')+'</h3><p>'+t.street+' · '+t.link_m.toFixed(1)+' m to street axis<br>'+(t.capacity?t.homes+' of '+t.capacity+' homes occupied · '+t.residents+' residents':t.served!=null?t.served+' residents served':'Dedicated site')+'</p>'+more+'<div class="trips">'+links+'</div>'+'<div class="foot">'+footing(t)+'</div><details><summary>Survey &amp; placement</summary><p>'+(t.ref?t.shift+' m from '+(t.ref.startsWith('mark:')?'design mark':'pivot '+t.ref)+'<br>':'')+'Level change at centre '+t.delta+' m<br>East, north, up in metres<br>'+t.xyz.map(n=>n.toFixed(2)).join(' / ')+'<br>Yaw '+t.yaw.toFixed(1)+'° · node '+t.node+'</p></details>');
 $('inspect').querySelector('.foot').addEventListener('click',function(e){
   const btn=e.target.closest('[data-section]');
   if(btn)this.innerHTML=footing(t,+btn.dataset.section)
 });
 $('inspect').querySelectorAll('[data-trip]').forEach(el=>el.onclick=()=>{
   if(layer<7){change(7);house(t)}
   const k=el.dataset.trip,d=t[k],dest=byId[d.id||d.to];label=k==='feed'?'Covered feeder · '+d.length+' m':k==='haul'?'Collection · '+d.length+' m':dest.title+' · '+d.walk+' m';
   const ps=d.via.map(i=>data.nodes[i]);if(k==='feed')ps.push(t.door);else ps.unshift(t.door);if(dest)ps.push(dest.door);
   routeView(ps)
   const panel=$('inspect');
   panel.querySelector('.profile')?.remove();
   if(d.via.length>1)panel.querySelector('.trips').insertAdjacentHTML('afterend','<div class="profile">'+profile(d.via)+'</div>');
 })
}
function overlay(){
 const k=$('overlay').value;
 let key=label||({water:'Teal · residents served     Gold · pressure breaks',cross:'Water crossings · deck above water',road:'Cart routes · 8% grade cap',anchor:'Local pivots and design marks · roof centres',grade:'Over 4 m · gold support / blue excavation',old:'Former sites · select a dot to follow its replacement'})[k]||'';
 $('key').hidden=!key;$('key').textContent=key;
 const ps=pts=>pts.map(([x,y])=>[240+x,860-y].join(',')).join(' ');
 const pts=(p,r=3,col='#ffe7a9',txt='')=>'<circle cx="'+(240+p[0])+'" cy="'+(860-p[1])+'" r="'+r+'" fill="'+col+'" stroke="#131e20" stroke-width="1.2"/>'+(txt?'<text x="'+(240+p[0]+r+1.5)+'" y="'+(862-p[1])+'" font-size="6.4" stroke="#142327" stroke-width="1.9" paint-order="stroke" fill="#fff8d5">'+txt+'</text>':'');
 const trace=x=>'<polyline points="'+ps(x)+'" stroke="#1c2628" stroke-width="3.3"/><polyline points="'+ps(x)+'" stroke="#fff1bb" stroke-width="1.6" stroke-dasharray="4 1"/>';
 let html='';
 if(k==='old')html=data.review.map(t=>pts(t.xy,2.7,t.delta>0?'#f6ad6d':'#97d1ef')).join('');
 if(k==='cross')html=data.crossings.map(b=>pts(b.xy,2.6,'#e5c481',b.free+' m')).join('');
 if(k==='water')html=P.filter(b=>b.feed).map(b=>pts(b.xy,3,'#98dfdb',b.served)).join('');
 if(k==='road')html=data.streets.filter(t=>t[1]==='cart').map(t=>trace(t.slice(3))).join('');
 if(k==='anchor')html=P.filter(t=>t.anchor).map(t=>trace([t.anchor,t.xy])+pts(t.anchor,2)+pts(t.xy,2,'#8dd6df',t.num||'')).join('');
 if(k==='grade')html=P.filter(t=>Math.max(t.foundation.fill,t.foundation.cut)>4).map(t=>pts(t.xy,2.6,t.foundation.fill>t.foundation.cut?'#ffca69':'#84cbef')).join('');
 if(route.length)html+=trace(route)+pts(route[0])+pts(route.at(-1),3.3,'#9bddd9');
 if(k==='water'||label.startsWith('Covered feeder'))html+=data.supply.drops.map((b,i)=>(!label.startsWith('Covered feeder')||picked?.feed?.tanks.includes(i))?pts(b.xy,2.5,'#e8ba5d',b.id):'').join('');
 if(focus)html+='<circle cx="'+(240+focus[0])+'" cy="'+(860-focus[1])+'" r="'+(picked?Math.max(10,Math.max(picked.w||0,picked.d||0)*.55):10)+'" stroke="#ffefbb" stroke-width="1.2"/>';
 $('plan').innerHTML='<svg viewBox="0 0 1500 1420" fill="none">'+html+'</svg>';draw()
}
function selectAt(x,y){
 let dist=p=>Math.hypot(p[0]-x,p[1]-y),nearest=a=>a.sort((b,c)=>dist(b.xy)-dist(c.xy))[0];
 if($('overlay').value==='old'){const r=nearest(data.review.filter(t=>dist(t.xy)<Math.max(5,10/scale)));if(r){revisit(r);return}}
 let point=nearest(sites.filter(t=>t.phase<=layer&&dist(t.xy)<(t.note?12:Math.max(3,4/scale))));
 let b=P.find(t=>{
 const dx=(x-t.xy[0])*data.scale,dy=(y-t.xy[1])*data.scale,a=t.yaw*Math.PI/180;
 return t.phase<=layer&&Math.abs(dx*Math.cos(a)+dy*Math.sin(a))<t.w/2+.38&&Math.abs(dy*Math.cos(a)-dx*Math.sin(a))<t.d/2+.38});
 let cross=nearest(data.crossings.filter(t=>dist(t.xy)<6));
 if(cross&&(layer>=4||$('overlay').value==='cross')){
    closeFocus();focus=cross.xy;overlay();panel('Channel crossing',data.streets[cross.edge][0],'<p>'+cross.water+' · '+cross.free+' m from water to deck centre. Proposed deck '+cross.length.toFixed(1)+' × '+cross.w+' m. Flood level and soffit remain untested.</p>');return
 }
 if(b||point){house(b||point);return}
 if(layer>=4)for(const [name,k,w,p,q] of data.streets){
   let u=q[0]-p[0],v=q[1]-p[1],f=Math.max(0,Math.min(1,((x-p[0])*u+(y-p[1])*v)/(u*u+v*v)));
   if(dist([p[0]+f*u,p[1]+f*v])>w/2+1)continue;
   closeFocus();route=[p,q];overlay();
   let l=Math.hypot(u,v),g=Math.abs(q[2]-p[2])/l;
   panel('Street section · '+k,name,'<p>'+w+' m wide · '+(data.scale*l).toFixed(1)+' m run · '+(100*g).toFixed(1)+'% grade. The proposed limit for this route class is '+(100*data.limits[k]).toFixed(1)+'%.</p>');return
 }
 closeFocus()
}
function ledger(){
 const occ=P.filter(t=>t.homes),sum=(a,k)=>a.reduce((n,t)=>n+t[k],0),table=(h,rows)=>'<table><tr>'+h.map(t=>'<th>'+t+'</th>').join('')+'</tr>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</table>';
 const trial=data.trials.find(t=>t.scale===data.scale);
 const wards=[...new Set(P.map(t=>t.ward))].map(k=>[k,P.filter(b=>b.ward===k)]);
 $('report').innerHTML='<small>Whiterun · feasibility study</small><h2>How big does the hill need to be?</h2><p>At 1.40 m per survey unit, the valley spans 2,100 × 1,988 m. Each test reruns the frontage search. Street widths, steps and room sizes stay in human metres. All three terrain axes grow together.</p>'+
 table(['m / unit','Named sites','Plots','Inside¹','Outside¹','People²'],data.trials.map(t=>[(t.scale===data.scale?'◆ ':'')+t.scale,t.sites+'/34',t.plots,t.inside,t.outside,t.at95.toLocaleString()]))+
 '<p>The first two trials could not seat Dragonsreach. At 1.35 the margin was 165 people. At 1.40 it rises to 560. The 1.45 trial pushes named buildings farther from their anchors. ¹ Whole home slots after reserving services. ² Five people per occupied home with 5% held back. A household needs 50 m² net at 78% usable area. Shops give up a floor. Named family houses count once. At four per home, the selected plan only holds '+(trial.at95*.8).toLocaleString()+'.</p><h3>Where the households go</h3>'+
 table(['District','Properties','Slots','Homes','People'],wards.map(([k,a])=>[k,a.length,sum(a,'capacity'),sum(a,'homes'),sum(a,'residents')]).concat([['All wards',P.length,sum(P,'capacity'),sum(P,'homes'),sum(P,'residents')]]))+
 '<p>The previous register placed 6,800 people inside the walls. Now 5,200 live inside and 4,800 below. All 2,000 occupied homes have a route to services.</p><h3>What was under the houses?</h3><p>The old plan had 205 centres more than 12 m from the exterior surface. The new maximum centre difference is 4.94 m. The deepest sampled support under a pad is 8.35 m. Stepped footings and cut benches take the ordinary slopes. The biggest spans need vaults. Use the 205-site register to examine individual changes.</p><h3>Daily walks from occupied doors</h3>'+
 table(['Destination','Median','95th percentile','Longest'],['water','bread','waste'].map(k=>{let a=occ.map(b=>b[k].walk).sort((a,b)=>a-b);return [k,...[.5,.95,1].map(x=>Math.round(a[Math.round((a.length-1)*x)])+' m')]}))+
 '<p>At 30 L per person the city needs 300 m³ of household water per day. The proposal places 53 covered reservoirs. A direct summit feed creates up to 213 m of static head. The proposed 19 pressure breaks bring the trunk below 26 m in a level test with 2 m/km of assumed loss. Pipe sizing and flow remain open. Collection assumes 12 tonnes of household waste daily. Routes stop at transfer. Disposal, winter flow, milling output, retaining work and cart turns still need design.</p><h3>Two ways into Whiterun</h3><p>The stable road to the summit covers 2,269 m with 225 m of ascent and 28 m of descent. The market and the Gildergreen break up the climb. The flour cart takes a separate 1,872 m route from the mill to the south gate. From there, smaller loads travel another 262 m to the oven. Compare the two routes with Climb to Dragonsreach and Follow the grain.</p><h3>Food beyond the frame</h3><p>Test a grain allowance of 0.5 kg per person per day and a net harvest of 0.6 tonnes per hectare. The city needs 1,825 tonnes per year from about 3,042 hectares. The visible cereal strips cover just 35.6 hectares. These are illustrative inputs. The hold must supply the balance.</p><h3>Read the evidence</h3><p><a href="../../wiki/terrain_city.md">Method and limits</a> · <a href="Whiterun-City.html">Previous atlas</a> · <a href="whiterun-terrain/properties.csv">Property register</a> · <a href="whiterun-terrain/city.json">City graph</a> · <a href="whiterun-terrain/terraces.jpg">3D view</a></p><p>'+['Layer1-Base','Layer2-Hydrology','Layer3-Fortifications','Layer4-Conveyance','Layer4A-District-Anchors'].map((f,i)=>'<a target="_blank" href="Whiterun-'+f+'.html">'+['Terrain','Water','Walls','Roads','Anchors'][i]+'</a>').join(' · ')+'</p><p>Press 1–8 to switch plates, C to compare, H for a clean frame. Look up a property by ID or name.</p>';
 document.querySelector('dialog').showModal()
}

