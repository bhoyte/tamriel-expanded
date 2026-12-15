"""Build the Cloud District stairs and municipal water on a local West03 derivative."""
from pathlib import Path
import sys,bpy,bmesh,math,random,json
from math import pi,sin,cos,atan2,hypot,sqrt,ceil
from mathutils import Vector
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
s=bpy.context.scene
assert Path(bpy.data.filepath).stem=='Whiterun-West03'
prior={m.name[5:]:m for m in bpy.data.materials if m.name.startswith('WR • ')}
import sky_architecture as A
from sky_architecture import box,rod,part,face,flush,frame,strip,ball,torus
import water_views
D=water_views.folder
plan=json.loads((D/'plan.json').read_text())
tag=A.tag
assert tag.startswith('Flow')
A.palette.update(prior)
city=bpy.data.collections['WR | Crown and valley West03']
bpy.data.collections.remove(A.city)
A.city=city;city.name='WR | Crown and valley '+tag
A.region=A.group(city,'08 | Survey streets and water')
A.palette['Quay']=bpy.data.materials['West | irregular coursed stone']
Q='Quay';R='Rubble';H='Flint';P='Paving';O='Blackwood';I='Iron';B='Basalt'
both=(-1,1)
T=frame(618,584,-pi/4)
def loc(x,y):return (x-y-34)*.70710678,(x+y-1202)*.70710678
rng=random.Random(651);rand=rng.uniform;pick=rng.choice
def smoothmat(name,c,d,grain,rough=.67):
    A.mat(name,c,d,grain,rough)
smoothmat('Foam','88a6ad','f8fcff',1,.4)
smoothmat('Spume','9ebabe','eef9ff',.44,.3)
smoothmat('Jade','356067','a2c4ca',.57,.18)
smoothmat('Rill','155464','53939c',.9,.22)
smoothmat('Gneiss','313639','696255',.52)
smoothmat('Flag','61584c','999080',.98)
smoothmat('Gravel','6b5b47','998065',.67)
smoothmat('Feather','2b3031','817d6b',.35)
smoothmat('Edge stone','444440','94866a',.73)
smoothmat('Carving','211f1d','564e3f',1.2)
A.mat('Embers','fa3209',shine=1.87)
A.mat('Melt','ff9926',shine=3.5)
def remove_parts(ob,condition):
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
def cut(x,y):
    u,v=loc(x,y)
    return (((x>430)&(x<585)&(y>422)&(y<518))|((abs(u)<64)&(v>-171)&(v<-6))|
            ((x>616)&(x<762)&(y>385)&(y<475))|((x>535)&(x<619)&(y>311)&(y<335)))
def remove_rocks(ob):
    # Weather02 bedrock consists of disconnected icospheres with contiguous triangles.
    # Move whole stones below the excavated ledges. Leave distant crags untouched.
    mesh=ob.data
    v=np.empty((len(mesh.vertices),3),'f4')
    mesh.vertices.foreach_get('co',v.ravel())
    indices=np.empty(len(mesh.loops),'i4');mesh.loops.foreach_get('vertex_index',indices)
    f=indices.reshape(-1,3)
    high=np.maximum.accumulate(f.max(1))
    low=np.minimum.accumulate(f.min(1)[::-1])[::-1]
    starts=np.r_[0,low[1:][low[1:]>high[:-1]]]
    assert len(starts)>10000
    a=np.minimum.reduceat(v,starts,axis=0)
    b=np.maximum.reduceat(v,starts,axis=0)
    x,y,z=((a+b)/2).T
    take=cut(x,y)|((a[:,0]<582)&(b[:,0]>551)&(a[:,1]<382)&(b[:,1]>355))
    for pts in [a,b]:
        take|=cut(pts[:,0],pts[:,1])
    mask=np.repeat(take,np.diff(np.r_[starts,len(v)]))
    v[mask,2]-=260
    mesh.vertices.foreach_set('co',v.ravel());mesh.update()
    print('Reserved channel and terraces',len(starts),sum(take),flush=True)
def spur_clearance(x,y):
    for r in lanes:
        a,b=r
        u,v=b[0]-a[0],b[1]-a[1]
        t=max(0,min(1,((x-a[0])*u+(y-a[1])*v)/(u*u+v*v)))
        if hypot(x-a[0]-t*u,y-a[1]-t*v)<4.1:return True
    return False
lanes=[(r['points'][0],r['points'][-1]) for r in plan['routes'] if r['kind']=='lane']
def setbacks():
    report=json.loads((D/'placement.json').read_text())
    assert report['revision']==plan['revision']
    selected=set(map(int,report['setbacks']))
    previous={r[0] for r in json.loads((D.parent/'west/West03-plots.json').read_text())['removed']}
    rows=json.loads((D.parent/'West03-floors.json').read_text())
    plots=A.doc['plots']
    groups={}
    for i,(x,y,*_) in enumerate(plots):
        if i in previous:continue
        tile=chr(65+min(10,max(0,int((x+200)//100))))+str(min(11,max(1,9-math.floor(y/100)))).zfill(2)
        groups.setdefault(tile,[]).append(i)
    for tile,ids in groups.items():
        if not selected.intersection(ids):continue
        ob=s.objects[tile+' • frontages']
        mesh=ob.data
        vs=np.empty((len(mesh.vertices),3),'f4')
        mesh.vertices.foreach_get('co',vs.ravel())
        # Every generated house starts with an eight-vertex foundation. Verify each
        # boundary against the ledger to remove whole houses including trim.
        starts=[]
        for idx in ids:
            x,y,z=plots[idx][:3]
            candidates=np.where(abs(vs[:-7,2]-(z-5))<.001)[0]
            found=[j for j in candidates if np.allclose(vs[j:j+4].mean(0),[x,y,z-5],atol=.001)
                    and np.allclose(vs[j+4:j+8].mean(0),[x,y,z+1.65],atol=.001)]
            assert len(found)==1,(tile,idx,found)
            starts.append(found[0])
        assert starts[0]==0 and starts==sorted(starts)
        bm=bmesh.new();bm.from_mesh(mesh)
        verts=list(bm.verts)
        doomed=[v for idx,a,b in zip(ids,starts,starts[1:]+[len(vs)]) if idx in selected for v in verts[a:b]]
        bmesh.ops.delete(bm,geom=doomed,context='VERTS')
        bm.to_mesh(mesh);bm.free()
    kept=[];lost=[]
    for row in rows:
        if row[3] in ('infill','outskirts'):
            idx=groups[row[0]].pop(0)
            assert abs(plots[idx][3]*plots[idx][4]*.792-row[1])<.2
            if idx in selected:
                lost.append([idx,*row]);continue
        kept.append(row)
    assert len(lost)==len(selected) and not any(groups.values())
    (D.parent/(tag+'-floors.json')).write_text(json.dumps(kept))
    audit=dict(removed=lost,gross_removed=round(sum(r[2]*r[3] for r in lost),1))
    for name in ['infill','outskirts','compound','public']:
        group=[r for r in kept if r[3]==name]
        audit[name]=[len(group),round(sum(r[1]*r[2] for r in group),1)]
    (D/(tag+'-plots.json')).write_text(json.dumps(audit,indent=2))
    print(audit,flush=True)
    city['route_revision']=report['revision']

setbacks()
def clear():
    for ob in list(city.all_objects):
        name=ob.name
        if name.startswith(('Upper pools','J06 • forge','H04 | Water stairs','H04 | Stair lamps')):
            bpy.data.objects.remove(ob,do_unlink=True)
        elif name.startswith('H04 | Exposed'):remove_rocks(ob)
        elif name.startswith(('H04 | Dressed','H04 | Finish')):
            def old(x,y,z):
                u,v=loc(x,y)
                return v<-70 or (abs(u)>25 and -69<v<-9 and z<171)
            remove_parts(ob,old)
        elif name.startswith('Masonry |'):
            def old(x,y,z):
                u,v=loc(x,y)
                return (597<x<622 and 305<y<378) or (x<636 and x>403 and y>420) or (202<x<246 and y>85) or (abs(u)<69 and -173<v<2 and z<182)
            remove_parts(ob,old)
        elif name.startswith(('Rock ledges','Wall dress','Tundra |','Garden trees','Shelter belts','Summit •','Cloud District •')):
            remove_parts(ob,lambda x,y,z:spur_clearance(x,y) or cut(x,y) or (410<x<623 and 398<y<495) or (600<x<777 and 365<y<487) or (445<x<521 and 162<y<299) or (201<x<260 and 160<y<423))
        elif name.startswith('Curtains •'):
            remove_parts(ob,lambda x,y,z:(448<x<519 and 221<y<258) or (452<x<547 and 485<y<560))
        elif name.startswith('G06 • sacred'):
            remove_parts(ob,lambda x,y,z: math.hypot(x-484.44,y-327.36)>37 and z<100)
    print('Clear',flush=True)

def surface():
    global grid,lo,step
    mesh=s.objects['Valley | registered hill and distant ranges'].data
    v=np.empty((len(mesh.vertices),3),'f4');mesh.vertices.foreach_get('co',v.ravel())
    width=np.count_nonzero(v[:,1]==v[0,1]);assert width**2==len(v)
    start=np.where(v[:width,0]==-200)[0][0];step=2;lo=-200
    a=v.reshape(width,width,3)[start:start+551,start:start+551]
    x,y,z=a.transpose(2,0,1);grid=z
    assert x[-1,-1]==900 and y[0,0]==-200
    u,vv=loc(x,y)
    m=np.empty(len(mesh.polygons),'i4');mesh.polygons.foreach_get('material_index',m)
    mat=m.reshape(width-1,width-1)[start:start+551,start:start+551]
    def shape(distance,height,fade=4,kind=0):
        w=np.clip(1-distance/fade,0,1)
        z[:]=z*(1-w)+height*w
        mat[distance<=0]=kind
    def rect(a,b,c,d,h,fade=4,k=0):
        shape(np.maximum.reduce([a-x,x-b,c-y,y-d]),h,fade,k)
    # Recess the basins and form solid shoulders under the landings. No water painted onto a tread.
    rect(435,553,435,487,111,3)
    rect(468,550,487,509,123,4)
    shape(np.maximum(abs(u)-33,np.maximum(-170-vv,vv+76)),126+np.clip((vv+154)*.44,0,36),6)
    rect(432,556,435,486,110,3)
    shape(np.maximum(abs(u)-57,np.maximum(-74-vv,vv+10)),149,3)
    rect(544,594,461,504,114,5)
    for r in plan['routes']:
        if r['id'].endswith('-fall'):
            for a,b in zip(r['points'],r['points'][1:]):
                X,Y,Z=a;dx,dy,dz=np.subtract(b,a)
                f=np.clip(((x-X)*dx+(y-Y)*dy)/(dx*dx+dy*dy),0,1)
                k=np.clip((11-np.hypot(x-X-dx*f,y-Y-dy*f))/5,0,1)
                z[:]=np.minimum(z,(1-k)*z+k*(Z+dz*f-4))
    # Retain tree levels and both district landings.
    rect(471,498,171,230,76.2+np.clip((y-180)/49,0,1)*22,2)
    rect(472,498,230,278,98.56,2)
    rect(472,498,377,440,98.67+21.6*np.clip((y-394)/48,0,1),3)
    rect(543,605,317,331,98+23.3*np.clip((x-548)/52,0,1),2)
    rect(606,625,317,393,121.6,4)
    rect(616,659,390,452,120+np.clip((y-401)/58,0,1)*6,5)
    rect(642,700,452,467,125.5+np.clip((x-651)/43,0,1)*19.7,3)
    rect(694,751,395,462,144.5,4)
    # Existing gate-to-market axis. Match both sides of the canal bridge.
    rect(183,236,136,147,65.81-(x-183)*.043,4,2)
    C=np.hypot(x-485,y-327)
    shape(abs(C-45.6)-4.6,96.15,1.7)
    for line in plan['routes']:
        if line['kind']!='water' or line['id'].startswith(('two','tree','spout','west-fork')) or 'fall' in line['id']:continue
        points=np.array(line['points'])[::-1]
        cy=np.interp(y,points[:,1],points[:,0])
        h=np.interp(y,points[:,1],points[:,2])
        mask=np.maximum.reduce([abs(x-cy)-line['width']/2,points[0,1]-y,y-points[-1,1]])
        shape(mask,h-1.5,1.9)
    mesh.vertices.foreach_set('co',v.ravel());mesh.polygons.foreach_set('material_index',m);mesh.update()
def height(x,y):
    a=(x-lo)/2;b=(y-lo)/2;i=int(a);j=int(b)
    f=a-i;g=b-j
    return (grid[j,i]*(1-f)+grid[j,i+1]*f)*(1-g)+(grid[j+1,i]*(1-f)+grid[j+1,i+1]*f)*g

def lamp(x,y,z,scale=1):
    rod((x,y,z-.15),(x,y,z+1.66*scale),.16*scale,I,.24*scale,9)
    rod((x,y,z+1.44*scale),(x,y,z+2.12*scale),.19*scale,I,.86*scale,12)
    rod((x,y,z+2.12*scale),(x,y,z+2.2*scale),.81*scale,'Coals',n=12)
    for j in range(7):
        dx=.38*scale*cos(j*.897);dy=.38*scale*sin(j*.897)
        rod((x+dx,y+dy,z+scale*2.2),(x+dx+.12,y+dy,z+scale*rand(2.44,3.03)),.16*scale,'Flame',.023)
def tiles(T,x,y,z,w,d,thick=1.5):
    box(*T(x,y,z-thick),w,d,thick-.04,Q,atan2(T(1,0,0)[1]-T(0,0,0)[1],T(1,0,0)[0]-T(0,0,0)[0]))
    nx=ceil(w/1.95);ny=ceil(d/1.6)
    for i in range(nx):
        for j in range(ny):
            x1=x-w/2+i*w/nx;y1=y-d/2+j*d/ny
            face([T(x1+u,y1+v,z) for u,v in [(0,0),(w/nx-.035,0),(w/nx-.035,d/ny-.035),(0,d/ny-.035)]],pick(['Flag','Flag','Flag','Flag']))
def run(key,p,q,w,n,flights,guards=True):
    x,y,z=p;xx,yy,zz=q
    length=hypot(xx-x,yy-y);ang=atan2(yy-y,xx-x)
    T=frame(x,y,ang)
    rise=(zz-z)/n
    platform=min(1.62,(length-n*.273)/(flights-1)) if flights>1 else 0
    tread=(length-platform*(flights-1))/n
    assert rise<=.18 and tread>.266 and (platform>0 or flights==1)
    pos=0;h=z
    for f in range(flights):
        a=pos;b=h
        count=n//flights
        for j in range(count):
            h+=rise
            box(*T(pos+tread/2,0,b-1.6),tread+.015,w,h-b+1.6,pick(['Flag','Flag','Flag',P]),ang)
            box(*T(pos+.048,0,h-.074),.115,w,.077,H,ang)
            pos+=tread
        end=pos if f==flights-1 else pos+platform
        if end>pos:box(*T((pos+end)*.5,0,h-2),end-pos+.02,w,2,'Flag',ang)
        for side in both:
            yy=side*(w/2+.46)
            strip(T(a,yy,b+.85),T(pos,yy,h+.85),1.07,5,Q)
            strip(T(a,yy,b+1.02),T(pos,yy,h+1.02),1.22,.21,H)
            if end>pos:
                box(*T((pos+end)*.5,yy,h-4),end-pos,1.12,4.83,Q,ang)
                box(*T((pos+end)*.5,yy,h+.83),end-pos,1.25,.2,H,ang)
            if guards and (f==flights-1 or f%3==1):
                box(*T(pos,yy,h-3),1.69,1.74,4.29,Q,ang)
                box(*T(pos,yy,h+1.29),1.95,1.91,.24,H,ang)
                lamp(*T(pos,yy,h+1.53),.92)
        if w>=15:
            for k in (-.17,.17):
                v=k*w
                rod(T(a,v,b+1.02),T(pos,v,h+1.02),.072,I)
                if end>pos:rod(T(pos,v,h+1.02),T(end,v,h+1.02),.072,I)
                for j in np.linspace(0,1,5):
                    t=a+(pos-a)*j;top=b+(h-b)*j
                    rod(T(t,v,top-.19),T(t,v,top+1),.064,I)
        pos=end
    assert abs(h-zz)<.001 and abs(length-pos)<.001
    print(key,n,'steps',round(rise,3),round(tread,3),round(platform,3),flush=True)
def streets():
    # Clear the old flat paint under the approach at the head of each terrace.
    for r in plan['routes']:
        kind=r['kind'];name=r['id']
        if kind not in ('lane','street','spine') or name in ['west','city-01','city-02','city-13']:continue
        path=np.array(r['points'])
        w=r['width']
        for a,b in zip(path,path[1:]):
            x,y=a[:2];X,Y=b[:2];dx=X-x;dy=Y-y;l=hypot(dx,dy)
            if l<.06:continue
            if 206<x<228 and 74<y<340 or 428<x<542 and y>275 or y>413 and x>424:continue
            if x>620 and y>369:continue
            if 452<x<517 and y>169:continue
            if 546<x<601 and 314<y<334:continue
            if kind=='lane':
                for sign in both:
                    t=sign*(w/2-.16)/l
                    px=x+dy*t;py=y-dx*t;qx=X+dy*t;qy=Y-dx*t
                    strip((px,py,height(px,py)+.135),(qx,qy,height(qx,qy)+.135),.24,.33,R)
            seg=max(1,ceil(w/1.95))
            def pt(x,y,t):
                xx=x+t*dy/l;yy=y-t*dx/l
                return xx,yy,height(xx,yy)+(.103 if kind=='lane' else .067)
            for i in range(seg):
                v=w*(i/seg-.5);u=v+w/seg
                face([pt(x,y,v),pt(x,y,u),pt(X,Y,u),pt(X,Y,v)],'Flag' if kind=='lane' else 'Gravel' if kind=='street' else P)
    flush('Lanes | stone margins and street surfaces')
    box(484,231,96.7,22,4,2,'Flag')
    for row in plan['stairs']:run(*row)
    # The east ledge wraps behind the mead hall. Follow the path to the forge stair.
    path=[(600,324,122),(614,324,122),(614,372,122),(625,393,122),(632,413,122.45),(643,441,125.42),(651,459,127)]
    for a,b in zip(path,path[1:]):
        strip(a,b,9,25,Q)
        strip(a,b,8.8,.4,'Flag')
    for x,y,z in path[1:]:
        rod((x,y,z-4),(x,y,z+.015),4.55,'Flag',n=20)
        for k in both:
            if y==324 and k<0:continue
            lamp(x+k*4.18,y,z,.71)
    flush('District steps | landings and side stairs')

clear()
surface()
streets()

def river(line):
    p=line['points'];w=line['width']
    for a,b in zip(p,p[1:]):
        if abs(a[2]-b[2])>15 and abs(a[1]-b[1])<16:continue
        strip(a,b,w+.4,.76,'Rill')
        dx=b[0]-a[0];dy=b[1]-a[1];L=hypot(dx,dy)
        for k in both:
            u=k*(w/2+.45)*dy/L;v=-k*(w/2+.45)*dx/L
            def bank(p,h):return p[0]+u,p[1]+v,p[2]+h
            strip(bank(a,.64),bank(b,.64),1,3,Q)
            strip(bank(a,.78),bank(b,.78),1.12,.24,H)
def foam(x,y,z,w):
    for i in range(390):
        a=rand(-pi,pi);r=rand(.05,1.1)**1.5*w*.83
        X=x+cos(a)*r;Y=y+sin(a)*r
        radius=rand(.06,.47)*(1.18-r/w)
        ball(X,Y,z+rand(.025,.18),radius*1.66,radius,radius*.49,pick(['Spume','Foam','Foam','Jade']),6)
    for i in range(235):
        a=rand(-pi,pi);r=rand(0,w*.48)
        t=rand(.045,.285)
        ball(x+r*cos(a),y+r*sin(a),z+rand(.25,1.05)*w*.24,t,t,.87*t,'Spume',6)
def falls(points,w,splash=True):
    # Connected, uneven rock channels with ballistic curtains, filaments and splash at the foot.
    for j,(p,q) in enumerate(zip(points,points[1:])):
        x,y,z=p;X,Y,Z=q
        dx=X-x;dy=Y-y;h=z-Z;run=hypot(dx,dy)
        vx=-dy/run;vy=dx/run
        steep=h>run*.8
        for i in range(-1,55):
            center=i/54-.5
            shift=rand(-.09,.09) if i>=0 else -.17
            size=rand(.007,.035) if i>=0 else .518
            material=pick(['Spume','Spume','Spume','Foam','Jade']) if steep else pick(['Jade','Rill','Jade','Spume'])
            freq=rand(3,11);phase=rand(0,6)
            def pair(t):
                u=t if steep else t+.014*sin(t*8)
                v=t*t if steep else t
                cx=x+dx*u;cy=y+dy*u;cz=z-h*v
                d=sin(pi*t)
                offset=(shift*w*.76+sin(freq*t+phase)*.36)*d
                lateral=(center+.05*d*sin(t*6+phase)) if i>=0 else 0
                spread=size*(.86+.61*d*cos(phase+t*9))
                return [(cx+vx*w*(lateral+sign*spread)+dx/run*offset,
                         cy+vy*w*(lateral+sign*spread)+dy/run*offset,
                         cz+offset+(.035 if i>=0 else -.1)+rand(-.055,.055)) for sign in both]
            a=pair(0);n=max(12,round(math.dist(p,q)/.72))
            for k in range(n):
                b=pair((k+1)/n)
                face([a[0],b[0],b[1],a[1]],material if i>=0 else 'Jade')
                a=b
        if j<len(points)-2:
            ball(X,Y,Z-.33,w*.57,w*.57,.47,'Jade')
            for i in range(90):
                cx=X+rand(-.43,.43)*w;cy=Y+rand(-.43,.43)*w
                ball(cx,cy,Z+.07,rand(.14,.48),rand(.1,.39),rand(.05,.3),pick(['Spume','Jade']))
        if steep:
            for i in range(270):
                t=rand(.09,1);side=rand(-.55,.55);r=rand(.021,.11)
                ball(x+dx*t+vx*w*side+rand(-.46,.46),y+dy*t+vy*w*side+rand(-.46,.46),z-h*t*t,r,r,rand(.07,.39),'Spume',4)
    if splash:foam(*points[-1],w)
def arch(x,y,z,r):
    box(x,y,z-6,2*r,.41,6,'Charcoal')
    rod((x,y-.22,z),(x,y+.72,z),r,'Charcoal',n=24)
    for j in range(17):
        a=j*pi/17;b=(j+.98)*pi/17
        part([(x+cos(t)*s,v,z+sin(t)*s) for v in (y-.44,y+.35) for t,s in [(a,r),(a,r+.75),(b,r+.75),(b,r)]],A.cube,pick([R,'Flag',H]))
    for sign in both:box(x+sign*(r+.375),y,z-7,.75,1.1,7,R)
def channels():
    for line in plan['routes']:
        if line['id'].startswith(('market-rill','rill','west-race')):river(line)
    torus(485,327,97.35,50.6,10,.8,'Rill',124)
    for r in (40.4,50.95):
        for i in range(128):
            t=(i+.5)*pi/64
            if min(abs(cos(t)),abs(sin(t)))<.152:continue
            if abs(sin(t))>.84 and 14<abs(r*cos(t))<26:continue
            box(485+cos(t)*r,327+sin(t)*r,96,1.28,r*pi/64+.05,2.98,Q,t)
            box(485+cos(t)*r,327+sin(t)*r,98.89,1.44,r*pi/64,.31,H,t)
    for x,y,ang in [(485,282,pi/2),(485,372,pi/2),(439.5,327,0),(530.5,327,0)]:
        box(x,y,98.42,17,13,.53,'Flag',ang)
        T=frame(x,y,ang)
        for k in both:
            box(*T(0,k*6.3,98.92),15,.51,.75,Q,ang)
            for j in (-7,7):lamp(*T(j,k*6.3,99.69),.73)
    # A shallow arch above the market, crossed by the Wind District wall.
    for x in [450,519]:
        box(x,240,62,12,12,53,Q)
        box(x,240,114,13,13,1.04,H)
        lamp(x,240,115,1.5)
    for x in (465,505):
        box(x,240,102,19,10,9,Q)
        for y in (234,246):box(x,y,110,20,1,1.56,R)
        for k in both:box(x+k*5.4,240,93,2.7,10,18,Q)
        falls([(x,436,117.94),(x,430,98.84)],7.1)
        box(x,174,73.26,8,6,.84,'Rill')
        box(x,170,73,10,1,3.6,Q)
    # Keep the entrance road on a deck across the lower millrace.
    falls([(216,261,99.32),(216,251,75.1)],12)
    for x,y,h,w in [(217,141.4,64.31,12),(217,187,69.8,7),(216,284,101.4,6.8),(224,338,103.1,6.8),(250,399,111.8,7)]:
        if y==141.4:
            strip((204,y,64.97),(230,y,63.94),w,1.12,'Flag')
        else:box(x,y,h-1,25,w,1,'Flag')
        for k in both:
            strip((x-12,y+k*w/2,h+1.2),(x+12,y+k*w/2,h+(.3 if y==141.4 else 1.2)),.72,1.4,Q)
            for j in (-11,11):lamp(x+j,y+k*w/2,h+.79,.59)
    flush('Races | west canal, tree ring and twin market channels')

def cliff(x,y,z,w,d,h):
    # Rough shelf with a sheared top and ledges, rooted below surrounding terrain.
    n=13;N=9
    phase=rand(-.4,.3)
    verts=[];faces=[]
    for j in range(N):
        k=j/(N-1)
        t=(1-.37*k**6+.16*sin(k*5+phase))
        for i in range(n):
            a=i*math.tau/n+phase+.12*k
            r=t*rand(.88,1.08)
            verts.append((x+w*(cos(a)*r+.13*k),y+d*(sin(a)*r+.09*k),z-h+h*(k+.064*sin(a*2+phase)+.041*cos(a)+rand(-.035,.035))))
    for j in range(N-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n
            faces.extend([(a,b,b+n),(a,b+n,a+n)])
    faces.append(tuple(range(n*(N-1),n*N)))
    part(verts,faces,'Cliff')

def terraces():
    # At the first basin the causeway separates two lobes. Three outlets discharge below the traverse.
    box(493.5,460.5,110,115,51,7.91,'Water')
    for x in (435,552):
        box(x,460.5,104,4,54,18 if x<540 else 12,Q)
        box(x,460.5,121.95 if x<540 else 115.9,4.54,54,.42,H)
    for x,w in [(448,25),(472.8,6.6),(497.2,6.6),(530.5,43)]:
        box(x,434.2,100,w,2.6,20.8,Q)
        box(x,434.2,120.7,w,2.92,.46,H)
    for x in (465,505):
        for sign in both:box(x+sign*4.46,433.9,95,1.32,5.4,26,Q)
        for y in [446,451,456,461,466,471,476]:
            ball(x+rand(-7,7),y,117.955,rand(.4,1.6),.19,.027,'Jade')
    box(485,454.5,105,21,25,15.48,Q)
    tiles(frame(485,454.5),0,0,121,21.2,25)
    for x in [474.3,495.7]:
        box(x,455,113,1.2,30,8.71,Q)
        box(x,455,121.71,1.4,30,.25,H)
        for y in (442,468):lamp(x,y,121.96,1.21)
    # Support each flight from below, leave its entire tread face exposed.
    for a,b,w in [((485,467,120.65),(485,486.5,131.25),17),
                  ((493,495,131.28),(521,495,146.28),17.8),
                  ((532,497,146.2),(559.8,524.8,167.5),17.85)]:
        strip(a,b,w,39,Q)
    for x,y,w,d,h in [(485,495,16.1,17.0,131.6),(529,495,16.1,17.1,146.6)]:
        box(x,y,103,w,d,h-103-.4,Q)
        tiles(frame(x,y),0,0,h,w,d)
    for p,q,h in [((476,486),(476,504),131.6),((476,504),(493,504),131.6),((521,486),(538,486),146.6),((538,486),(539,492),146.6)]:
        strip((*p,h+.9),(*q,h+.9),1.13,3.8,Q)
        strip((*p,h+1.1),(*q,h+1.1),1.38,.29,H)
        lamp(*q,h+1.1,1.22)
    # Reconcile the square turn with the diagonal rise, without changing the survey azimuth.
    face([(521,487,146.59),(539,487,146.59),(539,492,146.59),(526,505,146.59),(521,504,146.59)],'Flag')
    for x in [501,514,526]:
        box(x,487.5,107,13.1,3.7,24.22,Q)
        arch(x,485.48,127.3,2.54)
        falls([(x,485.03,128),(x,481.82,117.91)],4.64)
        for k in both:
            box(x+k*5.72,485.54,109,1.32,1.8,21.74,B)
    # Two fills beside the 45 degree bridge, separated by the original deck.
    for side in both:
        box(*T(32.5*side,-42,148),42,64,9.14,'Water',-pi/4)
        for pos in (54,):
            box(*T(pos*side,-42,133),4,67,35.46,Q,-pi/4)
            box(*T(pos*side,-42,168.42),4.2,67,.47,H,-pi/4)
        # A waterside service stair with intermediate landings.
        run('basin',T(43*side,-69,168.13),T(43*side,-46,157.6),9,60,4,False)
        box(*T(43*side,-42,148),10,8,9.6,'Flag',-pi/4)
        box(*T(32*side,-10,145),44,2.6,23.72,Q,-pi/4)
        for t in [19,46]:
            x,y,_=T(t*side,-11.88,0)
            box(*T(t*side,-11.61,158),4.35,.85,5.2,B,-pi/4)
            box(*T(t*side,-11.91,163),5.8,1.47,.66,H,-pi/4)
            for k in both:box(*T(t*side+k*2.25,-11.72,156.9),.59,.97,6.2,R,-pi/4)
            falls([(x,y,161.95),(x-2.91,y-2.91,157.14)],3.26)
        for j in range(47):
            v=-67+j*1.29
            for k in both:
                rod(T(11.23*side,v,168.21),T(11.23*side,v+k*1.28,170),.104,O)
        for j in range(7):
            v=-70+j*10
            box(*T(12*side,v,151),2.25,2.21,15.3,Q,-pi/4)
        # Raised wall and palisade with water openings.
        for a,b in [(10,22),(29,39),(46,58)]:
            box(*T(side*(a+b)/2,-75,121),b-a,6,47,Q,-pi/4)
        for a in [25.5,42.5]:
            box(*T(side*a,-75,121),7.03,6,29,Q,-pi/4)
            box(*T(side*a,-75,158.2),7.03,6,10,Q,-pi/4)
        box(*T(34*side,-75,167.5),49,6.45,1.08,H,-pi/4)
        for j in range(37):
            x=side*(13.5+j*1.18)
            rod(T(x,-75,168.34),T(x,-75,rand(174.2,176.4)),.55,O,.065,6)
        for h in (170,173):box(*T(side*35,-75.6,h),43,.29,.42,O,-pi/4)
        for v in (-74,-15):
            lamp(*T(53*side,v,168.89),1.51)
        for v in [-65,-51,-37,-23,-9]:
            box(*T(12.15*side,v,153),3.4,3.4,12.8,Q,-pi/4)
    tiles(T,0,-77.2,167.88,18.6,11,6)
    strip(T(0,-83.05,167.86),T(0,-82.42,167.86),18.6,5,H)
    # A shallow threshold apron meets the raised sill.
    strip(T(0,-13,167.91),T(0,-7.1,168.72),16,1.1,'Flag')
    flush('Cloud | millponds, switchback seats and high court')
    # Buttresses around the three chutes. Keep the left landing visible.
    for side in both:
        for j in range(44):
            u=rand(21,84)*side;v=rand(-131,-77)
            x,y,z=T(u,v,0)
            if 459<x<588 and y<524 or x<558 and y<504:continue
            h=rand(9,28);top=163+min(0,(v+77)*.76)+rand(-4,2)
            cliff(x,y,top,h*.46,h*.52,h+16)
    for x,y,z,w,d,h in [(455,498,138,17,20,39),(457,518,145,18,20,38),(476,527,145,20,15,42),
            (506,517,141,17,10,28),(549,498,141,7,8,34),(566,485,133,5,5,32),(588,480,136,8,8,42),
            (604,469,139,15,16,36),(566,467,118,6,6,36),(595,495,158,10,8,47)]:
        cliff(x,y,z,w,d,h)
    # Dressed rock and coarse scree connect the two outlets to the natural apron.
    for i in range(23):
        x=550+i*2.76;y=rand(429,451)
        cliff(x,y,rand(119,126),rand(3.4,8),rand(4,10),24)
    for i in range(18):
        x=554+i*2.5;y=rand(411,431)
        cliff(x,y,rand(112,119),rand(3,9),rand(3.7,9),19)
    for i in range(10):cliff(583+i*2.9,rand(455,468),rand(125,135),rand(4,9),8,29)
    # Rock falls turn against the bedrock where they leave the high pond.
    for line in plan['routes']:
        if line['id'].endswith('-fall'):
            p=line['points']
            for j,(a,b) in enumerate(zip(p,p[1:])):
                x,y,z=a;X,Y,Z=b
                L=hypot(X-x,Y-y)
                if L>12 and z-Z<L*.7:
                    strip((x,y,z-.45),(X,Y,Z-.53),9.6,19,'Cliff')
                    for k in both:
                        dx=k*(Y-y)/L;dy=-k*(X-x)/L
                        for t in np.linspace(0,1,10):
                            px=x+t*(X-x)+dx*5;py=y+t*(Y-y)+dy*5;h=z+t*(Z-z)
                            cliff(px,py,h+rand(.48,2.6),2.72,2.58,15)
                for t in np.linspace(.08,.9,7):
                    px=x+t*(X-x);py=y+t*(Y-y);h=z+t*(Z-z)
                    if line['id']=='west-fall':
                        if py>500:cliff(px-1.1,py+6,h-1.9,7,7.5,30)
                        else:cliff(px-5,py+6,h-3,7,6,27)
                    else:cliff(px+4,py+5,h-3.27,6.5,6.5,32)
            falls(p,6.72)
    falls(next(r['points'] for r in plan['routes'] if r['id']=='west-fork'),5.8,False)
    # Wet seams, small chipped ledges and grasses give the rock faces a human scale.
    for j in range(1100):
        x=rand(452,608);y=rand(451,528)
        if 475<x<540 and 482<y<505 or abs(x-y-34)<21 or x<553 and y<487:continue
        z=height(x,y)
        if z<115:continue
        r=rand(.26,1.6)
        ball(x,y,z-.18,r*1.35,r,r*.85,pick(['Cliff',R,'Grey']),7)
    flush('Cloud | cascades, rock spurs and impact foam')
channels()
terraces()


def forge():
    # Original relief. Local +Y points uphill into the crag. The head sits above the surveyed hearth.
    T=frame(730,441,-.52)
    def body(rings,m,n=22):
        vs=[];fs=[]
        for j,(x,y,z,w,d) in enumerate(rings):
            for i in range(n):
                a=i*math.tau/n
                vs.append(T(x+w*cos(a),y+d*sin(a),z))
                if j:
                    p=(j-1)*n+i;q=(j-1)*n+(i+1)%n
                    fs.append((p,q,q+n,p+n))
        fs.extend([tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))])
        part(vs,fs,m)
    def feather(p,q,width,depth,m):
        a=Vector(p);b=Vector(q);axis=(b-a).normalized()
        w=Vector((axis.z,0,-axis.x)).normalized();d=axis.cross(w)
        v=[];f=[]
        for j,(t,k) in enumerate(((0,.35),(.16,.86),(.42,1),(.81,.66),(1,.055))):
            for i in range(8):
                angle=i*pi/4
                x,y,z=a+(b-a)*t+w*cos(angle)*width*k+d*sin(angle)*depth*k
                v.append(T(x,y,z))
                if j:
                    k0=(j-1)*8+i;k1=(j-1)*8+(i+1)%8
                    f.append((k0,k1,k1+8,k0+8))
        part(v,f,m)
        rod(T(*[p[0],p[1]-depth*.44,p[2]]),T(*[q[0],q[1]-.15,q[2]]),.21,'Edge stone',.06)
    # Raised setts, retaining rock and recessed hearth. Open the NW landing.
    for i in range(44):
        j=rand(-50,50);v=rand(9,37)
        x,y,z=T(j,v,0)
        cliff(x,y,rand(156,172),rand(7,18),rand(8,15),rand(27,42))
    for side in both:
        for j in range(12):
            x,y,_=T(side*rand(36,52),rand(-16,3),0)
            if side<0 and y>446:continue
            cliff(x,y,rand(144,154),10,12,34)
    for x,y,z,w,d,h in [(704,389,146,19,10,38),(722,384,146,17,16,39),(741,391,149,16,11,29),
                        (676,411,128,19,14,30),(667,423,135,14,17,23),(682,422,143,13,16,32),
                        (751,404,146,13,13,38),(744,388,143,14,10,26)]:
        cliff(x,y,z,w,d,h)
    tiles(frame(723,427),0,0,146.7,58,66,36)
    tiles(frame(704,458),0,0,146.7,20,12,29)
    for j in range(38):
        y=397+j*1.4
        cliff(693+rand(-4,2),y,rand(144,147.8),rand(5,12),rand(5,12),rand(28,41))
    for i in range(12):
        x=654+i*3.5
        cliff(x,451,124+(x-648)*.41,6.1,5.5,22)
    for x,y in [(695,397),(708,393),(723,391),(737,392),(752,395),(754,410),(756,428)]:
        cliff(x,y,rand(145,148.6),rand(8,12),rand(8,13),43)
    for x,y in [(618,378),(627,402),(638,431),(645,445)]:
        for j in range(9):
            cliff(x-rand(7,15),y+rand(-7,7),rand(115,121),rand(4,9),rand(4,8),26)
    for j in range(4):
        x,y,_=T(-18+j*11,-31,0)
        if x>699 and y>397:lamp(x,y,146.7,1)
    for x,y in [(698,447),(699,405),(744,398),(747,418)]:lamp(x,y,146.7,1.3)
    x,y,_=719.3,427.8,0
    rod((x,y,143),(x,y,147.85),12.3,B,n=48)
    torus(x,y,147.85,12.2,2.62,1.4,Q,48)
    torus(x,y,149.25,12.28,2.83,.45,'Edge stone',48)
    torus(x,y,148.3,12.51,.5,.31,I,48)
    rod((x,y,147.35),(x,y,149.15),9.67,'Embers',n=48)
    for i in range(410):
        a=rand(0,math.tau);r=9.4*sqrt(rng.random())
        px=x+r*cos(a);py=y+r*sin(a)
        ball(px,py,149.17,rand(.28,1.16),rand(.26,.97),rand(.08,.37),pick(['Embers','Embers',B,B,'Melt']))
    for i in range(45):
        a=rand(0,math.tau);r=rand(2,8.45)
        rod((x+r*cos(a),y+r*sin(a),149.25),(x+r*cos(a)+.3,y+r*sin(a),149.45+rand(.21,1.53)),.37,'Melt',.014)
    flush('Skyforge | raised hearth and paved ledge')
    # Deep carved wings, shingled remiges and an undercut neck.
    for sign in both:
        p=lambda u,v,z:T(sign*u,v,z)
        for i in range(13):
            t=i/12
            feather((sign*(6+5*t),3,174-7*t),(sign*(25+17*t),5-10*t,148+7*t),5.2,4.4,'Gneiss')
        for j in range(3):
            for i in range(13-j*2):
                t=i/(12-j*2);u=8+j*5
                feather((sign*(u+6*t),-1-j*.65,174-j*4-7*t),
                        (sign*(u+17+12*t),-4-j*1.42,146+j*3+5*t),2.9-j*.29,1.94,pick(['Edge stone','Feather','Feather']))
        feather((sign*7,-2.5,170),(sign*18,-2,180),3,2.6,'Edge stone')
        feather((sign*17,-2,179),(sign*41,-6,151),4.2,3.12,'Feather')
        for j in range(6):
            a=17+j*3.2
            feather((sign*a,-4.16,180-j*3.75),(sign*(a+4),-6.84,166-j*3.1),2.26,1.16,'Edge stone')
        for j in range(5):
            feather((sign*(4+j*1.05),-2.8,165),(sign*(9+j*1.56),-10,147.3),2.12,2.5,'Feather')
    body([(0,1,149,9,5),(0,0,157,9.4,5.4),(0,-1,168,9.6,7.4),(0,-3.6,176,7.5,6.1),(0,-7.4,181,6.05,6.07)],'Feather')
    for j in range(4):
        for i in range(-4,5):
            u=i*1.62
            feather((u,-8.1+abs(i)*.82-j*.88,163+j*4.53),(u*.95,-9.7+abs(i)*.99-j*.67,155+j*4.66+abs(i)*.65),1.44,1.02,'Edge stone' if (i+j)%4==0 else 'Feather')
    body([(0,-8,176,4,5),(0,-10,179,6,7),(0,-10.4,183,6.4,7.7),(0,-10,186.5,5.4,7),(0,-9,188.5,3.1,4.5),(0,-9,189.2,.34,1)],'Edge stone')
    for k in both:
        rod(T(k*5.94,-13,183.1),T(k*4.2,-17.3,182.2),.97,'Carving',.63)
        rod(T(k*5.87,-12,184.35),T(k*4.4,-17.4,183.25),1.08,'Feather',.48)
        rod(T(k*5.63,-14.2,182.65),T(k*6.2,-14.3,182.7),1.15,'Carving',n=12)
        rod(T(k*6.15,-14.2,182.65),T(k*6.38,-14.3,182.7),.7,'Gold',n=14)
        rod(T(k*6.36,-14.2,182.65),T(k*6.46,-14.3,182.7),.39,'Charcoal',n=10)
        for j in range(5):feather((k*5.34,-10+j,185),(k*(6+j*.45),-12+j*1.26,175.3-j*.62),1.17,1,'Feather')
    body([(0,-22.35,175.3,.16,.22),(0,-22.33,177.9,1.45,1.04),(0,-20,180.4,2.55,3.92),(0,-17.8,182.1,3.14,5.22),(0,-15.4,183.41,2.96,3.1),(0,-15,184,.72,1.51)],'Carving')
    for k in both:
        rod(T(k*1.6,-16,183.7),T(k*1.2,-21.64,181.36),.32,'Edge stone',.24)
        rod(T(k*1.2,-21.64,181.36),T(k*.34,-22.7,176),.24,'Edge stone',.06)
    rod(T(0,-12.36,178.4),T(0,-19.11,177.15),2.5,'Feather',.56)
    flush('Skyforge | eagle and mantle')
    data=bpy.data.lights.new('Hearth light','POINT')
    data.energy=5450;data.color=(1,.192,.024);data.shadow_soft_size=4
    ob=bpy.data.objects.new('Hearth light',data);A.region.objects.link(ob);ob.location=(x,y,151.2)
forge()
s.camera=s.objects['SWITCHBACK'];s.render.filepath='//water/'+tag+'-'
s.render.resolution_x=1920;s.render.resolution_y=1080
s.view_layers[0].update()
print(A.counts,flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(A.folder/('Whiterun-'+tag+'.blend')),compress=True,relative_remap=True)

