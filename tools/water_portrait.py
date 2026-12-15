"""Add a 9:16 framing to the render session only. Run ahead of sky_render.py."""
import bpy
from mathutils import Vector
s=bpy.context.scene
cam=s.objects['SWITCHBACK'].copy()
cam.data=cam.data.copy()
cam.name='WATERSTAIR'
cam.location=(387,296,239)
cam.rotation_euler=(Vector((540,491,192))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=29.4
s.collection.objects.link(cam)
