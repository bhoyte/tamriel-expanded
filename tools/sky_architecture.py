"""Original aerial production layer. Build only in the local set folder."""
import bpy,sys,math,random,json,time
from math import sin,cos,pi,radians,sqrt,atan2,hypot
from mathutils import Vector,Matrix
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parents[1]
folder=root/'pipeline/set/art'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
tag=args[0] if args else 'study'
assert tag.replace('-','').isalnum()
rng=random.Random(27391)
rand=rng.uniform
pick=rng.choice
doc=json.loads((folder/'plots.json').read_text())
with np.load(folder/'base.npz') as f:
    G=f['height'];K=f['kind'];occupied=f['blocks'];ox,oy=f['origin']
def z(x,y):
    return float(G[min(G.shape[0]-1,max(0,round(y)-oy)),min(G.shape[1]-1,max(0,round(x)-ox))])
s=bpy.context.scene
s.render.engine='CYCLES'
bpy.context.preferences.filepaths.save_version=0
for layer in s.collection.children:
    if layer.name.startswith('Reference'):
        s.view_layers[0].layer_collection.children[layer.name].exclude=True
    if layer.name.startswith('02 |'):layer.hide_viewport=True
def group(parent,name):
    c=bpy.data.collections.new(name);parent.children.link(c)
    return c
city=group(s.collection,'WR | Crown and valley '+tag)
def rgb(hexv):
    return tuple((int(hexv[i:i+2],16)/255)**2.2 for i in (0,2,4))
palette={}
def mat(name,a,b=None,grain=1,rough=.76,shine=0):
    m=bpy.data.materials.new('WR • '+name)
    color=rgb(a)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links
    surf=n.get('Principled BSDF')
    surf.inputs['Base Color'].default_value=(*color,1)
    surf.inputs['Roughness'].default_value=rough
    def node(t,x,y):
        k=n.new(t);k.location=(x,y);return k
    if shine:
        surf.inputs['Emission Color'].default_value=(*color,1)
        surf.inputs['Emission Strength'].default_value=shine
    if b:
        geo=node('ShaderNodeNewGeometry',-1240,140)
        tex=node('ShaderNodeTexNoise',-990,160)
        tex.inputs['Scale'].default_value=grain
        tex.inputs['Detail'].default_value=5
        tex.inputs['Roughness'].default_value=.68
        l.new(geo.outputs['Position'],tex.inputs['Vector'])
        ramp=node('ShaderNodeValToRGB',-730,200)
        for e,v,t in zip(ramp.color_ramp.elements,(a,b),(.29,.71)):
            e.position=t;e.color=(*rgb(v),1)
        l.new(tex.outputs['Fac'],ramp.inputs[0])
        l.new(ramp.outputs[0],surf.inputs['Base Color'])
        noise=node('ShaderNodeTexNoise',-970,-170)
        noise.inputs['Scale'].default_value=3.4 if name!='Water' else 1.1
        noise.inputs['Detail'].default_value=3
        l.new(geo.outputs['Position'],noise.inputs['Vector'])
        bump=node('ShaderNodeBump',-400,-215)
        bump.inputs['Strength'].default_value=.44
        bump.inputs['Distance'].default_value=.18 if name!='Water' else .034
        l.new(noise.outputs['Fac'],bump.inputs['Height'])
        l.new(bump.outputs[0],surf.inputs['Normal'])
    palette[name]=m
for name,a,b,f in [
 ('Moor','3c4027','a18b57',.028),('Heath','645535','a89776',.063),('Ochre','71532d','b99550',.13),
 ('Pale','837762','bca787',.54),('Track','786451','b29c7d',.28),('Paving','746757','b9aa94',.62),
 ('Granite','46484b','95908b',.29),('Rubble','514d49','918779',.72),('Cliff','3b4144','817e72',.075),
 ('Ivory','947957','d5bc93',.55),('Lime','a68c68','e7ceb1',.24),('Daub','74583f','be9469',.47),
 ('Blackwood','241917','574035',1.1),('Oak','4b2e1d','96704c',1.5),('Trim','68452b','b58b52',1.5),
 ('Reed','77522d','c59851',.68),('Thatch','765b32','baa267',1.12),('Moss','52472e','937c4a',.89),
 ('Cedar','563322','a96837',.78),('Slate','25292f','5b6263',.86),('Shake','413729','837058',1.5),
 ('Rye','98763b','d6af5c',.27),('Fields','59572d','908847',.11),('Fallow','52391e','88633a',.1),
 ('Mountains','43494f','777871',.016),('Snow','9da7ac','edece3',.018)]:
    mat(name,a,b,f)
for name,color in [('Charcoal','211e1b'),('Glass','252932'),('Iron','434140'),('Gold','c38d3e'),('Banner','c3881e'),
 ('Sage','677045'),('Canvas','e3c895'),('Indigo','394858'),('Russet','98492e'),('Pine','182d26'),('Spruce','273d2d'),
 ('Tip','425234'),('Bark','423028'),('Bloom','db6684'),('Pink','f4a0ad'),('Bud','873345'),('Wine','672a3b'),
 ('Rose','ba405b'),('Leaf','3a4630'),('Aspen','bb8332'),('Ash','58402f')]:mat(name,color)
mat('Water','17454c','448b90',.048,.21)
mat('Amber','ffb549',shine=2.4)
mat('Flame','ff9029',shine=7)

# Batch by place. House geometry stays separate across tiles.
V=[];F=[];M=[];region=city
counts={}
def flush(name,parent=None):
    if not F:return
    names=list(dict.fromkeys(M))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(V,[],F)
    for k in names:mesh.materials.append(palette[k])
    idx={k:j for j,k in enumerate(names)}
    mesh.polygons.foreach_set('material_index',np.fromiter((idx[k] for k in M),dtype='i4'))
    mesh.update()
    o=bpy.data.objects.new(name,mesh)
    (parent or region).objects.link(o)
    counts[name]=len(F)
    V.clear();F.clear();M.clear()
    return o
def face(vs,m):
    j=len(V);V.extend(vs);F.append(tuple(range(j,j+len(vs))));M.append(m)
def part(vs,fs,m):
    j=len(V);V.extend(vs)
    F.extend(tuple(j+k for k in f) for f in fs);M.extend([m]*len(fs))
cube=((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))
def frame(x,y,theta=0):
    a,b=cos(theta),sin(theta)
    return lambda u,v,h:(x+u*a-v*b,y+v*a+u*b,h)
def box(x,y,h,w,d,t,m,angle=0):
    if t<=0:return
    a,b=cos(angle),sin(angle)
    points=[(x+u*a-v*b,y+v*a+u*b,q) for q in (h,h+t) for u,v in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))]
    part(points,cube,m)
def rod(p,q,r,m,tip=None,n=6):
    p=Vector(p);q=Vector(q)
    if (q-p).length<.001:return
    a=(q-p).normalized()
    b=a.cross(Vector((0,0,1)) if abs(a.z)<.97 else Vector((1,0,0))).normalized()
    c=a.cross(b)
    ri=r if tip is None else tip
    vs=[tuple(start+(b*cos(i*2*pi/n)+c*sin(i*2*pi/n))*radius) for start,radius in ((p,r),(q,ri)) for i in range(n)]
    part(vs,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n,2*n)),tuple(reversed(range(n)))],m)
def ball(x,y,h,w,d,t,m,n=7):
    if m in ('Cliff','Granite','Rubble') and t>3:
        # Broken strata with a broad shoulder and a slanted cap.
        pts=[]
        for k,(scale,level) in enumerate(((.82,-1),(1,-.2),(.72,.58),(.45,.83))):
            for i in range(n):
                a=i*2*pi/n+.13*k
                u=scale*(1+.15*sin(i*8+x+k))
                pts.append((x+w*(cos(a)*u+.08*k-.19),y+d*sin(a)*u,h+t*(level+.24*cos(a)+.12*sin(i*23+y))))
        faces=[tuple(reversed(range(n))),tuple(range(3*n,4*n))]
        for j in range(3):
            for i in range(n):
                a=j*n+i;b=j*n+(i+1)%n
                faces.extend([(a,b,b+n),(a,b+n,a+n)])
        part(pts,faces,m)
        return
    pts=[(x,y,h-t),(x,y,h+t)]
    for i in range(n):
        a=i*2*pi/n
        pts.append((x+w*cos(a)*rand(.75,1.17),y+d*sin(a)*rand(.8,1.18),h+t*rand(-.42,.4)))
    part(pts,[(k,2+(i+j)%n,2+(i+1-j)%n) for i in range(n) for j,k in ((1,0),(0,1))],m)
def strip(p,q,width,h,m):
    x,y,z0=p;u,v,z1=q
    a=atan2(v-y,u-x)
    dx,dy=sin(a)*width*.5,-cos(a)*width*.5
    part([(i+sign*dx,j+sign*dy,k+dz) for dz in (-h,0) for i,j,k,sign in [(x,y,z0,1),(u,v,z1,1),(u,v,z1,-1),(x,y,z0,-1)]],cube,m)
def torus(x,y,h,r,w,t,m,n=56):
    for i in range(n):
        a,b=2*pi*i/n,2*pi*(i+1)/n
        part([(x+rad*cos(j),y+rad*sin(j),level) for level in (h,h+t) for rad,j in ((r-w,a),(r,a),(r,b),(r-w,b))],cube,m)

def roof(T,w,d,h,t,m,trim='Blackwood',detail=True):
    # Steep opposing pitches with upturned ridge ends, barge boards and courses.
    f=w*.5;g=d*.5
    for side in [-1,1]:
        pts=[T(side*f,-g,h),T(side*f,g,h),T(0,g,h+t),T(0,-g,h+t)]
        face(pts if side>0 else pts[::-1],m)
        rod(T(side*f,-g,h),T(side*f,g,h),max(.17,w*.022),trim,n=5)
        if detail:
            for j in range(1,max(2,round(t/.92))):
                k=j/max(2,round(t/.92))
                a=f*(1-k)
                rod(T(side*a,-g,h+t*k+.02),T(side*a,g,h+t*k+.02),min(.12,w*.006),'Oak' if m in ('Cedar','Shake') else m,n=3)
        for end in [-1,1]:
            rod(T(side*f,end*g,h),T(-side*w*.082,end*(g+w*.033),h+t*1.16),w*.027,trim,w*.016,5)
            if detail:
                rod(T(side*f,end*g,h+.15),T(0,end*g,h+t+.12),w*.01,'Trim',n=4)
    rod(T(0,-g,h+t),T(0,g,h+t),max(.16,w*.025),trim,n=6)
    for side in [-1,1]:
        rod(T(0,side*g,h+t),T(0,side*(g+.12*w),h+t+.105*w),w*.041,trim,w*.013)
def house(x,y,b,w,d,theta,floors,material=None,rise=None,eaves=None,detail=False,porch=True):
    T=frame(x,y,theta)
    def cub(a,c,l,u,v,t,m):
        box(*T(a,c,l),u,v,t,m,theta)
    foundation=b+1.32
    h=b+(eaves if eaves else floors*3.15+1.1)
    t=rise if rise else w*rand(.48,.68)
    roofmat=material or pick(['Reed','Thatch','Moss','Cedar','Shake'])
    wallmat=pick(['Daub','Ivory','Lime','Oak'])
    cub(0,0,b-5,w,d,6.65,'Rubble')
    cub(0,0,foundation,w,d,h-foundation,wallmat)
    cub(0,0,h-.45,w+.35,d+.35,.6,'Blackwood')
    for side in [-1,1]:
        g=d/2*side
        face([T(-w/2,g,h),T(w/2,g,h),T(0,g,h+t)],'Oak')
        cub(0,g,h,w*.055,.42,t,'Blackwood')
        cub(0,g,h+t*.37,w*.51,.42,.35,'Blackwood')
        if detail:
            for sp in [-.32,-.17,.17,.32]:
                cub(w*sp,g,h,w*.023,.48,t*(1-abs(sp)*2),'Blackwood')
        for u in (-w/2,w/2):cub(u,g,b+.6,.36,.37,h-b,'Blackwood')
    for j in range(floors):
        z0=b+1.25+(h-b-1.25)/floors*j
        cub(0,0,z0,w+.27,d+.27,.27,'Blackwood')
        for side in [-1,1]:
            for i in range(max(2,round(d/4))):
                v=(i+.5)*d/max(2,round(d/4))-d/2
                cub(side*w/2,v,z0+.8,.17,1.15,1.45,'Amber' if rng.random()<.035 else 'Glass')
                if detail:cub(side*w/2,v+1.5,z0,.34,.31,(h-b-1)/floors,'Blackwood')
            for u in [-w*.26,w*.26]:
                cub(u,side*d/2,z0+.72,1.2,.21,1.4,'Glass')
    cub(0,-d/2,b,1.75,.42,2.8,'Blackwood')
    roof(T,w+min(2.6,w*.13),d+min(3.6,d*.16),h,t,roofmat,detail=detail)
    if w>14:
        # Fit many ordinary bays beneath a single familiar compound roof.
        n=max(3,int(w/3.6))
        for sign in [-1,1]:
            for j in range(n):
                u=(j+.5)*w/n-w/2
                cub(u-w*.5/n,sign*d/2,b+1,.38,.58,h-b,'Blackwood')
                for storey in range(floors):
                    l=b+1.9+storey*(h-b-1)/floors
                    cub(u,sign*d/2,l,1.37,.48,1.95,'Amber' if rng.random()<.05 else 'Glass')
                    cub(u,sign*(d/2+.25),l-.23,1.87,.47,.28,'Oak')
                    cub(u,sign*(d/2+.23),l,.17,.13,1.95,'Oak')
                if j%2==0:
                    cub(u,sign*d/2,b,1.8,.5,3.1,'Blackwood')
            # Roof windows cut the long pitch into readable human bays.
            bays=max(2,int(d/9))
            for j in range(bays):
                v=(j+.5)*d/bays-d/2
                x0,y0,_=T(sign*w*.38,v,0)
                R=frame(x0,y0,theta+sign*pi/2)
                box(x0,y0,h,5,w*.29,t*.41,'Oak',theta+sign*pi/2)
                face([R(-2.5,-w*.145,h+t*.41),R(2.5,-w*.145,h+t*.41),R(0,-w*.145,h+t*.41+4)],'Oak')
                box(*R(0,-w*.15,h+t*.41-2.8),2.5,.74,3.2,'Glass',theta+sign*pi/2)
                roof(R,6.8,w*.345,h+t*.41,4,pick(['Shake','Slate',roofmat]),detail=False)
                if j%3==0:
                    cub(w*.16*sign,v,h,1.9,1.9,t*.82+3.2,'Granite')
                    cub(w*.16*sign,v,h+t*.82+3.2,2.4,2.4,.76,'Rubble')
            for u in [-w*.26,0,w*.26]:
                cub(u,sign*d/2,h+1,2.25,.58,3.25,'Glass')
            for i in range(2):
                val=-.22 if not i else .22
                R=frame(*T(w*val,sign*(d/2+.55),0)[:2],theta)
                roof(R,w*.47,6.3,b+4.35,2.85,'Shake',detail=False)
                for j in [-1,0,1]:
                    cub(w*val+w*.19*j,sign*(d/2+3),b-.92,.38,.38,5.7,'Blackwood')
    if porch:
        wy=min(w*.65,5.9)
        roof(frame(*T(0,-d/2-.75,0)[:2],theta),wy,3.9,b+3.15,wy*.42,roofmat,detail=False)
        for sp in [-1,1]:cub(sp*wy*.4,-d/2-2.4,b,.27,.28,3.24,'Oak')
    if rng.random()<.78 or detail:
        x1=pick([-.24,.24])*w;y1=rand(-.36,.36)*d
        cub(x1,y1,h,1.3,1.38,t*.83+1.65,'Granite')
        cub(x1,y1,h+t*.83+1.55,1.74,1.8,.42,'Rubble')
        cub(x1,y1,h+t*.83+1.97,.84,.88,.16,'Charcoal')
    return h+t

def timber_hall():
    angle=-pi/4
    T=frame(618,584,angle)
    def slab(u,v,b,w,d,h,m):
        box(*T(u,v,b),w,d,h,m,angle)
    def hall(u,v,base,w,d,wall,peak,m,faceMat='Oak'):
        a,b,_=T(u,v,0)
        R=frame(a,b,angle)
        slab(u,v,base,w,d,wall-base,faceMat)
        for end in [-1,1]:
            side=v+d/2*end
            face([T(u-w/2,side,wall),T(u+w/2,side,wall),T(u,side,peak)],'Oak')
            for dx in range(-4,5):
                x=dx*w*.093
                top=wall+(peak-wall)*(1-abs(x)*2/w)
                slab(u+x,side,base,w*.029,1.5,top-base,'Blackwood')
                if dx%2==0:slab(u+x,side+.80*end,base,w*.01,.23,top-base,'Trim')
            for height in [wall-1,wall+(peak-wall)*.29]:
                slab(u,side,height,w*(.96 if height<wall else .67),2.2,1.5,'Blackwood')
            if w>=38:
                rad=w*.1
                center=(u,side+end*1.4,wall+(peak-wall)*.245)
                rod(T(*center),T(u,side+end*1.6,center[2]),rad,'Glass',n=20)
                for i in range(20):
                    a,b=pi*i/10,pi*(i+1)/10
                    rod(T(u+rad*cos(a),side+end*1.8,center[2]+rad*sin(a)),T(u+rad*cos(b),side+end*1.8,center[2]+rad*sin(b)),w*.012,'Trim')
        for j in range(round(d/6)):
            for sign in [-1,1]:
                slab(u+sign*w*.5,v-d/2+3+j*6,base,.99,1.45,wall-base,'Blackwood')
                slab(u+sign*w*.5,v-d/2+5.6+j*6,wall-12,1,2.8,10,'Glass')
        roof(R,w*1.085,d+5,wall,peak-wall,m,detail=True)
    # Stepped granite plinth, stone buttresses and recessed high arches.
    slab(0,92,119,143,124,69,'Granite')
    slab(0,133,150,134,95,143,'Granite')
    for u in (-56,-36,36,56):
        slab(u,83,188,15,7,78,'Charcoal')
        for side in [-1,1]:
            slab(u+side*8,79,176,2.8,9,96,'Rubble')
        for i in range(10):
            a=pi*i/10;b=pi*(i+1)/10
            rod(T(u+8*cos(a),78,265+9*sin(a)),T(u+8*cos(b),78,265+9*sin(b)),1.7,'Rubble',n=5)
    for side in [-1,1]:
        for j in range(6):
            slab(side*67,96+14*j,176,6,4,107,'Rubble')
            slab(side*67,103+14*j,222,1,6,41,'Charcoal')
    for level in (201,274,290):slab(0,133,level,139,98,3,'Rubble')
    hall(0,139,291,128,86,304,359,'Shake','Oak')
    hall(0,86,245,43,49,327,374,'Cedar')
    hall(0,61,177,66,65,239,291,'Reed')
    for side in [-1,1]:
        hall(side*49,111,270,26,37,315,340,'Slate')
        hall(side*43,61,174,29,58,216,238,'Reed')
        hall(side*49,36,178,17,25,206,225,'Slate')
    hall(0,27,167,56,52,207,249,'Shake')
    hall(0,6,167,32,27,193,222,'Cedar')
    slab(0,-8,167,15,1.3,21,'Blackwood')
    for u in (-7,7):slab(u,-9,167,.65,1,22,'Gold')
    # High bridge shares the registered deck and the arch sequence.
    slab(0,-43,163.45,24,78,4.1,'Granite')
    for i in range(9):
        v=-10-i*8.3
        for sign in [-1,1]:
            slab(sign*10.5,v,167,1.25,1.35,14,'Blackwood')
            rod(T(sign*10.5,v,180),T(0,v,192),1.15,'Oak',.8)
            rod(T(sign*10.5,v,173),T(sign*4,v,187),.65,'Trim')
            if i%2==0:
                slab(sign*11,v,181,1.4,1.4,3.1,'Gold')
                slab(sign*11,v,184,1,1,1,'Flame')
        for side in [-1,1]:
            if i:
                rod(T(10*side,v,171),T(10*side,v+8.3,171),.65,'Blackwood')
    rod(T(0,-78,192),T(0,1,192),.84,'Blackwood')
    flush('I03 • Dragonsreach and H04 • ribbed bridge')

def tree():
    # Mature Gildergreen. Build the wood and the blossom separately then fit
    # the combined envelope to the measured mature tree above the court.
    cx,cy,b=484.44,327.36,98.7
    def limb(p,q,r,t):
        rod(p,q,r,'Bark',t,8)
    for i in range(11):
        a=2*pi*i/11
        limb((0,0,8),(cos(a)*rand(8,14),sin(a)*rand(8,14),0),3.8,.34)
    p=Vector((0,0,0))
    for step in range(5):
        q=Vector((3*sin(step*1.4),2*cos(step*1.4),6.3*(step+1)))
        limb(p,q,6.2-step*.66,5.65-step*.66);p=q
    def split(p,a,run,up,r,level):
        mid=p+Vector((cos(a-.23)*run*.51,sin(a-.23)*run*.51,up*.39))
        q=p+Vector((cos(a)*run,sin(a)*run,up))
        limb(p,mid,r,r*.84);limb(mid,q,r*.84,r*.61)
        if level:
            for j in range(3):
                split(q,a+(j-1)*rand(.48,1.16),run*rand(.48,.82),up*rand(.51,1.08),r*rand(.43,.63),level-1)
        else:
            for _ in range(6):
                v=q+Vector((rand(-4.7,4.7),rand(-4.7,4.7),rand(-2.5,4.2)))
                m=pick(['Wine','Bud','Rose','Bloom','Rose','Pink'])
                limb(q,v,.14,.055)
                ball(*v,rand(1.3,3.2),rand(1.3,2.8),rand(1.4,3.2),m,6)
                for j in range(6):
                    x,y,h=v
                    ball(x+rand(-3.1,3.1),y+rand(-3,3),h+rand(.2,2.6),rand(.5,1.45),rand(.6,1.35),rand(.5,1.35),pick(['Rose','Bloom','Pink','Bud',m]),4)
    for i in range(17):
        up=i/16
        a=i*2.4
        split(Vector((1.3,0,14+up*16)),a,rand(18,26)*(1-.77*up**2),rand(5,13)+up*9,rand(2,3.6),3)
    pts=np.array(V)
    length=np.array([118.3,123.6,80.58])
    pts[:,:2]*=length[:2]/np.ptp(pts[:,:2],axis=0)
    pts[:,2]=(pts[:,2]-pts[:,2].min())*length[2]/np.ptp(pts[:,2])
    pts+=[cx,cy,b]
    V[:]=pts.tolist()
    ob=flush('G06 • Gildergreen | spring crown')
    ob['anchor']=[cx,cy,b];ob['span']=list(length)
    for r in [16,38,53]:
        torus(cx,cy,b-.94,r,2,1.48,'Granite')
    for i in range(48):
        a=i*pi/24
        if i%12 in (0,1,11):continue
        x,y=cx+36*cos(a),cy+36*sin(a)
        rod((x,y,b),(x,y,b+8),.57,'Oak')
        box(x,y,b+8,5.1,3.0,.72,'Blackwood',a+pi/2)
    flush('G06 • sacred court')

def ship():
    for j in range(35):
        y=256+j*3.96;v=(y-323)/70
        def hull(x,l):
            f=(l-323)/70
            return (650+x*(1-.79*abs(f)**3),l,141+18*(1-abs(x)/28)**.62+11*f**4)
        for i in range(-7,7):
            pts=[hull(i*4,y),hull((i+1)*4,y),hull((i+1)*4,y+4),hull(i*4,y+4)]
            face(pts,'Cedar')
            if j%2==0:rod(pts[0],pts[1],.37,'Blackwood')
            if i in (-7,6):
                p,q=(pts[0],pts[3]) if i==-7 else (pts[1],pts[2])
                face([p,q,(q[0],q[1],118),(p[0],p[1],118)],'Oak')
                rod(p,(p[0],p[1],118),.64,'Blackwood')
                rod(p,q,.64,'Gold')
    for sign in [-1,1]:
        rod((650,323+sign*58,164),(650,323+sign*74,176),2.1,'Blackwood',.62)
    house(650,324,119,35,111,0,3,'Cedar',10,16,True)
    house(677,325,120,16,47,-pi/2,3,'Shake',10,14,True)
    flush('I06 • Jorrvaskr hull')
    # Skyforge silhouette on a rocky shelf.
    for i in range(72):
        u=rand(665,766);v=rand(407,489)
        ball(u,v,z(u,v)-4,rand(8,29),rand(8,25),rand(6,17),'Cliff')
    for sign in [-1,1]:
        for j in range(11):
            rod((719+sign*5,437,155),(719+sign*(20+2.6*j),440+j,187-j*1.7),4.3,'Granite',1.3)
    ball(719,432,165,10,12,20,'Granite')
    rod((719,432,177),(719,414,168),6,'Granite',.45)
    torus(719,406,141,7,2,5,'Rubble')
    rod((719,406,144),(719,406,146),5,'Flame')
    flush('J06 • forge crag')

def homes():
    ledger=[]
    for name,x,y,b,w,d,t,top in doc['landmarks']:
        angle=radians(t)
        if name=='WRGuardHouse01':b=67
        shr='Shack' in name
        special='Temple' in name or 'Dead' in name
        w0=w*(.67 if not shr else .82);d0=d*.83
        ht=min(top-b-2,56 if special else 43 if not shr else 25)
        e=max(10,ht*.51)
        levels=max(2,round(e/3.75))
        material='Slate' if special else pick(['Thatch','Reed','Moss','Cedar'])
        house(x,y,b,w0,d0,angle,levels,material,ht-e,e,True)
        T=frame(x,y,angle)
        # Cross-gabled workshops and projecting market bays.
        for side in [-1,1]:
            for j in range(1 if d<43 else 2):
                size=w*.21 if w>30 else 7.8
                a,c,_=T(side*w*.31,(-.22+.4*j)*d,0)
                house(a,c,b,size,w*.275,angle+side*pi/2,levels-1,pick(['Reed','Shake',material]),size*.66,e*.77,False,False)
        if special:
            house(x,y,b,w*.39,d*.9,angle+pi/2,levels,'Slate',ht*.42,e+4,True)
            rod((x,y,b+ht-3),(x,y,b+ht+8),3,'Gold',.2)
        # Use central envelope only for the floor area ledger.
        ledger.append([name,round(w0*d0,1),levels,'public' if special or 'Guard' in name else 'compound'])
        flush(name+' | '+str(round(x))+' east')
    groups={}
    for x,y,b,w,d,a,inside,deep in doc['plots']:
        id=chr(65+min(10,max(0,int((x+200)//100))))+str(min(11,max(1,9-math.floor(y/100)))).zfill(2)
        groups.setdefault(id,[]).append((x,y,b,w,d,a,inside,deep))
    for id,plots in sorted(groups.items()):
        for x,y,b,w,d,a,inner,rear in plots:
            floors=pick([2,3,3,4,4]) if inner else pick([1,2,2,2,3])
            roofMat=pick(['Thatch','Reed','Moss','Shake','Slate','Reed','Cedar'] if inner else ['Moss','Thatch','Reed','Reed','Shake','Cedar'])
            house(x,y,b,w*.88,d*.9,a,floors,roofMat,detail=rng.random()<.23,porch=not rear)
            ledger.append([id,round(w*d*.88*.90,1),floors,'infill' if inner else 'outskirts'])
        flush(id+' • frontages')
    for i in range(17):
        a=2*pi*i/17
        if i in (0,4,9,13):continue
        x,y=477+26*cos(a),144+26*sin(a)
        h=z(x,y)
        for k in [-1,1]:
            for j in [-1,1]:rod((x+j*2.8,y+k*2.3,h-2),(x+j*2.8,y+k*2.3,h+3.5),.18,'Oak')
        roof(frame(x,y,a),7,5.6,h+3,1.7,pick(['Canvas','Banner','Russet','Indigo']),detail=False)
    torus(477,144,76,6,1,3.6,'Granite')
    for x,y in [(107,-3),(816,27)]:
        house(x,y,z(x,y),18,48,pi/2,2,'Thatch',9,10,True)
    flush('Market and stables')
    (folder/(tag+'-floors.json')).write_text(json.dumps(ledger))

def wallrun(p,level,width=10,cap=True):
    for a,b in zip(p,p[1:]):
        length=math.dist(a,b);count=max(1,round(length/11))
        for i in range(count):
            x=a[0]+(b[0]-a[0])*(i+.5)/count;y=a[1]+(b[1]-a[1])*(i+.5)/count
            angle=atan2(b[1]-a[1],b[0]-a[0])
            if 161<x<212 and 120<y<164:continue
            if 465<x<505 and 217<y<251:continue
            if 258<x<289 and 233<y<270:continue
            top=level(x,y)+rand(-.85,.85)
            w=length/count+.65
            box(x,y,top-55,w,width,55,'Granite',angle)
            box(x,y,top-2,w+.3,width+.8,2.3,'Rubble',angle)
            if cap:
                for k in range(3):
                    u=(k-1)*w/3
                    box(x+cos(angle)*u,y+sin(angle)*u,top,w*.205,width*.68,rand(1.1,2.7),'Granite',angle)
def walls():
    global tops
    path=doc['wall']
    # Interpolate between local level controls along the perimeter.
    tops=[103,86,85,86,90,92,99,103,100,101,100,104,109,118,134,136,141,143,159,168,172,199,201,200,202,202,201,202,200,198,195,182,165,143,139,135,136,138,121,115,111,100]
    assert len(path)==len(tops)
    for i,(a,b) in enumerate(zip(path,path[1:]+[path[0]])):
        def level(x,y):
            f=math.dist([x,y],a)/math.dist(a,b)
            return tops[i]*(1-f)+tops[(i+1)%len(tops)]*f
        wallrun([a,b],level,11,i<21 or i>31)
        if i in [2,3,7,11,14,16,19,21,24,27,30,34,37,40]:
            x,y=a;h=tops[i]
            rod((x,y,h-56),(x,y,h+5),14,'Granite',10,12)
            rod((x,y,h+3),(x,y,h+6),12,'Rubble',12,12)
            if i in (3,7,11,16,37):
                house(x,y,h+5,13,15,0,2,'Shake',9,7,True,False)
            else:
                torus(x,y,h+5,10,1.4,2,'Rubble',16)
            rod((x,y,h+6),(x,y,h+24),.27,'Blackwood')
            face([(x,y,h+24),(x+8,y+1,h+23),(x+6,y+.6,h+20),(x,y,h+19)],'Banner')
    wallrun([[185,257],[277,256],[386,245],[485,240],[620,222]],lambda x,y:111,9,False)
    wallrun([[229,458],[200,394],[105,338],[12,333],[-22,294],[-17,244]],lambda x,y:z(x,y)+13,6,False)
    wallrun([[190,77],[90,79],[42,106],[22,160]],lambda x,y:z(x,y)+10,6,False)
    flush('Curtains • civic terraces and outer approach')
    # West entrance with four lights on the stepped parapet.
    for sign in [-1,1]:
        y=142+sign*30
        box(185,y,35,30,27,66 if sign==1 else 81,'Granite')
        house(171,y,66,23,19,pi/2,3,'Slate',13,17,True,False)
    box(185,142,86,29,39,23,'Granite')
    for i in range(4):
        y=132+6*i
        box(170,y,94,2,3.1,6,'Charcoal')
        rod((169,y,100),(171,y,100),1.55,'Charcoal',n=9)
    box(183,142,63,4,34,23,'Oak')
    for y in range(127,159,4):box(180.9,y,63,.48,.66,22,'Blackwood')
    # Entry deck over running water. Two masonry abutments and a timber portal.
    for x in [99,131]:
        box(x,240,8,11,31,63,'Granite')
        box(x,240,70,12,32,2,'Rubble')
    box(115,239,67,37,26,8,'Granite')
    box(115,256,47,17,41,1.8,'Oak')
    for i in [-1,1]:
        for j in range(9):box(115+8*i,237+j*4.5,48,.9,.9,4.2,'Blackwood')
        rod((115+8*i,236,52),(115+8*i,274,52),.42,'Oak')
        rod((115+9*i,244,65),(115+8*i,271,49),.3,'Iron')
    box(-9,225,26,15,42,2,'Blackwood')
    for x in [-16,-2]:box(x,225,22,1.25,43,8,'Oak')
    flush('D08 • west gate and D07 • drawbridge')
def waterworks():
    for x,y1,y2,z0,z1 in [(484,185,227,76.7,98.7),(485,399,441,98.7,120.95)]:
        n=round((z1-z0)/.184)
        for i in range(n):
            box(x,y1+(i+.5)*(y2-y1)/n,z0-3,26,(y2-y1)/n+.03,3+(z1-z0)*(i+1)/n,'Pale')
        for sign in [-1,1]:
            for offset in (14,25):
                u=x+sign*offset
                strip((u,y1,z0+2),(u,y2,z1+2),2,6,'Granite')
            u=x+sign*20
            strip((u,y1,z0+.5),(u,y2,z1+.5),8,1.1,'Water')
    box(493,460,115,114,51,3,'Water')
    box(485,459,116,21,43,5,'Granite')
    box(505,477,117,56,16,4,'Granite')
    box(591,557,149,119,86,8.2,'Water',-pi/4)
    # Intermediate climb between the upper pool and high bridge.
    R=frame(591,557,-pi/4)
    for j in range(248):
        f=(j+.5)/248
        box(*R(0,-124+f*81,110+f*46),22,.41,11,'Pale',-pi/4)
    for sign in [-1,1]:
        strip(R(sign*12,-124,123),R(sign*12,-43,169),2.5,15,'Granite')
    torus(484,327,96,51,8,2.4,'Water')
    for i in range(4):
        a=pi*i/2
        box(484+47*cos(a),327+47*sin(a),97.6,15,11,1.6,'Pale',a)
    for y in [105,142,187,251,325,362]:
        h=z(215,y)
        box(215,y,h-1,16,10,1.5,'Oak')
    # Water surface below the southbound crossing.
    strip((73,257,14),(155,251,16),11,3,'Water')
    flush('Upper pools • spillways and steps')

def meshgrid(name,x,y,h,mats,indices,smooth=True):
    mesh=bpy.data.meshes.new(name)
    coords=np.stack([x,y,h],axis=2).astype('f4')
    ids=np.arange(x.size,dtype='i4').reshape(x.shape)
    a,b,c,d=[p.ravel() for p in (ids[:-1,:-1],ids[:-1,1:],ids[1:,:-1],ids[1:,1:])]
    loops=np.stack([a,b,d,c],1)
    mesh.vertices.add(x.size);mesh.vertices.foreach_set('co',coords.ravel())
    mesh.loops.add(loops.size);mesh.loops.foreach_set('vertex_index',loops.ravel())
    mesh.polygons.add(len(a));mesh.polygons.foreach_set('loop_start',np.arange(0,loops.size,4,dtype='i4'))
    for k in mats:mesh.materials.append(palette[k])
    mesh.polygons.foreach_set('material_index',indices[:-1,:-1].ravel().astype('i4'))
    mesh.polygons.foreach_set('use_smooth',np.full(len(a),smooth,bool))
    mesh.update(calc_edges=True)
    ob=bpy.data.objects.new(name,mesh);region.objects.link(ob)
def landscape():
    # Nested survey spacing and an invented mountain horizon outside the survey.
    def axis(a,b):
        return np.unique(np.r_[np.arange(-6800,-1100,32),np.arange(-1100,-340,8),np.arange(-340,1000,2),np.arange(1000,1770,7),np.arange(1770,6801,29)])
    xs=axis(0,1)
    x,y=np.meshgrid(xs,xs)
    u=np.clip(x-ox,0,G.shape[1]-1);v=np.clip(y-oy,0,G.shape[0]-1)
    h=G[v,u].copy()
    m=K[v,u].copy()
    radius=np.hypot(x-400,y-300)
    prng=np.random.default_rng(8123)
    def noise(scale):
        a,b=x/scale,y/scale
        t=np.floor(a).astype(int);r=np.floor(b).astype(int)
        A=a-t;B=b-r
        A=A*A*(3-2*A);B=B*B*(3-2*B)
        values=prng.random((768,768))
        values[-1,:]=values[0,:];values[:,-1]=values[:,0]
        t=t%767;r=r%767
        return ((1-A)*values[t,r]+A*values[t+1,r])*(1-B)+((1-A)*values[t,r+1]+A*values[t+1,r+1])*B
    outer=np.maximum.reduce([0*x,-x-300,x-1180,-y-560,y-1100])
    t=np.minimum(outer/380,1)
    m[outer>0]=0
    scale=np.clip((radius-1000)/3100,0,1)
    ridges=1-np.abs(noise(730)*2-1)
    height=(ridges**2*710+noise(408)*480+noise(168)*360+noise(70)*170+noise(36)*70+noise(20)*43-275)
    hills=8+noise(248)*50+noise(92)*22+noise(27)*9
    h=h*(1-t)+(hills+height*scale)*t
    h+=np.where(m==0,(noise(7)-.5)*1.95+(noise(19)-.5)*2.45,0)
    m[(m==0)&(noise(75)>.58)]=5
    m[(h>173)&(outer>5)]=6;m[h>435+noise(238)*310+noise(40)*116]=7
    # Follow the actual ground with furrows and field edges.
    for x0,y0,w,d,a in [(-265,-333,285,199,.24),(212,-433,344,194,-.21),(751,-367,372,207,.13),(1100,65,277,339,.3),(-382,229,206,384,-.09),(140,-640,390,143,.12),(522,-139,190,80,-.2),(730,67,102,130,-.43),(-97,470,173,113,-.13)]:
        u=(x-x0)*cos(a)+(y-y0)*sin(a);v=(y-y0)*cos(a)-(x-x0)*sin(a)
        rows=(u+w/2+4*np.sin(v*.027))
        mask=(np.abs(u)<w/2)&(np.abs(v)<d/2)&((m==0)|(m==5))&(rows%34>2.8)
        m[mask]=(8+(rows[mask]//34)%3).astype(int)
    meshgrid('Valley | registered hill and distant ranges',x,y,h,['Moor','Heath','Track','Paving','Water','Ochre','Mountains','Snow','Fields','Rye','Fallow'],m)
    return xs,h
def around(xs,H,revised=False):
    # Scattered rock seams at the base of the walls and the mountain bluff.
    p=doc['wall']
    for a,b in zip(p,p[1:]+p[:1]):
        for _ in range(int(math.dist(a,b)/3.8)):
            f=rng.random()
            x=a[0]+(b[0]-a[0])*f;y=a[1]+(b[1]-a[1])*f
            t=atan2(b[1]-a[1],b[0]-a[0])
            o=rand(6,28);x+=sin(t)*o;y-=cos(t)*o
            if x<214 and (105<y<162 or 225<y<278):continue
            sc=rand(4,16)*(1.75 if y>480 else 1)
            ball(x,y,z(x,y)-sc*.24,sc*1.5,sc,sc*rand(.6,1.5),pick(['Cliff','Granite','Cliff']))
    for x,y in [(575,565),(658,754),(797,540),(320,501),(153,105),(91,304)]:
        for j in range(67):
            u=x+rand(-62,62);v=y+rand(-57,57)
            if 445<u<640 and 410<v<587 or (u<200 and 120<v<171):continue
            if 180<u<770 and v<487 or u<220 and v<180:continue
            r=rand(4,21)
            if revised and abs(u-v-34)<96 and 1080<u+v<1230:continue
            ball(u,v,z(u,v)-3,r*1.5,r,r*1.28,'Cliff')
    flush('Rock ledges and talus')
    def at(x,y):
        return H[np.searchsorted(xs,y),np.searchsorted(xs,x)]
    # Irregular field strips, broken by turf borders, tracks and drainage.
    for x0,y0,w,d,a in [(-255,-352,240,192,.24),(235,-446,340,215,-.21),(740,-370,361,205,.13),
                        (1100,74,240,340,.3),(-378,224,200,400,-.09),(140,-640,390,143,.12)]:
        T=frame(x0,y0,a)
        n=round(w/37)
        for i in range(n):
            col=pick(['Rye','Fallow','Fields','Moss'])
            p=x0+i
            for j in range(28):
                q=[]
                for u,v in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]:
                    x,y,_=T(-w/2+u*w/n+(1.2 if u==i else -1.2)+4*sin(j*.13),-d/2+v*d/28,0)
                    q.append((x,y,at(x,y)+.63))
                # Field colour is carried on the terrain to avoid hovering planes.
                if j%3==0:ball(*q[0],1.2,3,2,'Sage',4)
    flush('Crofts | tillage and hedges')
    # Branch whorls on bowed pine silhouettes in groves beyond the walls.
    for i in range(122):
        cx,cy=rand(-950,1620),rand(-703,1555)
        if -150<cx<880 and -250<cy<815:continue
        for j in range(59):
            x,y=rng.gauss(cx,76),rng.gauss(cy,66)
            if -236<x<901 and -277<y<842:continue
            b=at(x,y)-2
            ht=rand(8,31);r=ht*.185
            fir(x,y,b,ht)
        if len(F)>49000:flush('Pine stands '+str(i))
    flush('Woodland horizon')
    # Fringe groves and yard trees in the lee of the ramparts.
    for cx,cy,num in [(216,-48,72),(552,-70,52),(623,57,63),(170,370,31),(98,25,53),(25,174,14),(-90,342,42),(342,566,112),(581,771,110),(709,135,45),(830,300,39),(74,524,48),(-208,-55,40),(668,-240,60)]:
        for j in range(num):
            x,y=rng.gauss(cx,34),rng.gauss(cy,24)
            if 180<x<610 and 35<y<474 or 442<x<539 and -58<y<24:continue
            if x<183 and x>31 and 101<y<295:continue
            if K[round(y)-oy,round(x)-ox] or occupied[round(y)-oy,round(x)-ox]:continue
            b=z(x,y);ht=rand(6.5,24)
            rod((x,y,b-5),(x,y,b+ht*.82),ht*.036,'Bark',.26,4)
            if rng.random()<.63:
                for k in range(7):
                    l=b+ht*(.19+.094*k);rad=ht*.185*(1-k*.115)
                    rod((x,y,l),(x+.5,y-.28,l+ht*.29),rad,pick(['Pine','Spruce','Spruce','Tip']),.08,7)
            else:
                hue=pick(['Sage','Aspen','Leaf','Leaf'])
                for k in range(8):
                    ball(x+rand(-2.7,2.7),y+rand(-2.7,2.7),b+ht*rand(.54,.97),ht*.18,ht*.18,ht*.22,hue,6)
    flush('Shelter belts and birch')
    for i in range(3100):
        x,y=rand(-280,1080),rand(-240,900)
        if 150<x<790 and -80<y<755:continue
        if 25<x<195 and 47<y<321:continue
        if K[round(y)-oy,round(x)-ox] or occupied[round(y)-oy,round(x)-ox]:continue
        b=z(x,y);r=rand(.65,4.5)
        ball(x,y,b,r*1.3,r,r*.92,pick(['Sage','Cliff','Leaf','Aspen']),5)
    flush('Tundra | scrub and scree')

def finish():
    # Retaining galleries and dressed wedge-shaped seats for the shrine and hall.
    T=frame(591,557,-pi/4)
    for sign in [-1,1]:
        for j in range(12):
            v=-47+j*8
            box(*T(sign*59,v,102),6,8.5,62,'Granite',-pi/4)
            box(*T(sign*59,v,163),7,9,1.5,'Pale',-pi/4)
            box(*T(sign*59,v,164),3,3,3,'Rubble',-pi/4)
        for j in range(6):
            u=sign*(15+8*j)
            box(*T(u,-44,96),8.1,8,66,'Rubble',-pi/4)
            box(*T(u,-44,161),8.8,9,2,'Pale',-pi/4)
            box(*T(u,43,126),8.5,8.6,43,'Rubble',-pi/4)
        for i in range(14):
            v=-119+i*5.8
            x,y,_=T(sign*15,v,0)
            top=124+46*(v+124)/81
            box(x,y,85,5,6,top-85,'Rubble',-pi/4)
            box(x,y,top,5.6,6.4,1,'Pale',-pi/4)
            if i%3==0:
                box(x,y,top,2.5,2.5,5,'Granite')
                rod((x,y,top+5),(x,y,top+6.8),.83,'Flame',.06)
        for i in range(34):
            u=sign*rand(22,58);v=rand(-113,-51)
            x,y,_=T(u,v,0)
            ht=rand(6,14)
            ball(x,y,max(z(x,y),111)-2,ht*.78,ht,ht*1.1,'Cliff')
    for x,y,w,d,h in [(493,435,120,4,120),(435,460,4,53,121),(550,460,4,53,121)]:
        box(x,y,89,w,d,h-89,'Granite')
        box(x,y,h,w+.7,d+.7,1.4,'Pale')
    for x in (465,505):
        strip((x,435,119),(x,427,98),6.5,1,'Water')
    for y1,y2 in [(281,376),(83,126),(146,172),(196,236)]:
        for i in range(y1,y2,5):
            x=216+max(0,i-245)*.1
            for sign in [-1,1]:
                a=x+sign*4.8
                h=z(a,i)
                box(a,i,h-5,1.8,5.4,6.3,'Rubble')
    for x in (181,207,241,319,363,416,550,598):
        # Watch posts along the change from Plains to Wind.
        y=256-(x-277)*.068
        if x==181:y=261
        box(x,y,67,9,11,44,'Rubble')
        box(x,y,110,11,12,2,'Pale')
        for i in (-1,1):box(x+i*4,y,111,2,9,3.4,'Rubble')
    for x,y in [(277,256),(485,240)]:
        for sign in [-1,1]:
            u=x+sign*13.5
            box(u,y,70,6,13,45,'Granite')
            box(u,y,114,7,14,2,'Pale')
        box(x,y,111,28,10,5,'Granite')
        roof(frame(x,y,pi/2),14,34,116,7,'Shake')
    # Timber porch wraps the south and north ends of the hull.
    for sign in [-1,1]:
        y=323+sign*59
        house(650,y,120,16,13,0,3,'Shake',12,15,True,False)
        for j in range(10):
            v=271+j*11
            dx=28*(1-.79*abs((v-323)/70)**3)
            box(650+sign*dx,v,126,1.6,3,7,'Blackwood')
            box(650+sign*(dx+.5),v,127,1,1.6,4.6,'Glass')
    # Workshop and attached dining porch.
    house(619,322,121,16,52,0,2,'Reed',10,11,True,False)
    for j in range(7):
        v=296+8*j
        rod((609,v,119),(609,v,136),.55,'Blackwood')
        if j%2==0:box(608,v,128,.36,4,7,'Banner')
    for j in range(8):
        box(603-j,322,104,1.2,20,17-j*1.45,'Granite')
    flush('Masonry | quays and tier gates')
    # The summit facade has galleries, timber screens and stepped roof returns.
    T=frame(618,584,-pi/4)
    for a,w,h in [(27,55,203),(62,65,231),(86,43,317),(139,127,300)]:
        for sign in [-1,1]:
            for j in range(-4,5):
                u=j*w*.09;v=a+sign*({27:26,62:33,86:25,139:43}[a]+1)
                box(*T(u,v,h-15),w*.05,1.7,14,'Glass',-pi/4)
                box(*T(u,v,h-16),w*.071,2,1,'Trim',-pi/4)
    for sign in [-1,1]:
        for j in range(8):
            u=sign*(14+j*6.6)
            box(*T(u,82,205),2,3,64,'Blackwood',-pi/4)
        for j in range(3):
            hallY=112+j*28
            house(*T(sign*61,hallY,283),15,20,pi/4,3,'Slate',14,16,True,False)
        for j in range(4):
            u=sign*(16+j*12)
            x,y,b=T(u,95,293)
            roof(frame(x,y,-pi/4),11,20,b+14,10,'Cedar')
        for j in range(3):
            u=sign*(18+j*15)
            x,y,b=T(u,20,167)
            box(x,y,121,14,18,46,'Granite',-pi/4)
            box(x,y,b,4,4,16,'Blackwood',-pi/4)
            box(x,y,b+14,2,2,3,'Gold',-pi/4)
    # Thin parchment-coloured chevrons and shields relieve dark gables.
    for sign in [-1,1]:
        for i in range(4):
            rod(T(0,-9,218-i*6),T(sign*(13-2*i),-9,195-i*3),.42,'Trim')
        box(*T(sign*13,-9,174),3,.65,15,'Banner',-pi/4)
    flush('Dragonsreach | screens and galleries')

def fir(x,y,b,ht):
    r=ht*rand(.14,.225)
    rod((x,y,b-5),(x,y,b+ht*.97),r*.12,'Bark',.08,4)
    tint=pick(['Spruce','Pine','Spruce','Tip'])
    for k in range(8):
        phase=rand(0,6)
        u=k/8
        h=b+ht*(.145+.092*k)
        rad=r*(1-.83*u)*rand(.76,1.1)
        pts=[(x,y,h+ht*(.33-.13*u)),(x,y,h+ht*.046)]
        for j in range(10):
            a=phase+j*pi/5
            R=rad*rand(.69,1.23)*(1 if j%2 else .54)
            pts.append((x+cos(a)*R,y+sin(a)*R,h+ht*rand(-.051,.059)))
        part(pts,[(0,2+j,2+(j+1)%10) for j in range(10)]+[(1,2+(j+1)%10,2+j) for j in range(10)],
             tint if rng.random()<.82 else 'Pine')
def copse(x,y,h,m):
    b=z(x,y)
    rod((x,y,b-4),(x+.38,y,b+h*.75),h*.04,'Bark',.18,5)
    for j in range(8):
        a=2.4*j;w=h*rand(.12,.25)
        p=(x+cos(a)*w,y+sin(a)*w,b+rand(.54,.99)*h)
        rod((x,y,b+h*.32),p,.3,'Bark',.11,4)
        ball(*p,h*.17,h*.17,h*.19,m,7)
        for _ in range(4):
            ball(p[0]+rand(-1.4,1.4),p[1]+rand(-1.4,1.4),p[2]+rand(0,1.9),h*.105,h*.096,h*.15,pick([m,'Sage',m]),5)
def dressing(revised=False):
    # Dress the exposed shoulders and retain the pools against the slope.
    for x0,y0,w in [(562,462,24),(596,515,19),(640,511,24),(410,481,13),(743,354,12),
                    (254,399,10),(575,355,12),(254,298,8),(194,336,12),(441,279,8),(338,232,6),(395,56,9),
                    (583,143,8),(560,38,7),(751,279,8),(681,223,9),(427,428,5),(280,39,6),(313,74,4)]:
        for j in range(6):
            x=x0+rand(-w,w);y=y0+rand(-w,w)
            if K[round(y)-oy,round(x)-ox]>1 or occupied[round(y)-oy,round(x)-ox]:continue
            if y>447 and rng.random()<.78:fir(x,y,z(x,y),rand(13,33))
            else:copse(x,y,rand(7,17),pick(['Aspen','Leaf','Leaf','Sage']))
    # Gardens on flat fragments and shrubs against stone edges.
    for i in range(2300):
        x=rand(190,790);y=rand(24,678)
        u=round(x)-ox;v=round(y)-oy
        if K[v,u]>1 or occupied[v,u] or hypot(x-484,y-327)<55:continue
        if 422<x<545 and y>393:continue
        h=z(x,y)
        # Preserve the random sequence while clearing the upper stair treads.
        vertex,poly=len(V),len(F)
        for j in range(2):ball(x+rand(-2,2),y+rand(-2,2),h,rand(.75,2.1),rand(.65,2.7),rand(.65,2.8),pick(['Sage','Leaf','Aspen','Tip']),5)
        if revised and abs(x-y-34)<29 and 935<x+y<1092:
            del V[vertex:],F[poly:],M[poly:]
    flush('Garden trees and hillside scrub')
    # Architectural parapets, buttresses and staggered ashlar coping.
    p=doc['wall']
    for i,(a,b) in enumerate(zip(p,p[1:]+p[:1])):
        length=math.dist(a,b)
        t=atan2(b[1]-a[1],b[0]-a[0])
        for j in range(max(1,round(length/13))):
            f=(j+.5)/max(1,round(length/13))
            x=a[0]+(b[0]-a[0])*f;y=a[1]+(b[1]-a[1])*f
            if x<211 and 103<y<176:continue
            top=tops[i]*(1-f)+tops[(i+1)%len(tops)]*f
            T=frame(x,y,t)
            for k in [-1,1]:
                box(*T(0,5*k,top-5.3),13,2,1.1,'Rubble',t)
                box(*T(0,6.5*k,top-38),2.6,3,35,'Granite',t)
                box(*T(0,6.5*k,top-4),3,4,1.5,'Pale',t)
            if j%3==0 and i<21:
                rod((x,y,top),(x,y,top+10),.19,'Oak')
                face([(x,y,top+10),(x+4,y,top+9),(x+3,y,top+7),(x,y,top+6)],'Banner')
            for h in [top-27,top-16,top-8]:
                box(*T(0,5.6,h),13.2,1.2,.7,'Rubble',t)
            if j%2==0:
                for u in (-4,4):box(*T(u,-5.6,top-13),1,.6,5,'Charcoal',t)
    # Entry wall and trestle cornice. Protect the clear lane at the centre.
    for x,y,h,w,d in [(185,142,109,31,39),(185,172,101,32,27),(185,112,116,32,27),(115,239,75,38,26)]:
        for dz in (0,-4):
            box(x,y,h+dz,w+.9,d+.8,1.2,'Rubble')
        for j in range(-3,4):
            box(x+j*w/7,y+d*.45,h+1,2,2,2.2,'Granite')
    for y in (121,163):
        box(168,y,65,2.7,3,31,'Rubble')
        box(166.4,y,72,1,4,19,'Banner')
    for x in (100,130):
        box(x,238,66,4,16,11,'Rubble')
        box(x,251,68,6,3,7,'Banner')
    for j in range(5):
        box(115,227+j*5.5,75,40,.8,1.6,'Blackwood')
    for i in range(18):
        x=182;y=142
        a=i*pi/18;b=(i+1)*pi/18
        rod((168,y+18*cos(a),83+5*sin(a)),(168,y+18*cos(b),83+5*sin(b)),1.27,'Rubble')
    for i in range(12):
        y=125+i*3
        box(180.35,y,64,.9,.53,19,'Blackwood')
    for y in (127,157):
        for h in (67,76,81):box(179,y,h,1,13,.8,'Iron')
    box(179,138,64,1.5,2.1,3.3,'Blackwood')
    # Add mantles of talus at the base and transition sizes toward turf.
    for a,b in zip(p,p[1:]+p[:1]):
        length=math.dist(a,b)
        for _ in range(int(length/1.05)):
            f=rng.random()
            t=atan2(b[1]-a[1],b[0]-a[0]);shift=rand(10,50)
            x=a[0]+(b[0]-a[0])*f+sin(t)*shift
            y=a[1]+(b[1]-a[1])*f-cos(t)*shift
            if x<200 and 80<y<285:continue
            h=z(x,y);radius=rand(.7,6.5)
            ball(x,y,h,radius*rand(1,1.6),radius,radius*.9,pick(['Cliff','Rubble','Granite','Sage']),7)
    flush('Wall dress | abutments, copings, talus')
    # The ridge below the high pool steps down toward the mead hall.
    for i in range(177):
        x=rand(559,678);y=rand(373,490)
        if K[round(y)-oy,round(x)-ox]!=1 or (x>622 and y<403):continue
        h=z(x,y)
        if y>467 or x<576 or x>652:
            r=rand(3,10)
            ball(x,y,h-1,r*1.3,r,r*rand(.5,1.1),pick(['Cliff','Granite','Rubble']))
        elif (i%6==0):
            if i%3==0 and i%4:fir(x,y,h,rand(10,24))
            else:copse(x,y,rand(9,19),pick(['Leaf','Aspen','Sage']))
        else:
            ball(x,y,h,rand(1,4),rand(1,4),rand(1,4),'Sage')
    for x0,y0 in [(579,397),(618,421),(681,396),(696,382),(549,370)]:
        for j in range(10):
            x=x0+j*3.2;y=y0+sin(j*.22)*5
            h=z(x,y)
            box(x,y,h-5,3.5,2,6,'Granite')
            box(x,y,h+1,3.6,2.4,.57,'Rubble')
    # Timber galleries on the outer crossing and west gate.
    for x,y,w,d,b,angle in [(115,239,39,27,76,0),(185,112,32,26,117,pi/2),
                           (185,172,32,26,102,pi/2),(185,142,39,30,110,0)]:
        T=frame(x,y,angle)
        box(*T(0,0,b),w*.91,d*.89,4.5,'Oak',angle)
        for k in [-1,1]:
            for j in range(11):
                box(*T(k*w*.46,d*(j-5)*.086,b),1.4,1.35,5,'Blackwood',angle)
            for j in range(9):
                box(*T(w*(j-4)*.107,k*d*.445,b+.8),2.3,1.3,2.6,'Charcoal',angle)
            face([T(-.49*w,k*d*.45,b+4),T(.49*w,k*d*.45,b+4),T(0,k*d*.45,b+14)],'Oak')
        roof(T,w*1.04,d*1.18,b+4,10,'Shake')
    for k in (-1,1):
        for j in range(9):
            x=95+5*j
            box(x,239+k*13,69,1,1.9,6,'Oak')
    # Side galleries and dormers on the long hall.
    if revised:
        flush('Gate galleries and high terraces')
        return
    T=frame(618,584,-pi/4)
    for sign in (-1,1):
        for j in range(4):
            v=107+j*20
            a,c,_=T(sign*51,v,0)
            view=-pi/4-sign*pi/2
            H=frame(a,c,view)
            box(a,c,299,13,33,19,'Oak',view)
            face([H(-6.5,16.5,318),H(6.5,16.5,318),H(0,16.5,330)],'Oak')
            for x in [-4,0,4]:box(*H(x,16.6,307),2.6,1,10,'Glass',view)
            roof(H,16,36,318,12,'Cedar')
            for h in (213,263):
                box(*T(sign*69,v,h),6,20,1.9,'Rubble',-pi/4)
        for j in range(1,9):
            u=sign*69*(1-j/9)
            h=304+55*j/9
            rod(T(u,94,h+.4),T(u,184,h+.4),.57,'Blackwood')
    flush('Gate galleries and high terraces')
    # Loading shelters, short palings and sheds make working yards legible.
    for x,y,b,w,d,ang,inner,rear in doc['plots']:
        T=frame(x,y,ang)
        if not inner:
            for sign in [-1,1]:
                u=w*.55*sign
                for i in range(3):
                    a,c,_=T(u,d*.42+i*2.8,0)
                    h=z(a,c)
                    box(a,c,h-1,.28,.28,2.8,'Oak')
                    box(a,c,h+.71,.27,3.1,.57,'Oak',ang)
        if rng.random()>.39:continue
        width=min(w*.75,7)
        l=b+3.35
        a,c,_=T(0,-.47*d,0)
        for j in [-1,1]:
            rod(T(j*width*.45,-d*.55,b-1),T(j*width*.45,-d*.55,l),.13,'Oak')
        strip(T(0,-.45*d,l+1.4),T(0,-.59*d,l),width,.28,pick(['Reed','Shake','Russet','Canvas','Banner']))
    flush('Yard screens | shed canopies')

def light():
    sky=bpy.data.worlds.new('Nordic daylight');sky.use_nodes=True;s.world=sky
    bg=sky.node_tree.nodes['Background']
    bg.inputs[0].default_value=(.56,.74,1,1);bg.inputs[1].default_value=.46
    sun=bpy.data.lights.new('Low west sun','SUN')
    sun.energy=5.2;sun.color=(1,.817,.587);sun.angle=.058
    ob=bpy.data.objects.new('Raking daylight',sun);s.collection.objects.link(ob)
    ob.rotation_euler=Vector((.19,1,-.68)).to_track_quat('-Z','Y').to_euler()
    for m in palette.values():
        n=m.node_tree.nodes;l=m.node_tree.links
        cam=n.new('ShaderNodeCameraData');cam.location=(-600,-620)
        r=n.new('ShaderNodeMapRange');r.location=(-330,-650)
        r.inputs[1].default_value=1080;r.inputs[2].default_value=3830;r.inputs[3].default_value=.006;r.inputs[4].default_value=.83
        r.interpolation_type='SMOOTHSTEP'
        l.new(cam.outputs['View Distance'],r.inputs[0])
        haze=n.new('ShaderNodeEmission');haze.inputs['Color'].default_value=(.39,.51,.64,1);haze.location=(0,-520)
        mix=n.new('ShaderNodeMixShader');mix.location=(410,220)
        l.new(r.outputs[0],mix.inputs[0]);l.new(n['Principled BSDF'].outputs[0],mix.inputs[1]);l.new(haze.outputs[0],mix.inputs[2])
        n['Material Output'].location=(670,240)
        l.new(mix.outputs[0],n['Material Output'].inputs['Surface'])
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=.05
    s.cycles.samples=16;s.cycles.max_bounces=3;s.cycles.diffuse_bounces=1
    s.cycles.use_denoising=True;s.cycles.use_adaptive_sampling=True
    s.render.resolution_percentage=100
    s.render.resolution_x=1920;s.render.resolution_y=1080
    s.render.image_settings.file_format='PNG'
    for name,eye,target,lens in [('COURT',(164,-52,275),(485,348,119),50),('CROWN',(-238,-487,425),(430,324,169),39),('WEST',(-550,32,380),(410,320,145),43),('SOUTH',(145,-818,505),(446,311,183),42),('RIDGE',(865,-465,665),(458,311,173),34),('GATEWAY',(-430,-388,231),(436,326,122),36)]:
        lensdata=bpy.data.cameras.new(name)
        lensdata.lens=lens;lensdata.clip_end=10000
        obj=bpy.data.objects.new(name,lensdata);s.collection.objects.link(obj)
        obj.location=eye;obj.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    for c in bpy.data.cameras:c.clip_end=10000
    s.camera=s.objects['CROWN']

def stage(summit=None,lighting=None):
    global region
    region=group(city,'01 | Landscape')
    xs,h=landscape()
    print('Surface built',flush=True)
    around(xs,h,summit is not None)
    region=group(city,'02 | Districts')
    rng.seed(483)
    homes()
    region=group(city,'03 | Walls and water')
    rng.seed(216)
    walls();waterworks()
    region=group(city,'04 | Civic skyline')
    if summit is None:timber_hall()
    ship();rng.seed(862);tree();finish()
    if summit:
        # Keep the original random sequence through finish(), but omit its screens.
        old=bpy.data.objects['Dragonsreach | screens and galleries']
        bpy.data.objects.remove(old,do_unlink=True)
        del counts['Dragonsreach | screens and galleries']
    region=group(city,"05 | Gardens and ramparts")
    dressing(summit is not None)
    if summit:
        region=group(city,'06 | Dragonsreach')
        summit()
    light()
    if lighting:lighting()
    print('Geometry',sum(counts.values()),flush=True)
    city['source']='Survey positions in unchanged atlas units | original exterior studies'
    city['coverage']='Wide cameras only. No claim of final frontage or physical clearances.'
    s.frame_set(1)
    bpy.context.view_layer.update()
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/('Whiterun-'+tag+'.blend')),compress=True,relative_remap=True)
    (folder/(tag+'-parts.json')).write_text(json.dumps(counts,indent=2))
if __name__=='__main__':stage()
