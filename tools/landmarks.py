"""Original Whiterun architectural studies in design metres. No game assets required."""
import math
import random
from math import cos, sin, pi, sqrt, atan2
import numpy as np
from mathutils import Vector


def entrance(mesh_object, road, bridge=None):
    # Local elevation coordinates: right on the elevation, depth into town, height.
    rng=random.Random(764)
    pick=rng.choice
    vary=rng.uniform
    verts,faces,slots=[],[],[]
    height=1.19
    def point(t):
        u,d,z=t
        return (182.16+d,141.68-u,41.22+z*height)
    def polygon(points,groups,m):
        n=len(verts)
        verts.extend([point(p) for p in points])
        faces.extend(tuple(n+i for i in group) for group in groups)
        slots.extend([m]*len(groups))
    def finish(label,b=.0):
        obj=mesh_object(label,verts,faces,slots)
        if b:
            mod=obj.modifiers.new('Rounded arrises','BEVEL')
            mod.width=b
            mod.segments=2
            mod.angle_limit=.61
            mod.use_clamp_overlap=True
            mod.harden_normals=True
        verts.clear()
        faces.clear()
        slots.clear()

    def prism(uv,front,back,m):
        n=len(uv)
        points=[(x,d,z) for d in [front,back] for x,z in uv]
        polygon(points,[tuple(range(n)),tuple(reversed(range(n,n*2)))]+
                [(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],m)
    def box(x,d,z,w,l,h,m):
        prism([(x-w/2,z-h/2),(x+w/2,z-h/2),(x+w/2,z+h/2),(x-w/2,z+h/2)],d-l/2,d+l/2,m)
    def rod(start,end,r,m,n=8,top=None):
        start,end=Vector(start),Vector(end)
        q=(end-start).to_track_quat('Z','Y')
        polygon([p+q@Vector((a*cos(i*2*pi/n),a*sin(i*2*pi/n),0))
                 for p,a in [(start,r),(end,r if top is None else top)] for i in range(n)],
                [tuple(reversed(range(n))),tuple(range(n,2*n))]+
                [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m)
    def line(a,b,r,m):
        rod(a,b,r,m,4)
    def ring(x,d,z,r,w,m):
        for i in range(24):
            phi=i*pi/12
            psi=phi+pi/12
            rod((x+r*cos(phi),d,z+r*sin(phi)),(x+r*cos(psi),d,z+r*sin(psi)),w,m)
    def bed(left,right,bottom,top,front,back,stone=True):
        if right-left<.06 or top-bottom<.06:return
        count=max(1,round((right-left)/vary(.83,1.31)))
        marks=[left]+[left+(right-left)*(i+vary(-.21,.21))/count for i in range(1,count)]+[right]
        for a,b in zip(marks,marks[1:]):
            depth=front+vary(-.075,.06)
            n=min(.075,(top-bottom)*.25,(b-a)*.2)
            t,v=bottom+.009,top-.009
            a+=.008
            b-=.008
            prism([(a,t+n),(a+n*.7,t),(b-n,t),(b,t+n*.7),(b,v-n),(b-n*.58,v),(a+n,v),(a,v-n)],
                  depth,back,pick([22,22,23,24,24,25]) if stone else 22)
    if bridge is not None:
        def point(t):
            u,d,z=t
            return (bridge[0]+u,bridge[1]+d,bridge[2]+z)
        drawbridge(bed,box,line,rod,prism,finish,pick)
        return

    # Asymmetric stone screen and four barred arched lights.
    def crown(x):
        return float(np.interp(x,[-16,-11,-7,-3,0,6,10,13,16],[12.2,13.1,13,14.9,15.5,15.8,16.7,17.51,17.9]))
    openings=[-4.5,-1.5,1.5,4.5]
    for i in range(-12,37):
        z=i*.5
        ranges=[(-16,16)]
        if z<8:ranges=[(-16,-6.97),(6.97,16)]
        if 11<=z<13:
            ranges=[]
            last=-16
            for x in openings:
                ranges.append((last,x-.55))
                last=x+.55
            ranges.append((last,16))
        for a,b in ranges:
            if z>=12:
                a=max(a,next((k*.5 for k in range(-32,33) if crown(k*.5)>z),16))
            if b<=a:continue
            if z>=crown((a+b)*.5)+1:continue
            bed(a,b,z,z+.5,.15,6.3)
            box((a+b)/2,3.3,z+.25,b-a,6.03,.5,1)
    for i in range(32):
        x=i-15.5
        z=math.ceil(crown(x)*2)/2
        box(x,3.1,z+.09,1.005,6.65,.29,26)
    # Low segmental arch with radial, individually cut voussoirs.
    for s in [-1,1]:
        for k in range(-4,11):
            box(s*6.54,2.8,k*.5+.25,.89,6.5,.501,25 if k%3 else 22)
        prism([(s*6.10,5.49),(s*6.99,5.49),(s*6.99,6.42)],-.44,6.3,25)
    def arch(f):return 5.52+1.4*(1-f*f)
    for j in range(31):
        a,b=j*2/31-1+.0006,(j+1)*2/31-1-.0006
        v=.87 if j!=15 else 1.04
        prism([(6.1*a,arch(a)),(6.1*b,arch(b)),(6.98*b,arch(b)+v),(6.98*a,arch(a)+v)],
              -.48,6.4,pick([25,25,22,24]))
        prism([(6.98*a,arch(a)+v-.04),(6.98*b,arch(b)+v-.04),(6.98*b,8.03),(6.98*a,8.03)],.15,6.3,22)
    for x in openings:
        for j in range(14):
            a=j*pi/14
            b=(j+1)*pi/14
            pts=[(x+r*cos(t),12.44+r*sin(t)) for r,t in [(.395,a),(.56,a),(.56,b),(.395,b)]]
            prism(pts,-.1,6.41,25)
            if j<7:
                p,q=.56*cos(a),.56*cos(b)
                for s in (-1,1):
                    prism([(x+s*p,12.44+.56*sin(a)),(x+s*q,12.44+.56*sin(b)),
                           (x+s*q,13.04),(x+s*p,13.04)],.12,6.3,23)
        for s in (-1,1):
            box(x+s*.475,3,11.72,.17,6.22,1.44,25)
        for delta in [-.23,0,.23]:
            rod((x+delta,.09,11),(x+delta,.09,12.44+sqrt(.395**2-delta**2)),.045,11)
        for z in (11.22,12.22):box(x,.09,z,.84,.11,.08,11)
        box(x,0,10.95,1.3,.69,.12,25)
    finish('Gate | limestone arch and four lights',.026)

    height=1.
    # Paired exterior shelters and stepped wings. No towers on the portal itself.
    for s in (-1,1):
        for j in range(16):
            z=j*.5-3
            bed(*sorted([s*16,s*33]),z,z+.5,.7,5.7)
        for j in range(9):
            z=5+.5*j
            bed(*sorted([s*16,s*(30-j*1.5)]),z,z+.5,.75,5.7)
        x=s*12.6
        # Rough front screen with three slit openings and worn, sloping cap.
        for j in range(-9,11):
            v=j*.5
            if v<3:bed(x-4.38,x+4.38,v,v+.5,-6.61,1.1)
            if v<1:bed(x-4.38,x+4.38,v,v+.5,-8.1,-6.60)
            elif v<3:
                for left,right in [(-4.38,-2.86),(-2.44,-.21),(.21,2.44),(2.86,4.38)]:
                    bed(x+left,x+right,v,v+.5,-8.1,-6.60)
            else:
                for k in range(10):
                    a=x-4.38+k*.876
                    if v<4.29+.62*cos((k-4)*.55)+.26*s*(k-4)/5:
                        bed(a,a+.876,v,v+.5,-8.1,-6.60)
                for t in (-4.1,4.1):
                    if v<4:bed(x+t-.28,x+t+.28,v,v+.5,-6.62,1.1)
        for i in (-1,1):
            for k in (-1,1):
                box(x+3.89*i,-3.5+3.34*k,5.15,.52,.53,5.1,28)
                line((x+3.89*i,-3.5+3.34*k,5.4),(x+2*i,-3.5+3.34*k,7.4),.26,27)
            for j in range(17):
                a,b=j/17,(j+1)/17
                z0,z1=12.47-5.05*a,12.47-5.05*b
                for k in range(7):
                    p=-8.25+1.37*k
                    prism([(x+i*a*5.3,z0),(x+i*b*5.3,z1),(x+i*b*5.3,z1+.24),(x+i*a*5.3,z0+.16)],p,p+1.35,pick([27,28,29]))
            for y in [-8.28,.95]:
                line((x+i*5.51,y,7.38),(x-i*.79,y,13.27),.34,29)
                line((x-4.37,y,7.69),(x+4.37,y,7.69),.23,28)
                line((x,y,7.55),(x,y,12.48),.24,28)
                line((x+i*2.85,y,7.55),(x,y,10.21),.17,28)
            box(x+i*3.86,-3.4,4.04,.45,7.1,.56,27)
            box(x+i*5.22,-3.48,7.44,.41,9.54,.42,28)
        box(x,-3.4,12.52,.39,9.95,.35,28)
        # Raised dais and the two short flights that bracket the cart ramp.
        box(s*11.9,-4.7,-1.61,13,9.8,3.15,23)
        for k in range(17):
            box(s*(5.78+.76*k),-8.99,-.12,.751,1.12,.27,pick([24,25,26]))
        for k in range(5):
            box(s*8.29,-9.81-k*.91,-1.64-.14*k,5.72,.93,2.91-.38*k,24)
            box(s*8.29,-9.83-k*.91,-.16-k*.33,5.81,.97,.18,25)
    finish('Gate | watch shelters',.033)
    height=1.19
    # Weathered double leaf, knobbed straps, paired ring pulls and carved posts.
    box(0,.52,2.62,10.89,.15,6.21,11)
    for s in (-1,1):
        for i in range(19):
            x=s*(i+.5)*.283
            z=arch(x/6.1)+.16
            box(x,.27,z/2-.15,.28,.35,z+.37,pick([27,27,28,29]))
        for x in (.21,5.16):
            box(s*x,.027,arch(x/6.1)*.5,.4,.29,arch(x/6.1),28)
        box(s*5.73,-.14,2.91,.78,.71,6.14,29)
        for k in range(4):
            for arm in (-1,1):
                prev=None
                for t in range(33):
                    theta=t*pi/16
                    q=(s*5.73+arm*.242*sin(theta),-.512,k*1.395+.72+.68*cos(theta/2))
                    if prev:rod(prev,q,.032,6,6)
                    prev=q
        for z in [.29,2.27,4.57]:
            box(s*2.67,-.01,z,5.12,.4,.41,28)
            box(s*2.72,-.245,z,4.65,.113,.147,11)
            for i in range(6):
                x=s*(.5+.84*i)
                rod((x,-.31,z),(x,-.38,z),.063,11,8,.036)
                for sign in [-1,1]:
                    line((x,-.29,z),(x+s*.17,-.28,z+sign*.14),.046,11)
                    line((x+s*.17,-.28,z+sign*.14),(x+s*.27,-.28,z+sign*.125),.041,11)
        ring(.48*s,-.43,1.6,.227,.044,11)
        rod((.48*s,-.17,1.82),(.48*s,-.51,1.82),.085,11)
        # Iron fire bowls on the two landings
        x=s*6.91
        for j in range(3):
            f=j*2*pi/3
            rod((x+.54*cos(f),-1.69+.54*sin(f),-.13),(x+.28*cos(f),-1.69+.28*sin(f),1.57),.072,11)
        rod((x,-1.69,1.39),(x,-1.69,1.96),.37,11,16,.76)
        rod((x,-1.69,1.97),(x,-1.69,2.04),.66,30,16,.55)
    finish('Gate | oak leaves and ironwork',.012)
    height=1.
    # The continuous ramp follows the surveyed grade, with a straight upper landing.
    road=road[(road[:,0]>125)&(road[:,1]<159)&(road[:,1]>124)]
    road=road[np.argsort(road[:,0])]
    def surface(d):
        if d>=-5:return .012
        if d>=-14:return .012+(-d-5)/9*(float(np.interp(168.16,road[:,0],road[:,2]))-40.932)
        return float(np.interp(d+182.16,road[:,0],road[:,2]))-40.92-.16*max(0,min(1,(-d-38)/6))
    def alignment(d):
        bend=max(0,min(1,(-d-17)/27))
        return bend*(141.68-float(np.interp(d+182.16,road[:,0],road[:,1]))),1-.26*bend
    y=-44.
    while y<0:
        ramp=y>-14.1
        end=min(0,y+vary(.31,.46) if ramp else y+vary(.42,.76))
        w=5.42 if ramp else 5.55
        center,width=alignment(y)
        box(center,y,surface(y)-.61,10.91*width,1.05,1.,23)
        n=24 if ramp else 19
        marks=np.linspace(-w,w,n+1)
        for j in range(1,n):marks[j]+=vary(-.12,.12) if ramp else vary(-.18,.18)
        for a,b in zip(marks,marks[1:]):
            offset=vary(-.008,.008) if ramp else vary(-.02,.024)
            m=pick([23,22,24,24,26]) if ramp or abs((a+b)/2)<vary(2.3,4.35) else pick([23,1,1,22])
            polygon([(alignment(d)[0]+x*alignment(d)[1],d,surface(d)+offset+h)
                     for h in (-.34,.025) for d in (y+.005,end-.005) for x in (a+.007,b-.007)],
                    [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)],m)
        y=end
    finish('Gate | graded approach',.016)

def drawbridge(bed,box,line,rod,prism,finish,pick):
    # Local north is through the portal. The near edge of the lowered leaf meets a landing.
    for s in (-1,1):
        for k in range(-25,23):
            z=.47*k
            bed(*sorted((s*4.54,s*12.7)),z,z+.47,-.54,5.6)
            # Real openings through the two side walls, below four recessed lights.
            if z < -2.35:
                r=2.34*sqrt(max(0,1-(max(0,z+4.23)/1.88)**2))
                for lo,hi in [(-11.6,-7.2-r),(-7.2+r,5.8)]:
                    bed(*sorted((s*10.83,s*14.2)),z,z+.47,lo,hi)
            else:
                bed(*sorted((s*10.83,s*14.2)),z,z+.47,-11.6,5.8)
        for y in (-10.75,-3.65):
            box(s*11.49,y,-4.14,1.1,2.3,7.91,23)
        box(s*11.51,-7.2,-.86,1.1,6.1,2.65,23)
        for k in range(4):
            y=-10.07+k*1.92
            box(s*10.72,y,1.75,.43,.63,1.9,11)
            for side in (-1,1):
                box(s*10.53,y+side*.37,1.75,.21,.12,2.09,23)
                line((s*10.49,y+side*.4,2.71),(s*10.49,y,3.17),.096,22)
            for delta in (-.2,0,.2):
                rod((s*10.46,y+delta,.78),(s*10.46,y+delta,2.75),.032,5)
        for k in range(9):
            y=-7.2+(k-4)*.49
            top=-4.23+1.87*sqrt(1-((y+7.2)/2.34)**2)
            rod((s*10.81,y,-6.92),(s*10.81,y,top+.24),.075,11)
        for z in (-4.31,-5.47):
            rod((s*10.79,-9.56,z),(s*10.79,-4.84,z),.087,11)
        for k in range(19):
            t=(k+.5)*pi/19
            p=(s*10.68,-7.2+2.58*cos(t),-4.23+2.1*sin(t))
            line(p,(p[0],p[1]-.35*sin(t),p[2]+.31*cos(t)),.37,pick([22,23,24]))
        for i in (-1,1):
            for k in range(8):
                box(s*10.74,-7.2+i*2.55,-4.4-.43*k,.59,.51,.425,24)
        for k in range(15):
            box(s*4.54,2.45,.23+k*.47,.49,6.42,.46,25)
        for j in range(3):
            x=s*(6.06+j*1.63)
            box(x,-.635,2.32,.62,.14,1.32,11)
            for t in (-1,1):box(x+t*.38,-.67,2.34,.15,.16,1.54,24)
        for k in range(23):
            for j in range(5):
                box(s*11.73,-1.09-1.04*j,.47*k+.24,2.26,1.035,.458,pick([22,23,24]))
        # Faded ochre hangings on the side walls.
        p=s*10.43
        box(p,-3.42,6.36,.055,2.58,4.72,32)
        box(p,-3.42,8.8,.17,3.25,.17,5)
        for j in (-1,1):
            box(p-.04*s,-3.42+j*1.16,6.36,.036,.077,4.65,4)
            for k in (-1,1):
                line((p-.05*s,-3.42,6.35+k*1.31),(p-.05*s,-3.42+j*.9,6.35),.052,28)
        # Interlaced double lozenge border on the two hanging cloths.
        for i in range(2):
            for j in range(28):
                def curl(t):
                    return (p-.06*s,-3.42+.57*cos(t*pi/14),6.35+.61*sin(t*pi/7+i*pi))
                rod(curl(j),curl(j+1),.029,27,5)
            for v in (-1,1):
                for t in (-1,1):
                    line((p-.05*s,-3.42,6.35+v*(1.55+.21*i)),(p-.05*s,-3.42+t*1.12,6.35+v*(.78+.21*i)),.035,27)
        # Bowls flanking the timber deck.
        x=s*5.95
        for k in range(3):
            a=k*2*pi/3
            rod((x+.57*cos(a),-2.42+.57*sin(a),0),(x+.26*cos(a),-2.42+.26*sin(a),1.37),.076,11)
        rod((x,-2.42,1.28),(x,-2.42,1.95),.41,11,16,.82)
        rod((x,-2.42,1.93),(x,-2.42,1.99),.73,30,16,.67)
        ash=random.Random(302+s)
        for k in range(48):
            a=ash.random()*pi*2
            r=.64*sqrt(ash.random())
            u,v=x+r*cos(a),-2.42+r*sin(a)
            rod((u,v,1.93),(u-.045,v+.08,2.05+ash.random()*.085),.125,11,6,.089)
        for k in range(12):
            a=ash.random()*pi*2
            r=.53*sqrt(ash.random())
            u,v=x+r*cos(a),-2.42+r*sin(a)
            rod((u,v,1.995),(u+.09,v+.02,2.16+ash.random()*.21),.096,30,6,.01)
    for k in range(15):
        box((k-7)*.626,2.49,7.39,.615,6.54,.78,pick([22,25,26]))
    for k in range(6):
        z=7.78+k*.47
        bed(-4.6,4.6,z,z+.47,-.54,5.6)
    for x in (-4.18,4.18):
        box(x,-.69,8.87,1.24,.36,1.45,24)
        box(x,-.91,8.87,.81,.1,.95,11)
    for x in range(-12,13):
        box(x,2.4,10.61,.99,6.43,.29,24)
        if x%3==0:box(x,2.5,12.45,.21,.22,3.55,28)
        if x%3==0:
            line((x,-1.6,10.74),(x,2.54,14.5),.22,28)
            line((x,6.6,10.74),(x,2.54,14.5),.22,28)
        for j in (-1,1):
            line((x,2.5,14.39),(x,2.5+j*4.1,10.82),.39,pick([27,28,29]))
    for side in (-1,1):
        box(0,2.5+side*3.89,10.88,25.6,.43,.38,5)
    finish('Drawbridge | stone passage',.022)
    # Transverse planks and two iron chains. Model the visible lowered position only.
    for k in range(-14,3):
        for p in (-1,1):
            box(p*10.98,-11.73,k*.47,1.07,1.21,.466,pick([22,23,24]))
    # Buttressed masonry beyond the outlet, with a short plank platform.
    for s in (-1,1):
        for k in range(-22,6):
            bed(*sorted([s*10.8,s*16.5]),k*.46,k*.46+.46,-14.6,-11.6)
        for j in range(5):
            box(s*(11.53+.93*j),-16.6,.34,.914,4.1,.26,pick([27,28,29]))
            box(s*(11.53+.93*j),-18.51,-4,.24,.24,9,5)
        line((s*16.05,-18.43,1.09),(s*16.05,-14.51,1.09),.115,28)
        box(s*16.05,-18.43,.61,.25,.25,1.36,5)
    # Both abutments run across the full street. The transverse millrace remains clear.
    for k in range(-21,0):
        z=k*.46
        bed(-10.98,10.98,z,z+.46,-3.19,-.32)
        bed(-10.98,10.98,z,z+.46,-14.12,-11.54)
    for start,stop,near,far in [(-14.12,-11.54,.49,.2),(-3.19,6.99,.35,.09)]:
        n=round((stop-start)*2.4)
        for k in range(n):
            t=(k+.5)/n
            y=start+(stop-start)*t
            z=near+(far-near)*t
            width=10.83 if y<-.48 else 4.61
            box(0,y,z-3.55,2*width,(stop-start)/n+.006,6.87,23)
            for j in range(-int(width),int(width)+1):
                box(j,y,z-.14,.985,(stop-start)/n-.011,.27,pick([22,23,24,24]))
    for y,h in [(-11.65,.26),(-3.11,.42)]:
        for s in (-1,1):
            for k in range(6):
                box(s*(5.39+k*.98),y,h-.13,.97,.42,.35,25)
    finish('Drawbridge | landings',.014)
    for k in range(22):
        y=-11.427+.382*k
        box(0,y,.23+.019*y,9.69,.365,.36,pick([27,29,29,6]))
    for s in (-1,1):
        for x in (1.63,4.43):
            line((s*x,-11.6,-.26),(s*x,-3.12,-.10),.29,28)
        x=s*4.41
        line((x,-11.62,.24),(x,-3.12,.41),.18,28)
        box(x,-10.94,.32,.62,.84,.37,11)
        def curve(t):
            return Vector((x-s*.23*t,-10.94+10.09*t,.52+8.34*t-5.14*t*(1-t)))
        for k in range(48):
            t=(k+.5)/48
            a=curve(t)
            u=(curve(t+.01)-curve(t-.01)).normalized()
            v=Vector((1,0,0))
            if k%2:v=v.cross(u).normalized()
            def pt(i):
                f=i*pi/6
                return a+.212*cos(f)*u+.117*sin(f)*v
            for j in range(12):rod(pt(j),pt(j+1),.044,11,6)
    finish('Drawbridge | oak deck and chains')


