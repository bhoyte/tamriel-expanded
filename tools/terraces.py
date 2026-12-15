"""Proposed streets and buildings, tested in plan against a registered local survey."""
from pathlib import Path
import json
import math
import numpy as np
import cv2
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import gaussian_filter
from city_survey import reference
from check_study import ROOT,load

DEST=ROOT/'pipeline'/'urban'
DEST.mkdir(parents=True,exist_ok=True)
case=load('urban_plan')['terrace_test']
survey,terrain=reference()
P=survey['points']
# Centre lines are authored from landmark order and wall-cap positions.
boundary=[[185,142],[182,76],[209,51],[275,11],[306,-12],[341,-9],[395,-34],[465,-54],[508,-55],[533,-31],[581,14],[595,86],[616,160],[635,222],[683,232],[714,235],[744,270],[775,303],[779,397],[779,459],[779,491],[749,538],[795,600],[813,627],[798,659],[710,761],[671,781],[639,766],[591,726],[545,680],[519,620],[534,558],[470,526],[418,489],[354,488],[290,492],[250,486],[229,458],[207,389],[187,329],[181,282],[197,215]]
divider=[[191,252],[223,253],[277,258],[322,252],[378,242],[409,237],[432,242],[484,238],[563,231],[635,222]]
upper=[[534,558],[581,507],[620,490],[683,490],[710,507],[749,538]]
outskirts=[[-114,7],[-114,-136],[-4,-197],[130,-234],[255,-231],[332,-142],[367,-94],[324,-50],[253,-36],[202,10],[134,36],[79,29],[11,9]]
# Water traces are hypotheses between survey points. Breaks show untraced reaches.
streams=[
 [[552,594],[541,561],[546,537],[518,513],[501,488],[492,462]],
 [[632,560],[628,519],[584,502],[547,475],[492,462]],
 [[465,454],[465,435],[465,400],[465,365],[447,349],[441,327],[447,302],[464,283],[474,277],[474,238],[469,191],[469,176]],
 [[504,454],[504,434],[504,401],[504,365],[521,353],[528,313],[504,281],[495,275],[495,234],[500,181]],
 [[253,444],[231,418],[220,374],[214,335],[218,289],[216,267],[217,254],[218,246],[216,208],[217,161],[217,114],[207,88]],
 [[149,258],[115,257],[91,256],[58,248],[38,230],[4,214],[-19,213]],
 [[360,-17],[353,-62],[372,-107],[419,-125],[495,-127],[551,-106]],
 [[518,-43],[521,-80],[551,-106],[605,-123],[699,-127]]]
basins=[(492,462,110,39),(558,565,37,32),(605,521,35,32)]
# Each monument keeps its game pivot. New building envelopes leave a protected court.
# width, depth, local angle, public name
sizes={
 'gate_lodge_n':(15,25,0,'North lodge'),'gate_lodge_s':(15,25,0,'South lodge'),
 'smith':(28,23,0,'Warmaiden’s'),'breeze':(21,18,16,'Breezehome'),
 'inn':(28,40,-4,'The Bannered Mare'),'barracks':(25,33,0,'Guard barracks'),
 'shops_w':(30,21,30,'Market shops'),'shops_e':(29,19,29,'East shops'),
 'temple':(44,43,45,'Temple of Kynareth'),'hall_dead':(32,29,0,'Hall of the Dead'),
 'companions':(41,77,-1,'Jorrvaskr'),'skyforge':(26,28,42,'Skyforge'),
 'hall':(94,127,-45,'Dragonsreach'),'stable':(32,28,40,'Stables')}
# WR house types and their associated lots are fixed before fitting new frontages.
def box(x,y,w,d,a):
    t=math.radians(a)
    c,s=math.cos(t),math.sin(t)
    return np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*[w*.5,d*.5]@np.array([[c,s],[-s,c]])+[x,y]
preserve=[]
for key,(w,d,a,title) in sizes.items():
    preserve.append([title,box(*P[key][:2],w,d,a).round(2).tolist()])
for n,x,y,z,a,b in survey['groups']['homes']:
    if (n.startswith(('WRHouseWind','WRHouseGrey','WRHouseShack','WRMarketStand')) or n=='WRHouse02') and x<850:
        w,d=(7,4) if 'Market' in n else (14,12) if 'Shack' in n else (24,21)
        preserve.append([n,box(x,y,w,d,a).round(2).tolist()])
# Streets ordered by growth stage. Areas along the axial ascent stay free of infill.
routes=[]
def lane(width,*pts,kind='lane'):
    routes.append([kind,width,list(pts)])
lane(9,(182,142),(217,142),(257,141),(294,137),(332,130),(363,127),(397,126),(439,135),(477,143),(501,133),(528,133),kind='trade')
lane(8,(477,143),(484,172),(484,222),(484,282),kind='stair')
lane(7,(484,282),(460,291),(448,312),(449,344),(465,361),(484,370),(507,360),(519,343),(520,310),(504,291),(484,282),kind='court')
lane(8,(484,370),(486,409),(486,452),(489,479),(515,498),(546,511),(566,530),(593,558),(628,596),kind='stair')
lane(6,(273,139),(272,181),(277,218),(277,258),(278,275),(291,298),(292,330),(271,363),(277,391),(274,397),kind='stair')
lane(7,(245,142),(245,122),(240,90),(250,65),(278,53),(317,56),(357,58),(401,69),(429,103),(477,143))
lane(6,(217,142),(224,164),(214,165),(211,202),(228,221),(258,222),(277,218),(319,209),(356,216),(399,218),(441,205),(460,184),(484,172))
lane(6,(294,137),(288,161),(300,185),(319,209))
lane(6,(363,127),(352,161),(359,188),(356,216))
lane(5,(399,218),(393,193),(394,156),(397,126),(386,94),(401,69))
lane(5,(272,181),(288,161),(312,151),(352,161),(394,156),(424,159),(441,169),(460,184))
lane(6,(294,137),(291,95),(317,56),(327,16),(365,10),(396,23),(401,69))
lane(5,(250,65),(286,27),(327,16))
lane(5,(357,58),(352,85),(363,127))
lane(5,(327,16),(369,-5),(410,-12),(460,-25),(505,-19),(535,8),(555,45),(574,77),(584,125),(577,159),(553,193),(518,192),(484,172))
lane(5,(401,69),(442,54),(469,43),(519,43),(555,45))
lane(6,(484,142),(474,110),(469,84),(469,43),(460,-25))
lane(5,(528,133),(536,98),(547,78),(555,45))
lane(4,(396,23),(437,10),(460,-25))
lane(4,(519,43),(505,12),(505,-19))
lane(5,(518,192),(513,164),(528,133))
lane(5,(553,193),(576,202),(599,188),(577,159))
lane(6,(291,298),(306,278),(348,270),(394,264),(424,268),(460,291))
lane(6,(292,330),(338,344),(373,338),(405,331),(448,312))
lane(5,(271,363),(304,377),(345,382),(373,370),(405,331))
lane(6,(277,391),(275,420),(298,443),(328,436),(346,426),(375,427),(391,401),(395,359),(449,344))
lane(4,(348,270),(355,305),(338,344),(345,382),(346,426))
lane(5,(375,427),(409,441),(420,421))
lane(4,(278,275),(251,270),(226,289),(239,332),(271,363))
lane(6,(519,343),(548,362),(584,359),(605,332),(628,324),kind='stair')
lane(5,(520,310),(535,297),(569,270),(599,251),(605,291),(605,332))
lane(5,(548,362),(545,395),(565,422),(595,427),(616,409),(615,376),(605,332))
lane(5,(615,376),(653,378),(677,405),(687,422),(722,425),(751,400),(760,351),(747,310),(710,276),(670,263),(635,253),(599,251))
lane(4,(677,405),(690,348),(693,310),(710,276))
lane(4,(693,310),(747,310))
lane(4,(690,348),(718,333),(754,334))
lane(4,(616,409),(630,455),(656,461),(687,422))
lane(4,(687,422),(718,451),(751,400))
# Extramural receiving yard and connected approach. No new gate through the wall.
lane(8,*[p[:2] for p in survey['approach']],kind='approach')
lane(8,tuple(survey['approach'][0][:2]),(111,-76),(164,-88),(213,-91),(272,-94),(336,-110),kind='trade')
lane(6,(111,-76),(121,-46),(148,-21),(144,10),(172,5),(196,-19),(224,-47),(213,-91))
lane(5,(148,-21),(168,-56),(164,-88),(153,-125),(161,-153))
lane(5,(111,-76),(90,-105),(121,-129),(153,-125),(204,-132),(253,-143),(297,-132),(310,-95),(277,-66),(224,-47))
lane(5,(168,-56),(198,-54),(224,-47))
lane(5,(213,-91),(204,-132),(207,-156))
lane(5,(272,-94),(253,-143))
lane(5,(90,-105),(64,-79),tuple(survey['approach'][0][:2]))
lane(5,(121,-46),(83,-39),tuple(survey['approach'][0][:2]))

lane(7,tuple(survey['approach'][0][:2]),(32,-82),(-19,-93),(-76,-79),(-108,-84),kind='trade')
lane(5,(32,-82),(42,-127),(80,-156),(110,-177),(161,-193),(209,-185),(253,-143))
lane(5,(42,-127),(64,-79))
lane(5,(110,-177),(121,-129))
lane(5,(161,-193),(161,-153))
lane(5,(209,-185),(207,-156))
lane(5,(-76,-79),(-60,-122),(-19,-142),(42,-127))
lane(5,(-19,-93),(-19,-142),(8,-172),(80,-156))
lane(6,(-76,-79),(-66,-32),(-38,-21),(14,-32),tuple(survey['approach'][0][:2]))
lane(5,(-19,-93),(-38,-21))
lane(5,(14,-32),(32,-82))
lane(5,(121,-46),(105,-30),(101,-25))
lane(5,(245,122),(258,108))
lane(4,(317,56),(319,86))
lane(5,(391,401),(403,413),(419,412))
lane(4,(375,427),(372,443))
lane(5,(718,333),(715,355))
lane(4,(395,359),(403,378))
lane(4,(253,-143),(244,-185),(209,-185))
lane(4,(121,-129),(110,-103),(111,-76))
lane(4,(429,103),(442,117),(439,135))
lane(4,(410,-12),(422,14),(451,32),(469,43))
lane(4,(535,8),(541,26),(519,43))
lane(4,(584,125),(568,99),(547,78))
lane(4,(373,338),(382,302),(394,264))
lane(4,(584,359),(571,396),(565,422))
lane(4,(595,427),(596,459),(630,455))
# Natural ground and proposed terrace levels are evaluated separately.
# Interpolate design spot heights through the civic platforms and principal streets.
spots=np.array([
 [180,140,70],[225,90,70],[260,110,70],[310,135,71],[321,185,82],[385,135,75],[435,141,78],
 [478,144,80],[534,130,87],[580,150,87],[593,72,83],[502,70,80],[454,16,73],[525,-8,74],
 [372,5,65],[340,50,66],[275,35,67],[228,208,70],[277,218,77],[352,213,81],[433,209,84],[482,203,86],
 [573,216,87],[609,205,90],[244,289,101],[288,290,104],[368,286,104],[416,301,104],
 [333,330,105],[278,368,109],[294,422,118],[369,441,103],[390,359,104],[440,360,103],
 [484,327,98],[483,274,98],[485,385,101],[486,452,118],[530,476,118],
 [537,296,101],[562,260,102],[585,314,111],[608,328,122],[633,324,127],[711,310,121],
 [590,397,113],[673,416,125],[736,396,121],[702,457,130],[645,473,124],[547,417,111],
 [561,528,160],[593,558,166],[616,586,177],[677,645,198],[727,695,201]])
# Bounding boxes in plan with a half-metre pixel and checks against every other use.
unit=2
off=np.array([-165,-255])
size=(2240,2160)
def pixels(pts):return np.rint((np.array(pts)-off)*unit).astype(np.int32)
def blank():return np.zeros(size,np.uint8)
def polygon(mask,p,v=1):cv2.fillPoly(mask,[pixels(p)],v)
def stroke(mask,p,w,v=1):cv2.polylines(mask,[pixels(p)],False,v,max(1,round(w*unit)))
def disc(mask,x,y,r):cv2.circle(mask,tuple(pixels([x,y])),round(r*unit),1,-1)
def sample(mask,p):
    i,j=pixels(p).T
    return mask[j,i]
def distance(mask):
    return cv2.distanceTransform(1-mask,cv2.DIST_L2,5)/unit
def domain(p):
    mask=blank()
    polygon(mask,p)
    return cv2.distanceTransform(mask,cv2.DIST_L2,5)/unit
core=domain(boundary)
outer=domain(outskirts)
protected=blank()
for name,p in preserve:polygon(protected,p)
for x,y,r in [(477,144,28),(484,327,42),(737,363,31),(677,645,111),(115,257,19),
              (182,142,20),(150,-70,16),(204,-69,12),(245,184,10)]:
    disc(protected,x,y,r)
for x,y,w,d in basins:polygon(protected,box(x,y,w,d,0))
for stream in streams:stroke(protected,stream,9)
for wall in [divider,upper]:stroke(protected,wall,8)
# A deliberate break in the building line at the tree and the approach to the summit.
stroke(protected,[[485,164],[485,473],[588,562]],38)
streets=blank()
for kind,width,p in routes:stroke(streets,p,width)
# Test projected centre lines against reserved building interiors.
masses=blank()
for name,p in preserve:polygon(masses,p)
for j,(kind,w,p) in enumerate(routes):
    centerline=blank()
    stroke(centerline,p,.5)
    assert not np.any(centerline & masses), ('route intersects reserved building',j)
count,labels=cv2.connectedComponents(streets)
assert count==2,(count,'disconnected streets')
clear=distance(protected)
setback=distance(streets)
# 1 m working grid in the design frame, including the proposed ground between spot heights.
yy,xx=np.mgrid[-255:865,-165:915]
natural=np.where(core[::2,::2]>0,terrain(xx,yy),terrain(xx,yy,False))
grade=LinearNDInterpolator(spots[:,:2],spots[:,2])(xx,yy)
inside=core[::2,::2]>0
# Keep the civic axis at its design levels. Let side streets step down to local benches.
civic=blank()
for kind,w,p in routes:
    if kind in ('stair','court') or p==routes[0][2]:stroke(civic,p,w)
weight=np.clip(1-distance(civic)[::2,::2]/48,0,1)
# Normalise the filter to avoid averaging the city with the exterior at the wall.
bench=gaussian_filter(natural*inside,10)/np.maximum(.00001,gaussian_filter(inside.astype(float),10))
bench=2*np.rint(bench/2)
land=np.where(inside&np.isfinite(grade),bench+weight*(grade-bench),natural)
def height(p,field=land):
    i,j=np.rint(p-off).astype(int).T
    return field[j,i]
def limits(q):
    v=pixels(q)
    lo,hi=v.min(0),v.max(0)
    shape=(hi-lo+1)[::-1]
    mask=np.zeros(tuple(shape),np.uint8)
    cv2.fillConvexPoly(mask,v-lo,1)
    y,x=np.where(mask)
    return (y+lo[1],x+lo[0])
def fit(field):
    used=blank()
    buildings=[]

    reject={}
    def skip(why):reject[why]=reject.get(why,0)+1
    def try_site(i,group,w,mid,a,side,width,depth,offset):
        # Face the street on which this building is registered.
        normal=np.array([-math.sin(a),math.cos(a)])*side
        front=mid+normal*(w/2+offset)
        center=front+normal*depth/2
        angle=math.degrees(a)+(180 if side<0 else 0)
        q=box(*center,width,depth,angle)
        x,y=center
        if not -130<x<830 or not -235<y<490:return
        inside=sample(core,center)>0
        if not inside and sample(outer,center)==0:return
        street=group in ('trade','approach')
        region=core if inside else outer
        if min(sample(region,q))<(7 if inside else 3):return skip('wall')
        if inside and (y>469 or (x>610 and y>435)):return
        key=limits(q)
        if np.min(clear[key])<1.75:return skip('protected')
        if np.min(setback[key])<.5:return skip('street')
        if used[key].any():return skip('occupied')
        # A 1.5 m connection from the front to the road centre.
        access=box(*(mid+front)*.5,1.5,w/2+offset,angle)
        conn=limits(access)
        if inside and not core[conn].all():return skip('wall')
        if protected[conn].any() or (used[conn]==1).any():return skip('door')
        samplepts=np.column_stack([key[1],key[0]])/unit+off
        v=height(samplepts,field)
        relief=np.ptp(v)
        if relief>3.5:return skip('grade')
        raw=height(samplepts,natural)
        # Reject sites where the raw land is a poor proxy for a working bench only
        # in the conservative sensitivity case. All such sites remain flagged.
        work=float(np.max(abs(raw-np.median(v))))
        district='Plains' if inside and y<np.interp(x,*np.array(divider).T) else 'Wind' if inside else 'Outskirts'
        mix=np.random.default_rng([i,*pixels(center)])
        stories=(3 if street or mix.random()<(.66 if district=='Plains' else .44) else 2) if inside else (2 if mix.random()<.85 else 1)
        business=bool((street and offset<5) or mix.random()<.16)
        net=(stories-(.55 if business else 0))*width*depth*case['usable_fraction']
        if net<case["net_m2_per_household"]:return skip("undersize")
        polygon(used,box(*center,width+1.1,depth+1.4,angle))
        polygon(used,access,2)
        step=abs(float(height(mid,field)-np.median(v)))
        run=w/2+offset+depth
        section=mid+np.linspace(0,run,35)[:,None]*normal
        cut=dict(run=round(run,2),depth=round(depth,2),
                 raw=height(section,natural).round(2).tolist(),design=height(section,field).round(2).tolist())
        buildings.append(dict(d=district,p=q.round(2).tolist(),floors=stories,trade=business,area=round(net,1),
           cut=cut,step=round(step,2),rear=bool(offset>5),lane=i,front=front.round(2).tolist(),street=mid.round(2).tolist(),level=round(float(np.median(v)),2),
           relief=round(float(relief),2),work=round(work,2)))
    for pass_no in range(5):
        for i,(group,w,points) in enumerate(routes):
            rng=np.random.default_rng([381,pass_no,i])
            if group=='court' or i in (1,3,29):continue
            for start,end in zip(points,points[1:]):
                diff=np.subtract(end,start)
                length=np.linalg.norm(diff)
                a=math.atan2(diff[1],diff[0])
                for side in [1,-1]:
                    pos=rng.uniform(0,2)
                    while pos<length:
                        width=rng.uniform(7.15,8.75) if pass_no==0 else rng.uniform(6.5,7.8)
                        depth=rng.uniform(11.5,14.5) if pass_no==0 else rng.uniform(11,13.2)
                        if pass_no>=3:
                            width=rng.uniform(6,8.2)
                            depth=rng.uniform(9,12.5)
                        mid=np.array(start)+diff*((pos+width*.5)/length)
                        if pos+width<length+2:
                            try_site(i,group,w,mid,a,side,width,depth,rng.uniform(1.48,2.3) if pass_no<3 else rng.uniform(13,17) if pass_no==3 else rng.uniform(19,24))
                        pos+=(width+rng.uniform(1.2,1.7)) if pass_no<1 else 1.25

    def budget(floor):
        out={}
        for d in ('Plains','Wind','Outskirts'):
            subset=[b for b in buildings if b['d']==d]
            units=[min(case['household_cap_per_building'],int(b['area']//floor)) for b in subset]
            out[d]=dict(count=len(subset),units=sum(units),low_work=sum(u for u,b in zip(units,subset) if b['work']<=case['screen_m']))
        return out

    check=blank()
    for house in buildings:
        key=limits(house['p'])
        assert not check[key].any() and not streets[key].any() and not protected[key].any()
        check[key]=1
    results=budget(case['net_m2_per_household'])
    print('excluded attempts',reject)
    print('capacity',results)
    return dict(buildings=buildings,results=results)
broad=np.where(inside&np.isfinite(grade),grade,natural)
plans={'stepped':fit(land),'broad':fit(broad)}
assert [b for b in plans['stepped']['buildings'] if b['d']=='Outskirts']==[b for b in plans['broad']['buildings'] if b['d']=='Outskirts']
# Compact local deliverable. Only derived, binned topography is used for the map.
fy,fx=np.mgrid[-246:841:3,-144:886:3]
ref=natural[fy+255,fx+165]
des=land[fy+255,fx+165]
hill=np.where((core[::2,::2][fy+255,fx+165]>0)&(fy<490),des,ref)
def topo(field):
    # Terrain chart, four-metre bands over broad shaded relief.
    field=gaussian_filter(field,.85)
    dy,dx=np.gradient(field,3)
    dot=(-.73*dy+.64*dx+1.1)/np.sqrt(1+dx*dx+dy*dy)
    colors=np.array([[99,125,107],[149,160,123],[187,175,129],[206,190,149],[170,153,123],[223,212,178],[231,223,200]])
    rgb=np.stack([np.interp(field,[0,32,55,78,110,156,200],c) for c in colors.T],axis=2)
    rgb*=np.clip(.69+dot[:,:,None]*.29,.35,1.23)
    h,w=field.shape
    rgb=cv2.resize(rgb,(w*4,h*4),interpolation=cv2.INTER_CUBIC)
    levels=cv2.resize(field,(w*4,h*4),interpolation=cv2.INTER_CUBIC)
    delta=np.hypot(*np.gradient(levels))
    line=np.clip(1-abs((levels+2)%4-2)/(.025+delta*.9),0,1)
    rgb*=1-.17*line[:,:,None]
    import base64
    ok,buf=cv2.imencode('.jpg',np.clip(rgb[::-1,:,::-1],0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,92])
    assert ok
    return 'data:image/jpeg;base64,'+base64.b64encode(buf).decode()
outer_works=[[[182,101],[147,104],[99,102],[99,148]],[[99,163],[99,221],[102,240],[129,240],[172,238],[179,221]],
             [[132,153],[132,208],[172,209]],[[69,149],[37,149],[37,201]],[[46,275],[69,281]],
             [[-63,163],[-68,230]],[[-30,310],[-30,345]],[[39,355],[79,355]]]
output=dict(outer_works=outer_works,case={k:v for k,v in case.items() if k!='test_summary'},survey=survey,wall=boundary,divide=divider,upper=upper,streams=streams,basins=basins,
            monuments=preserve,routes=routes,plans=plans)
(DEST/'terraces.json').write_text(json.dumps(output,separators=(',',':')),encoding='utf8')
template=Path(__file__).with_name('terraces.html.in')
if template.exists():
    output.update(existing=topo(ref),stepped=topo(hill),broad=topo(np.where(fy<490,broad[fy+255,fx+165],ref)))
    (DEST/'Whiterun-Atlas.html').write_text(template.read_text(encoding='utf8').replace('@data@',json.dumps(output,separators=(',',':'))),encoding='utf8')
