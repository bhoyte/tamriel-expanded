"""Reusable site kit. All numbers are metres in the episode survey."""
from ward_build import *
from functools import lru_cache
tri=[]; colors=[]; slots=[]; dressing=[]
wood='wood_plank';metal='metal';brick='bricks';rock='wall_brick';gold='d3984a';soot='241e1a'
def face(m,*points):
    for j in range(1,len(points)-1):
        tri.append([points[0],points[j],points[j+1]])
        slots.append('trim' if len(m)==6 and m!='bricks' else m)
        colors.append(list(bytes.fromhex(m)) if slots[-1]=='trim' else [103,82,60])

def finish(name):
    output.append(make(name,[(np.array(tri),np.array(colors)/255.)],slots=slots))
    tri.clear();colors.clear();slots.clear()

def prism(v,m):
    for a,b,c,d in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
        face(m,v[a],v[b],v[c],v[d])

corners=[(-1,-1),(1,-1),(1,1),(-1,1)]
def box(x,y,z,w,d,h,m=wood):
    prism([(x+i*w/2,y+j*d/2,Z) for Z in [z,z+h] for i,j in corners],m)

def beam(a,b,r,m=wood,d=None):
    A=np.array(a,float);B=np.array(b,float);T=B-A;T/=np.linalg.norm(T)
    U=np.cross(T,[0,0,1] if abs(T[2])<.96 else [0,1,0]);U/=np.linalg.norm(U)
    V=np.cross(T,U)
    prism([p+i*r*.5*U+j*(d or r)*.5*V for p in (A,B) for i,j in corners],m)

def drum(x,y,z,r,h,m,N=16,r2=None):
    def p(i,k):
        a=2*pi*i/N
        R=r if not k or r2 is None else r2
        return x+R*cos(a),y+R*sin(a),z+k*h
    for i in range(N):face(m,p(i,0),p(i+1,0),p(i+1,1),p(i,1))
    for k in [0,1]:face(m,*[p(i,k) for i in (range(N) if k else reversed(range(N)))])

def prop(k,x,y,z,a=0,s=1):
    folder={'grass_02':'Grass','bush':'Vegetation','flower_clump_01':'Flower','ground_detail_01':'Ground_detail','market_table_02':'Market','ivy_group_03':'Ivy'}.get(k,'Small_props')
    dressing.append([folder+'/SM_'+k,*[round(float(i),3) for i in (x,y,z,a,s)]])

def wheel(x,y,z,r=.58,along=False):
    def p(a,R,offset=0):
        u,v=R*cos(a),R*sin(a)
        return (x+offset,y+u,z+v) if along else (x+u,y+offset,z+v)
    beam(p(0,0,-.144),p(0,0,.144),r*.34,wood)
    for i in range(32):
        a=i*pi/16;b=(i+1)*pi/16
        for R,w,m in [(r-.05,.089,wood),(r,.028,metal)]:
            beam(p(a,R),p(b,R),.114,m,w)
        if not i%2:beam(p(a,0),p(a,r-.08),.045)
    for sg in [-1,1]:beam(p(0,0,sg*.142),p(0,0,sg*.166),r*.22,metal)

def cart(x,y,z):
    for side in [-1,1]:
        wheel(x+side*.737,y,z+.571,along=True)
        beam((x+side*.479,y-.94,z+.704),(x+side*.479,y+2.05,z+.403),.09)
        for j in [-1,1]:
            box(x+side*.602,y+j*.74,z+.674,.077,.092,.715)
        for j in range(4):
            box(x+side*.575,y,z+.823+j*.128,.062,1.62,.113)
            box(x,y+side*.782,z+.821+j*.128,1.1,.063,.112)
    for i in range(8):box(x+(i-3.5)*.145,y,z+.741,.142,1.64,.075)
    box(x,y,z+.516,1.57,.13,.147,metal)
    box(x,y+1.061,z,.088,.094,.645)
    prop('bag',x,y-.32,z+.816,13)
    prop('bag_02',x+.16,y+.32,z+.816,36)
    prop('bag_03',x-.31,y+.35,z+.816,-8)

def lamp(x,y,top):
    beam((x,y,top),(x,y,top-.51),.033,metal)
    for z,r,h,R in [(top-.94,.143,.05,.2),(top-.89,.164,.36,.175),(top-.53,.255,.164,.054)]:
        drum(x,y,z,r,h,'ffc871' if h==.36 else metal,6,R)
    for i in range(6):
        a=i*pi/3
        box(x+.17*cos(a),y+.17*sin(a),top-.9,.027,.027,.39,metal)

def yard():
    # Extend the working floor to both end piers. Parallel service steps face the lane.
    for x in [252.16,265.84]:
        box(x,120,63.15,2.05,8.56,2.136,brick)
        for j in range(3):
            box(x,124.465+.339*j,63.4,1.99,.34,1.73-j*.155,brick)
        for y in [119.935,120.24]:
            box(x-.645 if x<259 else x+.645,y,66.41,.4,.084,.092,metal)
    for x in [251.51,254.505,257.5,260.5,263.495,266.49]:
        for h in [66.43,66.59,68.61,68.97]:
            box(x,120.128,h,.372,.388,.062,metal)
        for dx in [-.118,.118]:
            for z in [66.47,68.65]:box(x+dx,120.344,z,.038,.052,.038,gold)
        if x in [254.505,263.495]:
            beam((x,120.09,68.89),(x,121.11,68.89),.071,metal)
            beam((x,120.29,68.36),(x,120.914,68.89),.054,metal)
            lamp(x,121,68.89)
    # Round stone hearth, battered projecting rim with staggered joints and iron bands.
    x,y,z=252.23,123.05,65.29
    drum(x,y,z-.012,.85,.76,soot,24)
    for j in range(4):
        for i in range(17):
            a=2*pi*(i+.5*(j%2))/17
            def pt(k,r,h):
                t=a+.361*k
                return (x+r*cos(t),y+r*sin(t),z+j*.212+h)
            prism([pt(k,r,h) for h in [0,rng.uniform(.198,.211)] for k,r in [(0,.61),(0,.957 if j!=3 else 1.015),(1,.957 if j!=3 else 1.015),(1,.61)]],rock)
    for h in [.13,.6]:drum(x,y,z+h,.97,.05,metal,24)
    drum(x,y,z+.70,.65,.092,'ed520e',24)
    for i in range(86):
        a=rng.random()*pi*2;r=.537*math.sqrt(rng.random())
        drum(x+r*cos(a),y+r*sin(a),z+.786,rng.uniform(.048,.119),rng.uniform(.035,.18)*(1.5-r),rng.choice([soot,soot,'a42e11','f67814','ffba35']),6,.026)
    # Raised work stump with iron head, tongs and stock on the covered bench.
    drum(261.60,122.13,65.29,.326,.64,wood,12,.286)
    for h in [65.4,65.816]:drum(261.60,122.13,h,.325,.059,metal)
    for z,w,d,h in [(65.93,.48,.378,.084),(66.01,.29,.205,.154),(66.16,.652,.269,.14)]:
        box(261.6,122.13,z,w,d,h,metal)
    prism([(261.28,122.13+sg*.133,z) if k else (260.96,122.13+sg*.018,66.262+.022*top) for top,z in enumerate([66.172,66.3]) for k,sg in [(0,-1),(1,-1),(1,1),(0,1)]],metal)
    for j in range(7):
        box(256.94,121.27+j*.079,66.35,rng.uniform(.86,1.32),.066,.066,metal)
    prop('bag_02',255.8,121.59,66.345)
    prop('barrel_01',265.6,123.22,65.284,11)
    prop('barrel_02',266.21,122.77,65.284,-41)
    prop('crate_01',265.8,121.78,65.284,-6)
    prop('crate_02',265.7,121.78,65.702,5)
    prop('bag',265.63,118.02,65.284,-32)
    prop('barrel_01',252.02,121.22,65.285,18)
    prop('bag_03',252.74,121.32,65.285,21)
    # Copper trade marker with a horseshoe in relief.
    box(264.82,120.95,69.23,.083,1.94,.093,metal)
    for u in [-.417,.417]:
        box(264.82,121.38+u,68.73,.041,.046,.54,metal)
    box(264.82,121.38,67.71,.106,1.19,1.09,wood)
    for side in [-1,1]:
        X=264.89 if side==1 else 264.75
        for i in range(23):
            a,b=[pi*(.735+1.54*k/23) for k in [i,i+1]]
            beam((X,121.38+.345*cos(a),68.31+.364*sin(a)),(X,121.38+.345*cos(b),68.31+.364*sin(b)),.048,gold,.081)
        for h in [67.715,68.737]:box(X,121.38,h,.037,1.19,.064,metal)
    finish('WardHearth')

def pave():
    base=Surface(local('Terrain'))
    @lru_cache(None)
    def height(x,y):
        z=base(x,y)
        if y>=124:
            edge=np.interp(x,[248,256,266,277,286],[136,135.4,134.5,131,130])
            # Cap the exposed ends of the old bedding slabs. Fade underneath the main road.
            rise=np.interp(y-edge,[-4,-.5,.32,1,2],[.117,.155,.158,.14,-.12])
            if x<255:rise*=np.interp(x,[249,251],[0,1])
            if y<127 and x<263:
                landing=64.56-.039*(y-126)+.023*(x-259)
                rise=min(rise,max(.034,landing-z)) if 257<=x<=261 else rise
            if x>=277 and y<130:rise=.13
            z+=rise
            if x<256 and y<131:
                z=max(z,64.14+.046*(x-252)-.067*(y-126))
        else:
            z+=.115
            if 269<=x<=281 and 111<=y<=115:
                z=max(z,65.43+(x-275)*.019)
        return z
    def p(i,j):return i,j,height(i,j)
    def panel(x1,x2,y1,y2):
        for x in np.arange(x1,x2,.5):
            for y in np.arange(y1,y2,.5):
                face('ground_street',p(x,y),p(x+.5,y),p(x+.5,y+.5),p(x,y+.5))
        for x in [x1,x2]:
            for y in np.arange(y1,y2,.5):
                a=p(x,y);b=p(x,y+.5)
                face(rock,a,(x,y,a[2]-1.5),(x,y+.5,b[2]-1.5),b)
        for y in [y1,y2]:
            for x in np.arange(x1,x2,.5):
                a=p(x,y);b=p(x+.5,y)
                face(rock,a,b,(x+.5,y,b[2]-1.5),(x,y,a[2]-1.5))
    panel(251,288,124,138)
    panel(277,288,115,124)
    panel(264,288,108,115)
    # Inner court sill, two parallel rows of stones trace the service lane.
    for x in [278.5,283.5]:
        for y in np.arange(116,129.99,.5):
            beam((x,y,height(x,y)-.052),(x,y+.485,height(x,y+.5)-.052),.195,brick,.162)
    for x in [256.5,261.5]:
        for y in np.arange(126,134.99,.5):
            beam((x,y,height(x,y)-.082),(x,y+.482,height(x,y+.5)-.082),.164,rock,.206)
    # Complete the deeper west stair where the hillside falls away.
    for j in range(3,8):
        box(252.16,124.465+.339*j,63.3,1.99,.34,1.83-j*.155,brick)
    # Retaining cheeks on either side of the steps keep cargo clear of the door.
    for x in [254.92,263.08]:
        for j in range(3):
            box(x,124.646,63.8+j*.533,3.11,.722,.523,rock)
        box(x,124.646,65.39,3.18,.777,.146,brick)
        for dx in [-1.28,1.28]:
            box(x+dx,124.92,64,.38,.36,1.652,brick)
            box(x+dx,124.92,65.65,.437,.43,.108,rock)
    for x in [254.8,263.14]:
        prop('flower_clump_01',x,124.66,65.49,22,.85)
        for dx in [-.75,.73]:prop('grass_02',x+dx,124.57,65.5,rng.randrange(360),.88)
    for x in [254,255.6,262.6,264.1,267.5,269,270,273,275,276,277.5]:
        y=125.33 if x<267 else 126.69
        prop('grass_02',x,y,base(x,y)+.058,rng.randrange(360),rng.uniform(.58,1.13))
    # Paired bollards and a small delivery lay-by leave the mouth open.
    for x in [278.5,283.5]:
        for y in [117,128]:
            z=height(x,y)
            drum(x,y,z-.13,.139,1.05,wood,9,.107)
            drum(x,y,z+.78,.126,.093,metal,9)
    for x,y in [(276.99,126.4),(284.3,127),(267.81,114.1),(284.5,118.5),(251.78,129.23),(266.5,126.34)]:
        prop('bush',x,y,height(round(x),round(y))-.17,rng.randrange(360),.93)
    finish('WardLane')
    # Broad landing and ten equal drops from the wheelwright to the receiving apron.
    floor=67.351734
    box(275,107.624,64.9,2.62,1.187,floor-64.9,brick)
    for j in range(10):
        top=floor-(j+1)*.163
        box(275,108.38+.317*j,64.96,2.62,.317,top-64.96,brick)
        box(275,108.497+.317*j,top-.078,2.656,.109,.079,rock)
    for x in [273.654,276.346]:
        for y,h in [(107.72,floor),(108.22,floor),(111.3,65.72)]:
            box(x,y,h-.28,.137,.137,1.223)
            box(x,y,h+.848,.148,.148,.076,metal)
        beam((x,107.71,floor+.93),(x,108.22,floor+.93),.095)
        beam((x,108.22,floor+.93),(x,111.32,66.64),.095)
    for s in [-1,1]:
        x=275+s*2.985
        box(x,108.516,64.69,3.14,3.01,2.651,rock)
        for j in range(14):box(x,107.106+j*.216,67.348,3.199,.207,.085)
        for dx in [-1.36,1.36]:
            box(x+dx,109.975,65.35,.197,.239,2.322)
            beam((x+dx,109.87,66.58),(x+dx,110.35,67.3),.151)
        box(x,110.174,67.186,3.229,.192,.197)
        prop('barrel_01',x+s*.8,107.92,67.432,-13)
        prop('crate_01',x,109.351,67.432,8)
        prop('bag',x,109.36,67.854,-19,.8)
        wheel(x-s*.68,108.48,68.021)
    # Independent handcart and wheel rack, parked outside the approach.
    for i in range(3):wheel(269.8+i*1.136,110.58,66.04,.52)
    box(270.95,110.39,65.23,3.858,.23,.675)
    for x in [269.14,272.75]:box(x,110.34,65.24,.156,.197,1.58)
    cart(268.22,112.33,height(268,112.5))
    prop('barrel_group_01',265.719,112.41,height(265.5,112.5)-.055)
    prop('crate_01',267.934,126.97,height(268,127)-.021,8)
    prop('barrel_01',268.91,127.017,height(269,127)-.029,11)
    prop('bag_02',267.71,126.94,height(268,127)+.394,18)
    for x,y in [(268,110),(266.5,110.5),(279.65,110.45),(272.92,110.8),(277.53,110.76),(277.58,117.27)]:
        prop('grass_02',x,y,height(round(x*2)/2,round(y*2)/2)-.077,rng.randrange(360),1.2)
    finish('WardReceiving')
