"""Blender background on Craft05. Only authored local mesh geometry and palette, never linked survey objects."""
import bpy,sys,json,re
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from episode_mesh import BASE,make
assert Path(bpy.data.filepath).stem=='Whiterun-Craft05'
C=bpy.data.collections['WR | Crown and valley Craft05']
D=Path(bpy.data.filepath).parent
idx={r['object']:r for r in json.loads((D/'street/Craft05-index.json').read_text())['objects']}
parts={}
def group(n):
    if n in idx:
        item=idx[n];x,y=item['xy']
        if item['kind']=='frontage' and not (201<x<603 and 49<y<220):return
        if item['kind']=='frontage' and y>170:return 'NorthRoofs'
        if item['kind']=='frontage':return 'WestRoofs' if x<395 else 'MarketRoofs'
        if 'Compound ' in n:
            # Re-allocate the overscale volumes separately.
            i=int(n.split('Compound ')[1].split()[0])
            if i not in (3,4,16):return
        if 'Gate road' in n or 'Market paving' in n:return 'Setts'
        if 'Breezehome threshold' in n:return 'HearthSteps'
        if 'Fuel and covered' in n:return 'WorkApron'
        if 'Inn stair' in n or 'Inn returns' in n or 'Raised lane' in n:return 'InnSteps'
        if 'Bank bay' in n or 'market bank' in n:return 'Arcade'
        if 190<x<608 and 40<y<224:return 'SquareAndYards'
    if n.startswith('Valley |'):return 'Terrain'
    if n.startswith(('D08 |','D07 |','West | battered','West | two','B08 |','West | worn')):return 'WestGate'
    if n.startswith(('Curtains','Wall dress','Masonry |','Rock ledges','Garden trees')):return 'Ramparts'
    if n.startswith(('Races |','Lanes |','District steps')):return 'ChannelsAndLanes'
    if n.startswith(('G06 ','I06 ','Skyforge |')):return 'WindSilhouette'
    if n.startswith(('I03 |','H04 |')) and 'Exposed' not in n:return 'Crown'
def colour(m):
    if m is None:return [.46,.42,.35]
    assert m.library is None
    col=m.diffuse_color[:3]
    if m.node_tree:
        node=next((x for x in m.node_tree.nodes if x.type=='VALTORGB'),None)
        if node:col=np.mean([t.color[:3] for t in node.color_ramp.elements],axis=0)
    return np.clip(np.array(col)**(1/2.2),.045,.96)
for o in C.all_objects:
    if o.type!='MESH':continue
    k=group(o.name)
    if not k or ('--inn' in sys.argv and k!='InnSteps'):continue
    assert not o.library and not o.data.library ,o.name
    if o.modifiers:print(o.name,[m.type for m in o.modifiers],flush=True)
    me=o.data
    vs=np.empty((len(me.vertices),3),'f4');me.vertices.foreach_get('co',vs.ravel())
    M=np.array(o.matrix_world,dtype='f4')
    vs=vs@M[:3,:3].T+M[:3,3]
    I=np.empty((len(me.loop_triangles),3),'i4');me.loop_triangles.foreach_get('vertices',I.ravel())
    J=np.empty(len(I),'i4');me.loop_triangles.foreach_get('material_index',J)
    if 'Inn stair and receiving gallery' in o.name:
        # Retire the old false facade beyond the porch, including the suspended banners.
        # Each beam and cloth strip was a separate cuboid.
        tri=vs[I]
        out=((tri[:,:,0]>534.8)&(tri[:,:,0]<535.8)&(tri[:,:,2]>85.0)).all(axis=1)
        out &= (np.abs(tri[:,:,1].mean(axis=1)-144)>3.32)
        I=I[~out];J=J[~out]
        print('Retired inn screen faces',int(out.sum()))
        assert out.sum()==2*7*6*12
    if k=='Terrain':
        x,y,z=vs[I[:,0]].T
        take=(x>-110)&(x<920)&(y>-190)&(y<840)
        I=I[take];J=J[take]
    colors=np.asarray([colour(m) for m in me.materials],dtype='f4')
    if not len(colors):colors=np.array([[.5,.4,.3]])
    parts.setdefault(k,[]).append((vs[I],colors[J]))
rows=[]
for k,v in sorted(parts.items(),key=lambda kv:sum(len(t) for t,c in kv[1])):
    rows.append(make(k,v))
    print(k,rows[-1]['faces'],flush=True)
if '--inn' in sys.argv:
    rows=[rows[0] if o['name']=='InnSteps' else o for o in json.loads((BASE/'context.json').read_text())]
(BASE/'context.json').write_text(json.dumps(rows,indent=2))
