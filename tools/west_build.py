"""Reconstruct the approach on a derivative of Weather02. No imported game geometry."""
from pathlib import Path
import sys,bpy,bmesh,math,random,json
from math import pi,sin,cos,atan2,hypot,sqrt,ceil
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
s=bpy.context.scene
assert Path(bpy.data.filepath).stem=='Whiterun-Weather02'
prior={m.name[5:]:m for m in bpy.data.materials if m.name.startswith('WR • ')}
import sky_architecture as A
from sky_architecture import box,rod,strip,part,face,flush,cube,frame,ball,torus
import west_views
assert A.tag.startswith('West')
out=A.folder/'west'
d=dict(np.load(out/'measure.npz'))
A.palette.update(prior)
city=bpy.data.collections['WR | Crown and valley Weather02']
bpy.data.collections.remove(A.city)
A.city=city
city.name='WR | Crown and valley '+A.tag
A.region=A.group(city,'07 | West approach')
rng=random.Random(4487)
u=rng.uniform
pick=rng.choice
stone='Granite'
rim='Rubble'
dark='Blackwood'
oak='Oak'
iron='Iron'
def get(k,x,y):
    return float(d[k][max(0,min(400,round(y)-20)),max(0,min(310,round(x)+100))])
def ground(x,y):return get('ground',x,y)
def remove_parts(ob,condition):
    # Strip complete connected pieces so no isolated faces remain.
    mesh=bmesh.new();mesh.from_mesh(ob.data)
    doomed=[]
    for v in mesh.verts:
        if v.tag:continue
        batch=[v];v.tag=True
        for p in batch:
            for edge in p.link_edges:
                q=edge.other_vert(p)
                if not q.tag:batch.append(q);q.tag=True
        c=sum((p.co for p in batch),Vector())/len(batch)
        if condition(c.x,c.y,c.z):doomed.extend(batch)
    bmesh.ops.delete(mesh,geom=doomed,context='VERTS')
    mesh.to_mesh(ob.data);mesh.free()
def clear():
    for ob in list(city.all_objects):
        name=ob.name
        if name.startswith(('D08 • west','Gate galleries')):
            bpy.data.objects.remove(ob,do_unlink=True)
        elif name.startswith(('Curtains •','Wall dress')):
            remove_parts(ob,lambda x,y,z: x<207 and 62<y<377 or x<241 and 376<=y<479)
        elif name.startswith('Masonry |'):remove_parts(ob,lambda x,y,z:x<195 and 228<y<280)
        elif name.startswith('Upper pools'):remove_parts(ob,lambda x,y,z:x<160)
        elif name.startswith(('Rock ledges','Tundra |','Garden trees','Shelter belts')):
            remove_parts(ob,lambda x,y,z:-92<x<195 and 48<y<416)
    # The plot array and ledger share per-tile ordering. Keep all unaffected pieces.
    plots=A.doc['plots']
    ledger=json.loads((A.folder/'Weather02-floors.json').read_text())
    kept=[];lost=[];groups={}
    for i,(x,y,*rest) in enumerate(plots):
        tile=chr(65+min(10,max(0,int((x+200)//100))))+str(min(11,max(1,9-math.floor(y/100)))).zfill(2)
        groups.setdefault(tile,[]).append(i)
    selected={i for i,(x,y,*_) in enumerate(plots) if -69<x<176 and 45<y<380}
    for tile in sorted({k for k in groups if selected.intersection(groups[k])}):
        def omit(x,y,_):
            return min(groups[tile],key=lambda i:hypot(plots[i][0]-x,plots[i][1]-y)) in selected
        remove_parts(s.objects[tile+' • frontages'],omit)
    for row in ledger:
        if row[3] in ['infill','outskirts']:
            i=groups[row[0]].pop(0)
            assert abs(plots[i][3]*plots[i][4]*.792-row[1])<.2
            if i in selected:
                lost.append([i,*row]);continue
        kept.append(row)
    assert len(lost)==len(selected)
    (A.folder/(A.tag+'-floors.json')).write_text(json.dumps(kept))
    audit=dict(removed=lost,gross_removed=round(sum(r[2]*r[3] for r in lost),1),
        outside_gross=round(sum(r[1]*r[2] for r in kept if r[3]=='outskirts'),1))
    print(audit,flush=True)
    (out/(A.tag+'-plots.json')).write_text(json.dumps(audit,indent=2))

def relief():
    mesh=s.objects['Valley | registered hill and distant ranges'].data
    v=np.empty(len(mesh.vertices)*3,'f4');mesh.vertices.foreach_get('co',v)
    a=v.reshape(-1,3);x,y,z=a.T
    ids=np.where((x>=-100)&(x<=210)&(y>=20)&(y<=420))[0]
    ij=(y[ids].astype(int)-20,x[ids].astype(int)+100)
    w=d['edge'][ij]
    z[ids]=z[ids]*(1-w)+d['ground'][ij]*w
    mesh.vertices.foreach_set('co',v)
    # The ground grid is structured. Replace the old painted stream and road only in this patch.
    width=np.count_nonzero(y==y[0])
    fi=ids-ids//width
    m=np.empty(len(mesh.polygons),'i4');mesh.polygons.foreach_get('material_index',m)
    m[fi[w>.2]]=0
    m[fi[(w>.2)&(d['dist'][ij]<7.7+np.sin(x[ids]*.6+y[ids]*.7)*1.2)]]=2
    mesh.polygons.foreach_set('material_index',m);mesh.update()
    # Rebuild crag mass from coarse projections then break up the shoulders.
    y,x=np.mgrid[20:421:2,-100:211:2]
    h=d['ground'][::2,::2];top=d['rock'][::2,::2]
    delta=top-h
    sel=(delta>1.55)&(d['edge'][::2,::2]>.5)&(abs(y-d['bed'][::2])>d['half'][::2]+2)
    ids=np.arange(x.size).reshape(x.shape)
    verts=np.stack([x,y,np.where(sel,top-1,h-2.2)],axis=2).reshape(-1,3)
    fs=[]
    for i,j in zip(*np.where(sel[:-1,:-1]|sel[1:,1:]|sel[1:,:-1]|sel[:-1,1:])):
        a,b,c,e=ids[i:i+2,j:j+2].ravel()
        fs.extend([(a,b,e),(a,e,c)])
    part(verts.tolist(),fs,'Cliff')
    for i,j in zip(*np.where(sel)):
        if rng.random()>.105:continue
        xx,yy=x[i,j],y[i,j]
        radius=min(u(2.1,10),delta[i,j]*.73+2,get('dist',xx,yy)*.5)
        ball(xx,yy,top[i,j]-radius*.59,radius*u(.67,1.24),radius*.89,radius,'Cliff',9)
    for _ in range(3300):
        x=u(-81,183);y=u(57,386)
        if get('dist',x,y)<10 or abs(y-d['bed'][int(x)+100])<10:continue
        h=get('rock',x,y);r=u(.25,1.8)
        if h-ground(x,y)<.2:r*=.39
        ball(x,y,h-r*.26,r*1.35,r,r*u(.5,1.4),pick(['Cliff','Rubble','Grey']),6)
    flush('West | fractured ledges and scree')
    # Continuous stream through both openings. The water heights are a design inference.
    for x in range(-92,171):
        i=x+100
        def bank(j,k):return (j-100,d['bed'][j]+k*d['half'][j],d['level'][j])
        face([bank(i,-1),bank(i+1,-1),bank(i+1,1),bank(i,1)],'Water')
        if 42<x<66 or 92<x<136:
            for _ in range(8):
                y=d['bed'][i]+u(-.92,.92)*d['half'][i]
                ball(x,y,d['level'][i]+.035,u(.35,1.55),u(.06,.29),.07,pick(['Pale','Water','Water','Shale']),5)
    flush('West | two reaches below decks')
    # Road patches sit on the sampled grade. Keep the channel open.
    line=d['line']
    for j in range(3,len(line)-3,2):
        x,y,h=line[j]
        if y<38 or (x<20 and 203<y<245) or (x>70 and (230<y<275 or y<154 and x>=155)):continue
        dx,dy,_=line[j+2]-line[j-2]
        a=atan2(dy,dx)
        for _ in range(8):
            t=u(-7.8,7.8);xx=x-t*sin(a);yy=y+t*cos(a)
            ball(xx,yy,ground(xx,yy)-.04,u(.16,.55),u(.17,.47),u(.085,.24),pick(['Pale','Rubble','Track','Paving']),6)
    flush('West | worn causeway')

def course(a,b,width,low,high,mat=stone):
    # Ends are vertical. Interpolate both edges to avoid a sawtooth silhouette.
    x,y=a;xx,yy=b;ang=atan2(yy-y,xx-x)
    dx,dy=sin(ang)*width*.5,-cos(ang)*width*.5
    part([(p[0]+k*dx,p[1]+k*dy,h[j]) for h in (low,high) for p,k,j in
         ((a,-1,0),(a,1,0),(b,1,1),(b,-1,1))],cube,mat)
def wall(path,w,base=-6,broken=0):
    for a,b in zip(path,path[1:]):
        n=ceil(hypot(a[0]-b[0],a[1]-b[1])/1.4)
        prev=a
        for j in range(1,n+1):
            t=j/n
            x,y,z=[i+(k-i)*t for i,k in zip(a,b)]
            z+=u(-.56,.53)*broken if j!=n else 0
            top=[prev[2],z];seam=[h-.5 for h in top]
            course(prev[:2],(x,y),w,[base]*2,seam)
            course(prev[:2],(x,y),w+u(.09,.39),seam,top,rim)
            if broken and rng.random()<.68:
                for _ in range(int(3*broken)):
                    ball(x+u(-.9,.9),y+u(-.9,.9),z-.16,u(.3,1.45),u(.31,1.31),u(.3,1.05),pick([rim,'Grey',stone]),6)
            prev=(x,y,z)
def arch(x,y,ang,span,spring,rise,depth,top,foot,band=1.4):
    T=frame(x,y,ang)
    n=round(span*1.35)+5
    for i in range(n):
        def point(j,dz=0):
            t=-pi/2+pi*j/n
            return (span/2+dz)*sin(t),spring+(rise+dz)*cos(t)
        a,h=point(i);b,k=point(i+1)
        course(T(a,0,0)[:2],T(b,0,0)[:2],depth,[h,k],[top]*2)
        part([T(u,v,z) for v in (depth/2+.28,-depth/2-.28) for u,z in (point(i),point(i+1),point(i+1,band),point(i,band))],cube,pick([rim,rim,'Grey','Shale']))
    for sign in [-1,1]:
        for j in range(ceil((spring-foot)/.66)):
            z=foot+.66*j
            box(*T(sign*(span/2+band/2),0,z),band,depth+.53,.64,rim,ang)
def shelter(x,y,h,w,length,rise,angle=0,ruin=True):
    T=frame(x,y,angle)
    eave=h+rise*.94
    for k in (-1,1):
        for j in (-1,1):
            a,b=k*w*.38,j*length*.42
            box(*T(a,b,h-1),.7,.7,eave-h+1,dark,angle)
            rod(T(a,b,eave-3.3),T(a-k*3,b,eave),.25,oak)
            rod(T(a,b,eave-3.3),T(a,b-j*3,eave),.25,oak)
        box(*T(0,k*length*.42,eave-.4),w*.84,.55,.59,oak,angle)
        box(*T(k*w*.385,0,eave-.36),.54,length,.77,dark,angle)
        for j in range(6):
            b=(j/5-.5)*length
            rod(T(0,b,eave+rise),T(k*w*.5,b,eave-.9),.46,dark,n=5)
        count=ceil(length/.61)
        for i in range(count):
            if ruin and rng.random()<.128:continue
            b=length*((i+.5)/count-.5)
            strip(T(0,b,eave+rise+.28),T(k*w*.51,b,eave-1+u(-.62,.2)),length/count-.023,.36,pick(['Shake','Shake','Moss',dark]))
        for j in [-1,1]:
            b=j*length*.51
            rod(T(-k*1.4,b,eave+rise+2.05),T(k*w*.52,b,eave-1.2),.61,oak,n=5)
            if not ruin:
                face([T(0,b*.97,eave+rise),T(k*w*.45,b*.97,eave),T(0,b*.97,eave)],dark)
    rod(T(0,-length*.54,eave+rise+.2),T(0,length*.54,eave+rise+.2),.51,dark)
def walk(p,q,w=9,rail=False):
    x,y,z=p;X,Y,Z=q;length=hypot(X-x,Y-y)
    angle=atan2(Y-y,X-x);T=frame(x,y,angle)
    strip((x,y,z-.21),(X,Y,Z-.21),w-.4,.45,dark)
    for k in (-1,1):
        v=k*w*.41
        strip(T(0,v,z-.45),T(length,v,Z-.45),.61,.73,dark)
        n=ceil(length/5.35)
        for j in range(n+1):
            a=length*j/n;h=z+(Z-z)*j/n
            floor=min(ground(*T(a,v,0)[:2])-1,h-1)
            box(*T(a,v,floor),.48,.48,h-floor+(1 if rail else -.32),dark,angle)
            if j:rod(T(a,v,h-.71),T(a-length/n,v,h-4.59),.24,oak)
        if rail:rod(T(0,v,z+1),T(length,v,Z+1),.1,oak)
    n=ceil(length/.39)
    for j in range(n):
        f=(j+.5)/n
        box(*T(length*f,0,z+(Z-z)*f-.45),length/n-.018,w+u(-.33,.37),.45,pick(['Shake',oak,'Shake','Trim']),angle)
def stair(x,y,z,xx,yy,zz,w):
    n=ceil(abs(zz-z)/.173);a=atan2(yy-y,xx-x)
    for j in range(n):
        f=(j+.5)/n
        box(x+f*(xx-x),y+f*(yy-y),z-6,hypot(xx-x,yy-y)/n+.01,w,6+(zz-z)*(j+1)/n,rim,a)


def main_gate():
    g=d['gate']
    # Rear wall, stepped south crown, and four recessed upper lights.
    for a,b in [(100,124.25),(159.25,184)]:
        box(193,(a+b)/2,28,23,b-a,62,stone)
    box(193,141.75,86.5,23,35,3.5,stone)
    arch(185.5,141.75,pi/2,35,81.6,4.6,9,90,65.9,2.2)
    openings=[129.8,137.8,145.8,153.8]
    left=100
    for c in openings+[185]:
        right=min(c-1.18,184)
        box(183,(left+right)/2,89.98,4,right-left,14.22 if c<165 else 8.22,stone)
        if c>165:break
        box(183,c,89.98,4,2.36,8.2,stone)
        for y in [-.76,0,.76]:box(184.1,c+y,98.15,.17,.19,6.2,dark)
        box(184.91,c,98.16,.16,2.4,6.05,'Charcoal')
        left=c+1.18
    for j in range(84):
        y=100+j
        a,b=g[max(0,j-1)],g[min(82,j)]
        base=104.16 if y<153 else 98.16
        if 153<=y<155:continue
        course((183,y),(183,y+1),4,[min(base,a-.7),min(base,b-.7)],[a-.5,b-.5])
        course((183,y),(183,y+1),4.35,[a-.5,b-.5],[a,b],rim)
    box(183,153.8,103.98,4.5,4.64,.82,rim)
    box(183,155.86,98.1,4,1.78,6.05,stone)
    box(183,151.67,98.1,4,1.88,6.05,stone)
    wall([(183,149,106.7),(183,153.8,105.5),(183,158,103.4)],4,102.91)
    box(193,112,90,22,22,12,stone)
    box(193,171,90,22,25,9,stone)
    # Pairs of doors with structural bands and a 2.1 m wicket scaled independently.
    for j in range(74):
        y=124.25+35*(j+.5)/74
        top=81.65+4.6*sqrt(max(0,1-((y-141.75)/17.5)**2))
        box(182.4,y,65.75,.95,.46,top-65.75,pick([oak,oak,dark,'Trim']))
    for k in [-1,1]:
        c=141.75+k*8.75
        for y in [c-8.13,c+8.13]:box(181.75,y,65.9,.54,.96,16,dark)
        for h in (67.1,71.9,78,81.15):
            box(181.55,c,h,.5,16.7,.78,dark)
            box(181.13,c,h+.11,.32,15.2,.46,iron)
            for j in range(16):rod((180.85,c+j-7.5,h+.35),(181.18,c+j-7.5,h+.35),.112,iron)
        for j in range(24):
            def point(i):return (180.51,141.75+2.28*k+.85*sin(i*pi/12),72.4+.85*cos(i*pi/12))
            rod(point(j),point(j+1),.14,iron)
    box(181,145,66,.58,1.53,2.35,dark)
    box(180.63,145,66,.24,1.14,2.1,oak)
    box(180.4,145.4,67,.25,.18,.15,'Gold')
    for y in (111,171):
        box(176.6,y,31,13.4,21.6,45.2,stone)
        wall([(170.1,y-10.8,79.2),(170.1,y,83.6),(170.1,y+10.8,79.2)],2.4,75.8,.23)
        for k in [-1,1]:box(176,y+k*9.8,75,12.7,2.26,5.2,stone)
        shelter(175,y,76.05,25,13.5,10.9,pi/2,False)
    strip((156,142,62.09),(170,142,65.24),25,2,'Paving')
    strip((170,142,65.24),(182.9,142,66.07),42,3,'Paving')
    for y in [125,159]:stair(156,y,62,170,y,65.2,8.8)
    wall([(182,101,84),(183,83,82),(188,72,82),(200,60,84)],11)
    wall([(182,99,78),(146,99,71),(112,98,69)],7,11,.42)
    wall([(187,179,101),(196,190,101),(196,211,97),(196,225,96),(196,246,104),(192,259,112)],12)
    wall([(197,248,104),(189,252,108),(184,258,114)],12)
    wall([(181,263,115),(181,243,104),(182,224,96),(191,203,94)],8)
    for i in range(17):
        ball(176+2.4*sin(i),223+1.96*i,66+1.3*i,9,7,9,'Cliff',9)
    wall([(193,265,119),(182,290,124),(182,326,128),(196,348,130),(205,389,133),(216,435,134),(222,460,133),(257,482,135)],13,50,.72)
    for x,y,z,r in [(191,264,125,17),(221,459,137,20),(99,96,72,17)]:
        rod((x,y,12),(x,y,z-2),r,stone,r-1,32)
        torus(x,y,z-2,r-1,3.5,2,rim,32)
        if y==264:
            for j in [-1,1]:
                for h in [95,108]:
                    box(x-r+.55,y+j*6,h,.58,1.21,5.5,'Charcoal')
        else:
            shelter(x,y-3,z-2,30,22,14,pi/2 if y>300 else 0)
            rod((x,y,z-5),(x,y,z-1.6),r-3,dark,n=30)
    flush('D08 | west doors, stepped crown and flanking lodges')

def channel():
    # East-west passage of water perpendicular to the southbound drawbridge.
    for x,w in [(88,35),(143.4,34.3)]:
        box(x,240,28,w,15.4,43.95,stone)
    box(115.875,240,65.1,20.75,15.4,6.86,stone)
    box(115.875,240,33,20.75,15.5,16,stone)
    for i in (-1,1):
        for x in [115.875+i*12.5,115.875+i*22]:
            box(x,248,48.7,4,1.83,23.55,rim)
        box(115.875+i*11.3,248.15,68.5,2.35,.88,2.5,'Charcoal')
    for x in np.arange(102,130,.57):box(x,248.1,64.9,.49,1.32,1.8,oak)
    for y in (246.6,273.9):
        box(115.6,y,28,65,3.3,20.9,stone)
    for x in [73.5,153.5]:
        box(x,240,28,18,10,44,stone)
        box(x,277,30,17,8,19,stone)
        for y in [251,271.9]:
            box(x,y,32,17,4,43,stone)
        # Outfall arches and recessed side lights.
        for y in (249,273):box(x,y,29,17,8,51,stone)
        arch(x,261,pi/2,16,38.2,5.3,17,79.78,31,1.15)
        for k in [-1,1]:
            for j in range(4):
                y=249.8+7.45*j
                box(x+8.53*k,y,50.2,.29,1.66,4.59,'Charcoal')
                rod((x+8.71*k,y,54.65),(x+8.32*k,y,54.65),.83,'Charcoal',n=12)
                for i in [-.55,0,.55]:box(x+8.78*k,y+i,50.2,.18,.09,4.87,iron)
    # Side sally port in the high return.
    profile=d['spine']
    wall([(71,y,profile[y-193]) for y in range(193,219)],6,26,.4)
    wall([(71,y,profile[y-193]) for y in range(227,249)],6,26,.4)
    box(71,223,27,6,9,22,stone)
    arch(71,223,pi/2,9,58.3,3.8,6,75.4,49,1)
    wall([(66,274,66),(66,285,57),(66,297,54),(66,306,45)],5,19,.85)
    wall([(144,248,83),(159,248,88),(170,248,87),(187,248,94),(205,248,99)],5,30,.52)
    wall([(145,273,80),(174,273,86),(184,273,93)],6,35,.7)
    wall([(171,197,52),(171,218,71),(171,246,81)],6,38,.68)
    wall([(147,232,72),(154,226,67),(160,213,59),(160,202,51)],8,30,.78)
    wall([(88,232,72),(87,221,67),(86,210,56)],10,35,.47)
    for x in [82.3,144.8]:box(x,261,45,.94,24,28,rim)
    # Narrow head and tail courses leave both outlets unobstructed.
    shelter(115.8,241,71.9,18.6,52,10.1,pi/2)
    for x in (82.7,144.4):
        box(x,261,55,.38,9,18,'Moss')
        box(x,261,73,.61,10,.62,dark)
    for y in (248.1,273.6):
        box(115.8,y,47,25,2.2,1.9,rim)
    for x in [106,110,116,122,125.4]:box(x,260.3,47.7,.71,25.93,.95,dark)
    box(115.65,260.15,48.21,22.7,25.93,.62,dark)
    for i in range(74):box(115.65,247.2+(i+.5)*25.9/74,48.57,22.94,.334,.48,pick([oak,'Shake','Trim']))
    for k in [-1,1]:
        x=115.65+9.85*k
        box(x,260,49.05,.65,25.7,.38,iron)
        for j in range(56):
            t=j/55
            y=248+19.1*t;z=69.5-19.7*t-3*sin(pi*t)
            rod((x,y,z),(x,248+19.1*(t+.018),69.5-19.7*(t+.018)-3*sin(pi*(t+.018))),.23 if j%2 else .31,iron)
    flush('D07 | drawbridge, gallery and arched watercourse')


def lower():
    # Second outer circuit, changes of grade, and lower portal.
    low=d['low']
    for start,end in [(-33,-7),(16,85)]:
        wall([(i,104,low[i+33]) for i in range(start,end+1)],6,-10,.55)
    box(4.5,104,30,23,6,11.6,stone)
    box(4.5,112,35.1,66,11,1.7,dark)
    box(4.5,104,10,23,6,4.6,stone)
    for j in range(55):box(-7+j*.42,104,29.6,.38,7.45,1.04,dark)
    for x in [-13,22]:
        box(x,97,7,12,15,29,stone)
        wall([(x-6,89,33),(x,89,34.8),(x+6,89,32)],2,30,.44)
        box(x,96,35.9,13,15,.74,rim)
    wall([(-32,104,39),(-38,94,27),(-61,90,23),(-61,127,26),(-57,153,25),(-63,192,24),(-71,223,13)],6,-5,.95)
    wall([(-59,152,27),(-37,152,29),(-13,152,20),(-9,152,15)],5,-6,.84)
    wall([(15,149,16),(32,149,25),(48,149,33)],5,-6,1.12)
    wall([(55,103,32),(55,121,47),(55,151,52),(55,177,50),(55,190,46),(55,200,31)],6,-5,1)
    wall([(72,104,56),(72,129,61),(72,155,66),(72,176,72),(72,193,70),(71,201,67)],6,10,.97)
    wall([(29,278,31),(35,278,43),(53,278,52),(65,278,58)],5,9,.97)
    wall([(-30,283,33),(-30,300,49),(-30,330,54),(-30,370,49),(-30,384,34)],6,8,1.24)
    wall([(13,357,46),(24,357,64),(51,357,70),(92,357,68),(113,357,47)],6,10,1.21)
    for x,y,z in [(-42,91,37),(27,126,38.6),(-21,304,56),(81,351,81)]:
        walk((x,y-5,z),(x,y+5,z),14,True)
        shelter(x,y,z,15,12,8.4,pi/2)
    for x,y,r,z in [(164,290,18,81),(77,72,15,38)]:
        pts=[]
        for i in range(25):
            t=i*pi/12
            pts.append((x+cos(t)*r,y+sin(t)*r,z-u(0,3)-max(0,sin(t))*11))
        wall(pts,5,8,1)
    for path in [
       [(65,117,62),(65,159,62),(65,181,55.7),(65,190,55.7)],
       [(75,180,72),(75,212,72)],[(86,210,72),(86,186,72),(86,140,55.6)],
       [(56,224,45),(56,246,45)],[(152,274,81.6),(152,290,81.6),(152,310,72)],
       [(-42,90,37),(-42,136,24)], [(-37,112,31.9),(-15,112,31.9)],
       [(-21,304,56),(-21,331,51),(-21,346,51),(11,346,51),(11,370,55)],
       [(11,334,40),(-15,334,51)]]:
        for p,q in zip(path,path[1:]):walk(p,q)
    for i in range(47):
        y=169+i*.45
        height=55.7-min(1,(190-y)/12)*.28
        rod((60,y,height-2.3),(59.4,y,height+u(1.8,3.3)),.24,oak,.05)
    for x in [-18,-12,-6,0]:box(x,224,25.1,1,19,2.3,dark)
    for p,q in [((-9,204,24.6),(-9,215,28.05)),((-9,215,28.05),(-9,233,28.05)),((-9,233,28.05),(-9,244,25.7))]:walk(p,q,22,True)
    for x,y,h in [(88,321,50.2),(178,125,66),(178,158,66),(102,250,49),(130,250,49),(-36,263,30),(-8,99,14),(20,99,14)]:
        for j in range(3):
            a=2*pi*j/3
            rod((x+.94*cos(a),y+.94*sin(a),h-1),(x,y,h+2.3),.12,iron)
        rod((x,y,h+1.65),(x,y,h+2.75),.39,iron,1.24,12)
        ball(x,y,h+2.79,1.05,1.05,.4,'Amber')
    flush('B08 | outer arch, first bridge and timber walks')

def returns():
    # Masonry broken above the outlet. Keep the arched daylight opening at the bed.
    wall([(66,245,78.1),(66,252,80.4),(66,262,80),(66,271,82),(66,277,78.4)],3.6,76,.73)
    wall([(67,246,78.4),(77,246,80.1),(83,246,76)],3.5,74,.67)
    wall([(153,246,79.9),(153,258,82),(153,272,79)],5,75,.82)
    wall([(66,247,76),(70,243,79),(71,232,77),(71,227,75.4)],5,71,.88)
    wall([(72,203,74),(71,211,75),(71,218,76),(71,225,76)],5,71,.65)
    wall([(73,206,72),(85,209,67),(93,216,57)],4,36,.56)
    wall([(103,98,68),(110,100,72),(129,99,68),(140,98,68)],5,58,.77)
    # Walkway at the foot of the sally port. Ends are seated on the western rock shelf.
    box(63.3,223,35,11,16,14,stone)
    stair(48,223,44,58,223,49,9)
    for y in [216,230]:
        box(63,y,47.9,9,.63,1.47,rim)
    box(64.65,261,59,.26,7.6,15,'Moss')
    box(64.33,261,74,.42,9.2,.51,dark)
    for j in (-1,1):
        rod((64.48,261+j*3.17,60),(64.48,261+j*3.17,73.6),.1,'Pale')
    for k in range(4):
        def knot(i):return (64.39,261+2.44*sin(i*pi/2),66.9+4.6*cos(i*pi/2))
        rod(knot(k),knot(k+1),.21,dark)
    # Outer return and lower bridge foundations.
    for y,z in [(204,24.55),(244,25.63)]:
        box(-9,y,z-6,23.3,2.4,5.9,stone)
    for y in [111,171]:
        for j in [-1,1]:
            box(169,y+j*9.85,65.5,1.87,1.64,19,dark)
            rod((168.4,y+j*10,84),(168.4,y,96.5),.56,oak)
        for j in range(-4,5):
            height=(1-abs(j/5))*10.7
            box(168.18,y+j*2.05,85.9,.25,1.89,height,'Shake')
    for x in (102.8,128.6):
        box(x,249.14,67,.41,1.4,2.86,iron)
        box(x,249.86,68.1,2.07,.32,2.41,dark)
    for x in (95.9,135.6):
        box(x,247.92,58,5,.43,11,'Moss')
        box(x,248.22,69,5.94,.42,.48,oak)
    # Flared weather caps on both lodges.
    for y in (111,171):
        for j in (-1,1):
            rod((168.34,y,83.52),(168.34,y+j*10.8,79.12),.68,rim)
    # A rough bevel on the low crown instead of intact crenellations.
    for j in range(170):
        t=u(0,1);x=182+14*max(0,(t-.66)/.34);y=284+64*t
        h=123+6*t
        ball(x+u(-5,5),y,h,u(.3,1.6),u(.45,1.67),u(.5,1.6),rim)
    # Banks and rock seams on the route down to the lower channel.
    for x in range(-95,65):
        y=d['bed'][x+100];half=d['half'][x+100];level=d['level'][x+100]
        if -21<x<3:continue
        for k in [-1,1]:
            for j in range(3):
                yy=y+(half+u(.2,3.7))*k
                r=u(.4,2.2)
                ball(x,yy,level-.37,r*1.36,r,r*.91,pick(['Cliff','Grey',rim]))
    for _ in range(1800):
        x=u(-55,179);y=u(47,376)
        if get('dist',x,y)<9 or abs(y-d['bed'][int(x)+100])<13 or get('rock',x,y)>ground(x,y)+.3:continue
        if x>70 and 227<y<275:continue
        z=ground(x,y)
        for i in range(7):
            a=u(-1.33,1.33);b=u(-1.25,1.25);h=u(.3,.98)
            face([(x+a-.19,y+b,z-.08),(x+a+.19,y+b+.12,z-.08),(x+a+.31,y+b+.17,z+h)],pick(['Moss','Sage','Reed','Leaf']))
    flush('West | battered parapets and stone returns')


def masonry():
    # Face-projected courses at everyday scale. Retain the existing stone albedo and roughness.
    m=A.palette[stone].copy();m.name='West | irregular coursed stone'
    A.palette[stone]=m
    tree=m.node_tree
    link=tree.links.new
    def node(name,x,y):
        a=tree.nodes.new('ShaderNode'+name);a.location=x,y;return a
    geo=node('NewGeometry',-1400,-1080)
    xyz=node('SeparateXYZ',-1170,-1080)
    link(geo.outputs['Position'],xyz.inputs[0])
    n=node('SeparateXYZ',-1170,-1310)
    link(geo.outputs['Normal'],n.inputs[0])
    # Map along the tangent of each vertical face.
    u=node('Math',-968,-1080);u.operation='MULTIPLY'
    v=node('Math',-968,-1260);v.operation='MULTIPLY'
    link(n.outputs[0],u.inputs[0]);link(xyz.outputs[1],u.inputs[1])
    link(n.outputs[1],v.inputs[0]);link(xyz.outputs[0],v.inputs[1])
    tangent=node('Math',-768,-1130);tangent.operation='SUBTRACT'
    link(u.outputs[0],tangent.inputs[0]);link(v.outputs[0],tangent.inputs[1])
    uv=node('CombineXYZ',-551,-1130)
    link(tangent.outputs[0],uv.inputs[0]);link(xyz.outputs[2],uv.inputs[1])
    brick=node('TexBrick',-340,-1130);link(uv.outputs[0],brick.inputs[0])
    for key,value in [('Color1',(.97,.95,.9,1)),('Color2',(.48,.54,.55,1)),('Mortar',(.165,.182,.172,1)),('Scale',1),('Mortar Size',.023),('Mortar Smooth',.67),('Brick Width',.85),('Row Height',.34)]:
        brick.inputs[key].default_value=value
    bs=tree.nodes.get('Principled BSDF')
    mix=node('MixRGB',0,-1030);mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.91
    link(bs.inputs['Base Color'].links[0].from_socket,mix.inputs[1])
    link(brick.outputs['Color'],mix.inputs[2]);link(mix.outputs[0],bs.inputs['Base Color'])
    bump=node('Bump',245,-1090);bump.invert=True;bump.inputs['Distance'].default_value=.055
    link(brick.outputs['Fac'],bump.inputs['Height'])
    link(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal']);link(bump.outputs[0],bs.inputs['Normal'])
    # Edge of the causeway fades into churned ground.
    ground_material=s.objects['Valley | registered hill and distant ranges'].data.materials[2]
    surface=ground_material.node_tree.nodes.get('Principled BSDF')
    if surface and surface.inputs['Base Color'].links:
        ramp=surface.inputs['Base Color'].links[0].from_node
        if ramp.type=='VALTORGB':
            for e,c in zip(ramp.color_ramp.elements,[(.093,.079,.057,1),(.31,.26,.19,1)]):e.color=c

clear()
masonry()
print('Cleared western proxy',flush=True)
relief()
main_gate()
channel()
lower()
returns()
assert len(prior)>20
s.view_layers[0].update()
print(A.counts,flush=True)
s.camera=s.objects['EXTERIOR']
s.render.resolution_x=1920;s.render.resolution_y=1080
s.render.filepath='//west/'+A.tag+'-'
bpy.ops.wm.save_as_mainfile(filepath=str(A.folder/('Whiterun-'+A.tag+'.blend')),compress=True,relative_remap=True)


