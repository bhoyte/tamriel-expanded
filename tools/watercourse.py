"""Local watercourse study. East to west is a design assumption, not a measured flow."""
import bpy
from math import pi,sin,cos
import numpy as np
import random


def build(bridge, mesh_object):
    # Simple sloping free surface. Disturbance patterns follow the rocks.
    # The moving material is a visual approximation, not a discharge simulation.
    rng=random.Random(106)
    x0,y0,z0=bridge
    y0-=7.2
    mat=bpy.data.materials.new("Channel | current and broken foam")
    mat.use_nodes=True
    mat.diffuse_color=(.05,.21,.22,1)
    tree=mat.node_tree
    tree.nodes.clear()
    def node(kind,x,y):
        n=tree.nodes.new("ShaderNode"+kind)
        n.location=(x,y)
        return n
    link=tree.links.new
    geom=node("NewGeometry",-1150,240)
    motion=node("VectorMath",-950,240)
    motion.operation='ADD'
    link(geom.outputs['Position'],motion.inputs[0])
    slide=motion.inputs[1]
    slide.default_value=(0,0,0)
    slide.keyframe_insert('default_value',index=0,frame=1)
    slide.default_value=(10,0,0)
    slide.keyframe_insert('default_value',index=0,frame=241)
    fine=node("TexNoise",-720,210)
    link(motion.outputs[0],fine.inputs[0])
    fine.inputs['Scale'].default_value=6.9
    fine.inputs['Detail'].default_value=6
    fine.inputs['Roughness'].default_value=.64
    fine.inputs['Distortion'].default_value=.34
    attr=node('Attribute',-720,-180)
    attr.attribute_name='Turbulence'
    blend=node('Math',-470,100)
    blend.operation='ADD'
    contrast=node("Math",-690,-44)
    contrast.operation='MULTIPLY_ADD'
    contrast.inputs[1].default_value=1.62
    contrast.inputs[2].default_value=-.318
    link(fine.outputs[0],contrast.inputs[0])
    link(contrast.outputs[0],blend.inputs[0])
    link(attr.outputs['Fac'],blend.inputs[1])
    palette=node('ValToRGB',-236,132)
    link(blend.outputs[0],palette.inputs[0])
    ramp=palette.color_ramp
    ramp.elements[0].color=(.011,.037,.043,1)
    ramp.elements[0].position=.33
    ramp.elements[1].position=.94
    ramp.elements[1].color=(.9,.969,.96,1)
    ramp.elements.new(.7).color=(.045,.089,.088,1)
    ramp.elements.new(.82).color=(.113,.207,.198,1)
    bump=node('Bump',-144,-125)
    bump.inputs['Strength'].default_value=.34
    bump.inputs['Distance'].default_value=.066
    link(fine.outputs[0],bump.inputs['Height'])
    shader=node('BsdfPrincipled',95,100)
    link(palette.outputs[0],shader.inputs['Base Color'])
    link(palette.outputs[0],shader.inputs['Emission Color'])
    shader.inputs['Emission Strength'].default_value=.135
    shader.inputs['Roughness'].default_value=.135
    shader.inputs['IOR'].default_value=1.333
    link(bump.outputs[0],shader.inputs['Normal'])
    link(shader.outputs[0],node('OutputMaterial',430,120).inputs[0])

    def level(x):
        return -5.79+.039*x+.14*np.tanh((x+3.5)*2)+.12*np.tanh((x-5.7)*2)
    stones=[(-8.85,.7,.64),(-7.4,-.28,.41),(-6.32,1.46,.74),(-4.6,-1.41,.47),
            (-2.22,.43,1.13),(-.19,1.56,.45),(1.77,-.56,.59),(3.92,1.22,.68),
            (5.2,-1.31,.98),(6.58,.21,.61),(8.58,1.22,.8),(9.6,-.59,.47)]
    for side in (-1,1):
        for i in range(65):
            stones.append((rng.uniform(-10.8,10.8),side*rng.uniform(2.48,4.22),rng.uniform(.17,.88)))
    verts,faces,indices=[],[],[]
    for x,y,r in stones:
        n=len(verts)
        m=rng.choice([1,16,23,23])
        for j,(h,width) in enumerate([(-1,1.08),(.08,1),(.5,.77),(.76,.38)]):
            for k in range(10):
                a=k*pi/5
                w=width*r*rng.uniform(.78,1.21)
                verts.append((x0+x+w*cos(a)*1.31,y0+y+w*sin(a),z0+level(x)+r*(h+rng.uniform(-.18,.16))))
                if j>0:
                    b=n+10*(j-1)
                    t=(k+1)%10
                    faces.append((b+k,b+t,b+t+10,b+k+10))
                    indices.append(m)
        faces.append(tuple(range(n+30,n+40)))
        indices.append(m)
    crags=mesh_object('Channel | wet stones',verts,faces,indices)
    stone=bpy.data.materials.new('Gneiss | splash zone')
    stone.use_nodes=True
    stone.diffuse_color=(.18,.16,.14,1)
    st=stone.node_tree
    bsdf=next(n for n in st.nodes if n.type=='BSDF_PRINCIPLED')
    flecks=st.nodes.new('ShaderNodeTexNoise')
    flecks.inputs['Scale'].default_value=7
    flecks.inputs['Detail'].default_value=7
    grain=st.nodes.new('ShaderNodeValToRGB')
    grain.color_ramp.elements[0].position=.33
    grain.color_ramp.elements[0].color=(.018,.014,.012,1)
    grain.color_ramp.elements[1].position=.72
    grain.color_ramp.elements[1].color=(.259,.226,.173,1)
    relief=st.nodes.new('ShaderNodeBump')
    relief.inputs['Distance'].default_value=.063
    relief.inputs['Strength'].default_value=.54
    st.links.new(st.nodes.new('ShaderNodeNewGeometry').outputs['Position'],flecks.inputs[0])
    st.links.new(flecks.outputs[0],grain.inputs[0])
    st.links.new(flecks.outputs[0],relief.inputs['Height'])
    st.links.new(relief.outputs[0],bsdf.inputs['Normal'])
    st.links.new(grain.outputs[0],bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value=.29
    crags.data.materials.clear()
    crags.data.materials.append(stone)
    softened=crags.modifiers.new('Eroded edges','BEVEL')
    softened.width=.019
    softened.segments=2
    softened.use_clamp_overlap=False
    # Soft bounced daylight at the channel mouth.
    sky=bpy.data.lights.new('Reflected daylight','AREA')
    sky.energy=530
    sky.shape='DISK'
    sky.size=6
    sky.color=(.76,.87,1)
    spill=bpy.data.objects.new('Channel | reflected light',sky)
    spill.location=(x0-6,y0,z0+1.66)
    bpy.context.scene.collection.objects.link(spill)
    # Restrict the width through both arches. Fall away beyond the west outlet.
    count=690
    x=np.linspace(-18,16,count)
    y=np.linspace(-1,1,155)
    X,Y=np.meshgrid(x,y)
    Y*=np.interp(X,[-18,-14,-11,-9,9,11,14,16],[3.6,2.25,2.25,4.1,4.1,2.24,2.24,1.82])
    H=level(X)-.38*np.maximum(-X-14,0)**2
    turbulence=np.zeros_like(X)
    for a,b,r in stones:
        dx=X-a
        dy=Y-b
        wake=np.exp(-((dx+r)/(1.85*r))**2-((abs(dy)-r*.77+dx*.13)/(.32*r+.14))**2)
        bore=np.exp(-((np.hypot(dx/1.29,dy)-r)/(.23*r+.088))**2)
        H+=.134*r*bore+.076*wake*np.sin(12*dx+6*dy)
        turbulence=np.maximum(turbulence,.248*wake+.116*bore)
    ripple=np.sin(4*X+2*Y+np.cos(7*Y))+np.sin(8*X-6*Y+np.cos(3*X))
    H+=.036*ripple+.018*np.sin(19*X+9*Y)
    froth=np.clip(turbulence+.057*ripple+.039+.159*np.exp(-((X+3.73)/.88)**2),0,.68)
    verts=np.stack((X+x0,Y+y0,H+z0),axis=-1).reshape(-1,3)
    start=np.arange(X.size).reshape(X.shape)[:-1,:-1].flatten()
    faces=start[:,None]+[0,1,count+1,count]
    obj=mesh_object('Channel | running water',verts.tolist(),faces.tolist(),np.zeros(len(faces),dtype=int))
    surf=obj.data
    surf.materials.clear()
    surf.materials.append(mat)
    surf.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    surf.attributes.new('Turbulence','FLOAT','POINT').data.foreach_set('value',froth.astype('f').ravel())
    surf.update()
