"""Additional matched views for the architecture review. Existing camera poses stay unchanged."""
import bpy
from mathutils import Vector
s=bpy.context.scene
for name,eye,target,lens in [
    ('PORCH',(323,134,70.37),(329,116.9,75.92),21),
    ('SMITHSHOP',(257,139,66.14),(261,114,72.48),25),
    ('HIGHSTREET',(294,133,68.31),(342,127,74.39),33),
    ('TANNERS',(443,132.2,78.34),(405,126,78.4),26),
    ('GABLES',(477,151,80.2),(467,95,94.7),25),
    ('WINDHALL',(345,371,139),(370,437,124),32),
    ('EAVES',(280,105,139),(396,133,79),38),
    ('ALEHOUSE',(482,140,81),(537,144,96),30)]:
    if name in s.objects:continue
    c=bpy.data.cameras.new(name);c.lens=lens;c.clip_end=18000
    ob=bpy.data.objects.new(name,c);s.collection.objects.link(ob)
    ob.location=eye;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
s.view_layers[0].update()

