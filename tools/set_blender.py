"""Create a private linked survey library and a separate artist-owned set, once."""
import bpy
import json
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector

work=Path(__file__).resolve().parents[1]/'pipeline/set'
data=json.loads((work/'coverage.json').read_text())
library=work/('Reference-'+data['revision']+'.blend')
master=work/'Whiterun-Set.blend'
root='Reference '+data['revision']
# One Blender unit per survey coordinate. No physical multiplier baked into the set.
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.unit_settings.system='NONE'
    s.render.resolution_x=1728
    s.render.resolution_y=972
    s.render.resolution_percentage=100
    return s


def collection(parent,name):
    group=bpy.data.collections.new(name)
    parent.children.link(group)
    return group


def build_library():
    s=scene()
    parent=collection(s.collection,root)
    with np.load(work/'relief.npz') as f:
        heights=f['height']
        colors=f['colors']
        classes=f['classes']
    mats=[]
    for name,color in zip(('Land','Stone','Buildings','Wall','Fences','Plateau','Crossings','Doors','Details','Road','Water','Tree'),colors):
        mat=bpy.data.materials.new('Study | '+name)
        mat.diffuse_color=(*((color/255)**2.2),1)
        mats.append(mat)
    step=2
    y,x=np.mgrid[0:101:step,0:101:step]
    index=np.arange(x.size,dtype='i4').reshape(x.shape)
    a,b,c,d=[v.ravel() for v in (index[:-1,:-1],index[:-1,1:],index[1:,:-1],index[1:,1:])]
    faces=np.concatenate([np.stack(f,axis=1) for f in ((a,b,d),(a,d,c))])
    for i,t in enumerate(data['tiles']):
        u=i%11*100
        v=1000-i//11*100
        mesh=bpy.data.meshes.new('Envelope '+t)
        xyz=np.stack((x,y,heights[v+y,u+x]),axis=2).astype('f4')
        mesh.vertices.add(x.size)
        mesh.vertices.foreach_set('co',xyz.ravel())
        mesh.loops.add(faces.size)
        mesh.loops.foreach_set('vertex_index',faces.ravel())
        mesh.polygons.add(len(faces))
        mesh.polygons.foreach_set('loop_start',np.arange(0,faces.size,3,dtype='i4'))
        mesh.update(calc_edges=True)
        for m in mats:mesh.materials.append(m)
        ids=classes[v+y,u+x].ravel()[faces].astype('i4')
        ids=np.where(ids[:,1]==ids[:,2],ids[:,1],ids[:,0])
        mesh.polygons.foreach_set('material_index',ids)
        obj=bpy.data.objects.new('REF '+t,mesh)
        obj.location=(u-200,v-200,0)
        obj['tile']=t
        obj.hide_select=True
        parent.objects.link(obj)
    bpy.ops.wm.save_as_mainfile(filepath=str(library),compress=True)


def make_set():
    s=scene()
    with bpy.data.libraries.load(str(library),link=True,relative=False) as (source,target):
        assert root in source.collections
        target.collections=[root]
    ref=target.collections[0]
    s.collection.children.link(ref)
    ref.hide_select=True
    shots=collection(s.collection,'01 | Camera bookmarks')
    labels=collection(s.collection,'02 | Location anchors')
    build=collection(s.collection,'03 | Local work by tile')
    collection(s.collection,'04 | Shared skyline and routes')
    for t in data['tiles']:
        if t.endswith('01') and t[0]!='A':continue
        if not t.startswith('A'):continue
        band=collection(build,'Row '+t[1:])
        for letter in 'ABCDEFGHIJK':
            id=letter+t[1:]
            places=', '.join(site['name'] for site in data['sites'].values() if site['tile']==id)
            group=collection(band,id+(' | '+places if places else ' | Work'))
            group['tile']=id
    for k,r in data['sites'].items():
        marker=bpy.data.objects.new(r['tile']+' · '+r['name'],None)
        marker.location=r['xyz']
        marker.empty_display_size=5
        marker.show_name=True
        marker['id']=k
        marker['note']=r['note']
        labels.objects.link(marker)
    for i,(id,cam) in enumerate(data['views'].items()):
        lens=bpy.data.cameras.new(id)
        lens.lens=cam['focal']*36/864
        lens.clip_end=5000
        lens.display_size=6
        ob=bpy.data.objects.new(id+' | '+cam['name'],lens)
        shots.objects.link(ob)
        ob.matrix_world=Matrix(np.array(cam['matrix'])@np.diag([1,-1,-1])).to_4x4()
        ob.location=cam['eye']
        mark=s.timeline_markers.new(id,frame=i+1)
        mark.camera=ob
        if not i:s.camera=ob
    s.frame_start=1
    s.frame_end=len(data['views'])
    s.frame_set(1)
    s['Guide']='Planning file. Frames 1 to 8 are camera bookmarks. Work in local collections. See START HERE.'
    text=bpy.data.texts.new('START HERE')
    text.write('Open Whiterun-Set.html beside Blender. Pick a tile and find its ID in the Outliner.\n'
               'The linked surface is sampled relief. It closes doors and undersides. Hide REF tiles before judging finished work.\n'
               'Frames 1 to 8 switch reference cameras. Only aerial framing is meaningful on the relief. Use the desk for street views.\n'
               'Enable overlays for anchor labels. Local work goes in 03 or 04. Save a copy for each episode.\n'
               'Coordinates are survey units. See wiki/set_desk.md for metre conversion, review evidence and handoff.\n')
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=False
            space.shading.type='SOLID'
            space.shading.color_type='MATERIAL'
            space.shading.show_cavity=True
            space.shading.cavity_type='BOTH'
            space.clip_end=6000
            space.region_3d.view_distance=1330
            space.region_3d.view_location=(345,306,90)
            space.region_3d.view_rotation=Vector((.35,.81,-.83)).to_track_quat('-Z','Y')
            space.region_3d.view_perspective='ORTHO'
    bpy.ops.wm.save_as_mainfile(filepath=str(master),compress=True,relative_remap=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=str(master),compress=True)


if master.exists():
    raise FileExistsError('Preserving existing artist file. Use another revision or directory.')
bpy.context.preferences.filepaths.save_version=0
if not library.exists():
    build_library()
make_set()
bpy.ops.wm.open_mainfile(filepath=str(master))
assert len(bpy.data.collections[root].objects)==121
assert all(obj.library for obj in bpy.data.collections[root].objects)
assert sum('tile' in c and not c.library for c in bpy.data.collections)==121
assert len(bpy.context.scene.timeline_markers)==8
assert len(bpy.data.cameras)==8
assert all(library.filepath.startswith('//') for library in bpy.data.libraries)
print('Reopened linked reference, 121 local work collections and 8 camera bookmarks.')
