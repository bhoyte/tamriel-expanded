"""Generate native MCP Python tool input for a fresh import. Review output before execution.
    python tools/episode_mcp.py Breezehome Warmaidens

Pass only the printed script to the Unreal Python tool. Skips nothing silently.
Existing production assets and actors are protected. Use new names for variants.
"""
import sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
folder=root/'pipeline/unreal/transfer'
rows={r['name']:r for f in ['context','estates'] for r in json.loads((folder/(f+'.json')).read_text())}
if (folder/'ward.json').is_file():
    rows.update({r['name']:r for r in json.loads((folder/'ward.json').read_text())})
if not 1<=len(sys.argv[1:])<=4:raise SystemExit('Choose one to four new groups from '+', '.join(rows))
items=[]
for k in sys.argv[1:]:
    x,y,z=rows[k]['offset_m']
    path=folder/(k+'.glb')
    assert path.is_file()
    items.append([k,path.as_posix(),dict(translation=dict(x=x*100,y=-y*100,z=z*100),rotation=dict(pitch=0,yaw=0,roll=0),scale3D=dict(x=1,y=1,z=1)),rows[k].get('replaces')])
print('items='+repr(items))
print("""assert unreal.Paths.get_project_file_path().replace(chr(92),'/').endswith('/tamriel-expanded/pipeline/unreal/Whiterun/Whiterun.uproject')
assert await call_tool('EditorToolset.LevelToolset.GetCurrentLevel')=='/Game/EP01/Maps/GateToMarket'
assert not await call_tool('EditorToolset.EditorAppToolset.IsPIERunning')
labels={a.get_actor_label() for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()}
for k,path,xf,replaces in items:
    assert 'EP01_'+k not in labels
    if replaces:assert 'EP01_'+replaces in labels
    assert not unreal.EditorAssetLibrary.does_asset_exist('/Game/EP01/Set/'+k+'/'+k+'/StaticMeshes/SM_'+k)
await call_tool('EditorToolset.LevelToolset.SaveCurrentLevel')
report=[]
for k,path,xf,replaces in items:
    refs=await call_tool('EditorToolset.StaticMeshToolset.ImportFile',folderPath='/Game/EP01/Set/'+k,assetName='SM_'+k,sourceFile=path,bImportMaterials=True,bImportTextures=True,bCombineMeshes=True,bSave=True,bReplaceExisting=False,bRecomputeNormals=False,bImportCollision=False)
    mesh=next(r for r in refs if '/StaticMeshes/SM_' in r['refPath'])
    await asyncio.sleep(0)
    await call_tool('EditorToolset.StaticMeshToolset.SetNaniteEnabled',mesh=mesh,bEnabled=False)
    await call_tool('EditorToolset.AssetToolset.SaveAsset',assetPath=mesh['refPath'])
    if replaces:
        assert not await call_tool('EditorToolset.StaticMeshToolset.IsNaniteMesh',mesh=mesh)
        report.append([k,'awaits ward_mcp bind',replaces])
        continue
    actor=await call_tool('EditorToolset.LevelToolset.AddToSceneFromAsset',assetPath=mesh['refPath'],name='EP01_'+k,xform=xf,bSnapToGround=False)
    assert actor and not await call_tool('EditorToolset.StaticMeshToolset.IsNaniteMesh',mesh=mesh)
    report.append(actor)
    await asyncio.sleep(0)
await call_tool('EditorToolset.LevelToolset.SaveCurrentLevel')
report""")
