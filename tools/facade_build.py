"""Build a local derivative of Street05 with measured entries and independent timber bays."""
from pathlib import Path
import sys,math,random,json,bpy,bmesh
import numpy as np
from math import pi,sin,cos,sqrt,ceil,hypot,atan2
from mathutils import Vector
s=bpy.context.scene
assert Path(bpy.data.filepath).stem=='Whiterun-Street05'
sys.path.insert(0,str(Path(__file__).resolve().parent))
import facade_views
prior={m.name[5:]:m for m in bpy.data.materials if m.name.startswith('WR • ')}
import sky_architecture as A
from sky_architecture import box,frame,rod,part,face,flush,strip,ball
from facade_survey import original
D=A.folder;F=D/'facade';tag=A.tag
assert tag.startswith('Craft')
bpy.data.collections.remove(A.city)
city=A.city=bpy.data.collections['WR | Crown and valley Street05']
city.name='WR | Crown and valley '+tag
A.palette.update(prior)
registry=json.loads((D/'street/Street05-index.json').read_text())
assert registry['revision']==city['route_revision']
home=json.loads((F/'candidates.json').read_text())
index={r['object']:r for r in registry['objects']}
for o in original(s):bpy.data.objects.remove(o,do_unlink=True)
for name,x,*_ in A.doc['landmarks']:
    bpy.data.objects.remove(s.objects[name+' | '+str(round(x))+' east'],do_unlink=True)
for key,item in index.items():
    if item['kind'] in ('frontage','compound','stoop','workshop'):bpy.data.objects.remove(s.objects[key],do_unlink=True)
def group(k):return bpy.data.collections[k+' | Street set']
def save(key,**kw):
    if key not in index:
        index[key]=dict(tile=key[:3],object=key,kind='compound')
        registry['objects'].append(index[key])
    item=index[key];item.update(kw)
    ob=flush(key,group(item['tile']))
    assert ob.name==key
    ob['street_tile']=item['tile'];ob['role']=item['kind']
    for k,v in kw.items():
        if isinstance(v,(str,float,int)):ob[k]=v
def clear_talus():
    mesh=next(o.data for o in city.all_objects if o.name.startswith('H04 | Exposed'))
    v=np.empty((len(mesh.vertices),3),'f4');mesh.vertices.foreach_get('co',v.ravel())
    idx=np.empty(len(mesh.loops),'i4');mesh.loops.foreach_get('vertex_index',idx)
    f=idx.reshape(-1,3);low=np.minimum.accumulate(f.min(1)[::-1])[::-1];high=np.maximum.accumulate(f.max(1))
    starts=np.r_[0,low[1:][low[1:]>high[:-1]]]
    a=np.minimum.reduceat(v,starts,axis=0);b=np.maximum.reduceat(v,starts,axis=0)
    take=(a[:,0]<587)&(b[:,0]>578)&(a[:,1]<409)&(b[:,1]>398)&(b[:,2]>114)
    remove=np.flatnonzero(np.repeat(take,np.diff(np.r_[starts,len(v)])))
    bm=bmesh.new();bm.from_mesh(mesh);bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.verts[int(i)] for i in remove],context='VERTS')
    bm.to_mesh(mesh);bm.free()
    print('Summit stones trimmed',sum(take),flush=True)
    mesh.update()
clear_talus()
# A board-length grain aligned to the local timber axis is built in geometry.
for name,a,b,f in [('Pine tar','1b1b17','534537',2),('Weathered','392f25','978365',2.3),
 ('Heartwood','33251b','89603c',3),('Silver','594f3e','ada58a',3.8),('Oiled','433422','996c44',3.3),
 ('Fallow plaster','786249','c7ae83',.74),('Chalk','867762','d5c5a6',.62),('Smoke','4d473d','998e73',.86),
 ('Lichen','494128','a58340',3.6),('Shingle','775225','d0ad5a',3.1),('Hay','88612e','e0c474',2.7),
 ('Ochre shake','654924','ad853e',2),('Peat','393422','876a3c',2.9),('Iron blue','2f3637','706d5d',2.35),
 ('Worn block','41403d','979181',1.23),('Deep block','383630','77715e',1.52),('Clay block','544637','a38e75',1.87),
 ('Cool pane','111718','465053',3.5),('Black glass','080909','28221c',5),('Soot','11110e','2c241b',2.1)]:
    A.mat(name,a,b,f)
A.mat('Horn','b88453',shine=.29)
A.mat('Hearth','ffac45',shine=2.45)
rng=random.Random(943);rnd=rng.uniform;pick=rng.choice
tar='Pine tar';oak='Weathered';wood='Heartwood';metal='Iron';stone='Worn block';both=(-1,1)
stones=[stone,stone,'Deep block','Clay block','Cut stone'];gold=['Lichen','Ochre shake','Shingle','Shingle','Hay']
def yaw(T):
    a,b,_=T(0,0,0);x,y,_=T(1,0,0)
    return atan2(y-b,x-a)
def turn(T,x,y,r=0):return frame(*T(x,y,0)[:2],yaw(T)+r)
def B(T,x,y,z,w,d,t,m):box(*T(x,y,z),w,d,t,m,yaw(T))
def beam(T,p,q,r,m=tar,n=5):rod(T(*p),T(*q),r,m,n=n)
def panel(T,x,y,z,w,h,m):B(T,x,y,z,w,.087,h,m)
def diamond(T,x,y,z,w,h,r,m):
    for i in both:
        for j in both:beam(T,(x,y,z+i*h),(x+j*w,y,z),r,m,4)
def lamp(T,x,v,z):
    B(T,x,v,z,.21,.21,.34,'Hearth')
    for j in [0,.32]:B(T,x,v,z+j,.32,.32,.055,metal)
    for i in both:
        for j in both:B(T,x+.105*i,v+.105*j,z,.025,.025,.34,tar)
    rod(T(x,v,z+.38),T(x,v,z+.57),.245,metal,.053,4)
    beam(T,(x,v,z+.57),(x,v,z+.82),.026,metal)
    beam(T,(x,v,z+.82),(x,v+.49,z+.82),.05,tar)
def masonry(T,x,y,b,w,h,d=.26,unit=.79):
    courses=max(1,round(h/.35))
    B(T,x,y+d*.42,b,w,d,h-.03,'Ashlar')
    for j in range(courses):
        u=-w/2
        while u<w/2-.001:
            a=min(w/2-u,unit*(.49 if j%2 and u==-w/2 else rnd(.71,1.4)))
            if w/2-u-a<.24:a=w/2-u
            B(T,x+u+a*.5,y+rnd(-.035,.035),b+j*h/courses,a-.018,d,h/courses-.017,pick(stones))
            u+=a
def post(T,x,y,z,h,r=.165):
    B(T,x,y,z,2*r,2*r,h,tar)
    B(T,x,y-r,z,r*1.27,.036,h,oak)
    for t in [.08,h-.19]:B(T,x,y,z+t,2*r+.059,2*r+.065,.117,wood)
def leaf(T,x,b,w=1.24,hero=False):
    B(T,x,-.055,b,w+.28,.18,2.28,'Soot')
    for i in range(8):panel(T,x+(i-3.5)*w/8,-.163,b+.021,w/8-.012,2.085,pick([wood,'Oiled',oak]))
    for i in both:
        post(T,x+i*(w*.5+.1),-.113,b,2.3,.107)
        if hero:
            for j in range(3):
                u=x+i*w*.24;z=b+.38+j*.666
                panel(T,u,-.231,z-.268,w*.43,.547,tar)
                diamond(T,u,-.301,z,w*.196,.251,.031,'Silver')
                beam(T,(u,-.315,z),(u,-.365,z),.065,'Gold',8)
        else:beam(T,(x+i*w*.45,-.25,b+1.62),(x,-.25,b+2.03),.053)
    for z in (.17,1.95) if not hero else (.07,.705,1.365,2.03):
        B(T,x,-.247,b+z,w,.067,.069,metal)
        for i in both:beam(T,(x+i*w*.39,-.28,b+z+.034),(x+i*w*.39,-.31,b+z+.034),.03,'Gold')
    B(T,x,-.132,b+2.12,w+.55,.34,.21,tar)
    B(T,x,-.137,b+2.32,w+.65,.36,.061,oak)
    beam(T,(x+.24,-.29,b+1.01),(x+.24,-.406,b+1.01),.068,'Gold',7)
def light(T,x,b,w,h,style,detail):
    # Recessed horn lights, boarded hatches, paired pointed heads and shutters.
    panel(T,x,-.042,b,w+.14,h+.12,tar)
    if style==0:
        for j in range(4):panel(T,x+(j-1.5)*w/4,-.121,b+.05,w/4-.016,h,pick([oak,wood,'Patina']))
        for j in [.16,h-.12]:B(T,x,-.179,b+j,w,.07,.074,tar)
        beam(T,(x-w*.39,-.2,b+.18),(x+w*.39,-.2,b+h-.12),.044)
    else:
        n=2 if style==1 else 1
        for j in range(n):
            u=x+j*w/n-w/2+w/n/2
            hh=h if style!=1 else h*.78
            m=pick(['Black glass','Cool pane','Black glass','Cool pane','Horn'])
            if m=='Horn' and abs(T(u,0,b)[0])%3<2.2:m='Black glass'
            panel(T,u,-.119,b+.055,w/n-.067,hh,m)
            if style==1:
                face([T(u+k*w*.23,-.169,b+hh+.039) for k in both]+[T(u,-.169,b+h+.1)],m)
                for k in both:beam(T,(u+k*w*.24,-.18,b+hh+.05),(u,-.18,b+h+.13),.047,wood)
            if style==2 or detail and style==1:
                for z in (.29,.75):diamond(T,u,-.173,b+hh*z+.046,w/n*.39,hh*.236,.022,oak)
            else:
                B(T,u,-.166,b+.06,.052,.043,hh,oak)
                B(T,u,-.163,b+hh*.51,w/n,.055,.057,oak)
        if style==3:
            for k in both:
                B(T,x+k*w*.74,-.038,b,w*.315,.112,h+.11,'Patina')
                for a in (.14,h-.11):panel(T,x+k*w*.74,-.109,b+a,w*.32,.078,wood)
    B(T,x,-.114,b-.072,w+.35,.32,.12,oak)
    if detail:
        B(T,x,-.14,b+h+.095,w+.32,.37,.106,tar)
        for k in both:B(T,x+k*(w*.5+.048),-.09,b,.077,.23,h+.15,wood)
def ridge(T,w,d,b,t,m,grade=0):
    # Scalloped shingles follow each roof pitch. Larger roofs use courses in distant areas.
    for side in both:
        half=w*.5
        def P(u,v,lift=0):return T(side*half*(1-v),u,b+t*v+lift)
        face([P(-d/2,0),P(d/2,0),P(d/2,1),P(-d/2,1)],m)
        if grade>0:
            n=max(4,round(hypot(half,t)/(.34 if grade==2 else .66)))
            cols=round(d/(.30 if grade==2 else .63))
            for j in range(n):
                rod(P(-d/2,j/n,.027),P(d/2,j/n,.027),.046,tar,n=4)
                for k in range(cols):
                    u=(k/cols-.5)*d;step=d/cols;u+=step*.5 if j%2 else 0
                    v=j/n;v2=(j+1.06)/n
                    lift=.106+rnd(-.016,.022)
                    face([P(u+step*x,level,h) for x,level,h in [(0,v2,.038),(.008,v+.19/n,lift),(.22,v+.035/n,lift),(.63,v,lift),(.984,v+.13/n,lift),(1,v2,.038)]],pick(gold if m in gold else [m,m,'Iron blue','Peat']))
        else:
            for i in range(1,7):rod(P(-d/2,i/7,.04),P(d/2,i/7,.04),.052,m,n=4)
        rod(P(-d/2,0),P(d/2,0),.205 if grade else .143,tar,n=6)
        for sign in both:
            y=sign*d*.5
            tip=.51 if grade else .33
            R=.21 if grade else .12
            beam(T,(side*half,y,b-.12),(-side*tip,y+sign*.35,b+t+tip*t/half),R,tar,6)
            beam(T,(side*half,y+sign*.135,b),(-side*tip,y+sign*.48,b+t+tip*t/half+.12),R*.58,oak,6)
            if grade:
                beam(T,(side*half,y,b+.19),(0,y+sign*.36,b+t+.28),.083,'Silver')
                for j in range(1,max(2,int(t*1.36))):
                    v=j/int(t*1.36)
                    beam(T,(side*half*(1-v),y+sign*(.16+.35*v),b+t*v),(side*half*(1-v),y+sign*(.31+.35*v),b+t*v),.047,'Trim',6)
    beam(T,(0,-d/2,b+t+.08),(0,d/2,b+t+.08),.2,tar,7)
    for sign in both:
        beam(T,(0,sign*d/2,b+t+.06),(0,sign*(d/2+.77),b+t+.49),.186,wood,6)
def gable(T,w,b,h,deep=False):
    face([T(-w/2,0,b),T(w/2,0,b),T(0,0,b+h)],wood)
    n=max(5,round(w/(.38 if deep else 1.07)))
    for i in range(n):
        u=(i+.5)*w/n-w/2
        panel(T,u,-.036,b,w/n-.015,h*(1-2*(abs(u)+w/n*.5)/w)+.07,pick([oak,wood,oak,'Silver']))
    B(T,0,-.13,b,w,.27,.21,tar)
    for j in (-1,0,1):B(T,w*.19*j,-.105,b,.18,.23,h*(1-abs(j)*.38),tar)
    if deep:
        for i in both:
            beam(T,(i*w*.39,-.183,b+.12),(0,-.183,b+h*.73),.122)
            B(T,0,-.132,b+h*.4,w*.59,.26,.21,tar)
        diamond(T,0,-.28,b+h*.374,w*.137,h*.25,.075,'Oiled')


def stoop(T,e):
    b=e['sill'];l=e['depth']
    v0=min(.64,l*.54)
    B(T,0,-v0/2,b-1.47,1.75,v0+.009,1.47,stone)
    lo,mid,hi=e['edge']
    # Splay the outer stones to meet the measured cross slope at the toe.
    for j in range(3):
        u=-.848+j*.564
        def toe(x):return mid+min(1,abs(x)/.53)*((lo if x<0 else hi)-mid)+.033
        n=max(1,ceil((b-min(toe(u),toe(u+.566)))/.17))
        n=min(n,max(1,int((l-v0)/.269)))
        for k in range(n):
            pts=[]
            for dz in [-1.32,0]:
                for x,v in [(u,0),(u+.566,0),(u+.566,1),(u,1)]:
                    q=(k+v)/n
                    slope=(k+.76*v)/n if n>1 else q
                    if k==n-1 and v==1:slope=1
                    pts.append(T(x,-v0-(l-v0)*q,b+(toe(x)-b)*slope+dz))
            part(pts,A.cube,pick(stones))
def select_entries():
    # Resolve landing conflicts before mesh generation. Old foundation anchors stay fixed.
    overrides={'lot-318':2,'lot-433':1}  # alternate toes on less severe cross grades
    reserved=[]
    for r in sorted(home,key=lambda h:len(h['choices'])):
        if r['id']=='lot-084':
            r['choices']=[dict(x=583.115,y=404.555,a=-1.133,offset=0,face=0,depth=1.63,sill=116.72,foot=116.57,edge=[116.53,116.56,116.61])]
        for j,e in enumerate(r['choices']):
            if r['id']=='lot-424':e['depth']=1.31  # shorter apron beside garden edge
            if r['id'] in overrides and j!=overrides[r['id']]:continue
            T=frame(e['x'],e['y'],e['a'])
            p=np.array([T(i,-v,0)[:2] for i in [-.68,0,.68] for v in [.19,e['depth']*.5,e['depth']-.1]])
            if any(np.min(np.linalg.norm(q[:,None,:]-p,axis=2))<.42 for q in reserved if abs(q[0,0]-p[0,0])<5 and abs(q[0,1]-p[0,1])<5):continue
            break
        else:raise ValueError(r["id"]+" needs a clear landing")
        r['entry']=e;r['option']=j
        reserved.append(p)
select_entries()
def house(r):
    idx=int(r['id'][4:]);rng.seed(839+idx)
    x,y=r['centre'];w=r['width'];d=r['depth'];b=r['grade']
    e=r['entry'];T=frame(x,y,r['angle']);U=frame(e['x'],e['y'],e['a'])
    close=r['inner'] and (105<y<186 or idx%4==0)
    top=r['crest']
    # Lower wall plates, steepen slopes, keep ridge heights and axes.
    n=r['levels']
    h=max(e['sill']+2.92,min(b+n*2.87+.53,top-w*.63))
    base=min(e['sill']-.28,b+.47)
    mat=pick(['Fallow plaster','Smoke','Chalk',oak,wood,oak])
    rm=pick(['Moss','Shake','Reed','Lichen','Peat','Ochre shake'])
    B(T,0,0,b-8,w,d,base-b+8.14,'Ashlar')
    B(T,0,0,base,w,d,h-base,mat)
    B(T,0,0,base-.34,w+.105,d+.1,.53,'Deep block')
    B(T,0,0,h-.22,w+.25,d+.26,.3,tar)
    ridge(T,w+.93,d+1.12,h,top-h,rm,0)
    for k in range(4):
        span=w if not k%2 else d
        length=d if not k%2 else w
        L=turn(T,0,0,k*pi/2);L=turn(L,0,-length*.5)
        if k%2==0:gable(L,w,h,top-h,close)
        for side in both:B(L,side*(span/2-.109),-.047,base-.32,.224,.24,h-base+.32,tar)
        levels=max(1,round((h-base)/3.14))
        mode=pick([0,1,1,2,3,3])
        for floor in range(levels):
            f=base+(h-base)*floor/levels
            height=(h-base)/levels
            if floor:
                B(L,0,-.041,f-.1,span,.245,.235,tar)
                if close:B(L,0,-.088,f+.12,span,.187,.068,oak)
            bays=max(2,int(span/pick([2.55,3.2,3.55])))
            for i in range(bays):
                u=span*((i+.5)/bays-.5)
                if k==e['face'] and abs(e['offset']-u)<1.91 and f+.5<e['sill']+2.71:continue
                if i!=0 and (close or k%2):
                    p=u-span*.5/bays
                    if k!=e['face'] or abs(p-e['offset'])>1.25:
                        B(L,p,-.033,f,.172,.22,height,tar)
                        if close:beam(L,(p,-.137,f+height-.96),(p+.97,-.137,f+height-.08),.102)
                if (i+floor+idx+k)%6==0 or height<2.14:continue
                style=(mode if floor else pick([0,2,3,1]))
                light(L,u,f+.82,1.16 if style==1 else .92,min(height-1.12,1.4 if style in [1,3] else 1.07),style,close)
    if idx%5!=0:
        u=pick([-.23,.19])*w
        B(T,u,.19*d,h,.8,.9,top-h+.43,'Ashlar')
        B(T,u,.19*d,top+.37,1.08,1.14,.22,stone)
        B(T,u,.19*d,top+.59,.54,.51,.043,'Soot')
    leaf(U,0,e['sill'],1.12,close)
    stoop(U,e)
    if e['depth']>1 and h-e['sill']>2.9:
        for k in both:beam(U,(k*.82,-.11,e['sill']+2.13),(k*.82,-.88,e['sill']+2.52),.078)
        strip(U(0,-1.04,e['sill']+2.49),U(0,.009,e['sill']+2.96),2.22,.124,rm)
        if close:lamp(U,1.06,-.36,e['sill']+1.43)
    key=r['tile']+' / '+r['id']
    save(key,apron=1,old_apron=r['old_apron'],entry=e,option=r['option'],crest=top,levels=n)
for row in home:house(row)
print('Homes finished',sum(A.counts.values()),flush=True)
import facade_bays as bays
bays.decorate(globals())
def hall(r,T,w,d,b,crest,m,kind):
    # The long roof owns the original ridge. Smaller side halls and dormers step down to the street.
    hero=r in [1,2,5,6,7,14]
    plate=b+min(10.9,(crest-b)*.32)
    if r==7:plate=b+5.82
    if r==6:plate=b+7.52
    if kind=='small':plate=b+4.73
    rise=crest-plate
    B(T,0,0,b-14,w,d,14.67,'Deep block')
    B(T,0,0,b+.54,w,d,plate-b-.54,oak)
    ridge(T,w+2.15,d+2.54,plate,rise,m,1 if hero else 0)
    for k in range(4):
        span=w if not k%2 else d
        length=d if not k%2 else w
        R=turn(T,0,0,k*pi/2);R=turn(R,0,-length/2)
        if not k%2:
            # Trusses, recessed darker boards and small lights break up the upper gable.
            gable(R,w,plate,rise,True)
            for j in range(1,ceil(rise/3.35)):
                t=j*3.35
                B(R,0,-.22,plate+t,w*(1-t/rise),.39,.32,tar)
                if w*(1-t/rise)>6 and j%2:
                    for u in [-1.06,1.06]:
                        light(turn(R,0,-.23),u,plate+t-1.92,1.33,1.47,1,True)
            for side in both:
                beam(R,(side*w*.49,-.25,plate+.05),(0,-.25,crest),.31,tar)
                beam(R,(side*w*.45,-.25,plate+.05),(0,-.25,crest-1.29),.155,'Silver')
        n=max(4,round(span/3.67))
        masonry(R,0,-.097,b-1.54,span,2.3,.26,1.06)
        count=max(1,round((plate-b-.66)/3.35))
        for fl in range(count):
            z=b+.7+fl*(plate-b-.7)/count
            h=(plate-b-.7)/count
            B(R,0,-.17,z,span,.36,.27,tar)
            for j in range(n):
                x=(j+.5)*span/n-span/2
                u=x-span/n*.5
                if fl==0:post(R,u,-.15,z,plate-z,.168)
                if abs(x)<2.18 and not k%2 and fl==0:continue
                if fl==count-1 or j%3==0:
                    for i in both:beam(R,(x+i*.31,-.23,z+h-.06),(x+i*span/n*.49,-.23,z+h-1.24),.125)
                if (j+fl+r)%5==0:
                    for i in range(5):panel(R,x+(i-2)*.47,-.096,z+.39,.436,h-.59,wood)
                    continue
                light(turn(R,0,-.086),x,z+.74,1.5 if fl else 1.16,min(1.52,h-1.07),1 if fl else (3 if j%2 else 2),True)
        B(R,0,-.26,plate-.27,span+.37,.56,.37,wood)
        if k%2 and kind!='small':
            if r in [1,2,5,6,7,14]:continue
            # Short dormers let light reach the upper rooms, with a few blank roof bays.
            for j in range(max(1,round(d/13))):
                u=((j+.5)/max(1,round(d/13))-.5)*d
                if r==1 and abs(u)<7 or j%4==3:continue
                V=turn(R,u,1.49)
                B(V,0,1.81,plate,4.36,3.85,3.31,wood)
                gable(V,4.38,plate+3.26,3.08,True)
                light(turn(V,0,-.12),0,plate+.58,1.94,1.92,1,True)
                ridge(turn(V,0,2.23),5.7,6.13,plate+3.26,3.31,m,1 if hero else 0)
    if hero:
        bays.roof_rooms(T,w,d,plate,rise,r,m)
        for j in both:
            V=turn(T,0,j*d*.5,pi if j==1 else 0)
            bays.gable_end(V,w,plate,rise,r,m)
    # Deep framing at the head and foot of each hall, with carved raised ridge ends.
    for k in both:
        beam(T,(0,d*.5*k,crest),(0,(d*.5+2.04)*k,crest+.5),.346,wood)
        beam(T,(0,(d*.5+2)*k,crest+.48),(0,(d*.5+2.52)*k,crest+1.84),.299,tar)
        beam(T,(0,(d*.5+2.52)*k,crest+1.84),(0,(d*.5+3.26)*k,crest+1.51),.253,oak)
    for k in [-1,1] if d>45 else [1]:
        B(T,w*.18,k*.24*d,plate,1.37,1.56,.78*rise,'Deep block')
        B(T,w*.18,k*.24*d,plate+.78*rise,1.69,1.82,.39,stone)


def porch(T,w,d,b,rise,entry=0):
    # Scaled posts, plank seams, split shutters, pinned braces and an individual inner leaf.
    z=b+3.41
    B(T,0,d*.5,b-3,w,d,3.29,'Ashlar')
    B(T,0,d*.5,b+.24,w,d,z-b-.24,tar)
    for j in range(ceil(w/.236)):
        u=((j+.5)/ceil(w/.236)-.5)*w
        panel(T,u,-.048,b+.16,w/ceil(w/.236)-.012,3.17,pick([oak,'Silver',wood]))
    leaf(turn(T,0,-.145),entry,b,1.66,True)
    for i in both:
        u=i*(w/2-.16)
        post(T,u,-.34,b,3.53,.231)
        post(T,i*1.44,-.27,b,3.37,.173)
        lamp(T,i*1.38,-.69,b+1.64)
        beam(T,(u,-.54,z-1.18),(u-i*1.11,-.54,z-.08),.15)
        light(turn(T,0,-.14),i*w*.315,b+.88,1.27,1.39,1,True)
        for j in range(4):B(T,u,-.35,b+j*.17,.62,.72,.163,pick(stones))
    B(T,0,-.34,z-.32,w+.67,.47,.38,wood)
    gable(turn(T,0,-.23),w,z,rise,True)
    for j in range(13):diamond(T,(j-6)*w/14,-.592,z-.131,w*.033,.127,.021,'Silver')
    ridge(turn(T,0,d*.5-.01),w+1.43,d+2.82,z,rise+.88,'Shingle',2)
    for k in both:
        beam(T,(k*(w/2+.58),-1.42,z),(0,-1.49,z+rise+.76),.126,'Silver')
def lean(T,span,d,z,rise):
    # Lower sheltered walk. Diamond-pattern tiles and braced weathered posts.
    strip(T(0,-d,z),T(0,0,z+rise),span,.21,tar)
    nc=max(2,round(span/.31));nr=max(2,round(hypot(d,rise)/.39))
    for j in range(nr):
        def p(u,v,dz):return T(u,-d+d*v,z+rise*v+dz)
        for i in range(nc):
            a=(i-nc*.5+.5*(j%2))*span/nc
            face([p(a+f*span/nc,(j+u)/nr,h) for f,u,h in [(0,1.06,.035),(.01,.19,.091),(.48,0,.12),(.99,.19,.09),(1,1.06,.04)]],pick(gold))
    B(T,0,-d,z-.27,span+.17,.31,.29,wood)
    n=5 if span==15.4 else round(span/3.55)  # keep central smith entry open
    for j in range(n+1):
        u=(j-n*.5)*(span-.42)/n
        beam(T,(u,-d,z+.11),(u,0,z+rise+.11),.131,oak)
        post(T,u,.61-d,z-3.97,3.94)
        for k in both:beam(T,(u,.61-d,z-1.16),(u+k*.87,.61-d,z-.26),.115)
        B(T,u,.61-d,z-5.89,.51,.54,3.08,'Deep block')
def landmark(i,r):
    name,x,y,b,w,d,a,top=r
    if i==16:b=67
    small='Shack' in name
    crest=b+min(top-b-2,56 if i in [13,14] else 25 if small else 43)
    w*=.82 if small else .67;d*=.83
    T=frame(x,y,math.radians(a));m='Iron blue' if i in (13,14,16) else pick(gold)
    hall(i,T,w,d,b,crest,m,'small' if small else 'main')
    if i in (13,14):
        # Transverse nave, as in the earlier massing.
        V=turn(T,0,0,pi/2)
        B(V,0,0,b-6,w*.54,d*1.08,16.58,wood)
        ridge(V,w*.54+1.32,d*1.08+1.27,b+10.49,crest-b-12,m)
        for j in both:
            U=turn(V,0,j*d*.54,0 if j<0 else pi)
            gable(U,w*.54,b+10.52,crest-b-12,True)
            for k in range(-2,3):light(U,k*2.18,b+2.33,1.62,4.75,1,True)
        rod(T(0,0,crest-2),T(0,0,crest+7.86),.57,'Gold',.16)
    if i in [2,5,8,9,10,11,12,13,14,15,16]:
        # Keep projected roof wings within the previous compound margins.
        for sign in both:
            if i in (13,14) and sign<0:continue
            V=turn(T,sign*(w/2+1.9),0,sign*pi/2)
            size=min(10,w*.39)
            B(V,0,3.38,b-5,size,6.76,10.16,wood)
            gable(V,size,b+5.14,size*.66,True)
            ridge(turn(V,0,3.45),size+1.43,8.97,b+5.14,size*.69,m,1)
            for k in both:light(V,k*size*.265,b+1.67,1.43,1.73,1,True)
        if i in [2,5,10,14]:
            sign=1 if i==2 else -1
            L=turn(T,0,d*.5*sign,pi if sign==1 else 0)
            lean(L,w*.87,3.08,b+3.46,2.64)
            leaf(turn(L,0,-.226),0,b+.32,1.58,True)
    key=next((k for k in index if k.endswith('Compound '+str(i)+' bays')),None)
    if not key:
        t=chr(65+int((x+200)//100))+str(9-math.floor(y/100)).zfill(2)
        key=t+' / Compound '+str(i)+' bays'
    save(key,xy=[x,y],use=name,crest=round(crest,3),axis=a)
    if i==7:
        U=turn(T,0,d/2+.47,pi)
        porch(U,7.33,3.38,70.75,5.05)
        for side in both:
            V=turn(U,side*7.27,.62)
            lean(V,6.41,1.85,74.12,1.63)
            masonry(V,0,-.42,68.07,6.4,2.86,.87)
        B(U,0,-.92,67.27,4.52,1.85,3.47,'Deep block')
        for j in range(13):
            q=70.75-(j+1)*2.22/13
            B(U,0,-2.01-j*.338,67.4,3.74,.351,q-67.4,pick(stones))
            B(U,0,-2.17-j*.338,q-.065,3.78,.114,.068,oak)
        B(U,0,-6.414,67.4,3.91,.42,.964,stone)
        for k in both:
            masonry(U,k*3.73,-2.08,68,3.8,2.34,.28)
            for j in range(5):
                B(U,k*(2.19+j*.77),-1.26,68,.73,1.46,2.36,pick(stones))
                for l in range(14):ball(*U(k*(2.19+j*.77)+rnd(-.39,.39),rnd(-1.76,-.65),70.42),.18,.19,rnd(.15,.53),pick(['Sage','Leaf','Tip']))
        save('F08 / Breezehome threshold')
    if i==6:
        U=frame(259,118,pi)
        lean(turn(U,0,2.64),15.4,5.38,69.26,2.28)
        # A swept gable rises out of the continuous work canopy.
        porch(turn(U,0,1.8),6.45,5.81,66.48,6.08)
        B(U,0,-.21,63.7,7.68,4.09,1.6,'Deep block')
        B(U,0,1.38,64,2.96,.89,2.48,stone)
        for j in range(7):B(U,0,.78-.316*j,64,2.87,.322,2.48-(j+1)*.17,pick(stones))
        B(U,0,-3.42,62.81,11.65,5.72,2.48,'Ashlar')
        for j in range(5):B(U,0,-6.45-.377*j,63.23,3.73,.38,2.06-(j+1)*.138,stone)
        for side in both:
            masonry(U,side*4.29,-4.53,64.27,2.53,1.71,1.41)
            B(U,side*4.29,-4.53,65.96,2.16,1.09,.073,'Rill')
            for j in range(4):
                for k in range(7):beam(U,(side*4.7+(k-3)*.213,-3.41,65.44+j*.21),(side*4.7+(k-3)*.213,-1.9,65.44+j*.21),.102,'Bark')
        for j in [-1,1]:
            for k in [-1,1]:B(U,2.35+j*1.09,-3.57+k*.417,65.26,.17,.17,1.01,tar)
        for j in range(5):B(U,2.35,-3.57+(j-2)*.211,66.25,2.66,.2,.097,oak)
        save('E08 / Fuel and covered workbench')
for j,r in enumerate(A.doc['landmarks']):landmark(j,r)
print('Buildings',sum(A.counts.values()),flush=True)


# Return both exposed ends of the inn shelf into the slope. Build the footing down
# to the original ground, with a coping, buttresses and loose talus below.
for x0,y0,x1,y1 in [(512.1,134.85,519.1,134.85),(512.3,163.34,518.7,163.34),(518.35,163.2,518.35,169.4),(517.7,129.44,517.7,134.73)]:
    L=hypot(x1-x0,y1-y0)
    T=frame((x0+x1)/2,(y0+y1)/2,atan2(y1-y0,x1-x0))
    if y0>160:T=turn(T,0,0,pi)
    masonry(T,0,0,76.22,L,7.64,.59,1.03)
    B(T,0,0,83.85,L+.19,.95,.27,stone)
    for i in both:
        B(T,i*L*.42,-.39,76.39,.67,.59,7.77,'Deep block')
        B(T,i*L*.42,-.39,84.11,.94,.91,.38,stone)
save('H08 / Inn returns',xy=[516,135],use='Retaining walls')
# Dress harsh road cuts with staggered stone rows, a seat over the footings and
# mineral pockets. Keep the lane surface and the water reservation intact.
with np.load(D/'water/reserve.npz') as g:mask=g['reserved'];ox,oy=g['origin']
ground=s.objects['Valley | registered hill and distant ranges']
def grade(x,y):
    ok,p,_,_=ground.ray_cast((x,y,360),(0,0,-1),distance=580)
    return float(p.z)
# Turn the final arcade bay into the cut. Only flush paving enters the lane margin.
# The raised courses sit beyond the road reserve, following its stepped boundary.
axis=np.array(json.loads((D/'water/plan.json').read_text())['routes'][0]['points'])
def shoulder(x,dy):
    y=float(np.interp(x,*axis.T))+dy
    return x,y,grade(x,y)
saved=rng.getstate()
rng.seed(1842)
for i in range(37):
    x=429.5+i*.322
    for j in range(9):
        d=5.62+.367*j
        pts=[]
        for dz in [-.34,.162+rnd(-.008,.008)]:
            for dx,dy in [(0,0),(.314,0),(.314,.359),(0,.359)]:
                a,b,c=shoulder(x+dx,d+dy)
                pts.append((a,b,c+dz))
        part(pts,A.cube,pick(stones))
V=frame(429.58,131.59,pi/2)
masonry(V,0,0,74.33,5.46,5.79,.27,.86)
masonry(V,1.71,.03,80.12,3.18,4.18,.29,.87)
B(V,0,-.14,79.91,5.57,.41,.28,tar)
for k in [-1,1]:
    post(V,k*2.39,-.24,75.01,5.08,.147)
    beam(V,(k*2.39,-.24,78.41),(k*1.21,-.28,79.99),.156,wood)
lamp(V,-1.81,-.27,77.12)
# A slatted vent recessed into the end of the covered store.
B(V,-.28,-.18,76.55,1.78,.1,1.66,tar)
for i in range(8):
    B(V,-.28,-.24,76.61+.197*i,1.62,.14,.084,oak)
for side in both:
    B(V,-.28,-.26,77.33+side*.87,2.04,.26,.163,wood)
    B(V,-.28+side*.91,-.27,76.53,.125,.18,1.63,wood)
for i in range(10):
    x=429.93+.81*i
    a,b,c=shoulder(x,8.93)
    if any(mask[round(b+dy)-oy,round(a+dx)-ox] for dx in [-.57,0,.57] for dy in [-.47,0,.47]):continue
    T=frame(a,b,atan2(shoulder(x+.42,8.93)[1]-shoulder(x-.42,8.93)[1],.84))
    L=math.dist(shoulder(x+.41,8.93)[:2],shoulder(x-.41,8.93)[:2])
    masonry(T,0,0,c-1.2,L+.04,2.03,.43,.69)
    B(T,0,0,c+.83,L+.02,.63,.154,'Pale cobble')
    for j in range(9):
        ball(*T(rnd(-.45,.45),.48,c+.89),.26,.28,rnd(.16,.47),pick(['Sage','Leaf','Tip']))
rng.setstate(saved)
for name,points in [('G08 / West market bank',[(445,144),(446,151),(449,158),(451,165),(455,169)]),
     ('F08 / South wall',[(359,119),(371,116),(382,115),(393,114),(404,113)]),
     ('E08 / Smith lane',[(248,123),(249,130),(253,132)]),
     ('G08 / East market bank',[(507,157),(508,163),(509,168),(510,172)])]:
    for p,q in zip(points,points[1:]):
        n=round(math.dist(p,q)/1.23)
        for j in range(n):
            a=(j+.5)/n;x,y=np.array(p)*(1-a)+np.array(q)*a
            if mask[round(y)-oy,round(x)-ox] or (x>504 and abs(y-159.94)<1.95):continue
            z=grade(x,y)
            B(frame(x,y,atan2(q[1]-p[1],q[0]-p[0])),0,0,z-1.17,math.dist(p,q)/n+.003,.83,1.54,pick(stones))
            for k in range(18):
                u=x+rnd(-1.12,1.12);v=y+rnd(-.88,.88)
                if mask[round(v)-oy,round(u)-ox] or (u>504 and abs(v-159.94)<1.95):continue
                zz=grade(u,v)
                ball(u,v,zz+.026,rnd(.17,.44),rnd(.14,.38),rnd(.13,.42),pick(stones+['Sage','Tip','Leaf']))
                for l in range(4):
                    rod((u,v,zz-.03),(u+rnd(-.22,.22),v+rnd(-.21,.21),zz+rnd(.23,.63)),.023,pick(['Fields','Sage','Reed']),.002,3)
    if A.V:save(name,xy=list(points[0]),use='Roadside edging')
# The elevated approach around the south side had no supporting edge.
route=next(r for r in json.loads((D/'water/plan.json').read_text())['routes'] if r['id']=='city-09')
section=[p for p in route['points'] if 506<p[0]<523 and 119<p[1]<139]
with np.load(D/'street/ground.npz') as f:
    g=f['height'];xx,yy=f['origin']
if section:
    for (x,y),(u,v) in zip(section,section[1:]):
        if hypot(u-x,v-y)>2.4:continue
        a=atan2(v-y,u-x);H=float(g[round(y)-yy,round(x)-xx]);K=float(g[round(v)-yy,round(u)-xx])
        T=frame(x,y,a)
        strip((x,y,H+.076),(u,v,K+.076),4.29,9,'Ashlar')
        L=hypot(u-x,v-y)
        if y>128:
            for i in both:
                strip(T(0,i*2,H+.47),T(L,i*2,K+.47),.47,8.1,stone)
                strip(T(0,i*2,H+.62),T(L,i*2,K+.62),.55,.164,'Pale cobble')
if A.V:save('H08 / Raised lane footing',xy=[514,129],use='Supporting edge')
sun=s.objects['Raking daylight']
sun.rotation_euler=Vector((.56,-.88,-1.07)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=4.97;sun.data.angle=.13
s.view_settings.exposure=.48
s.camera=s.objects['PORCH']
s.render.filepath='//facade/'+tag+'-'
city['coverage']='Exterior reconstruction. No verified capacity or interior routes.'
s.view_layers[0].update()
(D/'street'/(tag+'-index.json')).write_text(json.dumps(registry,indent=1))
bpy.ops.wm.save_as_mainfile(filepath=str(D/('Whiterun-'+tag+'.blend')),compress=True,relative_remap=True)

