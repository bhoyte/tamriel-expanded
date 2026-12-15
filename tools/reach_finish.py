"""Local material and terrain variant. Launch with the WR-wide-01 starter."""
from pathlib import Path
import sys, math, random
import numpy as np
import bpy,bmesh
from math import sin,cos,pi,sqrt
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sky_architecture as A
import reach_build as R
from reach_materials import patina, textures, image
from reach_build import T,P,wood,bronze,dark,rim,rock,both

rng=random.Random(316)
rand=rng.uniform
choose=rng.choice
old_ball,old_fir,old_rod=A.ball,A.fir,A.rod
old_grid=A.meshgrid
def ranges(name,x,y,h,mats,indices,smooth=True):
    # Only adjust the synthetic horizon beyond the registered terrain.
    outer=np.maximum.reduce([x*0,-x-680,x-1560,-y-940,y-1480])
    distant=np.clip(outer/1080,0,1)
    h=h-(np.maximum(h-140,0)*.21)*distant
    old_grid(name,x,y,h,mats,indices,smooth)
rocks=[]
trees=[]
lamps=[]
def local(x,y):
    return (x-y-34)*.70710678,(x+y-1202)*.70710678
def replace_rocks(x,y,z,w,d,h,m,n=7):
    u,v=local(x,y)
    if abs(u)<198 and -203<v<255 and m in ('Cliff','Granite','Rubble') and h>3:
        if abs(u)<50 and -84<v<4:return
        rocks.append([x,y,z,w,d,h])
        return
    if abs(u)<135 and -220<v<150 and m in ('Sage','Leaf','Aspen','Tip'):
        a,b=len(A.V),len(A.F)
        old_ball(x,y,z,w,d,h,m,n)
        del A.V[a:],A.F[b:],A.M[b:]
        return
    old_ball(x,y,z,w,d,h,m,n)

def replace_fir(x,y,z,height):
    v,f=len(A.V),len(A.F)
    old_fir(x,y,z,height)
    u,b=local(x,y)
    if abs(u)<181 and -203<b<240:
        del A.V[v:],A.F[f:],A.M[f:]
        trees.append((x,y,z,height))

def replace_light(p,q,r,m,tip=None,n=6):
    if m=='Flame' and r<1:
        lamps.append(tuple(p))
        return
    old_rod(p,q,r,m,tip,n)

def shell(rank):
    bm=bmesh.new()
    bmesh.ops.create_icosphere(bm,subdivisions=rank,radius=1)
    bm.verts.index_update()
    v=np.array([tuple(x.co) for x in bm.verts])
    f=np.array([[v.index for v in p.verts] for p in bm.faces],dtype='i4')
    bm.free()
    return v,f

def rock_mesh():
    print('Displacing strata',len(rocks),flush=True)
    # Truncate irregular blocks with oblique fracture planes, then displace
    # their skins at two scales using the cliff survey maps.
    for s in both:
        for j in range(210):
            u=s*rand(30,119);v=rand(-169,-70)
            if abs(u)<55 and v>-87:continue
            x,y,_=T(u,v,0)
            r=rand(.67,4.5)
            rocks.append([x,y,A.z(x,y)-r*.12,r*1.5,r,.77*r])
        for i in range(72):
            u=rand(43,119)*s;v=rand(-151,51)
            if abs(u)<57 and v<-3:continue
            x,y,_=T(u,v,0)
            z=A.z(x,y)
            radius=rand(2.8,13)
            rocks.append([x,y,z-radius*.32,radius*1.45,radius*.83,radius*rand(.65,1.22)])
        for i in range(42):
            u=rand(21,51)*s;v=rand(-169,-87)
            x,y,_=T(u,v,0);z=A.z(x,y)
            radius=rand(1.5,6.4)
            rocks.append([x,y,z-.73,radius*1.32,radius,radius*1.16])
    for x,y,z,w,d,h in list(rocks):
        for j in range(7):
            a=rand(0,2*pi);u=x+cos(a)*w*.96;v=y+sin(a)*d*.92
            i,k=local(u,v)
            if abs(i)<52 and -83<k<4 or abs(i)<18 and -180<k<0:continue
            r=rand(.38,2.25)
            rocks.append([u,v,A.z(u,v)-r*.28,r*1.48,r,r*rand(.63,1.31)])
    # Exposed vertical banks behind the approach and under the two bridge abutments.
    # Isolate their random stream so the other rock faces stay registered.
    state=rng.getstate()
    for u,v,z,span in [(91,-66,142,13),(26,-90,158,5),(-28,-91,154,6),
                       (81,-82,134,11),(96,-80,134,12),(-66,-104,137,10)]:
        for i in range(37):
            x,y,_=T(u+rand(-span,span),v+rand(-5,4),0)
            r=rand(1.4,5.8) if abs(u)>35 else rand(.51,2.7)
            rocks.append([x,y,z+rand(-5,6),r*1.27,r*.91,r])
    rng.setstate(state)
    def load(name):
        im=image(name,'disp')
        data=np.empty(im.size[0]*im.size[1]*4,'f4')
        im.pixels.foreach_get(data)
        return data.reshape((im.size[1],im.size[0],4))[:,:,0].copy()
    coarse=load('cliff_side');fine=load('rock_face')
    def sample(tex,x,y):
        return tex[(y*tex.shape[0]).astype(int)%tex.shape[0],(x*tex.shape[1]).astype(int)%tex.shape[1]]
    vs=[];fs=[];count=0
    for rank,lo,hi in ((1,0,1),(2,1,3),(4,3,10),(5,10,99)):
        v,f=shell(rank)
        blocks=[r for r in rocks if lo<=r[-1]<hi]
        for x,y,z,w,d,h in blocks:
            p=v.copy()
            p*=np.max(abs(p),axis=1)[:,None]**(-rand(.51,.85))
            p[:,2]+=.17*p[:,0]-.09*p[:,1]
            a=rand(-.72,.31)
            p[:,2]=np.minimum(p[:,2],.93+a*p[:,1])
            p[:,1]=np.maximum(p[:,1],-.9+rand(-.24,.22)*p[:,0])
            p[:,0]=np.minimum(p[:,0],.88-.23*p[:,2])
            p[:,1]=np.minimum(p[:,1],.75+rand(-.48,.48)*p[:,0])
            p[:,0]=np.maximum(p[:,0],-.81+rand(-.3,.3)*p[:,2])
            p[:,2]+=np.floor((p[:,2]+.04*p[:,0])*5.45)*.054-.139*p[:,2]
            p*=np.array((w,d,h))
            angle=rand(-1.34,.24)
            sn,cs=sin(angle),cos(angle)
            p=p@np.array([[cs,sn,.15],[-sn,cs,-.07],[.07,.09,1]])
            X,Y,Z=p.T
            l=sample(coarse,(X+.46*Y+x)*.065,(Z+.33*Y+z)*.102)
            k=sample(fine,(Y+.7*X+y)*.163,(Z-.23*X+z)*.163)
            p+=v*((l-.55)*min(4.97,h*.68)+(k-.5)*min(2.12,h*.56))[:,None]
            p+=np.array([x,y,z])
            vs.append(p);fs.append(f+count);count+=len(p)
    mesh=bpy.data.meshes.new('Slope • fractured stone')
    print('Vertices',count,flush=True)
    verts=np.vstack(vs).astype('f4')
    tris=np.vstack(fs).astype('i4')
    mesh.vertices.add(len(verts));mesh.vertices.foreach_set('co',verts.ravel())
    mesh.loops.add(tris.size);mesh.loops.foreach_set('vertex_index',tris.ravel())
    mesh.polygons.add(len(tris));mesh.polygons.foreach_set('loop_start',np.arange(0,tris.size,3,dtype='i4'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(tris),bool))
    mesh.materials.append(A.palette['Cliff']);mesh.update()
    ob=bpy.data.objects.new('H04 | Exposed bedrock and talus',mesh)
    A.region.objects.link(ob);A.counts[ob.name]=len(tris)
    print('Exposed slopes',len(rocks),len(tris),flush=True)
    return BVHTree.FromPolygons(verts.tolist(),tris.tolist(),all_triangles=True)

def planting(surface):
    for name,a,b in [('Grass','58522a','ac8a44'),('Rush','30371c','636632'),('Heather','553e29','966341'),
                     ('Needles','132220','3e4930'),('Juniper','1c291c','4a5633')]:
        A.mat(name,a,b,.95)
    for i in range(10200):
        side=choose(both);u=rand(19,148)*side;v=rand(-186,94)
        if abs(u)<54 and v>-83 or v>3 and abs(u)<81:continue
        x,y,_=T(u,v,0)
        point,normal,_,_=surface.ray_cast(Vector((x,y,273)),Vector((0,0,-1)),260)
        z=A.z(x,y)
        if point and point.z>z:
            if normal.z<.25:continue
            z=point.z
        if z<80:continue
        m=choose(['Grass','Rush','Rush','Heather'])
        radius=rand(.26,1.25)
        for j in range(13):
            a=rand(0,pi*2);r=rand(.03,radius)
            dx,dy=r*cos(a),r*sin(a)
            p=x+dx;q=y+dy
            ht=rand(.26,1.27)*radius
            if abs(u)>25 or v<-132:
                blade=.043
                A.face([(p-blade,q+blade,z-.36),(p+blade,q-blade,z-.36),(p+dx*.34+.16,q+dy*.44,z+ht*.78)],m)
        if i%3==0:
            r=rand(.14,.48)
            old_ball(x,y,z,r*1.32,r,r*.87,choose(['Cliff','Granite','Rubble']),6)
        if len(A.F)>45000:A.flush('Summit • wind grass '+str(i))
    A.flush('Summit • broken verge')
    for x,y,b,ht in trees:
        if ht<10:continue
        A.rod((x,y,b-4),(x,y,b+ht),ht*.019,'Bark',.046)
        for j in range(54):
            u=j/55;a=j*2.4
            z=b+ht*(.18+.81*u);rad=ht*(1-u)**.71*rand(.12,.25)
            dx=cos(a)*rad;dy=sin(a)*rad
            A.rod((x,y,z),(x+dx,y+dy,z-rad*.11),.056,'Bark',.015,4)
            m=choose(['Juniper','Needles','Needles'])
            for t in range(14):
                f=t/14;bx=x+dx*f;by=y+dy*f
                s=rand(.07,.22)*rad*(1.2-f*.71)
                for k in both:
                    A.face([(bx,by,z-rad*.11*f+s*.5),(bx+dx*.21,by+dy*.21,z-rad*.11*f-s*.17),
                        (bx+k*s*cos(a+pi/2),by+k*s*sin(a+pi/2),z-rad*.11*f-s)],m)
    A.flush('Cloud District • spruce boughs')

def carving(self,x,y,z,sign,size=1):
    # A continuous swept section avoids broken joints in the hooked ridge ends.
    profile=np.array([[-4,-.3,1.54],[-2,.04,1.89],[-.3,.72,1.85],[.84,2.1,1.64],
                      [1.42,4,1.33],[1.88,6.1,1.32],[2.75,7.4,1.65],[4.13,7.58,1.34],
                      [5.64,6.71,1.08],[6.36,5.54,.73],[6.28,4.38,.33],[5.92,4.14,.03]])
    path=np.vstack([profile[0],profile,profile[-1]])
    def pt(a,b,c=0):return (x+sign*a*size,y+c*size,z+b*size)
    rings=[]
    for j in range(1,len(profile)):
        a,b,c,d=path[j-1:j+3]
        for i in range(5):
            t=i/5
            rings.append(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    rings.append(profile[-1])
    verts=[];faces=[];sides=12
    for i,((u,v,r),(a,b,_)) in enumerate(zip(rings,np.gradient(rings,axis=0))):
        a,b=a/math.hypot(a,b),b/math.hypot(a,b)
        for k in range(sides):
            t=pi*2*k/sides
            verts.append(self.P(*pt(u-r*b*cos(t),v+r*a*cos(t),r*sin(t)*.83)))
            if i:
                j=i*sides+k;h=i*sides+(k+1)%sides
                faces.append((j-sides,h-sides,h,j) if sign>0 else (j,h,h-sides,j-sides))
    A.part(verts,faces,wood)
    for side in both:
        for k in [-.42,.42]:
            self.trace([pt(u+k*r,v,side*.78*r) for u,v,r in rings[:34]],.095*size,bronze)
        self.line(pt(3.49,7.97,side*1.04),pt(3.49,7.97,side*1.37),.52*size,dark,n=16)
        self.line(pt(3.49,7.97,side*1.37),pt(3.49,7.97,side*1.51),.285*size,bronze,n=14)
        self.line(pt(3.48,8.56,side*.95),pt(.25,10.22,side*1.16),.63*size,rim,.04*size)
    self.line(pt(3.76,6.39),pt(4.89,4.93),.64*size,wood,.21*size)
    for i in range(6):
        u,v,r=rings[10+i*3]
        self.line(pt(u-r*.68,v+.35),pt(u-r*1.63,v+1.06),.62*size,wood,.045*size)

def dressed_block(x,y,b,w,d,h,m,angle=0):
    p=A.frame(*T(x,y,0)[:2],-pi/4+angle)
    r=min(w,d,h)
    w/=2;d/=2
    corner=rand(.065,.17)*r
    outline=[(-w+corner,-d),(w-corner,-d),(w,-d+corner),(w,d-corner),
             (w-corner,d),(-w+corner,d),(-w,d-corner),(-w,-d+corner)]
    vs=[];fs=[]
    for i,(z,f) in enumerate([(0,.92),(.1,1),(.89,1),(1,.925)]):
        for k,(a,c) in enumerate(outline):
            vs.append(p(a*f+rand(-.028,.028)*r,c*f+rand(-.026,.026)*r,b+z*h+rand(-.029,.029)*r))
            j=i*8+k;t=i*8+(k+1)%8
            if i:fs.append((j-8,t-8,t,j))
    fs.extend([tuple(reversed(range(8))),tuple(range(24,32))])
    A.part(vs,fs,m)
def masonry():
    # Chipped facing stones, iron ties and bronze nail heads around the entry.
    for s in both:
        for i in range(11):
            start=13
            while start<58:
                w=min(58-start,rand(1.98,4.42))
                if w>.25:
                    dressed_block(s*(start+w*.5),-79.41+rand(-.13,.13),155+i*1.19,w-.06,1.49,1.18,choose(['Grey','Flint','Basalt']))
                start+=w
        for i in range(13):
            dressed_block(s*(14.7+i*3.44),-78.12,168.05,3.4,4.72,1.02,'Flint')
        for j in range(9):
            dressed_block(s*(11.3+j*5.5),-74.8,168.12,5.46,3.1,.76,'Flint')
        # Outer stair cheek and projecting stone returns.
        for j in range(12):
            v=-152+j*5.8;top=124+46*(v+162)/81
            for k in range(2):
                dressed_block(s*17.7,v,top-2.3+k*1.04,5.62,1.32,1.01,'Grey',pi/2)
            dressed_block(s*15,v,top-.25,6.18,6.1,.93,'Flint')
        for j in range(16):
            x=(j+1)*2.31+22.24
            for z in (170,172.9):
                P.box(s*x,-75.64,z,2.29,.24,.59,'Iron')
                P.line((s*x,-75.78,z+.29),(s*x,-75.92,z+.29),.15,bronze)
        for y in (-65,-51,-37,-23,-9):
            x=s*12.25
            for z in (171,177,188,193,200):
                P.box(x,y,z,2.85,2.97,.54,'Iron')
                for j in both:
                    P.line((x+.94*j,y-1.46,z+.27),(x+.94*j,y-1.65,z+.27),.145,bronze)
            for j in both:
                # Carved rope along the front of the portal.
                P.trace([(x+.8*j*cos(i*pi/13),y-1.58,190+.165*i) for i in range(63)],.069,rim)
            for z in (204.1,213.65):
                P.line((x,y,z),(x,y,z+.85),1.56,'Iron',2.05,16)
                for j in range(12):
                    a=pi*j/6
                    P.line((x+1.98*cos(a),y+1.98*sin(a),z+.84),(x+2.11*cos(a),y+2.11*sin(a),z+1.9),.117,'Iron')
                P.line((x,y,z+.84),(x,y,z+1.1),1.97,'Copper glow',1.92,16)
        # Replace flat expanses on the gable by thin, inset cross members.
        for y,z,w,h in [(43.2,221,24,29),(-6.9,182,18,18)]:
            for v in range(1,h,2):
                end=min(w,(h-v)*1.7)
                if end<2:continue
                P.box(s*end*.5,y-.14,z+v,end,1.15,.17,dark)
        # Carved rosette and mullions, coffered eaves.
        for y,z,r in [(-9.1,214,6.56),(42.1,262,6.9)]:
            for j in range(12):
                a=j*pi/12
                P.line((s*(r+.76)*sin(a),y,z+(r+.76)*cos(a)),(s*(r+.76)*sin(a),y-.43,z+(r+.76)*cos(a)),.204,bronze)
            P.trace([(s*(r-.47)*sin(j*pi/48),y,z+(r-.47)*cos(j*pi/48)) for j in range(49)],.19,bronze)
    ob=A.flush('H04 | Dressed water stair and portal fittings')
    if ob:
        from reach_materials import grain_and_edges
        grain_and_edges(ob)

def site():
    A.rod=old_rod
    A.ball=old_ball
    A.fir=old_fir
    A.region=A.group(A.city,'07 | Crags and waterline')
    for x,y,z in tuple(lamps):
        A.rod((x,y,z-.3),(x,y,z+.42),.55,'Iron',1.04,12)
        A.rod((x,y,z+.42),(x,y,z+.46),.95,'Coals',.94,12)
        for i in range(10):
            a=i*pi/5
            A.rod((x+.95*cos(a),y+.95*sin(a),z+.26),(x+1.01*cos(a),y+1.01*sin(a),z+.9),.069,'Iron')
            A.rod((x+.39*cos(a),y+.39*sin(a),z+.47),(x+.56*cos(a),y+.41*sin(a),z+rand(.6,1.12)),.145,'Flame',.012)
    A.flush('H04 | Stair lamps')
    A.mat('Copper glow','ff9f38',shine=1.9)
    masonry()
    planting(rock_mesh())

def daylight():
    R.sky()
    world=A.s.world
    nodes=world.node_tree.nodes
    env=nodes.new('ShaderNodeTexEnvironment')
    env.image=bpy.data.images.load(str(textures/'approaching_storm_2k.hdr'))
    rot=nodes.new('ShaderNodeVectorRotate')
    rot.rotation_type='Z_AXIS';rot.inputs['Angle'].default_value=1.07
    tc=nodes.new('ShaderNodeTexCoord')
    link=world.node_tree.links.new
    link(tc.outputs['Generated'],rot.inputs[0]);link(rot.outputs[0],env.inputs[0])
    bg=nodes['Background']
    link(env.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.61
    output=next(n for n in nodes if n.type=='OUTPUT_WORLD')
    link(bg.outputs[0],output.inputs['Surface'])
    for n in list(nodes):
        if n not in (bg,env,rot,tc,output):nodes.remove(n)
    for j,n in enumerate((tc,rot,env,bg,output)):n.location=(-1060+350*j,0)
    # Fade only camera rays near the far horizon into the terrain haze.
    # Ground reflections and lighting still sample the original environment.
    def node(kind,x,y):
        n=nodes.new('ShaderNode'+kind);n.location=(x,y);return n
    xyz=node('SeparateXYZ',-606,-320)
    absolute=node('Math',-401,-360);absolute.operation='ABSOLUTE'
    mask=node('MapRange',-145,-380);mask.interpolation_type='SMOOTHSTEP'
    mask.inputs[1].default_value=.059;mask.inputs[2].default_value=.196
    mask.inputs[3].default_value=1;mask.inputs[4].default_value=0
    path=node('LightPath',-118,-730)
    factor=node('Math',163,-417);factor.operation='MULTIPLY'
    mist=node('Background',156,-218);mist.inputs[0].default_value=(.55,.67,.79,1)
    mix=node('MixShader',445,0)
    link(tc.outputs['Generated'],xyz.inputs[0]);link(xyz.outputs[2],absolute.inputs[0])
    link(absolute.outputs[0],mask.inputs[0]);link(mask.outputs[0],factor.inputs[0])
    link(path.outputs['Is Camera Ray'],factor.inputs[1]);link(factor.outputs[0],mix.inputs[0])
    link(bg.outputs[0],mix.inputs[1]);link(mist.outputs[0],mix.inputs[2])
    link(mix.outputs[0],output.inputs['Surface']);output.location=(685,0)
    sun=A.s.objects['Raking daylight']
    sun.data.angle=.063
    sun.data.energy=4.55
    sun.data.color=(1,.851,.682)
    sun.rotation_euler=Vector((-.06,1,-.54)).to_track_quat('-Z','Y').to_euler()
    A.s.cycles.diffuse_bounces=2
    A.s.cycles.max_bounces=5
    A.s.cycles.samples=32
    A.s.view_settings.exposure=.18
    print('Mapping hall',flush=True)
    A.palette['Coals'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=1.78
    patina()
    print('Surface shaders ready',flush=True)
    site()
    # Textures remain beside the local artwork. No dependencies on the network.
    for im in bpy.data.images:
        if im.source=='FILE' and im.filepath and not im.library:im.pack()

if __name__=='__main__':
    A.meshgrid=ranges
    R.Bay.dragon=carving
    A.ball=replace_rocks
    A.fir=replace_fir
    A.rod=replace_light
    A.stage(R.summit,daylight)
