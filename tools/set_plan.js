'use strict';
function desk(config,index){
 const {tiles,sites,views}=index;
 const keys=Object.keys;
 const ensure=(condition,message)=>{if(!condition)throw Error(message)};
 ensure(config.revision===index.revision,'Regenerate the survey index for this revision.');
 const unique=a=>[...new Set(a)];
 function preset(id){
  const p=config.episodes[id];ensure(p,'Unknown episode');
  return {revision:config.revision,id,cameras:[...p.cameras],routes:[...p.routes],focus:[...p.focus],pins:{},notes:''};
 }
 function validate(p){
  ensure(p&&p.revision===config.revision&&Object.hasOwn(config.episodes,p.id),'Unknown episode or set revision');
  for(const [name,db] of [['cameras',views],['routes',config.routes],['focus',sites]]){
   const a=p[name];ensure(Array.isArray(a)&&a.length===unique(a).length&&a.every(k=>typeof k==='string'&&Object.hasOwn(db,k)), 'Invalid '+name);
  }
  if(p.id==='single')ensure(p.cameras.length===1,'Choose one frame');
  ensure(typeof p.notes==='string'&&p.notes.length<=3000,'Keep notes within 3,000 characters');
  ensure(p.pins&&typeof p.pins==='object'&&!Array.isArray(p.pins)&&keys(p.pins).every(k=>tiles.includes(k)&&[1,2,3].includes(p.pins[k])),'Invalid tile pins');
  return p;
 }
 function scope(p){
  validate(p);
  const single=p.id==='single';
  const rows=Object.fromEntries(tiles.map(id=>[id,{id,need:single?0:1,done:config.production[id]?.level||0,why:[single?'Single frame':'Citywide skyline'],shots:[],locations:[]}]));
  for(const [k,v] of Object.entries(sites))rows[v.tile].locations.push(k);
  const requireAt=(key,n,why)=>{
    rows[key].need=Math.max(n,rows[key].need);
    rows[key].why.push(why);
  };
  const heroes=[...p.focus];
  for(const code of p.cameras){
   const v=views[code];
   if(v.target)heroes.push(v.target);
   for(const [key,count] of Object.entries(v.pixels)){
    rows[key].shots.push(code);
    const level=v.target&&(count>=2100)?2:1;
    requireAt(key,level,v.name+' · '+(count*100/(864*486)).toFixed(2)+'% of frame');
   }
  }
  for(const k of p.routes){
   const [label,ids]=config.routes[k];
   for(const node of ids.split(' '))requireAt(sites[node].tile,2,label+' · '+sites[node].name);
  }
  for(const k of unique(heroes))requireAt(sites[k].tile,3,'Close work · '+sites[k].name);
  for(const [id,n] of Object.entries(p.pins))requireAt(id,n,'Manual minimum');
  const close=tiles.filter(k=>rows[k].need===3);
  for(const id of close){
    const a=tiles.indexOf(id);
    for(let i=0;i<tiles.length;i++){
     if(i!==a&&Math.abs(i%11-a%11)<=1&&Math.abs(Math.floor(i/11)-Math.floor(a/11))<=1)
       requireAt(tiles[i],2,'Adjacent to '+id);
    }
  }
  for(const r of Object.values(rows)){
   const reviewed=config.production[r.id]?.views||[];
   r.recheck=r.done&&r.need?r.shots.filter(k=>!reviewed.includes(k)):[];
  }
  const work=Object.values(rows).filter(r=>r.done<r.need||r.recheck.length);
  return {rows,work,close};
 }
 function brief(p){
  const {rows,work}=scope(p),e=config.episodes[p.id];
  const b=['# '+e.title+' · '+config.revision,'',e.question,'',config.anchor,
   'Preserve surveyed positions. Keep ordinary construction details at human scale. No people, paid generation or game assets in shared work.',
   'Private survey references only. Use a work copy of pipeline/set/Whiterun-Set.blend. Preserve linked survey data. Check wiki/set_desk.md before editing.',
   '', '## Views'];
  if(!p.cameras.length)b.push('No camera selected. Plan only.');
  for(const k of p.cameras){
   const v=views[k];
   b.push('- '+k+' · '+v.name+' · '+Object.keys(v.pixels).length+' tiles · '+v.offGrid+' depth samples outside the grid. Check sky and beyond the frame.');
  }
  b.push('','## Logistics and continuity');
  if(config.street){
   const focus=Object.values(rows).filter(r=>r.need>=2).map(r=>r.id);
   b.push('Open '+config.street.review+' to find street objects by tile. Check the original route reservations before placing scenery.',
    'Frontage or close tiles for this plan include '+(focus.length?focus.join(', '):'no additional tiles')+'.',
    'Use python tools/street_book.py G08 with any tile ID for its inventory. Add --street G08 to a new set_copy.py job to edit that tile locally.');
  }
  for(const k of p.routes){
   const [label,ids,note]=config.routes[k];
   b.push('- '+label+' · '+ids.split(' ').map(id=>sites[id].name).join(' → ')+'. '+note);
  }
  if(!p.routes.length)b.push('No route selected.');
  for(const level of [3,2,1]){
   const group=Object.values(rows).filter(r=>r.need===level);
   b.push('','## '+config.levels[level]+' · '+group.length+' tiles · '+group.filter(r=>r.done<level||r.recheck.length).length+' outstanding',config.acceptance[level]);
   if(level===1){b.push(group.filter(r=>r.done<level||r.recheck.length).map(r=>r.id).join(' '));continue}
   for(const r of group){
    b.push('- '+r.id+' · '+(r.locations.map(k=>sites[k].name).join(', ')||'Connecting scenery')+' · reviewed through '+config.levels[r.done]+' · '+r.why.slice(1).join(' / '));
    for(const k of r.locations)b.push('  - '+sites[k].note);
   }
  }
  for(const r of work)if(r.recheck.length)b.push('Recheck '+r.id+' in '+r.recheck.join(', '));
  if(p.id==='single')b.push('','Only the sampled frame, close neighbors and manual dependencies are in scope. Validate motion, reverse views and effects separately.');
  b.push('','## Handoff',work.length+' tiles needing work or review. Finish work by shot. Citywide coverage can progress in parallel with close work.',
   'Review overlapping frames, projected shadows, reflection paths, reverse angles and movement beyond still samples. Check both wide views after skyline changes.',
   'Save work separately from generated reference layers. Record reviewed evidence in production/whiterun.json. No tile is certified for filming by this planner.',
   '', '## Director notes',p.notes||'None');
  return b.join('\n')+'\n';
 }
 return {preset,validate,scope,brief};
}
if(typeof module!=='undefined'&&module.exports){
 module.exports=desk;
 if(require.main===module){
  const fs=require('fs'),path=require('path'),root=path.join(__dirname,'..');
  const config=require(path.join(root,'production/whiterun.json'));
  const index=require(path.join(root,'pipeline/set/coverage.json'));
  const api=desk(config,index);
  const key=process.argv[2]||'list';
  if(key==='list')console.log(Object.keys(config.episodes).join('\n'));
  else{
   const input=key.endsWith('.json')?JSON.parse(fs.readFileSync(key,'utf8')):api.preset(key);
   if(process.argv.includes('--packet'))process.stdout.write(JSON.stringify({plan:api.validate(input),...api.scope(input),brief:api.brief(input)}));
   else process.stdout.write(process.argv.includes('--json')?JSON.stringify(api.scope(input),null,2):api.brief(input));
  }
 }
}
