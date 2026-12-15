"""Freestanding gate and market properties. Inputs are trial metres, no game assets."""
import json,math,random
import numpy as np
from episode_mesh import make,BASE
from episode_sites import grade,points,check,plan
rng=random.Random(47)
oak='533b2c';tar='312823';rail='86613c';slate='545551';pale='b19b77'
stones=['77736e','8e8779','a89c86','6f6962','9a8b7b']
gold=['ad7c38','c89e51','aa853d','c89643','b78b45','d5aa60']
peat=['68563a','7a6a43','706042','897249']
def shape(row):
    key,label,x,y,angle,w,d,b,n,rise=row
    project=points(x,y,angle)
    hero=label in ('House','Smithy','Common hall')
    shed=label in ('Cart shed','Fuel store','Woodshed')
    z0=b or max(grade(x,y)+.16,max(grade(*project(u,v)) for u in [-w/2,0,w/2] for v in [0,d/2,d])+.04)
    f=2.73 if shed else 3.14
    e=f*n+.45
    if label=='House':e=4.54;rise=6.44
    if label=='Smithy':e=4.4
    if label=='Common hall':e=7.02
    left=[];colors=[]
    def face(col,*vs):
        for j in range(1,len(vs)-1):
            left.append([vs[0],vs[j],vs[j+1]]);colors.append(col)
    def block(verts,col):
        for a,b,c,k in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            face(col,verts[a],verts[b],verts[c],verts[k])
    def box(u,v,z,W,D,H,col):
        block([(u+i*W*.5,v+j*D*.5,t)for t in [z,z+H]for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],col)
    def beam(a,b,r,col=tar):
        A=np.array(a);B=np.array(b);t=B-A
        t/=np.linalg.norm(t)
        X=np.cross(t,[0,0,1] if abs(t[2])<.9 else [0,1,0]);X*=.5*r/np.linalg.norm(X)
        Y=np.cross(t,X)
        block([p+i*X+j*Y for p in [A,B]for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],col)
    start=2.8 if label=='House' else 0
    box(0,(d+start)/2,-4,w,d-start,4.49,slate)
    box(0,(d+start)/2,.46,w,d-start,e-.46,rng.choice([pale,rail,'a8875b','977550']) if not hero else '936b47')
    for v,sg in [(start,-1),(d,1)]:
        for j in range(6):
            k=round(w/.85)
            for i in range(k):
                box((i+.5)*w/k-w/2,v+sg*.052,.49-(j+1)*.29,w/k-.012,.16,.276,rng.choice(stones))
        face(oak,(-w/2,v,e),(w/2,v,e),(0,v,e+rise))
        for j in range(-int(w*1.8),int(w*1.8)+1):
            u=j*.263;h=rise*(1-2*abs(u)/w)
            if h>.12:box(u,v+sg*.06,e,.25,.144,h,rng.choice(['705239',rail,'78573a',oak]))
        box(0,v+sg*.2,e-.17,w+.28,.29,.26,tar)
        box(0,v+sg*.2,e,.23,.25,rise,tar)
        for i in [-1,1]:
            beam((i*w*.47,v+sg*.2,e),(0,v+sg*.2,e+rise*.9),.21)
            beam((i*w*.32,v+sg*.19,e),(0,v+sg*.19,e+rise*.47),.155)
            if not shed:
                u=i*w*.138
                box(u,v+sg*.15,e+.32,.74,.16,1.02,tar)
                box(u,v+sg*.24,e+.42,.56,.09,.85,'25211c')
                for sign in [-1,1]:
                    beam((u-.26,v+sg*.3,e+.83+sign*.38),(u+.26,v+sg*.3,e+.83-sign*.38),.042,rail)
        bays=max(3,round(w/2.53))
        if bays%2==0:bays+=1
        for i in range(bays+1):
            u=w*(i/bays-.5)
            box(u,v+sg*.105,0,.2,.24,e+.08,tar)
            for j in range(n):
                if i<bays:
                    beam((u,v+sg*.116,j*f+f-.55),(u+.88,v+sg*.116,j*f+f+.35),.13)
                    if v==start and j==0 and i==bays//2:continue
                    U=u+w/bays*.5
                    if rng.random()<.13:continue
                    h=j*f+1.09
                    box(U,v+sg*.102,h,1.09,.26,1.35,oak)
                    box(U,v+sg*.249,h+.11,.85,.052,1.14,rng.choice(['322825','273034','45342a','9e7041']))
                    box(U,v+sg*.295,h,.072,.07,1.32,rail)
                    box(U,v+sg*.295,h+.62,1,.09,.074,rail)
                    box(U,v+sg*.22,h-.086,1.37,.41,.13,tar)
                    if (i+j)%3==0:
                        for k in [-1,1]:box(U+k*.74,v+sg*.19,h,.34,.115,1.3,'535546')
        for j in range(1,n):box(0,v+sg*.15,j*f+.41,w+.23,.37,.24,tar)
    if not hero:
        box(0,-.12,.02,1.46,.34,2.34,tar)
        for i in range(6):box((i-2.5)*.19,-.32,.04,.183,.085,2.08,oak if i%2 else rail)
        for h in [.24,1.68,2.14]:box(0,-.39,h,1.21,.084,.073,tar)
        ground=grade(*project(0,-1.1));count=max(1,math.ceil((z0-ground)/.17))
        for i in range(count):
            box(0,-.28-.32*i,-2,1.96,.34,2-i*.16,stones[i%5])
    for i in [-1,1]:
        u=i*w/2
        count=max(3,round((d-start)/2.55))
        for k in range(count+1):
            v=start+(d-start)*k/count
            box(u,v,0,.26,.22,e,tar)
            if k==count:break
            for j in range(n):
                h=j*f+.4
                if (k+j)%3==0:
                    beam((u,v,h),(u,v+(d-start)/count,h+f-.1),.18)
                else:
                    box(u,v+1.16,h+.54,.25,.92,1.44,tar)
                    box(u+i*.14,v+1.16,h+.62,.08,.71,1.23,'3e312b')
                    box(u+i*.192,v+1.16,h+1.21,.09,.87,.08,rail)
                    box(u+i*.19,v+1.16,h+.49,.27,1.03,.11,oak)
        for j in range(n+1):box(u,(d+start)/2,min(e-.18,j*f+.41),.32,d-start+.5,.22,tar)
    pal=gold if hero or (not shed and rng.random()>.4) else peat
    L=start-.57;R=d+.57
    for i in [-1,1]:
        def pt(t,v,h=0):return (i*(w/2+.54)*(1-t),v,e-.49+t*(rise+.49)+h)
        def pitch(a,b,t,q,h,col):
            vs=[pt(t,a,h),pt(t,b,h),pt(q,b,h),pt(q,a,h)]
            face(col,*(vs if i>0 else vs[::-1]))
        pitch(L,R,0,1,0,tar)
        rows=round(math.hypot(w/2+.54,rise+.49)/.34)
        cols=round((R-L)/.38)
        for j in range(rows):
            for k in range(cols):
                pitch(L+(R-L)*k/cols,L+(R-L)*(k+1)/cols-.008,j/rows,(j+.989)/rows,.04,rng.choice(pal))
            if j%3==0:beam(pt(j/rows,L),pt(j/rows,R),.08,oak)
        for v in [L,R]:
            beam(pt(0,v),pt(1,v,.16),.27,tar)
            beam(pt(0,v,.2),pt(1,v,.36),.088,rail)
            if hero:beam(pt(.07,v,.06),pt(-.04,v,.82),.194,oak)
    beam((0,L-.32,e+rise+.14),(0,R+.32,e+rise+.14),.29)
    for v,sign in [(L,-1),(R,1)]:
        beam((0,v,e+rise+.09),(0,v+sign*.89,e+rise+.72),.22,oak)
    if not shed:
        box(-w*.19,d*.64,e,.84,1.1,rise+.43,slate)
        box(-w*.19,d*.64,e+rise+.34,1.12,1.33,.29,stones[3])
    vs=np.asarray(left,dtype=float)
    u=vs[:,:,0].copy();v=vs[:,:,1].copy()
    vs[:,:,0],vs[:,:,1]=project(u,v);vs[:,:,2]+=z0
    rgb=np.array([list(bytes.fromhex(c)) for c in colors])/255
    return (vs,rgb),dict(site=key,use=label,front=[x,y,z0],width=w,depth=d,ridge=round(e+rise,2))
if __name__=='__main__':
    assert not check()
    groups={};register=[]
    for row in plan['buildings']:
        part,entry=shape(row)
        groups.setdefault(row[0],[]).append(part);register.append(entry)
    rows=[make(k,v) for k,v in groups.items()]
    (BASE/'estates.json').write_text(json.dumps(rows,indent=2))
    (BASE/'register.json').write_text(json.dumps(register,indent=2))
    print([(r['name'],r['faces']) for r in rows])
