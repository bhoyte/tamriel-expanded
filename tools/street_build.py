"""Street-scale working scenery. Make a new Blender library, keeping Flow04 intact."""
import bpy,bmesh,sys,json,math,random
from pathlib import Path
from math import sin,cos,pi,atan2,hypot,ceil
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
s=bpy.context.scene
assert Path(bpy.data.filepath).stem=='Whiterun-Flow04'
prior={m.name[5:]:m for m in bpy.data.materials if m.name.startswith('WR • ')}
import sky_architecture as A
from sky_architecture import frame,box,part,rod,face,ball,flush,roof,strip
import street_views
W=A.folder/'street'
plan=json.loads((W/'sites.json').read_text())
routes=json.loads((A.folder/'water/plan.json').read_text())
tag=A.tag
assert tag.startswith('Street')
city=bpy.data.collections['WR | Crown and valley Flow04']
assert city['route_revision']==plan['revision']==routes['revision']
bpy.data.collections.remove(A.city)
city.name='WR | Crown and valley '+tag
A.city=city
A.palette.update(prior)
street=A.group(city,'09 | Streets and service courts')
tiles={};registry=[]
with np.load(W/'ground.npz') as f:
    g=f['height'];ox,oy=f['origin']
with np.load(A.folder/'water/reserve.npz') as f:
    mask=f['reserved'];rx,ry=f['origin']
def h(x,y):
    u,v=x-ox,y-oy;i,j=int(u),int(v)
    u-=i;v-=j
    return float((1-v)*((1-u)*g[j,i]+u*g[j,i+1])+v*((1-u)*g[j+1,i]+u*g[j+1,i+1]))
def reserved(x,y):return mask[round(y)-ry,round(x)-rx]
def tile(x,y):return chr(65+int((x+200)//100))+str(9-math.floor(y/100)).zfill(2)
def group(k):
    if k not in tiles:tiles[k]=A.group(street,k+' | Street set')
    return tiles[k]
def save(k,label,xy,kind,**fields):
    name=k+' / '+label
    ob=flush(name,group(k))
    ob['street_tile']=k;ob['role']=kind
    registry.append(dict(tile=k,object=ob.name,xy=[round(float(v),2) for v in xy],kind=kind,**fields))
R=random.Random(4015)
rnd=R.uniform;pick=R.choice
both=(-1,1)
for name,a,b,grain in [('Fir','241812','60452d',3),('Split oak','553720','b68552',2.5),
    ('Cut stone','514c44','aba190',1.5),('Pale cobble','665f56','b5a68a',2),('Setts','4c4842','968775',2.7),
    ('River rock','464442','8b8882',1.8),('Clay render','8e6848','d8ae77',.97),
    ('Warm straw','755528','c1a051',4),('Blue cloth','225461','498291',2.2),
    ('Oat cloth','b59666','f2dda4',3.6),('Red cloth','712314','b95431',1.6),
    ('Patina','374d40','708870',3),('Leather','392319','815538',2),('Ashlar','464341','827766',2.2)]:
    A.mat(name,a,b,grain)
A.mat('Window glow','ffae4e',shine=.82)
A.mat('Lamp oil','ffba57',shine=3.2)
A.mat('Apple','992819');A.mat('Pear','adad45');A.mat('Turnip','e8c692')
wood='Fir';oak='Split oak';stone='Cut stone';iron='Iron';dark='Charcoal'
def Txy(T,x,y):return T(x,y,0)[:2]
def yaw(T):
    x,y=Txy(T,0,0);u,v=Txy(T,1,0)
    return atan2(v-y,u-x)
def cub(T,u,v,z,w,d,t,m):box(*T(u,v,z),w,d,t,m,yaw(T))
def beam(T,p,q,r,m=wood):rod(T(*p),T(*q),r,m,n=5)
def turn(T,u,v,a=0):return frame(*Txy(T,u,v),yaw(T)+a)
def cask(T,u,v,b,scale=1):
    x,y=Txy(T,u,v);p=lambda z:(x,y,b+z*scale)
    for j in range(2):
        rod(p(j*.48),p((j+1)*.48),(.305 if not j else .376)*scale,oak,(.376 if not j else .305)*scale,12)
    for z,r in [(.07,.331),(.32,.369),(.65,.369),(.84,.345)]:
        rod(p(z),p(z+.048),r*scale,iron,n=12)
    rod(p(.961),p(.98),.285*scale,wood,n=12)
    for j in [-1,0,1]:cub(T,u+j*.143*scale,v,b+.983*scale,.12*scale,.43*scale,.02,oak)
def crate(T,u,v,b,w=.93,d=.71,t=.68,goods=False):
    cub(T,u,v,b,w-.06,d-.06,t*.78,wood)
    for side in both:
        for i in range(4):
            cub(T,u,v+side*d/2,b+i*t/4,w,.05,t/4-.026,pick([oak,'Trim']))
            cub(T,u+side*w/2,v,b+i*t/4,.05,d,t/4-.026,oak)
        for j in both:cub(T,u+side*(w/2-.02),v+j*d/2,b,.085,.091,t+.04,wood)
    if goods:
        m=pick(['Pear','Apple','Turnip','Aspen'])
        for j in range(5):
            for i in range(4):ball(*T(u+w*(j-2)*.179,v+d*(i-1.5)*.209,b+t+.01+rnd(-.02,.05)),.09,.083,.096,m)
    else:
        for j in range(4):cub(T,u+(j-1.5)*w/4,v,b+t,w/4-.014,d,.044,oak)
def lantern(T,u,v,z):
    cub(T,u,v,z,.21,.21,.33,'Lamp oil')
    for j in [0,.32]:cub(T,u,v,z+j,.32,.32,.062,iron)
    for i in both:
        for j in both:cub(T,u+.104*i,v+.104*j,z,.024,.024,.34,wood)
    rod(T(u,v,z+.38),T(u,v,z+.53),.23,iron,.065,4)
    beam(T,(u,v,z+.51),(u,v,z+.84),.033,iron)
def door(T,x,b,w=1.23):
    cub(T,x,-.025,b,w+.31,.16,2.31,dark)
    for j in range(7):cub(T,x+(j-3)*w/7,-.127,b+.04,w/7-.015,.09,2.06,oak if j%3 else 'Oak')
    for i in both:
        cub(T,x+i*(w/2+.09),-.12,b,.16,.24,2.34,wood)
        cub(T,x+i*(w/2+.09),-.13,b+.03,.21,.26,.34,stone)
        beam(T,(x+i*w*.48,-.205,b+1.61),(x+i*.01,-.205,b+2.06),.058)
    for j in [.28,1.64,2.04]:
        cub(T,x,-.187,b+j,w,.05,.077,iron)
        for i in both:rod(T(x+i*w*.37,-.22,b+j+.04),T(x+i*w*.37,-.235,b+j+.04),.026,'Gold')
    cub(T,x,-.14,b+2.14,w+.56,.33,.23,wood)
    cub(T,x,-.14,b+2.36,w+.64,.34,.055,oak)
    rod(T(x+.38,-.215,b+.98),T(x+.38,-.305,b+.98),.068,'Gold',n=8)
def window(T,x,y,z,w=1.09,t=1.28,shutters=True):
    cub(T,x,y,z,w+.16,.18,t+.15,wood)
    cub(T,x,y-.1,z+.078,w,.09,t,'Window glow' if R.random()<.11 else 'Glass')
    for j in [-1,0,1]:cub(T,x+j*w*.44,y-.16,z+.055,.055,.081,t+.04,oak)
    for j in [.28,.68]:cub(T,x,y-.16,z+j*t,w,.075,.052,oak)
    cub(T,x,y-.08,z-.08,w+.4,.41,.13,stone)
    if shutters:
        for k in both:
            cub(T,x+k*w*.74,y,z,w*.35,.15,t+.12,'Patina')
            for j in (.17,t-.12):cub(T,x+k*w*.74,y-.09,z+j,w*.36,.08,.066,wood)
def roofed(T,w,d,b,rise,m):
    roof(T,w,d,b,rise,m,wood,False)
    for side in both:
        for i in range(10):
            a=i/10;c=(i+1)/10
            p=T(side*w*.5*(1-a),-d*.5,b+a*rise+.06)
            q=T(side*w*.5*(1-a),d*.5,b+a*rise+.06)
            rod(p,q,.059,m,n=4)
        for j in both:
            beam(T,(j*w*.48,side*d*.5,b+.1),(-j*.29,side*(d*.5+.16),b+rise+.32),.08,oak)
def awning(T,w,b,clr,reach=1.8):
    n=2*int(w/.85)+1
    for i in range(n):
        a=w*(i/n-.5);c=a+w/n
        m='Oat cloth' if i%2 else clr
        for j in range(6):
            def p(u,f):return T(u,-f*reach,b-.39*f-.16*sin(pi*f))
            face([p(u,f) for u,f in [(a,j/6),(a,(j+1)/6),(c,(j+1)/6),(c,j/6)]],m)
        face([T(a,-reach,b-.39),T(c,-reach,b-.39),T(c,-reach,b-.63),T((a+c)/2,-reach,b-.7),T(a,-reach,b-.63)],m)
    beam(T,(-w/2,-reach,b-.42),(w/2,-reach,b-.42),.075)
    for i in both:beam(T,(i*w*.48,0,b-.98),(i*w*.48,-reach,b-.42),.069)
def stones(T,x,y,b,w,d,thick=.53):
    cub(T,x,y,b-thick,w,d,thick-.036,'Ashlar')
    nx,ny=max(2,round(w/.77)),max(2,round(d/.54))
    for j in range(ny):
        for i in range(nx):
            cub(T,x+w*((i+.5)/nx-.5),y+d*((j+.5)/ny-.5),b-.053,w/nx-.016,d/ny-.016,.05+rnd(0,.008),pick([stone,'Setts','Pale cobble']))
def firewood(T,x,y,b,n=7):
    for j in range(5):
        for k in range(n-j//2):
            a=x+(k-(n-j//2-1)/2)*.198
            c=b+.1+j*.174
            rod(T(a,y-.39,c),T(a,y+.4,c),.103,'Bark',n=8)
            rod(T(a,y-.396,c),T(a,y-.41,c),.084,'Trim',n=8)
def steps(T,w,depth,b,top):
    n=max(1,ceil(abs(top-b)/.176))
    for j in range(n):
        h0=b+(top-b)*(j+1)/n
        cub(T,0,-depth+(j+.5)*depth/n,min(b,top)-.38,w,depth/n+.006,h0-min(b,top)+.38,stone if j%3 else 'River rock')
        cub(T,0,-depth+j*depth/n,h0-.06,w+.045,.105,.063,'Pale cobble')
def retain(T,x,y,b,w,d,t):
    cub(T,x,y,b,w,d,t,'Ashlar')
    cub(T,x,y,b+t,w+.12,d+.12,.15,stone)
def scope_road(T,x,y,w,d):
    r=math.ceil(2*w);q=math.ceil(2*d)
    return any(reserved(*Txy(T,x+w*(i/r-.5),y+d*(j/q-.5))) for i in range(r+1) for j in range(q+1))


# Remove the provisional well and canopies, leaving the two original stables untouched.
def clear_components(ob,test):
    bm=bmesh.new();bm.from_mesh(ob.data);removed=[]
    for v in bm.verts:
        if v.tag:continue
        v.tag=True;batch=[v]
        for p in batch:
            for edge in p.link_edges:
                q=edge.other_vert(p)
                if not q.tag:batch.append(q);q.tag=True
        if test(*v.co):removed.extend(batch)
    bmesh.ops.delete(bm,geom=removed,context='VERTS')
    bm.to_mesh(ob.data);bm.free()
clear_components(s.objects['Lanes | stone margins and street surfaces'],lambda x,y,z:(505<x<526 and abs(y-144)<4.5) or hypot(x-477,y-144)<9 or (507<x<519 and 134<y<164))
clear_components(s.objects['Market and stables'],lambda x,y,z:400<x<555)
clear_components(s.objects['Garden trees and hillside scrub'],lambda x,y,z:228<x<535 and 107<y<174)
# A narrow shelf for inhabited arches at the foot of the high north bank.
mesh=s.objects['Valley | registered hill and distant ranges'].data
v=np.empty((len(mesh.vertices),3),'f4');mesh.vertices.foreach_get('co',v.ravel())
axis=np.array(routes['routes'][0]['points'])
def line(x):return float(np.interp(x,*axis.T))
def road(x):return h(x,line(x))
for i in np.where((v[:,0]>=380)&(v[:,0]<=430)&(v[:,1]>125)&(v[:,1]<140))[0]:
    x,y,z=v[i];d=y-line(x)
    if 4.8<d<=12.8:
        v[i,2]=min(z,road(x)+.07+.04*(d-5))
    if 12.8<d<=15:v[i,2]=min(z,road(x)+4.3)
# Ease the transition from the market to the receiving stair.
for i in np.where((v[:,0]>=506)&(v[:,0]<=528)&(v[:,1]>=138)&(v[:,1]<=150))[0]:
    x,y,z=v[i]
    if abs(y-144)<=4:v[i,2]=min(z,77.2+(x-506)*.35)
for i in np.where((v[:,0]>=506)&(v[:,0]<=518)&(v[:,1]>=134)&(v[:,1]<=164))[0]:
    x,y,z=v[i]
    if abs(y-144)>=4:v[i,2]=77.34
mesh.vertices.foreach_set('co',v.ravel());mesh.update()

ledger=json.loads((A.folder/'Flow04-floors.json').read_text())
levels={}
def original_tile(r):
    x,y=r['centre']
    # The prototype ledger counted fringe buildings with the nearest edge tile.
    return chr(65+min(10,max(0,int((x+200)//100))))+str(min(11,max(1,9-math.floor(y/100)))).zfill(2)
for r,entry in zip(sorted(plan['homes'],key=original_tile),ledger[17:]):
    assert original_tile(r)==entry[0] and abs(r['width']*r['depth']-entry[1])<.13
    levels[r['id']]=entry[2]
assert len(levels)==433
def frontages():
    for r in plan['homes']:
        x,y=r['centre'];w=r['width'];d=r['depth'];b=r['grade']
        T=frame(x,y,r['angle'])
        front=turn(T,0,-d/2-.21)
        z=h(*Txy(front,0,-1.68))
        # Use only free aprons. A buried or suspended portal needs a later individual survey.
        diff=b+.105-z
        apron=0
        if -.4<diff<1.19 and not scope_road(front,0,-.85,2.1,1.65):
            apron=1
            if diff>.18:steps(front,2.05,1.66,z,b+.105)
            else:cub(front,0,-.64,max(b,z)-.38,2.07,1.38,.48,stone)
        door(front,0,b+.11)
        near=not r['rear'] and r['inner']
        for sign in both:
            F=turn(T,0,sign*(d/2+.055),0 if sign<0 else pi)
            for side in both:
                window(F,side*w*.26,0,b+1.93,1.18,1.39,near and w>6.6)
                cub(F,side*(w/2-.28),-.05,b-.92,.25,.32,5.38,wood)
                beam(F,(side*(w/2-.21),-.21,b+3.25),(side*(w/2-1.29),-.21,b+4.46),.116)
                if near:
                    cub(F,side*w*.26,-.04,b+5.64,.095,.22,.92,oak)
            if sign==1 and near:door(F,0,b+.07,1.52)
            if r['inner']:
                count=levels[r['id']]
                for j in range(1,count):
                    base=b+1.25+(3.15-.15/count)*j
                    for side in both:
                        window(F,side*w*.26,-.066,base+.65,1.19,1.42,j==1 and w>=7.4)
                        cub(F,side*w*.47,-.04,base-.1,.21,.28,3.19,wood)
                        beam(F,(side*.18,-.15,base+.16),(side*w*.145,-.15,base+1.15),.094)
                    cub(F,0,-.09,base-.1,.24,.31,3.17,wood)
            if r['inner']:
                S=turn(T,w/2*sign,0,sign*pi/2)
                n=max(2,round(d/4))
                for k in range(n):
                    u=(k+.5)*d/n-d/2
                    window(S,u,-.04,b+1.967,1.16,1.41,False)
                    for top in [4.37+3.1*j for j in range(levels[r["id"]])]:
                        if top>5:window(S,u,-.06,b+top-2.45,1.1,1.38,False)
                        cub(S,u,-.12,b+top-2.12,.087,.123,1.24,oak)
                        cub(S,u-d/n/2,-.06,b+top-3,.21,.29,3.16,wood)
                        beam(S,(u-d/n/2,-.127,b+top-.81),(u-d/n/2+.94,-.127,b+top),.103)
        if near:
            lantern(front,.94,-.28,b+1.88)
            for j in both:
                cub(front,j*min(w*.65,5.9)*.4,-2.19,b-1.85,.32,.33,1.91,stone)
        save(r['tile'],r['id'],r['centre'],'frontage',apron=apron)
frontages()
def shelter(T,w,d,b):
    for j in both:
        for i in both:
            u=i*(w/2-.24);v=j*(d/2-.24)
            cub(T,u,v,b,.19,.19,2.68,wood)
            cub(T,u,v,b,.29,.29,.35,stone)
            beam(T,(u,v,b+1.76),(u-i*.73,v,b+2.52),.092)
        cub(T,0,j*(d/2-.24),b+2.4,w,.22,.26,oak)
    roofed(turn(T,0,0,pi/2),d,w,b+2.61,1.34,'Shake')
def yard(r,T,w,d,b):
    retain(T,0,d*.5-.24,b-.1,w,.41,1.58)
    for k in both:
        retain(T,k*(w*.5-.25),0,b-.1,.4,d,1.11)
        span=w*.5-1.68
        retain(T,k*(w*.5-span*.5),.25-d/2,b-.1,span,.43,1.06)
        cub(T,k*1.65,.25-d/2,b,.33,.35,2,wood)
        cub(T,k*1.65,.25-d/2,b+1.93,.47,.47,.17,stone)
    sy=d*.5-1.96
    if r['use']!='garden':shelter(turn(T,0,sy),w-1.22,2.8,b)
    if r['use']=='wood':
        for i in [-1,0,1]:firewood(T,i*1.57,sy,b,7)
        for j in range(4):rod(T(-w*.5+.87+j*.37,-d*.26,b+.18),T(-w*.5+.87+j*.37,.41,b+.18),.161,'Bark',n=10)
    if r['use']=='delivery':
        for j in range(4):
            crate(T,-1.72+j*1.09,sy+.41,b)
            if j<2:crate(T,-1.72+j*1.09,sy+.41,b+.73)
        for i in range(3):cask(T,w*.5-1,-.97+i*.84,b)
        # Two-wheel handcart and a clear entrance between the gateposts.
        U=turn(T,-.45,-.84,.38)
        for i in both:
            cub(U,i*.52,-.68,b+.6,.1,3.14,.13,oak)
            for j in range(10):
                t=j*math.tau/10
                p=lambda a:U(i*.75,.16+.51*sin(a),b+.53+.51*cos(a))
                rod(p(t),p(t+math.tau/10),.072,wood)
                rod(p(t),U(i*.75,.16,b+.53),.034,oak)
        for i in range(7):cub(U,0,i*.24-.71,b+.74,1.28,.228,.1,oak)
        crate(U,.02,.16,b+.84)
    if r['use']=='laundry':
        for u in (-2,2):
            cub(T,u,0,b,.16,.16,2.41,wood);cask(T,u,sy,b)
        beam(T,(-2,0,b+2.31),(2,0,b+2.31),.027)
        for i in range(4):cub(T,i*.97-1.48,0,b+1.04,.84,.04,1.28,pick(['Canvas','Lime','Oat cloth']))
        for i in [-1,1]:
            cub(T,i*1.69,-2.1,b,2.5,1.55,.71,stone)
            cub(T,i*1.69,-2.1,b+.69,2.25,1.31,.05,'Rill')
    if r['use']=='garden':
        for i in both:
            cub(T,i*w*.28,0,b,w*.26,d*.67,.42,oak)
            cub(T,i*w*.28,0,b+.4,w*.25,d*.66,.066,'Moor')
            for j in range(72):
                ball(*T(i*w*.28+rnd(-.1,.1)*w,rnd(-.3,.3)*d,b+.54),.19,.18,rnd(.18,.51),pick(['Sage','Spruce','Leaf','Tip']))
        cask(T,0,d*.36,b)
def frontage_row(T,w,d,b,lodging):
    depth=d-2.68;span=w-1.11
    L=turn(T,0,1.06);F=turn(L,0,-depth/2)
    e=b+(8.94 if lodging else 5.99)
    rise=span*.62
    cub(L,0,0,b-.13,span,depth,e-b+.15,pick(['Clay render','Ivory','Daub']))
    cub(L,0,0,b-.17,span+.21,depth+.13,.75,stone)
    for side in both:
        Y=turn(L,0,side*depth/2,0 if side<0 else pi)
        face([Y(-span/2,0,e),Y(span/2,0,e),Y(0,0,e+rise)],oak)
        cub(Y,0,0,e,.21,.28,rise,wood)
        for i in both:
            u=i*(span*.5-.16);cub(Y,u,0,b,.29,.31,e-b,wood)
            beam(Y,(u,-.09,e-1.2),(u*.43,-.09,e),.124)
            window(Y,i*span*.247,-.05,b+3.65)
            if lodging:window(Y,i*span*.247,-.05,b+6.61)
        for z in np.arange(b+2.87,e+.15,2.95):cub(L,0,0,z,span+.31,depth+.44,.23,wood)
        for j in range(2):window(turn(L,side*span/2,0,side*pi/2),0,-.03,b+1+j*3)
    roofed(L,w-.32,depth+.89,e,rise,pick(['Warm straw','Reed','Moss','Cedar']))
    cub(L,span*.23,depth*.26,e,.82,.85,rise+.62,stone)
    cub(L,span*.23,depth*.26,e+rise+.59,1.1,1.08,.22,wood)
    door(F,-1.19,b+.09)
    awning(turn(F,.87,0),2.72,b+3,pick(['Blue cloth','Red cloth','Patina']),1.5)
    cub(F,.89,-.14,b+.88,2.37,.18,1.48,dark)
    cub(F,.89,-.59,b+.79,2.47,.98,.15,oak)
    for u in (.18,1.43):crate(F,u,-.62,b+.95,.92,.62,.31,True)
def lots():
    for r in plan['lots']:
        T=frame(*r['centre'],r['angle']);w=r['width'];d=r['depth'];b=r['floor']
        k=r['kind']
        stones(T,0,0,b,w,d,3.11)
        # Each bay or court has an independent walk from the street-facing side.
        p=T(0,-d*.5,b)
        x,y=r['origin']
        approach=h(x,y)+.145
        dx=p[0]-x;dy=p[1]-y;length=hypot(dx,dy)
        link=min(2.15,length*.42)
        base=h(*Txy(T,0,-d/2-link))+.13
        if not r['inner']:
            # Valley roads have wider shoulders. Grade the entire opening back to the lane.
            for j in range(14):
                def point(t):
                    px,py=Txy(T,0,-d*.5-length*(1-t))
                    return (px,py,max(h(px,py)+.065,approach+(b-approach)*t))
                strip(point(j/14),point((j+1)/14),2.49,.74,stone)
        elif b-base>.22:steps(turn(T,0,-d*.5),2.6,link,base,b)
        else:strip(T(0,-d/2-link,base),p,2.6,.51,stone)
        if k=='court':yard(r,T,w,d,b)
        elif k=='store':
            shelter(T,w-.28,d-.39,b)
            for j in range(3):
                crate(T,-1.17+j*1.18,.87,b)
                cask(T,1.43-j*.86,-.22,b)
        else:frontage_row(T,w,d,b,k=='row')
        save(r['tile'],r['id']+' '+r['use'],r['centre'],k,route=r['route'],use=r['use'],width=w,depth=d,angle=r['angle'],floor=b)
lots()
print('Street parcels',len(registry),flush=True)


def paving():
    # A crown of irregular setts follows the surveyed bend. Shallow edge courses
    # stay flush at junctions. No inferred connection to the drinking well.
    for start,end in [(230,300),(300,380),(380,450)]:
        count=round((end-start)/.39)
        for i in range(count):
            x=start+(end-start)*i/count;X=start+(end-start)*(i+1)/count
            def pt(xx,dy,z):
                yy=line(xx)+dy
                return (xx,yy,h(xx,yy)+z+.036*max(0,1-abs(dy)/5))
            v=-5
            while v<4.999:
                u=min(5,v+rnd(.38,.78))
                if 5-u<.28:u=5
                top=.164+rnd(-.009,.011)
                part([pt(xx,yy,z) for z in (-.35,top) for xx,yy in [(x,v),(X-.012,v),(X-.012,u-.012),(x,u-.012)]],A.cube,pick(['Pale cobble',stone,'Setts',stone,'River rock']))
                v=u
            for side in both:
                a,b=sorted((5*side,5.52*side))
                part([pt(xx,yy,z) for z in (-.46,.147) for xx,yy in [(x,a),(X-.015,a),(X-.015,b),(x,b)]],A.cube,'Ashlar')
                if i%23<2:
                    for j in range(5):rod(pt(x+.04+j*.07,a,.165),pt(x+.04+j*.07,b,.165),.031,iron,n=4)
                else:
                    for yy in (a,b):rod(pt(x,yy,.159),pt(X,yy,.159),.073,stone,n=4)
        save(tile(start,130),'Gate road '+str(start),[start,line(start)],'road',route='city-00')
    # Stone field and radial courses around the well.
    for i in range(82):
        y=119.4+i*.6;d=y-144
        if abs(d)>24.5:continue
        run=(24.5**2-d**2)**.5
        for j in range(-int(run),int(run)):
            x=477+j+(i%2)*.48
            if hypot(x-477,d)<6.54:continue
            box(x,y,76.53,.978,.581,(h(x,y) if y>162 else 77.44)-76.39+rnd(-.009,.009),pick([stone,'Pale cobble','Setts',stone]))
    rod((477,144,77.13),(477,144,77.56),7.52,'Ashlar',n=80)
    for radius in np.arange(3.24,9,.54):
        A.torus(477,144,77.35,radius,.525,.275 if radius<6.72 else .268,'Pale cobble' if radius>5.5 else 'Setts',80)
    save('G08','Market paving',[477,144],'road')
paving()
def arcade():
    # Five paired bays under the retained northern bank.
    for i in range(10):
        x=383.45+i*4.84;y=line(x);b=road(x)+.47
        T=frame(x,y+6.19)
        cub(T,0,4,b-2,4.94,7.15,2,stone)
        cub(T,0,6.01,b-.24,4.98,1.61,9.31,'Ashlar')
        cub(T,0,5.07,b+4,4.99,3.6,4.72,'Ashlar')
        cub(T,0,5.09,b+8.72,5.14,3.9,.34,stone)
        cub(T,0,4.98,b,4.77,.32,4.82,wood)
        for u in [-2.21,2.21]:
            cub(T,u,2.85,b-.6,.44,5.1,4.76,'Ashlar')
            cub(T,u,.51,b-.62,.53,.75,4.94,stone)
            for z0 in [0,2.55,4.1]:cub(T,u,.51,b+z0,.67,.88,.22,stone)
        for k in range(17):
            m=k*pi/17+.004;n=(k+1)*pi/17-.004
            part([T(r*cos(t),v,b+2.68+r*sin(t)) for v in (.08,1.21) for r,t in [(1.97,m),(2.39,m),(2.39,n),(1.97,n)]],A.cube,pick([stone,'Pale cobble','Ashlar']))
        cub(T,0,2.53,b+4.98,4.87,5.04,.36,wood)
        # Gold thatch on a continuous sloping pentice.
        strip(T(0,-.41,b+4.94),T(0,4.5,b+7.62),4.9,.24,'Warm straw')
        for j in range(13):
            v=j*.392-.4
            beam(T,(-2.43,v,b+4.96+j*.214),(2.43,v,b+4.96+j*.214),.06,'Reed')
        for side in both:beam(T,(side*2.37,-.48,b+5.04),(side*2.37,4.48,b+7.7),.144)
        beam(T,(-2.55,-.35,b+4.9),(2.55,-.35,b+4.9),.186)
        stones(T,0,.92,b,4.3,1.77,.52)
        for j in range(2):
            for k in range(5):
                u=(k-2)*.83
                strip(T(u,-1.04+j*.54,h(*Txy(T,u,-1.04+j*.54))+.159),T(u,-.50+j*.54,b if j else h(*Txy(T,u,-.50))+.18),.817,.59,'Pale cobble')
        door(turn(T,0,4.81),0,b+.04,1.96)
        if i%3:
            clr=['Red cloth','Oat cloth','Blue cloth','Patina'][i%4]
            awning(turn(T,0,1.62),3.57,b+3.26,clr,1.86)
            cub(T,0,1.42,b,3.06,.76,.89,oak)
            for j in (-1,0,1):crate(T,j,1.42,b+.9,.91,.64,.27,True)
        else:
            for j in range(3):crate(T,1.21,1.24+j*.95,b)
            for j in range(2):cask(T,-1.31,1+j,b)
        lantern(T,-1.86,.06,b+1.84)
        save(tile(x,y),'Bank bay %02d'%(i+1),[x,y+8],'arcade',route='city-00',use='counter' if i%3 else 'receiving')
arcade()
def market():
    # Replace the oversized solid rim with coursed stone, open water, and a capped spindle.
    T=frame(477,144)
    for j in range(4):
        for i in range(36):
            a=(i+.5*(j%2))*pi/18;b=a+pi/18-.006
            part([T(r*cos(t),r*sin(t),77.54+j*.272+z) for z in (0,.266)
                 for r,t in [(2.38,a),(3.14 if j in (0,3) else 3.02,a),(3.14 if j in (0,3) else 3.02,b),(2.38,b)]],A.cube,pick([stone,'Ashlar','River rock']))
    rod(T(0,0,77.46),T(0,0,77.74),2.41,'Water',n=44)
    for j in both:
        cub(T,2.72*j,0,78.55,.24,.29,1.48,wood)
        cub(T,2.72*j,0,79.88,.36,.43,.17,oak)
    beam(T,(-3.24,0,79.57),(3.24,0,79.57),.131)
    for j in range(10):rod(T(j*.068-.33,0,79.57),T(j*.068-.266,0,79.57),.167,'Canvas',n=12)
    beam(T,(.2,.145,79.57),(.2,.145,77.69),.037,'Canvas')
    for angle in [2.06,2.95,4.04,5.15,.87]:
        U=turn(T,cos(angle)*19.3,sin(angle)*19.3,angle)
        for j in range(3):cask(U,1.1+j*.83,0,77.59,.86+j*.08)
        for i in range(2):crate(U,1.45+i*1.12,.88,77.59)
    for x,y,a in [(453,161,.98),(470,161,0),(494,164,0),(456,126,-.56),(489,120,.26)]:
        U=frame(x,y,a)
        cub(U,0,0,77.33,3.81,1.72,.66,'Ashlar')
        cub(U,0,0,77.96,3.99,1.86,.135,stone)
        cub(U,0,0,78.08,3.54,1.41,.05,'Moor')
        for j in range(55):
            v=rnd(-1.65,1.65);u=rnd(-.6,.6)
            ball(*U(v,u,78.24),.18,.19,rnd(.17,.46),pick(['Leaf','Sage','Tip']))
            if j%3==0:ball(*U(v,u,78.54),.073,.075,.099,pick(['Canvas','Rye','Aspen']))
    # Rear carts and short secondary counters sit outside the walking lines.
    for x,y,a in [(450,146,.42),(471,157,.16),(487,132,-1.12),(505,154,-.68),(459,124,.6)]:
        U=frame(x,y,a)
        b=h(x,y)+.14
        for sign in both:
            cub(U,sign*.53,-.63,b+.6,.105,3.36,.118,oak)
            for j in range(12):
                def rim(t):return U(sign*.83,.17+.56*sin(t),b+.56+.56*cos(t))
                rod(rim(j*pi/6),rim((j+1)*pi/6),.08,wood)
                rod(rim(j*pi/6),U(sign*.83,.17,b+.56),.032,oak)
        cub(U,0,0,b+.69,1.5,2.12,.19,oak)
        crate(U,0,.48,b+.88,1.22,.91,.55,True)
        crate(U,0,-.51,b+.88,1.22,.91,.47)
    for x,y,a in [(457,161,.88),(469,120,pi),(501,160,-1.4)]:
        U=frame(x,y,a)
        for j in range(6):
            crate(U,(j-2.5)*1.06,0,77.6)
            if j in [1,2,4]:crate(U,(j-2.5)*1.06,0,78.33,.83,.61,.42,True)
    save('G08','Well and windlass',[477,144],'well')
    for name,x,y,a in [('Greengrocers',460,155,.96),('Cloth',499,156,-1.4),('Provisioners',476,125,pi)]:
        # Facing direction is -Y. Three short groups echo the reference.
        T=frame(x,y,a)
        for j in (-1,0,1):
            U=turn(T,5.24*j,0)
            b=77.65
            stones(U,0,0,b,4.97,3.99,.63)
            for i in both:
                for k in both:
                    cub(U,i*2.09,k*1.33,b,.17,.2,2.63,wood)
                    beam(U,(i*2.09,k*1.33,b+1.87),(i*1.35,k*1.33,b+2.52),.084)
                cub(U,0,1.32*i,b+2.44,4.88,.21,.22,oak)
                for k in both:beam(U,(i*2.43,k*1.77,b+2.54),(i*2.43,-k*.21,b+3.72),.112)
                cub(U,0,i*1.19,b+.77,4.34,.8,.15,oak)
                for k in range(12):cub(U,(k-5.5)*.35,i*1.41,b,.337,.092,.81,pick([oak,'Oak']))
            for i in range(15):
                col='Blue cloth' if i%2==0 else 'Oat cloth'
                u=(i/15-.5)*4.88
                for k in both:
                    for l in range(5):
                        def p(a,t):return U(a,k*1.91*t,b+3.62-1.13*t-.19*sin(t*pi)+.04*cos(a*3))
                        face([p(a,t) for a,t in [(u,l/5),(u+.327,l/5),(u+.327,(l+1)/5),(u,(l+1)/5)]],col)
                    cub(U,u+.16,k*1.9,b+2.28,.327,.037,.25,col)
            beam(U,(-2.51,0,b+3.64),(2.51,0,b+3.64),.095)
            for i in range(4):
                if name=='Cloth':
                    for m in range(3):
                        cub(U,i-1.5,-1.21,b+.93+m*.123,.85,.6,.114,pick(['Red cloth','Oat cloth','Patina','Indigo']))
                else:crate(U,i-1.51,-1.21,b+.935,.92,.69,.26,True)
            lantern(U,2.04,-1.51,b+1.51)
            for k in both:crate(U,k*1.34,1.17,b+.93,.94,.62,.54)
        save(tile(x,y),name,[x,y],'market',use=name)
market()


def forecourt():
    # The Bannered Mare is above the square. A public stair leads into a timber receiving gallery.
    T=frame(506,144,-pi/2)
    b=77.54
    stones(T,0,-2.78,b,7.16,5.63,.65)
    for j in range(3):
        t=b+2.5
        steps(turn(T,0,5.18+j*6.61),6.7,5.18,b,t)
        stones(T,0,5.9+j*6.61,t,6.73,1.49,3.6)
        for side in both:
            u=side*3.59;v=j*6.61
            strip(T(u,v,b+.72),T(u,v+5.18,t+.72),.57,5,'Ashlar')
            strip(T(u,v,b+.81),T(u,v+5.18,t+.81),.71,.16,stone)
            cub(T,u,v+5.9,t-4,.61,1.46,4.73,'Ashlar')
            cub(T,u,v+5.9,t+.68,.77,1.53,.17,stone)
            cub(T,u,v+5.92,t,.46,.46,1.98,wood)
            lantern(T,u,v+5.92,t+1.94)
        b=t
    for sign in both:
        for k in range(3):
            u=sign*(6.21+5.17*k)
            if sign>0 and k>0:continue
            stones(T,u,7.83,77.56,5.16,8.4,1.3)
            retain(T,u,13.03,76.1,5.16,2.7,8.84)
            for j in range(3):
                cub(T,u,11.65,81.95+j,5.18,.62,.97,'Ashlar')
                cub(T,u,11.32,82.85+j,5.19,.64,.105,stone)
            for j in both:
                cub(T,u+j*2.36,11.03,77.42,.42,.71,7.69,stone)
                cub(T,u+j*2.36,11.01,84.88,.69,.98,.37,stone)
            for k0 in range(9):
                cub(T,u+(k0-4)*.547,11.32,85,.16,.19,1.04,wood)
            cub(T,u,11.32,86,5.19,.23,.19,oak)
            cub(T,u,11.5,77.23,4.56,1.23,5.65,wood)
            Y=turn(T,u,11)
            door(Y,0,77.64,1.93)
            shelter(turn(T,u,9.27),4.99,3.28,77.56)
            for i in both:
                cask(Y,i*1.29,-1.51,77.6)
                lantern(Y,i*1.75,-1.29,79.21)
    # Stone cheeks at each end of the quays meet the upper bank.
    for u in [-8.91,19.01]:
        retain(T,u,9.4,76.84,.61,5.73,6.69)
        retain(T,u,5.4,76.84,.61,2.32,4.25)
    for i in both:
        retain(T,i*3.92,10.23,76.54,.66,5.01,5.53)
        retain(T,i*3.92,14.65,76.54,.66,4.27,7.27)

    stones(T,0,23.74,b,12,8,1.21)
    shelter(turn(T,0,24.35),11.76,6.7,b)
    cub(T,0,28.12,b,11.4,2.1,4.19,oak)
    door(turn(T,0,27),0,b+.08,1.96)
    for i in both:
        window(T,i*3,27,b+.84)
        lantern(T,i*1.83,26.51,b+1.53)
        for j in range(3):cask(T,i*4.14,22.7+j,b+.04)
    # Timber screen and deep central gable break up the oversized side of the inn.
    U=turn(T,0,27.58)
    for k in both:
        cub(U,k*4.2,-2.48,b,.35,.45,6.48,wood)
        beam(U,(k*4.2,-2.48,b+4.37),(k*2,-2.48,b+6.32),.2,oak)
        lantern(U,k*4.2,-2.84,b+2.71)
        for j in range(7):
            u=5.6+j*3.9
            cub(U,k*u,1.78,b,.31,.45,11.2,wood)
            cub(U,k*u,1.78,b+3.98,1.24,.26,2.91,'Red cloth')
            cub(U,k*u,1.51,b+4.35,.34,.14,1.83,'Gold')
            for z in (3.57,7.04,10.49):cub(U,k*u,1.63,b+z,4.11,.47,.23,oak)
    cub(U,0,.23,b+3.4,8.52,4.84,3.05,'Clay render')
    face([U(-4.3,-2.22,b+6.41),U(4.3,-2.22,b+6.41),U(0,-2.22,b+12.27)],wood)
    roofed(turn(U,0,.56),9.92,8.15,b+6.2,6.39,'Warm straw')
    for j in range(-2,3):
        cub(U,j*1.53,-2.26,b+3.29,.24,.32,8.27-abs(j)*2,oak)
    for j in (-1,1):window(U,j*.77,-2.35,b+4.31,1.02,1.52,False)
    cub(U,0,-2.46,b+6.29,8.88,.33,.29,oak)
    save('H08','Inn stair and receiving gallery',[518,144],'inn',route='city-12')
    for idx,entry in enumerate(A.doc['landmarks']):
        name,x,y,z,w,d,angle,top=entry
        if 'Shack' in name or 'Guard' in name:continue
        L=frame(x,y,math.radians(angle));w*=.67;d*=.83
        ht=min(top-z-2,56 if 'Temple' in name or 'Dead' in name else 43)
        e=max(10,ht*.51)
        levels=max(2,round(e/3.75))
        count=max(2,round(d/4))
        for side in both:
            S=turn(L,w*.5*side,0,side*pi/2)
            for j in range(count):
                u=(j+.5)*d/count-d/2
                cub(S,u-d/count*.5,-.14,z+.51,.26,.27,e-.55,wood)
                for f in range(levels):
                    hh=z+1.25+(e-1.25)*f/levels
                    window(S,u,-.098,hh+.71,1.17,1.46,False)
                    if f in (0,levels-1):
                        beam(S,(u-d/count*.5,-.245,hh+2),(u-.5,-.245,hh+3.22),.103)
        save(tile(x,y),'Compound '+str(idx)+' bays',[x,y],'compound',use=name)
    # Workshop court and raised thresholds. Keep the road on the canal side fully open.
    T=frame(259,121,pi)
    stones(T,0,0,65.29,11.6,5.9,2.47)
    steps(turn(T,0,-2.93),3.67,2.6,64.61,65.29)
    shelter(turn(T,.0,1.03),11.12,3.87,65.32)
    for k in both:
        firewood(T,k*3.22,1.16,65.36,9)
        cask(T,k*4.61,-1.42,65.3)
        retain(T,k*5.55,0,64.88,.49,5.71,.98)
        lantern(T,k*4.93,-1.04,67.13)
    cub(T,0,.32,65.31,3.14,1.24,.87,'Ashlar')
    cub(T,0,.32,66.12,3.39,1.35,.13,oak)
    for j in both:
        U=turn(T,j*2.16,-2)
        retain(U,0,0,65.29,1.53,.76,.79)
        cub(U,0,0,66.24,1.28,.55,.04,'Rill')
    save('E08','Fuel and covered workbench',[259,121],'workshop')
    # A threshold in the surveyed gable, plus low receiving walls.
    U=frame(335,98,math.radians(16.7))
    T=turn(U,0,20.88,pi)
    door(T,0,70.75,1.81)
    for i in both:
        cub(T,i*1.28,-.22,69.35,.39,.44,5.16,wood)
        lantern(T,i*1.26,-.53,72.71)
        beam(T,(i*2.04,-.71,73.41),(0,-.71,75.59),.171)
    stones(T,0,-.79,70.75,4.33,1.75,2.7)
    steps(turn(T,0,-1.65),3.82,4.44,68.53,70.75)
    for side in both:
        for j in range(4):
            u=side*(2.3+j*.97)
            cub(T,u,-2.04,68.88,.99,1.18,1.62,'Ashlar')
            cub(T,u,-2.04,70.47,.99,1.24,.17,stone)
            for m in range(8):
                ball(*T(u+rnd(-.46,.46),rnd(-2.43,-1.62),70.82),.22,.21,rnd(.21,.54),pick(['Sage','Tip','Leaf']))
    save('F08','Breezehome threshold',Txy(T,0,0),'stoop')
forecourt()
s.camera=s.objects['WELL'];s.render.filepath='//street/'+tag+'-'
s.view_layers[0].update()
print('Objects',len(registry),'faces',sum(A.counts.values()),flush=True)
(W/(tag+'-index.json')).write_text(json.dumps(dict(revision=plan['revision'],objects=registry),indent=1))
bpy.ops.wm.save_as_mainfile(filepath=str(A.folder/('Whiterun-'+tag+'.blend')),compress=True,relative_remap=True)

