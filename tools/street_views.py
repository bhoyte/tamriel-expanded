"""Repeatable lenses for the assembled street set and the previous library."""
import bpy
from mathutils import Vector
s=bpy.context.scene
views=[
 ('WELL',(469,135,79.34),(479,150,80.45),22),
 ('CARTWAY',(367.5,124.1,72.67),(402,125.5,76.68),25),
 ('SMITHY',(276,139.5,66.9),(260,115,69.7),23),
 ('BAYS',(421,118,76.35),(402,133,77.88),23),
 ('MARKETS',(446,110,117),(480,145,78),28),
 ('RECEIVING',(491,143.5,79.4),(528,144,87.1),25),
 ('YARDS',(348,274,109),(344,260,103.2),25),
 ('FLAX',(153,-80,17.8),(156,-69,11.3),26),
 ('HEARTH',(317,132,70.04),(329,113,75),22),
 ('STREETPLAN',(438,209,1000),(438,209,0),815)]
for key,eye,target,lens in views:
    c=bpy.data.cameras.new(key)
    if lens>300:c.type='ORTHO';c.ortho_scale=lens
    else:c.lens=lens
    c.clip_end=18000
    ob=bpy.data.objects.new(key,c);s.collection.objects.link(ob);ob.location=eye
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
sun=s.objects['Raking daylight']
sun.rotation_euler=Vector((.48,.76,-1.02)).to_track_quat('-Z','Y').to_euler()
sun.data.angle=.097
sun.data.energy=4.6
s.view_layers[0].update()
