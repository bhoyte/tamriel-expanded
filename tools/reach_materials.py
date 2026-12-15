"""Weathered finish for the summit. Uses the local Poly Haven maps, all distances in atlas units."""
import bpy
import numpy as np
import math
from mathutils import Vector
from pathlib import Path
import sky_architecture as A
from reach_build import wood,bronze,rim,dark,rock,shadow,lead

textures=A.folder/'reach'
images={}
def image(name,kind):
    key=(name,kind)
    if key not in images:
        path=next(textures.glob(name+'_'+kind+'_*k.jpg'))
        im=bpy.data.images.load(str(path))
        if kind!='diff':im.colorspace_settings.name='Non-Color'
        images[key]=im
    return images[key]

def grain_and_edges(ob):
    """Project long grain along each member, independent of the gable angle."""
    mesh=ob.data
    co=np.empty((len(mesh.vertices),3),'f4')
    mesh.vertices.foreach_get('co',co.ravel())
    edges=np.empty((len(mesh.edges),2),'i4')
    mesh.edges.foreach_get('vertices',edges.ravel())
    # The builder appends each independent solid with contiguous vertex indices.
    end=np.arange(len(co))
    np.maximum.at(end,edges.min(1),edges.max(1))
    last=np.maximum.accumulate(end)
    groups=np.r_[0,(last[:-1]==np.arange(len(co)-1)).cumsum()]
    d=co[edges[:,1]]-co[edges[:,0]]
    length=np.linalg.norm(d,axis=1)
    gid=groups[edges[:,0]]
    biggest=np.zeros(groups[-1]+1)
    smallest=np.full_like(biggest,1e6)
    np.maximum.at(biggest,gid,length)
    np.minimum.at(smallest,gid,length)
    axis=np.zeros((len(biggest),3))
    mask=length==biggest[gid]
    axis[gid[mask]]=d[mask]/np.maximum(length[mask,None],1e-7)
    vi=np.empty(len(mesh.loops),'i4')
    mesh.loops.foreach_get('vertex_index',vi)
    norm=np.empty((len(mesh.polygons),3),'f4')
    mesh.polygons.foreach_get('normal',norm.ravel())
    totals=np.empty(len(norm),'i4')
    mesh.polygons.foreach_get('loop_total',totals)
    n=np.repeat(norm,totals,axis=0)
    v=axis[groups[vi]]
    u=np.cross(v,n)
    cut=np.linalg.norm(u,axis=1)<.03
    u[cut]=np.cross(n[cut],[.23,.76,.41])
    u/=np.maximum(np.linalg.norm(u,axis=1,keepdims=True),1e-7)
    v=np.cross(n,u)
    coords=np.stack([(co[vi]*u).sum(1)/5.4,(co[vi]*v).sum(1)/10.8],axis=1)
    coords+=np.random.default_rng(137).uniform(-.5,.5,(len(biggest),2))[groups[vi]]
    layer=mesh.uv_layers.new(name='Sawn direction')
    layer.data.foreach_set('uv',coords.astype('f4').ravel())
    ok=(np.bincount(groups)>=8)&(smallest>.36)&(biggest>1)
    if ok.any():
        vg=ob.vertex_groups.new(name='Hand eased edges')
        vg.add(np.where(ok[groups])[0].tolist(),1,'REPLACE')
        mod=ob.modifiers.new('Worn arris','BEVEL')
        mod.limit_method='VGROUP';mod.vertex_group=vg.name;mod.width=.094
        mod.segments=2;mod.use_clamp_overlap=False;mod.harden_normals=True

class Finish:
    def __init__(self,key):
        self.m=A.palette[key]
        self.nodes=self.m.node_tree.nodes
        self.links=self.m.node_tree.links
        self.bs=self.nodes.get('Principled BSDF')
        self.geo=self.node('NewGeometry',-1700,150)
        self.pos=self.geo.outputs['Position']
        rot=self.node('VectorRotate',-1470,120)
        rot.rotation_type='Z_AXIS'
        self.set(rot,0,self.pos);rot.inputs['Angle'].default_value=math.pi/4
        self.local=rot.outputs[0]
        self.up=self.sep(self.geo.outputs['Normal'],2)
    def node(self,kind,x=0,y=0):
        n=self.nodes.new('ShaderNode'+kind);n.location=(x,y)
        return n
    def set(self,node,idx,val):
        if isinstance(val,bpy.types.NodeSocket):self.links.new(val,node.inputs[idx])
        else:node.inputs[idx].default_value=val
    def sep(self,v,i):
        s=self.node('SeparateXYZ',-1160,-510);self.set(s,0,v);return s.outputs[i]
    def scale(self,v,xyz):
        m=self.node('VectorMath',-1210,390)
        m.operation='MULTIPLY';self.set(m,0,v);self.set(m,1,xyz);return m.outputs[0]
    def noise(self,v,scale,detail=5):
        t=self.node('TexNoise',-920,-740)
        self.set(t,0,v);self.set(t,'Scale',scale);self.set(t,'Detail',detail)
        t.inputs['Roughness'].default_value=.68
        return t.outputs['Fac']
    def rng(self,s,a,b,c=0,d=1):
        m=self.node('MapRange',-490,-350)
        for j,value in enumerate((s,a,b,c,d)):self.set(m,j,value)
        return m.outputs[0]
    def mix(self,a,b,f=1,op='MIX'):
        m=self.node('MixRGB',-280,550);m.blend_type=op
        for i,v in enumerate((f,a,b)):self.set(m,i,v)
        return m.outputs[0]
    def mul(self,color,tint,f=1):return self.mix(color,tint,f,'MULTIPLY')
    def grey(self,c,sat=0):
        m=self.node('HueSaturation',-560,180)
        self.set(m,'Saturation',sat);self.set(m,'Color',c);return m.outputs[0]
    def tex(self,name,kind,v,box=True):
        im=self.node('TexImage',-930,460)
        im.image=image(name,kind)
        if box:
            im.projection='BOX';im.projection_blend=.24
        self.set(im,0,v)
        return im.outputs['Color']
    def bump(self,h,dist,power,normal=None):
        b=self.node('Bump',-230,-550)
        self.set(b,'Height',h);self.set(b,'Distance',dist);self.set(b,'Strength',power)
        if normal is not None:self.set(b,'Normal',normal)
        return b.outputs[0]
    def surface(self,color,rough,normal,metal=0):
        for idx,val in [('Base Color',color),('Roughness',rough),('Normal',normal),('Metallic',metal)]:self.set(self.bs,idx,val)
        # Lay out the connected graph in columns and remove the superseded preview shader.
        out=self.nodes['Material Output'];depth={}
        def visit(n,i):
            if depth.get(n,-1)>=i:return
            depth[n]=i
            for inp in n.inputs:
                for link in inp.links:visit(link.from_node,i+1)
        visit(out,0)
        lines={}
        for n in list(self.nodes):
            if n not in depth:self.nodes.remove(n);continue
            rank=depth[n];y=lines.get(rank,0)
            n.location=(820-rank*330,y);lines[rank]=y-530
    def weather(self,c,low,high,factor=.65):
        streaks=self.noise(self.scale(self.pos,(1,1,.115)),.72,4)
        dirt=self.noise(self.pos,.095,6)
        wash=self.mix(streaks,dirt,.54)
        c=self.mul(c,self.rng(wash,.33,.68,.34,1.39),factor)
        height=self.sep(self.pos,2)
        wet=self.rng(height,low,high,.44,1)
        return self.mul(c,wet)
    def timber(self,key):
        uv=self.node('UVMap',-1260,820);uv.uv_map='Sawn direction'
        t=uv.outputs['UV']
        src='weathered_planks' if key=='Cladding' else 'rough_wood'
        albedo=self.tex(src,'diff',t,False)
        h=self.tex(src,'disp',t,False)
        tint={wood:(.59,.403,.269,1),dark:(.24,.184,.14,1),rim:(1.27,.9,.54,1),
              'Cladding':(1.37,1.18,.97,1),'Board':(.85,.68,.51,1),'Gesso':(1.3,1.21,1.03,1)}[key]
        base=self.mul(albedo,tint)
        wash=self.rng(self.noise(self.pos,.21,6),.48,.66,0,.56)
        base=self.mix(base,self.mul(self.grey(albedo,.32),(.86,.8,.71,1)),wash)
        base=self.weather(base,159,185,.77)
        rough=self.tex('rough_wood','rough',t,False)
        bumps=self.bump(self.grey(albedo),.11,.56)
        bumps=self.bump(h,.17,.53,bumps)
        self.surface(base,self.rng(rough,.24,.84,.37,.81),bumps)
    def stone(self,key):
        wall=key in ('Granite','Basalt','Recess','Pale')
        src='old_stone_wall_02' if key in ('Granite','Recess','Pale') else 'stone_wall' if wall else 'rock_face'
        size=15.8 if key in ('Granite','Pale') else 7.8 if key=='Recess' else 7.2 if wall else 4.4
        # Planar courses align with the hall axes. Use world coordinates on the irregular returns.
        t=self.scale(self.pos if key in ('Granite','Pale','Rubble','Flint') else self.local,(1/size,)*3)
        c=self.tex(src,'diff',t)
        h=self.tex(src,'disp',t)
        c=self.grey(c,.4)
        value={'Granite':.77,'Rubble':.53,'Basalt':.34,'Grey':.265,'Recess':.17,'Pale':1.14,'Shale':.84,'Flint':1.32}[key]
        base=self.mul(c,(value*.88,value*.985,value,1))
        base=self.weather(base,156,178,.93)
        growth=self.rng(self.noise(self.pos,.39,5),.5,.69,0,.69)
        base=self.mul(base,(.36,.47,.21,1),growth)
        fine=self.bump(self.noise(self.pos,4.5,4),.09,.61)
        n=self.bump(h,.55 if wall else .25,.86,fine)
        self.surface(base,self.rng(h,.12,.78,.52,.88),n)
    def crag(self):
        v=self.scale(self.pos,(.054,.054,.08))
        t=self.scale(self.pos,(.136,.136,.136))
        a=self.tex('cliff_side','diff',v)
        h=self.tex('cliff_side','disp',v)
        grain=self.tex('rock_face','diff',t)
        c=self.mix(self.grey(a,.08),self.grey(grain,.15),.59)
        c=self.mul(c,(.85,.89,.95,1))
        lichen=self.tex('mossy_rock','diff',t)
        spread=self.rng(self.noise(self.pos,.18,5),.37,.65)
        upward=self.rng(self.up,-.2,.85,.05,1)
        c=self.mix(c,self.mul(lichen,(.73,.77,.68,1)),self.mul(spread,upward,.88))
        c=self.weather(c,157,168,.72)
        rough=self.tex('rock_face','rough',t)
        n=self.bump(self.grey(grain),.15,.68)
        n=self.bump(self.tex('rock_face','disp',t),.37,.8,n)
        n=self.bump(h,1.67,.84,n)
        self.surface(c,self.rng(rough,.16,.84,.33,.85),n)
    def gilding(self,key):
        brass=key==bronze
        scale=self.scale(self.pos,(.26,.26,.26))
        pigment=self.grey(self.tex('rusty_iron','diff',scale),.35)
        stain=self.rng(self.noise(self.pos,.47),.39,.65)
        aged=(.065,.125,.101,1) if brass else (.061,.041,.027,1)
        c=self.mix((.66,.38,.128,1) if brass else (.14,.132,.11,1),aged,stain)
        c=self.mul(c,pigment,.47)
        self.surface(c,self.rng(self.tex('rusty_iron','rough',scale),.21,.87,.19,.52),self.bump(pigment,.096,.47),.82)
    def shingle(self,key):
        v=self.scale(self.pos,(.108,.108,.108))
        t=self.tex('rough_wood','diff',v)
        wear=self.noise(self.scale(self.pos,(1,1,.38)),.36)
        color={'Gilt':(.46,.26,.087,1),'Gilded pine':(.3,.158,.053,1),'Lichen':(.25,.152,.053,1),'Smoked':(.224,.128,.045,1)}[key]
        c=self.mix(color,(.132,.117,.081,1),self.rng(wear,.43,.64,0,.83))
        c=self.mul(c,self.rng(self.grey(t),.02,.49,.54,1.5))
        c=self.weather(c,145,166,.78)
        self.surface(c,self.rng(wear,.34,.61,.29,.64),self.bump(self.grey(t),.155,.58),.16)
    def ground_color(self):
        t=self.scale(self.pos,(.064,)*3)
        a=self.tex('rocky_terrain_02','diff',t)
        b=self.tex('rock_01','diff',self.scale(self.pos,(.142,)*3))
        f=self.rng(self.noise(self.pos,.075),.35,.62,.16,.95)
        c=self.mix(self.mul(self.grey(a,.66),(1.72,1.11,.62,1)),b,f)
        c=self.mul(c,self.rng(self.noise(self.pos,.038),.25,.69,.23,1.5))
        scree=self.grey(self.tex('cliff_side','diff',self.scale(self.pos,(.08,.08,.14))),.13)
        return self.mix(c,scree,self.rng(self.up,.25,.75,1,0))
    def ground(self):
        c=self.ground_color()
        self.surface(c,.87,self.bump(self.grey(c),.49,.73))
    def ridge(self):
        # Continuous snow line across both of the early terrain material zones.
        large=self.noise(self.scale(self.pos,(.95,.95,.54)),.016,7)
        relief=self.noise(self.pos,.092,5)
        snowline=self.rng(self.sep(self.pos,2),280,930)
        bank=self.mix(large,relief,.37)
        drift=self.mix(self.mix(bank,self.up,.37),snowline,.34)
        snow=self.rng(drift,.643,.747)
        stone=self.mix((.02,.031,.04,1),(.16,.17,.19,1),self.rng(bank,.23,.78))
        c=self.mix(stone,(.75,.82,.88,1),snow)
        c=self.mix(self.ground_color(),c,self.rng(self.sep(self.pos,2),180,360))
        self.surface(c,.85,self.bump(large,7.3,.68,self.bump(relief,2.3,.51)))
    def pool(self):
        ripples=self.noise(self.scale(self.pos,(1,2.2,1)),.89,4)
        c=self.mix((.012,.045,.043,1),(.038,.122,.12,1),self.noise(self.pos,.08))
        self.surface(c,.12,self.bump(ripples,.105,.63),.29)
        self.set(self.bs,'IOR',1.333)

def patina():
    for ob in bpy.data.collections['06 | Dragonsreach'].objects:
        if ob.type=='MESH':grain_and_edges(ob)
    for key in (wood,rim,dark,'Board','Cladding','Gesso'):Finish(key).timber(key)
    for key in (rock,shadow,'Grey','Flint','Pale','Granite','Rubble','Shale'):Finish(key).stone(key)
    for key in (bronze,'Iron'):Finish(key).gilding(key)
    for key in ('Gilt','Smoked','Gilded pine','Lichen'):Finish(key).shingle(key)
    for key in ('Moor','Ochre','Heath'):Finish(key).ground()
    for key in ('Mountains','Snow'):Finish(key).ridge()
    for key in ('Mountains','Snow','Moor','Heath','Ochre','Pine','Spruce','Tip','Bark'):
        for n in A.palette[key].node_tree.nodes:
            if n.type=='MAP_RANGE' and n.inputs[1].default_value>900:
                n.inputs[1].default_value=1070;n.inputs[2].default_value=4440
                n.inputs[3].default_value=.012;n.inputs[4].default_value=.83
            if n.type=='EMISSION':n.inputs[0].default_value=(.49,.61,.74,1)
    Finish('Water').pool()
    Finish('Cliff').crag()
