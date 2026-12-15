"""Print scoped native UE MCP Python for rebuilding a backed-up GateToMarket level.
The generated scripts run inside the Unreal editor's Python tool only.
"""
from pathlib import Path
import json,sys
folder=Path(__file__).resolve().parents[1]/'pipeline/unreal/transfer'
common="""assert unreal.Paths.get_project_file_path().replace(chr(92),'/').endswith('/tamriel-expanded/pipeline/unreal/Whiterun/Whiterun.uproject')
assert await call_tool('EditorToolset.LevelToolset.GetCurrentLevel')=='/Game/EP01/Maps/GateToMarket'
assert not await call_tool('EditorToolset.EditorAppToolset.IsPIERunning')
ed=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors={a.get_actor_label():a for a in ed.get_all_level_actors()}
kit='/Game/Medieval_Town_kit/'
"""
jobs={
'bind':"""report={}
for name,target in pairs:
    a=actors['EP01_'+target]
    c=a.static_mesh_component
    m=unreal.load_asset('/Game/EP01/Set/'+name+'/'+name+'/StaticMeshes/SM_'+name)
    assert m and c.static_mesh in (m,unreal.load_asset('/Game/EP01/Set/'+target+'/'+target+'/StaticMeshes/SM_'+target))
    a.modify()
    c.modify()
    if c.static_mesh!=m:assert c.set_static_mesh(m)
    report[name]=[]
    for i,slot in enumerate(c.get_material_slot_names()):
        s=str(slot)
        if s.startswith('Ward_'):
            mat=unreal.load_asset(kit+'Materials/MI_'+s[5:])
            assert mat,s
            c.set_material(i,mat)
        report[name].append(s)
    a.set_folder_path('EP01/Gate Ward')
    await asyncio.sleep(0)
await call_tool('EditorToolset.EditorAppToolset.SelectActors',actors=[])
await call_tool('EditorToolset.LevelToolset.SaveCurrentLevel')
report""",
'dressing':"""report=[]
for idx,(key,x,y,z,yaw,s) in enumerate(props):
    label='Supply_%02d_%s'%(idx,key.split('/')[-1])
    if label in actors:continue
    path=kit+'Meshes/'+key
    assert unreal.load_asset(path),path
    xf=dict(translation=dict(x=(x-330)*100,y=(130-y)*100,z=(z-68)*100),rotation=dict(yaw=yaw,pitch=0,roll=0),scale3D=dict(x=s,y=s,z=s))
    actor=await call_tool('EditorToolset.LevelToolset.AddToSceneFromAsset',assetPath=path,name=label,xform=xf,bSnapToGround=False)
    assert actor,label
    report.append(label)
    if idx%4==0:await asyncio.sleep(0)
for a in ed.get_all_level_actors():
    if a.get_actor_label() in report:a.set_folder_path('EP01/Gate Ward/Cargo and planting')
await call_tool('EditorToolset.EditorAppToolset.SelectActors',actors=[])
await call_tool('EditorToolset.LevelToolset.SaveCurrentLevel')
len(report)""",
'lights':"""lights=[('Coals',252.23,123.05,66.47,36,245),('WestLantern',254.505,121.29,68.19,5,222),('EastLantern',263.495,121.29,68.19,5,222),('PorchBounce',259,119.85,68.33,39,545),('YardBounce',275,112.02,69.12,68,875)]
for key,x,y,z,power,radius in lights:
    label='Ward_'+key
    a=actors.get(label)
    if not a:
        a=ed.spawn_actor_from_class(unreal.PointLight,unreal.Vector((x-330)*100,(130-y)*100,(z-68)*100))
        a.set_actor_label(label)
        a.set_folder_path('EP01/Gate Ward/Practical lights')
    c=a.light_component
    c.modify()
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_light_color(unreal.LinearColor(1,.136 if key=='Coals' else (.83 if key=='YardBounce' else .51),.024 if key=='Coals' else (.659 if key=='YardBounce' else .214),1))
    c.set_intensity(power)
    c.set_attenuation_radius(radius)
await call_tool('EditorToolset.EditorAppToolset.SelectActors',actors=[])
await call_tool('EditorToolset.LevelToolset.SaveCurrentLevel')
len(lights)""",
'verify':"""report={}
for k,a in actors.items():
    if k in ['EP01_WorkApron','EP01_WestRoofs','EP01_Setts','EP01_Warmaidens'] or k.startswith('EP01_Ward'):
        c=a.static_mesh_component
        report[k]=[c.static_mesh.get_name(),sum(kit in str(c.get_material(i)) for i,slot in enumerate(c.get_material_slot_names()))]
assert len(report)==9 and all(n>0 for _,n in report.values())
assert sum(k.startswith("Supply_") for k in actors)==50
assert sum(k.startswith('Lens_') for k in actors)==10
assert sum(k.startswith('Ward_') for k in actors)==5
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_set_game_view(True)
[len(actors),report]""",
'bounds':"""out={}
for k in sorted(set(row[0] for row in props)):
    o=unreal.load_asset(kit+'Meshes/'+k)
    assert o,k
    b=o.get_bounding_box()
    out[k.replace('/SM_','/')]=[round(v,2) for p in [b.min,b.max] for v in [p.x,p.y,p.z]]
out"""
}
if __name__=='__main__':
    if len(sys.argv)!=2 or sys.argv[1] not in jobs:
        raise SystemExit('Choose one of '+', '.join(jobs))
    task=sys.argv[1]
    print(common)
    if task in ['bounds','dressing']:
        print('props='+repr(json.loads((folder/'ward_props.json').read_text())))
    if task=='bind':
        rows=json.loads((folder/'ward.json').read_text())
        print('pairs='+repr([(r['name'],r.get('replaces',r['name'])) for r in rows]))
    print(jobs[task])

