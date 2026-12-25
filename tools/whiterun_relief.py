"""North-up relief drawing in survey units. RGB albedo and a local height buffer.
Terrain is derived from the project's own DEM. No external textures or services.
"""
from pathlib import Path
import math
import random
import cv2 as cv
import numpy as np
from PIL import Image

S = 4
W, H = 1500*S, 1420*S
rng = random.Random(1701)
pick, rand = rng.choice, rng.uniform
def px(p):
    return round((240+p[0])*S), round((860-p[1])*S)

def point(p, a, x, y=0):
    co, si = math.cos(a), math.sin(a)
    return p[0]+x*co-y*si, p[1]+x*si+y*co

def corners(p,a,l,w):
    return [point(p,a,l*i/2,w*j/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]

def stations(ps, step):
    for p,q in zip(ps,ps[1:]):
        length=math.dist(p,q)
        a=math.atan2(q[1]-p[1],q[0]-p[0])
        n=max(1,round(length/step))
        for i in range(n):
            yield point(p,a,(i+.5)*length/n),a

def color(c,k=1):
    return tuple(min(255,max(0,int(i*k))) for i in c)

def blur(m,s):
    return cv.GaussianBlur(m,(0,0),s)

def noise(shape,scale,g):
    h,w=shape
    small=g.standard_normal((int(h/scale)+1,int(w/scale)+1),dtype=np.float32)
    return cv.resize(small,(w,h),interpolation=cv.INTER_CUBIC)

def clip(x):
    return np.clip(x,0,1)

def land(z, water):
    # Low sun across the shoulder of the bluff. Mix scales to keep cliff
    # edges legible without painting a contour on each terrace.
    g=np.random.default_rng(575)
    shape=(2840,3000)
    def n(s): return noise(shape,s,g)
    z=cv.resize(z,(3000,2840),interpolation=cv.INTER_CUBIC)
    rough=n(70)*.45+n(25)*.24+n(10)*.14+n(4)*.08+n(2)*.05
    v,u=np.gradient(z)
    rock=clip((np.hypot(u,v)-.12)*4+rough*.75)
    z2=z+rough*(.45+rock*2.5)
    dy,dx=np.gradient(z2)
    shade=(.7+dx*1.05+dy*.75)/np.sqrt(1+3*(dy*dy+dx*dx))
    concave=clip((blur(z,10)-z)*.25)
    light=np.clip(.68+.57*shade-.27*concave+rough*.084+n(2)*.055,.29,1.42)
    m=cv.resize(water.astype(np.uint8),(3000,2840),interpolation=cv.INTER_NEAREST)
    dist=cv.distanceTransform(1-m,cv.DIST_L2,5)-cv.distanceTransform(m,cv.DIST_L2,5)
    dist=blur(dist,2)+n(9)*1.75+n(3)*.7
    green=clip(.34+n(123)*.23+n(35)*.12+rough*.32+clip(1-dist/65)*.45)
    bank=clip((9-dist)/9)
    foam=clip(1+dist/11+n(5)*.08)
    spec=n(7)*4+n(2)*5+rough*6
    img=np.empty((*shape,3),np.uint8)
    for k,(damp,dry,stone,gravel,deep,shoal) in enumerate(zip(
            (86,99,62),(174,136,79),(126,122,110),(193,179,137),(28,69,78),(92,155,145))):
        base=dry+(damp-dry)*green
        bed=base+(stone-base)*rock
        soil=(bed+(gravel-bed)*bank)*light
        stream=deep+(shoal-deep)*foam+spec+clip((dist+3)/3)*43
        img[:,:,k]=np.clip(np.where(dist<0,stream,soil),0,255)
    return cv.resize(img,(W,H),interpolation=cv.INTER_CUBIC)

STONE=(187,175,150)
OAK=(102,67,40)
BLACK=(57,43,32)
GOLD=(212,154,68)
SLATE=(91,106,112)
STRAW=(180,144,82)
TILE=(157,77,48)
POOL=(59,133,135)
LIGHT=(236,217,174)

class Relief:
    def __init__(self):
        self.z=np.zeros((H,W),np.uint8)
        self.rgb=np.zeros((H,W,3),np.uint8)

    def line(self,ps,c,w=1,z=None):
        pts=[np.array([px(p) for p in ps],np.int32)]
        t=max(1,round(w*S))
        cv.polylines(self.rgb,pts,False,c,t)
        if z is not None: cv.polylines(self.z,pts,False,z,t)

    def poly(self,ps,c,z=None):
        pts=[np.array([px(p) for p in ps],np.int32)]
        cv.fillPoly(self.rgb,pts,c)
        if z is not None: cv.fillPoly(self.z,pts,z)

    def disc(self,p,r,c,z=None):
        xy=px(p)
        cv.circle(self.rgb,xy,round(r*S),c,-1)
        if z is not None: cv.circle(self.z,xy,round(r*S),z,-1)

    def box(self,p,a,l,w,c,z=None):
        self.poly(corners(p,a,l,w),c,z)

    def pool(self,p,r):
        for dr,c,h in [(1,BLACK,2),(.6,STONE,4),(0,(36,72,75),1),(-.6,POOL,1)]:
            self.disc(p,r+dr,c,h)
        self.disc(point(p,0,.3,-.3),r*.64,(44,102,112))

    def roof(self,p,a,l,w,c=STRAW,h=14,grand=False):
        """Pitched longhouse with stepped eaves, ridge beam, gable caps and flue."""
        def at(x,y): return point(p,a,x,y)
        self.box(p,a,l+.95,w+.9,BLACK,h-5)
        self.box(p,a,l+.4,w+.35,color(c,.63),h-3)
        # Individual courses of shingles and thatch with directional light.
        n=max(3,int(w*.65))
        sun=math.cos(a-.68)
        for sign in [-1,1]:
            scale=1+sign*.39*sun
            for i in range(n):
                y=sign*(n-i-.5)*w/(2*n)
                self.box(at(0,y),a,l,w/(2*n)+.14,color(c,scale*rand(.87,1.07)),h+i)
            for x in np.arange(-l/2+1,l/2,rand(1.3,2.2)):
                self.line([at(x,0),at(x,sign*w*.48)],color(c,scale*rand(.66,1.14)),.18)
        for x in (-l*.47,l*.47):
            self.box(at(x,0),a,.56,w+.24,BLACK,h+n)
            self.box(at(x-.24,0),a,.22,w+.35,color(c,1.36))
        self.box(p,a,l+1.3,.85,BLACK,h+n+1)
        self.box(at(0,.2),a,l+1.6,.28,LIGHT)
        for x in (-l*.52,l*.52):
            self.disc(at(x,0),.58 if grand else .33,GOLD,h+n+4)
        if grand:
            for x in np.arange(-l*.37,l*.4,4):
                self.box(at(x,0),a,.4,w,color(c,.48))
                self.box(at(x-.4,0),a,.28,w,GOLD)
            for s in (-1,1):
                self.line([at(-l*.5,s*w*.5),at(l*.5,s*w*.5)],GOLD,.4)
        elif w>5:
            t=at(l*.29,-w*.22)
            self.box(t,a,1.25,1.25,STONE,h+n+5)
            self.box(t,a,.67,.67,BLACK,h+n+5)

    def turret(self,p,r,h=31,c=SLATE):
        self.disc(p,r+1,BLACK,h-2)
        self.disc(p,r+.55,STONE,h)
        for i in range(12):
            a=i*math.pi/6
            self.poly([p,point(p,a,r),point(p,a+math.pi/6,r)],
                      color(c,1+.47*math.cos(a-2.1)),h+5)
            self.line([p,point(p,a,r)],color(c,.54),.23)
        self.disc(p,r*.23,OAK,h+10)
        self.disc(p,r*.12,GOLD,h+12)

    def tree(self,p,r,kind=0):
        # Stippled crowns with rough edges. Pink is reserved for the Gildergreen.
        c=pick([[(52,73,53),(65,83,51),(55,76,65)],
                [(158,113,47),(195,145,56),(117,114,48)],
                [(220,135,138),(239,176,171),(200,104,117)]][kind])
        h=int(min(42,r*5+5))
        self.disc(p,r*.82,color(c,.52),h)
        for i in range(13 if kind!=2 else 115):
            a=rand(0,6.28)
            d=rand(.1,.81)
            q=point(p,a,r*d)
            size=r*rand(.18,.43)*(1 if kind!=2 else .65)
            self.disc(q,size,color(c,.85-.33*d*math.cos(a+.74)),h+round((1-d)*6))
            self.disc(point(q,2.35,size*.35),size*.6,color(c,rand(1,1.35)-.37*d*math.cos(a+.74)))
        if kind!=0:
            for _ in range(int(r*4)):
                q=point(p,rand(0,6.28),rand(0,r*.86))
                self.disc(q,.24,color(c,1.48))

    def expose(self,terrain):
        # Occlusion and cast shadows from built relief. Height buffer in half
        # survey units. Banded composition keeps memory bounded on laptop GPUs.
        out=np.empty_like(terrain)
        g=np.random.default_rng(523)
        for start in range(0,H,320):
            lo,hi=max(0,start-100),min(H,start+340)
            z=self.z[lo:hi]
            shadow=z.copy()
            for d in range(2,86,2):
                np.maximum(shadow[d:,d:],cv.subtract(z[:-d,:-d],d*.56),out=shadow[d:,d:])
            cast=clip(blur(cv.subtract(shadow,z),2).astype('f')*.4)
            ao=clip((blur(z,5).astype('f')-z)*.14)
            ink=self.rgb[lo:hi]
            drawn=ink[:,:,0]>0
            lit=1-.43*cast-.32*ao
            grain=g.standard_normal(z.shape,dtype=np.float32)*7
            for k in range(3):
                base=np.where(drawn,ink[:,:,k],terrain[lo:hi,:,k])
                col=base*lit+grain+(1-lit)*(9+12*k)
                out[start:start+320,:,k]=np.clip(col[start-lo:start-lo+320],0,255)
        return out

