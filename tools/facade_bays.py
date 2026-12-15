"""Secondary roof volumes and dry-stone returns fitted to the larger compounds."""
from math import ceil,sin,cos,pi

def decorate(kit):
    global B,turn,beam,post,ridge,gable,light,diamond,tar,wood,oak,stone,rod,face,pick,both,strip,masonry
    for key in 'B turn beam post ridge gable light diamond tar wood oak stone rod face pick both strip masonry'.split():globals()[key]=kit[key]

def loft(T,w,d,b,h,m,full=False):
    # Deep projecting timber oriel on corbels. Boards close the flanks to the roof.
    B(T,0,d*.5,b,w,d,h,'Weathered')
    gable(T,w,b+h,w*.68,True)
    ridge(turn(T,0,d*.5-.24),w+1.11,d+1.55,b+h,w*.71,m,2 if full else 1)
    B(T,0,-.158,b-.18,w+.42,.41,.39,tar)
    for side in both:
        u=side*(w*.5-.21)
        post(T,u,-.154,b,h,.166)
        beam(T,(u,-.28,b+h-.13),(u-side*1.1,-.28,b+h-1.27),.123)
        beam(T,(u,-.24,b-.11),(u,1.33,b-1.79),.18,wood)
        if w>6:light(turn(T,0,-.079),side*w*.24,b+.63,1.33,1.79,1,True)
    light(turn(T,0,-.075),0,b+.63,1.54,1.79,2,True)
    for j in [-1,1]:
        B(T,j*w*.129,-.14,b,.18,.31,h,tar)
    if w>6:
        B(T,0,-.53,b-.12,w+.7,1.43,.28,wood)
        B(T,0,-1.15,b+.9,w+.77,.21,.14,tar)
        n=ceil(w/.42)
        for j in range(n+1):B(T,(j/n-.5)*w,-1.15,b,.108,.113,.95,oak)
        for i in both:
            B(T,i*w*.5,-.54,b+.91,.12,1.23,.117,tar)
            beam(T,(i*w*.44,-1.12,b-.1),(i*w*.44,.28,b-1.8),.146)

def gable_end(T,w,plate,rise,k,m):
    # Two receding roof tiers flank the central truss, breaking up the original flat end.
    span=w*.81
    for side in both:
        length=span*.332
        V=turn(T,side*span*.269,-1.63)
        B(V,0,.86,plate-1.51,length,1.84,3.7,'Heartwood')
        for j in [-1,0,1]:light(V,j*length*.295,plate-.97,1.14,1.51,1,True)
        for j in [-1,1]:
            post(V,j*length*.482,-.16,plate-1.58,3.67,.156)
            beam(V,(j*.45*length,-.11,plate-1.57),(j*.45*length,1.79,plate-3.42),.19)
        B(V,0,-.1,plate-1.84,length+.37,.54,.35,tar)
        strip(V(0,-.64,plate+1.2),V(0,1.95,plate+4.33),length+.63,.24,m)
        for j in range(11):
            y=-.64+.241*j
            beam(V,(-length*.5-.36,y,plate+1.24+j*.292),(length*.5+.36,y,plate+1.24+j*.292),.094,'Lichen')
    V=turn(T,0,-2.22)
    if k in (6,7):light(T,0,plate+2.5,1.94,1.82,1,True)
    else:loft(V,w*.286,2.8,plate+1.51,3.87,m)
    # A small round opening sits under the carved verge.
    z=plate+rise*.637
    if rise>19:
        for r,y,col in [(1.795,-.27,tar),(1.5,-.49,oak),(1.31,-.66,'Black glass')]:
            rod(T(0,y,z),T(0,y-.21,z),r,col,n=26)
        for a in range(8):beam(T,(0,-.91,z),(1.33*cos(a*pi/4),-.91,z+1.33*sin(a*pi/4)),.083,oak)
        rod(T(0,-.89,z),T(0,-1.01,z),.22,'Gold',n=10)

def roof_rooms(T,w,d,plate,rise,i,m):
    # Project upper rooms through both pitches, meeting the sloping main roof at the back.
    for side in both:
        R=turn(T,w*.5*side,0,side*pi/2)
        n=3 if d>46 else 2
        width=min(12.6,d/(n+1)*.77)
        for j in range(n):
            x=(j+.5-n*.5)*d/n*.91
            central=abs(x)<1
            V=turn(R,x,-.38 if not central else -.95)
            bottom=plate+(.9 if not central else 2.5)
            height=4.12 if not central else 5.04
            depth=(bottom+height+width*.72-plate)*(w/2+1)/rise+3.3
            loft(V,width*(1.13 if central else 1),depth,bottom,height,m,True)
            if central:
                V=turn(R,x,7.12)
                loft(V,width*.63,w*.32,plate+rise*.48,3.42,'Peat')

