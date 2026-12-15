"""Shared cameras for West03 and the water stair. Never save over the input."""
import bpy
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
folder=Path(__file__).resolve().parents[1]/'pipeline/set/art/water'
folder.mkdir(exist_ok=True)
views=[
 ('RISE',(407,344,205),(544,509,175),32),
 ('WEIR',(482,444,125.3),(521,494,142),20),
 ('EAGLE',(642,362,174),(719,436,161),33),
 ('TERRACES',(86,-207,355),(516,359,136),42),
 ('BASIN',(644,475,202),(590,563,168),32),
 ('UPLAND',(476,88,268),(615,438,159),37),
 ('LANES',(375,-108,343),(394,174,73),35),
 ('STAIR',(393,324,219),(535,495,166),27),
 ('COURTYARD',(533,465,198),(584,559,175),26),
 ('CARVING',(632,406,169),(723,438,163),31),
 ('RIDGELINE',(62,-242,385),(519,355,181),34),
 ('SWITCHBACK',(383,301,251),(531,493,161),30),
 ('WATERSIDE',(636,487,175),(578,568,177),34),
 ('MARKETWAY',(491,97,135),(488,255,105),33),
 ('NETWORK',(422,270,1200),(422,270,0),1210)]
for name,eye,target,lens in views:
    data=bpy.data.cameras.new(name)
    if lens>500:data.type='ORTHO';data.ortho_scale=lens
    else:data.lens=lens
    data.clip_end=14000
    ob=bpy.data.objects.new(name,data);s.collection.objects.link(ob)
    ob.location=eye;ob.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
s.camera=s.objects['RISE']
sun=s.objects['Raking daylight']
sun.rotation_euler=Vector((.71,.89,-.81)).to_track_quat('-Z','Y').to_euler()
sun.data.angle=.104
sun.data.energy=4.15
sun.data.color=(1,.90,.78)

