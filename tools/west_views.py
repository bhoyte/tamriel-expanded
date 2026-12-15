"""Camera match plus map and approach views, in the existing survey frame."""
import bpy, numpy as np
from mathutils import Vector
from math import sin,cos
from pathlib import Path
s=bpy.context.scene
folder=Path(__file__).resolve().parents[1]/'pipeline/set/art/west'
x,y,z,pan,tilt,f=np.load(folder/'measure.npz')['cam']
views=[
 ('EXTERIOR',(x,y,z),(x+cos(pan)*cos(tilt),y+sin(pan)*cos(tilt),z+sin(tilt)),36*f/1920),
 ('CIRCUIT',(-275,-62,319),(62,205,52),30),
 ('CROSSING',(101,289,57),(117,242,58),29),
 ('PLATE',(73,225,740),(73,225,0),735),
 ('THRESHOLD',(102,142,63.5),(183,142,85),27)]
for name,eye,target,lens in views:
    data=bpy.data.cameras.new(name)
    if lens>500:data.type='ORTHO';data.ortho_scale=lens
    else:data.lens=lens
    data.clip_end=14000
    ob=bpy.data.objects.new(name,data);s.collection.objects.link(ob)
    ob.location=eye;ob.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
s.camera=s.objects['EXTERIOR']
sun=s.objects['Raking daylight']
sun.rotation_euler=Vector((.88,-.58,-.78)).to_track_quat('-Z','Y').to_euler()
sun.data.angle=.18
sun.data.energy=3.3
sun.data.color=(1,.939,.84)
