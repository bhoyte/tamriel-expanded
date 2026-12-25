// The route marker uses horizontal chainage. The ledger separately reports walking distance.
const stops=[
 [0,'The last level ground','The stable road is where a traveller chooses. Stay low for the mills or turn north toward Whiterun. The longer road earns its keep before a single city roof comes into view.','terraces',360],
 [172,'The wrong way up','The road heads away from the gate. Following the shoulder buys a gentler climb and puts the next crossing on a different bank.','ravine',338],
 [303,'A bridge over empty air','The survey records a walking surface nearly 60 metres above the raw valley here. The timber leaf occupies one part of a much longer stone crossing.','ravine',180],
 [426,'A street with a downstairs','Just inside the gate, look under the road toward Warmaiden’s. A buried hollow turns a familiar street into a second bridge. The proposed arches leave space for the channel below.','understreet',190],
 [584,'Where the cart turns back','A freight wagon has its own switchback below the southern wall. Bread comes the rest of the way in smaller loads. Find the ovens by selecting a roof.','terraces',215],
 [712,'Around the Gildergreen','The street divides here. Look east to the long keel of Jorrvaskr. The hall sits on stone vaults while the Skyforge takes a separate shelf above the Underforge.','hearth',370],
 [892,'The last span','Across the neck of rock the high bridge still carries the eye toward the hall. Its new landing meets a lower saddle so the summit needs less underpinning.','crown',305],
 [937,'The roof above Whiterun','The hall has traded a deep artificial platform for the shoulder of the hill. Look back down the full climb. The lower wards now house almost half the city.','crown',270]
];
const section=data.climb.samples, endRun=section.at(-1)[2];
const sectionX=t=>12+776*t[2]/endRun,sectionY=z=>123-(z+6)*.465;
const svgRange=section.map(t=>sectionX(t)+','+sectionY(t[4])).join(' ');
const svgDeck=section.map(t=>sectionX(t)+','+sectionY(t[3])).join(' ');
const insert=document.createElement('section');insert.id='climbStrip';insert.hidden=true;main.append(insert);
insert.innerHTML='<div class="stripTitle"><small>2.27 KM &nbsp; / &nbsp; 225 M ASCENT</small><button id="endClimb">Close ×</button></div><div id="transect"><svg viewBox="0 0 800 133" preserveAspectRatio="none"><defs><pattern id="stone" width="5" height="6" patternUnits="userSpaceOnUse"><path d="M0 6L5 0" stroke="#c6b482" stroke-width=".7"/></pattern></defs>'+
 [0,50,100,150,200].map(h=>'<path stroke="#f9ebcb24" d="M12 '+sectionY(h)+'h776"/>').join('')+
 '<polygon points="12,129 '+svgRange+' 788,129" fill="#6c6247"/><polygon points="12,129 '+svgRange+' 788,129" fill="url(#stone)"/><polyline points="'+svgDeck+'" fill="none" stroke="#ffdc8c" stroke-width="2.3"/>'+
 stops.map(([index])=>'<circle stroke="#ffe3a2" fill="#152123" r="3.5" cx="'+sectionX(section[index])+'" cy="'+sectionY(section[index][3])+'"/>').join('')+
 '<path id="probe" stroke="#e6fff7" stroke-width="1.5"/><circle id="traveller" r="4.5" fill="#a7f2e1"/></svg><input type="range" aria-label="Position on the climb" id="mile" min="0" max="'+Math.round(endRun)+'" value="0"></div><div id="station"></div>';
function track(index){
 const [x,y,run,deck,rock]=section[index],diff=deck-rock;
 $('mile').value=Math.round(run);
 $('probe').setAttribute('d','M'+sectionX(section[index])+' 2v126');
 $('traveller').setAttribute('cx',sectionX(section[index]));$('traveller').setAttribute('cy',sectionY(deck));
 $('station').textContent=Math.round(run)+' m along plan  ·  street '+deck.toFixed(1)+' m  ·  raw ground '+rock.toFixed(1)+' m  ·  '+Math.abs(diff).toFixed(1)+' m '+(diff>=0?'above':'below');
 focus=[x,y];overlay();
}
function climb(index=0){
 if(compare)$('compare').click();
 if(layer!==8)change(8);
 closeFocus();$('overlay').value='';insert.hidden=false;main.classList.add('climbing');
 const [id,name,detail,photo,span]=stops[index];
 route=section;track(id);label='';
 panel('The ascent &nbsp; / &nbsp; '+full(index+1)+' of 08',name,'<a class="still" target="_blank" href="whiterun-terrain/'+photo+'.jpg"><img alt="Open 3D massing study" src="whiterun-terrain/'+photo+'.jpg"><span>3D study ↗</span></a><p>'+detail+'</p><div class="turn"><button id="prior" '+(index?'':'disabled')+'>←</button><button id="advance">'+(stops[index+1]?.[1]||'Full valley')+' →</button></div>');
 $('advance').onclick=()=>index===7?$('fit').click():climb(index+1);
 $('prior').onclick=()=>climb(index-1);
 const centre=()=>{let [x,y]=focus;fly([x-(main.clientWidth>660?span*.18:0),y-span*.08,span])};
 centre();
 $('mile').oninput=e=>{let t=+e.target.value,i=section.findIndex(p=>p[2]>=t);track(i<0?section.length-1:i);centre()};
 $('mile').onchange=()=>{let t=+$('mile').value,i=stops.reduce((a,b,j)=>Math.abs(section[b[0]][2]-t)<Math.abs(section[stops[a][0]][2]-t)?j:a,0);
 if(i!==index){const at=section.findIndex(p=>p[2]>=t);climb(i);track(at<0?section.length-1:at);centre()}}
}
$('endClimb').onclick=closeFocus;$('ascent').onclick=()=>climb(0);
function footing(t,axis=1){
 const f=t.foundation,a=t.section[axis],height=Math.max(3,...a.map(Math.abs));
 const coords=a.map((v,i)=>[12+264*i/(a.length-1),49-33*v/height].join(',')).join(' ');
 return '<small>'+f.method+' · '+(axis?'door to rear':'along frontage')+'</small><svg viewBox="0 0 288 94"><path fill="#c2ad7645" d="M12 90 L'+coords+' L276 90 Z"/><polyline points="'+coords+'" stroke="#d2ba87" stroke-width="1.6" fill="none"/><path stroke="#93d5ce" fill="none" d="M10 49H278M12 43v12m264-12v12"/><text x="14" y="12" fill="#9ce8d7" font-size="10">Finished floor</text><text x="273" y="85" fill="#ffedc8" font-size="10" text-anchor="end">Survey ground</text></svg><p>Whole pad · '+f.cut+' m cut / '+f.fill+' m support<br>'+f.steps+' entrance steps · '+t.delta+' m at centre</p><button data-section="'+(1-axis)+'">View '+(axis?'along frontage':'door to rear')+' ↻</button>'
}
function archive(){
 const report=$('report');
 report.innerHTML='<small>THRESHOLD REVIEW &nbsp; / &nbsp; ALL 205 SITES</small><h2>Where did the old lots go?</h2><p>Eight landmarks changed levels, 21 services were reassigned and 176 residential properties contributed to a new allocation. The same 460 households are counted once. Select a row to see its principal replacement. Some former lots contributed homes to several new addresses. Each household stays together.</p><p><a href="whiterun-terrain/205-sites.csv">Full register ↗</a> &nbsp; <a href="whiterun-terrain/allocation.json">All home assignments ↗</a></p><input type="search" id="lookup" placeholder="Old WR number, ward or name" aria-label="Filter 205 sites"><table><thead><tr><th>Earlier site</th><th>Old Δ</th><th>New Δ</th><th>Homes</th></tr></thead><tbody id="audit"></tbody></table>';
 const rows=()=>{$('audit').innerHTML=data.review.filter(r=>(r.title+' '+r.ward+' '+r.id).toLowerCase().includes($('lookup').value.toLowerCase())).map(r=>'<tr><td><button data-old="'+r.id+'">'+r.title+' ↗<br><small>'+r.id+'</small></button></td><td>'+r.delta+' m</td><td>'+r.afterDelta+' m</td><td>'+r.homes+'</td></tr>').join('')};
 $('lookup').oninput=rows;rows();
 $('audit').onclick=e=>{let id=e.target.closest('button')?.dataset.old;if(id)revisit(data.review.find(r=>r.id===id))};
 document.querySelector('dialog').showModal()
}
function revisit(r,target=r.to){
 document.querySelector('dialog').close();$('overlay').value='';const b=byId[target];house(b);
 const choices=Object.entries(r.allocations).map(([id,n])=>'<option value="'+id+'" '+(id===target?'selected':'')+'>'+n+' × '+id+' · '+byId[id].ward+'</option>');
 const choose=choices.length>1?'<label>Destinations by household<select id="shares">'+choices.join('')+'</select></label>':'';
 $('inspect').querySelector('h2').insertAdjacentHTML('afterend','<div class="revisit">'+r.action+' · '+r.id+'<br>'+r.delta+' m → '+b.delta+' m at centre<br>'+(data.scale*Math.hypot(b.xy[0]-r.xy[0],b.xy[1]-r.xy[1])).toFixed(1)+' m plan shift · '+r.homes+' old homes<br>'+choose+'<button id="returnList">← All 205 sites</button></div>');
 if($('shares'))$('shares').onchange=e=>revisit(r,e.target.value);
 $('returnList').onclick=archive;
 routeView([r.xy,b.xy]);label='Old centre → new address';overlay()
}
$('archive').onclick=archive;

