"""Build the offline Whiterun atlas. Run from the project root with Python 3.11+."""
import json
import sys
import math
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image
from build_layer4_conveyance import catmull_rom, wall_paths
from whiterun_hydro_mask import build_natural_water_mask
from whiterun_relief import (S,W,H,Relief,px,point,corners,stations,color,blur,land,
                            rng,rand,pick,STONE,OAK,BLACK,GOLD,SLATE,STRAW,TILE,POOL,LIGHT)

root=Path(__file__).resolve().parents[1]
urban=root/'pipeline/urban'
art=urban/'whiterun-atlas'
art.mkdir(exist_ok=True)
survey=root/'pipeline/survey/city'
def read(p):
    return json.loads(p.read_text(encoding='utf8'))

water,fort,wards,traffic=[read(root/'state'/f'{s}.json') for s in
    ('layer2_hydrology','layer3_fortifications','layer4a_anchors','layer4_conveyance')]
ox,oy=read(survey/'terrain.json')['origin']
crop=np.s_[-560-oy:860-oy,-240-ox:1260-ox]
dem=np.load(survey/'terrain.npz')['exterior'][crop].astype('f')
river=build_natural_water_mask(dem,np.load(survey/'map.npz')['water'][crop])[::-1]
ground=cv.imread(str(urban/'ue5-layer4/Whiterun_L4_Graded_Heightmap_16bit.png'),-1).astype('f')*(260/65535)-20
slope=np.hypot(*np.gradient(blur(ground,2)))/1.2
im=Relief()
pi=math.pi
path=art/'layout.json'
grit=(163,135,99)
chalk=(212,191,151)
iron=(67,66,62)
limestone=(159,153,133)
FIR=(65,84,56)
def save(n,terrain):
    print('Exposure',n,flush=True)
    if n<7 and '--finish' in sys.argv: return
    if ('--proof' in sys.argv and n!=8) or ('--late' in sys.argv and n<5):
        return
    img=Image.fromarray(im.expose(terrain))
    img.save(art/f'{n}.webp',quality=87,method=3)
    if n==8:
        img.save(art/'Whiterun.png',compress_level=2)
        img.resize((1500,1420),Image.Resampling.LANCZOS).save(art/'overview.jpg',quality=93)
        img.crop((1510,1570,3370,3090)).resize((1302,1064),Image.Resampling.LANCZOS).save(art/'district.jpg',quality=95)

curtain,divider,crown,pale,bailey,inner=wall_paths()
curtain=curtain+[curtain[0]]
walls=[curtain,divider,crown,pale,bailey,inner,[[55,102],[55,200],[72,200],[72,103]]]
# Atlas alternatives keep the west road out of the flooded channel and let the
# central cascade pass beside the stair and divide around the sacred tree.
alternates={
 'R-REG-W':[[-228,-96],[-115,-56],[-32,-48],[62,-32],[112,-26],[182,-74],[228,-131],[267,-145],[345,-162],[420,-171],[475,-180]],
 'R-REG-S':[[495,-545],[478,-420],[476,-315],[475,-222],[475,-180]],
 'R-FRT-SE':[[475,-180],[531,-170],[596,-198],[670,-178],[735,-128],[728,-72],[655,-52],[568,-63],[532,-72],[485,-78],[465,-54],[478,-12],[477,68],[477,143]],
 'R-TIMBER':[[1085,-395],[1005,-342],[953,-312],[906,-291],[872,-238],[805,-185],[735,-128]],
 'ST-WATER':[[477,143],[480,220],[480,284],[461,305],[456,329],[464,352],[484,368],[528,456],[593,558],[642,596],[656,614]],
 'R-CITADEL':[[593,558],[642,596],[684,605],[724,639],[708,688],[656,695],[608,636],[592,592]],
 'R-EX-SUBURB':[[62,-32],[112,16],[162,-48],[228,-131],[267,-145],[358,-116],[465,-145],[575,-118],[670,-178]],
}
roads=[(catmull_rom(alternates.get(r['id'],r['raw_pts']),8),r['w_m']/1.2,r['cls']) for r in traffic['roads']]
# Lanes serving the backs of plots, terraced footways and the farm track.
lanes=[
 [(199,147),(198,176),(206,204),(229,232),(264,237),(309,228),(361,224)],
 [(197,147),(210,117),(247,123),(284,149),(304,153),(339,155),(393,149),(432,150)],
 [(257,207),(249,181),(256,158),(253,121),(258,85)],
 [(292,111),(302,83),(361,76),(408,75),(480,86),(513,68),(555,94),(588,128)],
 [(342,173),(354,150),(366,121),(366,77),(371,25)],
 [(328,42),(367,48),(408,43),(450,44),(477,38),(522,39),(552,50)],
 [(389,179),(369,206),(377,230)],[(298,168),(321,190),(357,206)],
 [(431,150),(435,177),(480,185),(530,186),(562,169),(570,140)],
 [(544,148),(551,121),(535,91),(528,53),(535,18)],
 [(513,185),(511,205)],[(444,127),(437,88),(436,46),(435,-6)],
 [(264,292),(295,281),(338,275),(385,256),(443,251),(484,261),(558,250),(588,255)],
 [(216,310),(240,311),(256,355),(288,362),(329,385),(384,395),(394,421),(393,479)],
 [(241,444),(257,418),(277,390),(314,350),(312,315),(296,279)],
 [(342,350),(363,334),(382,296),(406,278),(435,311),(423,356),(392,368)],
 [(243,444),(321,445),(361,435),(400,441),(461,424),(492,434)],
 [(524,327),(546,327),(552,346)],[(587,324),(617,365),(666,372),(679,366)],
 [(656,258),(693,257),(724,286),(736,329),(713,368)],
 [(655,625),(632,621),(608,636),(616,682),(656,695)],
 [(5,110),(14,64),(60,32),(110,16),(178,20)],
 [(-52,-49),(-30,-93),(31,-115),(78,-84),(115,-72),(155,-99),(198,-99)],
 [(62,-32),(66,-81),(86,-121),(114,-177),(108,-247),(83,-340),(108,-435),(215,-477),(359,-471),(486,-485)],
 [(269,-143),(294,-96),(343,-78),(412,-88),(462,-109),(465,-145),(475,-180)],
 [(358,-116),(346,-162)],[(527,-128),(546,-87),(600,-80),(693,-100),(735,-128)],
 [(825,62),(866,8),(887,-67),(968,-96),(1015,-35)],
 [(886,-66),(824,-127),(805,-185)],[(477,-331),(577,-363),(699,-417),(781,-454),(896,-423),(1005,-342)],
 [(735,-128),(707,-146),(672,-125),(650,-86)],[(1045,-350),(1005,-342)],
 [(133,-11),(112,-26),(93,-48),(77,-83)],[(454,-126),(465,-145),(504,-147),(530,-174)],
 [(828,-132),(875,-161),(904,-146),(946,-99)],[(781,-454),(817,-398),(847,-361),(906,-291)],
 [(607,636),(642,596)],[(326,445),(329,385)],[(386,255),(377,230)]
]
lanes=[catmull_rom(x,6) for x in lanes]
canals=[[(620,580),(590,545),(535,495),(505,460),(490,400),(490,355)],
        [(490,300),(490,225),(490,150),(492,65),(497,-59)],
        water['open_cascades'][1]['pts'][:8],water['open_cascades'][2]['pts'][:3],
        water['hydropower'][2]['leat_pts']]
def arc(p,r,a,b,n=48):
    return [point(p,t,r) for t in np.linspace(a,b,n)]
canals+= [arc((484,327),28,1.36,b) for b in (-1.36,4.92)]
sewer=water['subsurface_sewer_system']
facilities=water['municipal_waste_metabolism']['facilities']
# Raster reservations keep housing off streets, open water and shared land.
def stroke(mask,ps,w):
    cv.polylines(mask,[np.array([px(p) for p in ps],np.int32)],False,1,max(1,round(S*w)))
def reserve(mask,p,r):
    cv.circle(mask,px(p),round(S*r),1,-1)
def polygon(mask,ps):
    cv.fillPoly(mask,[np.array([px(p) for p in ps],np.int32)],1)
def value(mask,p):
    x,y=px(p)
    return mask[y,x]

roadspace=np.zeros((H,W),np.uint8)
for ps,w,_ in roads: stroke(roadspace,ps,w+1.6)
for ps in lanes: stroke(roadspace,ps,3)
for f in traffic['turning_yards']: reserve(roadspace,f['xy'],f['r_m']/2.4+2)
for f in fort['plazas']: reserve(roadspace,f['xy'],f['r_su'])
busy=cv.resize(river.astype('uint8'),(W,H),interpolation=cv.INTER_NEAREST)
busy=cv.dilate(busy,np.ones((19,19),np.uint8))
busy|=roadspace
for ps in walls: stroke(busy,ps,8)
for f in fort['terraces']: stroke(busy,f['pts'],3)
for ps in canals: stroke(busy,ps,5)
for f in water['castella']+water['standpipes']+water['hydropower']+sewer['nodes']+facilities+traffic['troughs']+traffic['toll_bars']+fort['towers']+fort['bridges_and_gates']:
    reserve(busy,f['xy'],10 if f['id'][0:2]!='SP' else 3)
for f in traffic['hoists']: stroke(busy,[f['base_xy'],f['top_xy']],11)
for ps in sewer['trunks']: stroke(busy,ps['pts'],2.3)
for ps in water['potable_runs']: stroke(busy,ps['pts'],1.4)

def rivers():
    for ps in canals:
        for w,c,z in [(4.4,iron,2),(3.8,STONE,3),(2.8,(32,78,84),0),(2,POOL,0)]:
            im.line(ps,c,w,z)
        for p,a in stations(ps,6):
            im.box(p,a,.35,2.5,LIGHT)
    for i,f in enumerate(water['castella']):
        p=f['xy']
        im.box(p,0,19,14,iron,4)
        im.box(p,0,18,13,STONE,5)
        for k in (-4.2,4.2):
            im.box(point(p,0,k),0,7.4,11,BLACK,4)
            im.box(point(p,0,k),0,6.7,10,POOL,3)
    for p in [(1072,-109),(1089,-91),(1105,-74)]:
        im.pool(p,10)
        for _ in range(54):
            im.disc(point(p,rand(0,2*pi),rand(6,10)),rand(.3,1),pick([FIR,STRAW]),3)
    for f in water['standpipes']: im.pool(f['xy'],1.85)
    for f in sewer['nodes']:
        im.disc(f['xy'],1.4,STONE,1)
        im.disc(f['xy'],.95,iron,2)
    for f in water['hydropower']:
        for i in range(4 if 'leat_pts' in f else 1):
            p=point(f['xy'],.37,-i*9)
            im.box(p,0,3,8,BLACK,6)
            for j in range(-4,5): im.box(point(p,0,0,j),0,3,.44,STRAW,8)

def stone():
    for f in fort['plazas']:
        p,r=f['xy'],f['r_su']
        for dr,c in [(0,iron),(.85,STONE),(2,limestone),(2.6,STONE),(6,limestone),(6.5,STONE)]:
            im.disc(p,r-dr,c,1)
        for t in np.arange(0,2*pi,.24):
            im.line([point(p,t,r-6),point(p,t,r-1)],limestone,.25)
    rivers()
    for f in fort['terraces']:
        ps=f['pts']
        im.line(ps,iron,2.6,7)
        im.line(ps,STONE,1.5,8)
        for p,a in stations(ps,12): im.box(p,a,1.6,4.5,limestone,8)
    im.disc((477,143),24,STONE,1)
    im.line([(490,171),(490,115)],POOL,2,0)
    im.pool((477,144),2)
    for i,ps in enumerate(walls):
        w=[5.1,4.3,4.5,2.5,3.8,3.5,2.6][i]
        h=[22,17,20,6,8,16,10][i]
        if i==3:
            # On the southern floodplain the palisade stops at each bank.
            # Preserve the original easement, leave the open channel visible.
            rows=slice(4040,4620)
            prior=im.rgb[rows].copy()
            heights=im.z[rows].copy()
            im.line(ps,(99,76,48),7,0)
            im.line(ps,(57,49,35),4,0)
        im.line(ps,BLACK,w+.8,h)
        im.line(ps,STONE if i!=3 else OAK,w,h+1)
        im.line(ps,(119,111,95) if i!=3 else STRAW,w*.51,h)
        for p,a in stations(ps,3.4):
            if i==4 and rand(0,1)<.25:
                im.box(p,a,2.4,w,(108,95,76),3)
                continue
            for sign in (-1,1):
                t=point(p,a,0,sign*w*.41)
                im.box(t,a,1.75,.95,iron,h+2)
                im.box(point(t,2.35,.24),a,1.54,.87,LIGHT if i!=3 else OAK,h+3)
        if i==3:
            wet=cv.resize(river.astype('uint8'),(W,H),interpolation=cv.INTER_NEAREST)[rows]
            wet=cv.dilate(wet,np.ones((18,18),np.uint8))>0
            im.rgb[rows][wet]=prior[wet]
            im.z[rows][wet]=heights[wet]
        if i<3:
            for p,a in stations(ps,79):
                if not value(roadspace,p): im.turret(p,4.2,21,OAK)
    for f in fort['bailey_ruins']:
        ps=f['pts']+[f['pts'][0]]
        im.line(ps,iron,2.2,3)
        for p,a in stations(ps,2.7):
            im.box(p,a,rand(.7,2.55),1.8,color(limestone,rand(.7,1.22)),rng.randint(1,5))
    for f in fort['towers']+fort['outer_watchtowers']:
        im.turret(f['xy'],f.get('diam_m',11)/2.4,27,OAK if 'WT' in f['id'] else SLATE)

def portals():
    for f in fort['bridges_and_gates']:
        p,k=f['xy'],f['id']
        a=-math.radians(f['rot'])
        if k.startswith('BR') or k in ['B2','B3','G7']:
            p,a,l={'BR-0':((236,-135),-.46,27),'BR-1':((475,-215),pi/2,44),
                   'BR-2':((888,-265),.98,48),'B2':(p,1.29,24),'B3':(p,-.19,32),
                   'G7':(p,.79,27)}[k]
            im.box(p,a,l,7.8,iron,5)
            im.box(p,a,l,7,STONE,7)
            for i in np.arange(-l/2,l/2,1):
                timber=(k=='B2' and abs(i)<3) or (k=='B3' and i>l/2-4) or k=='G7'
                im.box(point(p,a,i),a,.74,5.2,OAK if timber else limestone,6)
            for sign in (-1,1):
                for end in (-1,1):
                    im.turret(point(p,a,l*.48*end,sign*3.6),1.5,9,OAK)
        else:
            w=f['clear_m']/1.2
            im.box(p,a,13,w+2,STONE,2)
            for sign in (-1,1):
                q=point(p,a,0,sign*(w*.5+4))
                im.box(q,a,12,8,iron,18)
                im.roof(q,a,10,7,SLATE if k.startswith('G') else OAK,22,True)
            im.box(p,a,2.25,w+2,limestone,18)
            im.box(p,a,.75,w+2,LIGHT,20)

def streets():
    for ps in lanes:
        im.line(ps,(131,111,83),2.9,0)
        im.line(ps,(194,165,116),2.1,0)
    for ps,w,cl in roads: im.line(ps,iron,w+.88,1)
    for ps,w,cl in roads:
        stair=cl.endswith('stair')
        im.line(ps,chalk if cl=='primary' else STONE,w,1)
        im.line(ps,limestone if stair else (182,158,126),w*.73,1)
        if stair:
            for p,a in stations(ps[::2],1):
                im.box(p,a,.39,w,LIGHT,2)
        else:
            for p,a in stations(ps,2):
                for s in [-1,1]:
                    im.box(point(p,a,0,w*.41*s),a,1.53,.27,color(chalk,rand(.8,1.2)))
                    if w>4: im.box(point(p,a,0,w*.17*s),a,2,.28,(146,122,99))
    for f in traffic['turning_yards']:
        for dr,c in [(0,iron),(.7,STONE),(1.4,grit),(2,chalk)]:
            im.disc(f['xy'],f['r_m']/2.4-dr,c,1)
    portals()
    # timber spans on the east fork, at the stable track and the mill race
    for p,a,l in [((498,-170),.15,24),((498,-140),.25,23),((497,-78),-.08,23),((1038,-364),-.54,9)]:
        im.box(p,a,l,6.5,BLACK,4)
        for i in np.arange(-l/2,l/2,.92): im.box(point(p,a,i),a,.48,6,STRAW,5)
    for f in traffic['troughs']:
        im.box(f['xy'],0,5,2.6,STONE,2)
        im.box(f['xy'],0,4.4,1.95,POOL,1)
    for f in traffic['toll_bars']:
        p,a=f['xy'],-math.radians(f['rot'])
        im.roof(point(p,a,0,6),a,7,4,TILE)
        im.box(p,a,.7,8,BLACK,2)
    for f in traffic['hoists']:
        p,q=f['base_xy'],f['top_xy']
        a=math.atan2(q[1]-p[1],q[0]-p[0])
        for t in (p,q):
            im.box(t,a,12,10,OAK,8)
            for i in range(-5,6): im.box(point(t,a,i),a,.68,9,STRAW,9)
        for s in [-1,1]: im.line([point(t,a,0,s*1.4) for t in [p,q]],BLACK,.29,3)
        im.box(q,a,19,1.6,BLACK,24)
        im.box(q,a,18,.68,GOLD,25)
        im.turret(point(q,a,0,3),2.7,18,OAK)
    b=traffic['timber_boom']
    im.line(b['boom_pts'],BLACK,1.7,2)
    for p,a in stations(b['boom_pts'],5): im.box(p,a,4.5,1.25,STRAW,3)
    for p in b['dolphins']: im.disc(p,3,STONE,4)
    for i in range(27): im.box((1080+i*.72,-433+i*.62),1.08,rand(8,18),.62,pick([OAK,STRAW]),3)
    im.box(b['dock_xy'],.31,28,12,OAK,3)
    for x in range(-14,15): im.box(point(b['dock_xy'],.31,x),.31,.8,11,STRAW,4)

# Fixed signature compounds. Keep a separate entrance coordinate for every
# named property whose original point was a road junction.
lots=[]
pins={}
def lot(p,a,l,w,margin=1,commit=True):
    ps=np.array([px(t) for t in corners(p,a,l+margin,w+margin)],np.int32)
    x,y,dx,dy=cv.boundingRect(ps)
    if x<0 or y<0 or x+dx>W or y+dy>H: return False
    roi=busy[y:y+dy,x:x+dx]
    patch=np.zeros_like(roi)
    cv.fillConvexPoly(patch,ps-(x,y),1)
    if cv.countNonZero(patch & roi): return False
    if commit: roi|=patch
    return True

def mark(p,r):
    reserve(busy,p,r)

def yard(p,a,l,w):
    im.box(p,a,l,w,OAK,2)
    im.box(p,a,l-1.2,w-1.2,grit,0)
    polygon(busy,corners(p,a,l+2,w+2))

def court():
    # Golden transverse roof, high central hall, paired wings and entry pools.
    p=(680,648)
    a=.92
    def at(x,y=0):return point(p,a,x,y)
    yard(p,a,85,66)
    mark(p,53)
    im.box(p,a,81,62,STONE,4)
    for s in [-1,1]:
        im.box(at(-26,17*s),a,22,17,iron,4)
        im.box(at(-26,17*s),a,20,15,POOL,4)
        im.roof(at(6,23*s),a,40,11,OAK,23,True)
        im.turret(at(29,24*s),6.7,31)
        im.turret(at(-36,27*s),4.5,20)
    im.roof(at(15),a+pi/2,67,16,GOLD,32,True)
    im.roof(at(4),a,57,23,(190,112,42),45,True)
    im.roof(at(6),a,50,12,GOLD,56,True)
    im.roof(at(-27),a,16,10,STRAW,27,True)
    for i in range(13): im.box(at(-35-i),a,.64,9,LIGHT,6)
    # Jorrvaskr has a curved keel and tapering ribs.
    p=(652,323)
    a=1.28
    for x in np.arange(-26,26,.5):
        w=10*math.sqrt(1-(x/27)**2)
        for s in [-1,1]:
            q=point(p,a,x,w*s*.5)
            im.box(q,a,.72,w,color((176,98,54),1+s*.29),24)
        if x%3==0: im.box(point(p,a,x),a,.79,2*w+1,BLACK,26)
    im.box(p,a,59,1.9,OAK,32)
    im.box(p,a,60,.7,GOLD,33)
    for s in [-1,1]: im.turret(point(p,a,s*26),2.55,29,OAK)
    # Forge hearth and apron, anvil court, Talos plinth.
    for p in [(725,425),(535,392)]:
        mark(p,13)
        for r,c,z in [(11,iron,3),(10,STONE,5),(8,limestone,7),(6,iron,9)]:
            im.disc(p,r,c,z)
    for r,c in [(4,(114,48,30)),(3,(230,99,33)),(1.8,LIGHT)]: im.disc((725,425),r,c,10)
    im.box((535,392),.75,5,5,LIGHT,15)
    im.box((535,392),.75,3,3,SLATE,24)
    # The market stalls face a working pump. Keep the road approaches open.
    p=(477,143)
    for i in range(22):
        a=i*pi/11
        q=point(p,a,22)
        if abs(q[0]-489)<4 or abs(q[0]-478)<4 or abs(q[1]-143)<4: continue
        im.box(q,a,6,5,BLACK,5)
        c=pick([TILE,GOLD,(62,104,103)])
        for j in range(-3,4):
            im.box(point(q,a,0,j*.68),a,5.8,.68,LIGHT if j%2 else c,7)
    im.pool(p,4.5)
    im.box(p,.3,9,1.2,OAK,8)
    for t in np.arange(0,2*pi,.39):
        q=point((484,327),t,17)
        im.box(q,t,2.4,5,limestone,3)
    im.disc((484,327),15,FIR,2)
    im.tree((484,327),14,2)
    for t in [.6,2.4,4.1,5.5]:
        im.tree(point((484,327),t,9),6,2)

def property_site(anchor,l,w):
    p=anchor['xy']
    if anchor['num'] in [15,13]: l,w=min(l,21),min(w,10)
    if anchor['num']==13: p=(230,110)
    # Look along both frontages. A street station becomes a threshold rather
    # than the centre of a house. Favour short paths and a parallel ridge.
    sites=[]
    for ps,width,_ in roads+[(lane,2,'lane') for lane in lanes]:
        for q,a in stations(ps,4):
            if math.dist(p,q)>56: continue
            for s in [-1,1]:
                for depth in (2,6,11,16):
                    t=point(q,a,0,s*((width+w)/2+depth))
                    sites.append((math.dist(t,p)+depth*.67,t,a))
    for _,t,a in sorted(sites):
        if lot(t,a,l,w,2): return t,a,l,w
    if l>12: return property_site(anchor,l*.87,w*.87)
    raise ValueError(anchor['name'])

def landmarks():
    court()
    for f in wards['landmarks_26']:
        i=f['num']
        p=f['xy']
        if i not in [1,5,14,17,18,19,26]:
            grand=i in [15,20,24,6,25,2,7]
            l,w={15:(30,16),20:(23,13),24:(26,14),6:(25,13),25:(23,12),13:(17,10)}.get(i,(16,8.5))
            p,a,l,w=property_site(f,l,w)
            c=SLATE if i in (25,15,7,2) else GOLD if i in (20,6,12) else TILE if i in (24,13,8) else STRAW
            im.roof(p,a,l,w,c,22 if grand else 17,grand)
            if grand:
                for s in [-1,1]:
                    q=point(p,a,-l*.23,s*(w*.5+6))
                    if lot(q,a+pi/2,10,6,1):
                        im.roof(q,a+pi/2,10,6,c)
            if i==15:
                im.turret(p,w*.36,33,GOLD)
        pins[str(i)]=p
    # Stables, caravan court, lower granaries, mills, Pelagia and Honningbrew.
    for p,a,l,w in [((55,6),.16,46,28),((162,-24),-.58,28,15),
                     ((498,-105),.16,39,22),((128,-411),-.34,48,36),
                     ((754,-462),.33,48,33),((1048,-391),.32,37,22),
                     ((1012,-60),-.24,38,28),((846,-93),-.26,44,26)]:
        # Reserve the precinct, then fit its buildings against the street
        # margins and wet banks. Keep towpaths and loading approaches open.
        polygon(busy,corners(p,a,l+2,w+2))
        if p==(498,-105):
            for x in [484,512]:
                im.box((x,-105),0,10,17,grit,0)
                im.roof((x,-105),pi/2,15,6,pick([STRAW,OAK,TILE]),14,True)
                im.box((x+math.copysign(4,498-x),-105),0,2,9,OAK,3)
            continue
        if p in [(754,-462),(1048,-391),(1012,-60),(846,-93)]:
            for side in [-1,1]:
                found=False
                for length in [l*.78,l*.6,l*.45,l*.32]:
                    for offset in [0,.08,-.08,.17,-.17,.25,-.25,.32,-.32]:
                        if abs(offset*l)+length/2>l/2: continue
                        for shift in [w/2-4,w/2-7,5]:
                            q=point(p,a,offset*l,side*shift)
                            points=np.array([px(t) for t in corners(q,a,length+2,9)],np.int32)
                            x,y,dx,dy=cv.boundingRect(points)
                            patch=np.zeros((dy,dx),np.uint8)
                            cv.fillConvexPoly(patch,points-(x,y),1)
                            if np.any(patch & roadspace[y:y+dy,x:x+dx]): continue
                            im.box(q,a,length+2,9,grit,0)
                            im.roof(q,a,length,7,pick([STRAW,OAK,TILE]),14,True)
                            found=True
                            break
                        if found: break
                    if found: break
                assert found, (p,side)
            continue
        yard(p,a,l,w)
        for s in [-1,1]:
            im.roof(point(p,a,0,s*(w/2-4)),a,l*.82,7,pick([STRAW,OAK,TILE]),14,True)
        for j in range(6):
            im.box(point(p,a,j*3-9),a,2,3,STRAW,3)
    for i,p in enumerate([(651,-124),(687,-106),(709,-153)]):
        mark(p,13)
        im.turret(p,6,22,OAK)
        for t in np.arange(0,2*pi,pi/2):
            a=t+.29+i*.41
            im.box(point(p,a,7),a,15,1,OAK,29)
            im.box(point(p,a,9,1.35),a,10,2,LIGHT,29)
            for x in range(4,15,2): im.box(point(p,a,x,1.35),a,.22,2,OAK)
    for f in facilities:
        p={'LAT-2':(244,145),'LAT-3':(82,-55),'ASH-1':(357,56)}.get(f['id'],f['xy'])
        mark(p,6)
        if f['id'].startswith('MID'):
            yard(p,0,14,10)
            for i in [-4,0,4]: im.box(point(p,0,i),0,3,8,BLACK,2)
        elif f['id']!='SHAM-1': im.roof(p,0,9,4.5,OAK,9)
    for i in range(8):
        p=(159+i*6,-76+3*math.sin(i))
        im.roof(p,.12,4,4,LIGHT,6)
        mark(p,4)
    # Southbridge unloading shed and a stepped transfer landing below G2.
    im.roof((456,-126),.02,15,7,TILE,13)
    im.roof((470,-83),.04,15,7,STRAW,13)
    mark((456,-126),10)
    mark((470,-83),10)
    stairs=[(465,-145),(465,-103),(479,-84),(465,-54)]
    im.line(stairs,iron,5,1)
    stroke(busy,stairs,7)
    for p,a in stations(stairs,1): im.box(p,a,.56,4,STONE,2)
    for p in [(815,95),(842,103),(828,128),(868,116),(855,145)]:
        for r,c in [(10,iron),(9,limestone),(7,FIR)]: im.disc(p,r,c,3)
        im.box(p,0,3,4,BLACK,4)
        mark(p,12)

district=np.zeros_like(busy)
for i,f in enumerate(wards['districts'],1):
    cv.fillPoly(district,[np.array([px(p) for p in f['pts']],np.int32)],i)
# Keep the bluff edge clear even where the suburban district envelope
# extends across the glacis.
bluff=np.zeros_like(busy)
polygon(bluff,curtain)
edge=np.zeros_like(busy)
stroke(edge,curtain,66)
busy[(edge==1)&(bluff==0)]=1
district[(district>=10)&(bluff==1)]=0
district[(district<=9)&(bluff==0)]=0
extras=[]
def housing():
    # Frontage first, then the second rank. Rows share a direction and street
    # setback but vary in frontage, depth, roof colour and occupied storeys.
    # Keep placement stable when details on the preceding plates change.
    rng.seed(201)
    reserve_services()
    rng.seed(1701)
    target=[f['pop_target'] for f in wards['districts']]
    counts=[0]*12
    for rank in (0,1,2,3):
        for ps,w,kind in roads+[(lane,2,'lane') for lane in lanes]:
            for sign in (-1,1):
                for q,a in stations(ps,1.85):
                    d=int(value(district,point(q,a,0,sign*(w/2+7+(rank%2)*14))))
                    if not d: continue
                    sparse=d in [1,2,3,5,12]
                    if counts[d-1]>=target[d-1]/(6 if d==12 else 10 if sparse else 4): continue
                    l=rand(5.3,8.3) if not sparse else rand(8,13)
                    width=rand(8.6,12.2) if rank<2 else rand(6.6,9.6)
                    dist=sign*(w/2+width/2+rand(1.72,2.42)+(rank%2)*14.5)
                    p=point(q,a,0,dist)
                    if value(district,p)!=d or value(busy,p): continue
                    if max(slope[round(860-y),round(x+240)] for x,y in [p]+corners(p,a,l,width))>.35: continue
                    if not lot(p,a,l,width,1.23): continue
                    floors=pick([2,3,3]) if d in [4,6,7,8,9] else 2 if d<=9 else pick([1,2,2,2,2])
                    counts[d-1]+=1
                    lots.append(dict(xy=[round(v,2) for v in p],angle=round(a,5),l=round(l,2),w=round(width,2),
                                     ward=d,floors=floors,rank=rank))
    # Fit remaining courts inside the block, close to an existing street.
    # Keep the original slopes, utility and wall exclusions for these too.
    from scipy.ndimage import distance_transform_edt
    dist, near = distance_transform_edt(1-roadspace[::S,::S],return_indices=True)
    for depth in [12,10,8,7]:
        room=cv.distanceTransform(1-busy[::S,::S].copy(),cv.DIST_L2,5)
        ys,xs=np.where((room>4)&(dist<32)&(slope<.35)&np.isin(district[::S,::S],[4,6,7,8,9,10,11,12]))
        for k in np.argsort(-room[ys,xs]):
            x,y=int(xs[k]),int(ys[k])
            if busy[y*S,x*S]: continue
            p=(x-240,860-y)
            d=int(value(district,p))
            if counts[d-1]>=target[d-1]/(4 if d!=12 else 5): continue
            a=math.atan2(y-int(near[0,y,x]),int(near[1,y,x])-x)+pi*.5
            l=depth*.73
            for t in [a,round(a*4/pi)*pi/4,0,pi/2]:
                if max(slope[round(860-v),round(u+240)] for u,v in corners(p,t,l,depth))>.35: continue
                if not lot(p,t,l,depth,1.5): continue
                lots.append(dict(xy=p,angle=round(t,5),l=l,w=depth,ward=d,floors=2 if d>=10 else pick([2,3]),rank=4))
                counts[d-1]+=1
                break
    for t in lots:
        d=t['ward']
        p,a,l,w=t['xy'],t['angle'],t['l'],t['w']
        im.box(p,a,l+1.15,w+1.15,grit,0)
        c=pick([STRAW,STRAW,STRAW,OAK,GOLD,TILE] if d in [7,8,9,10,11] else
               [STRAW,OAK,SLATE,SLATE,TILE] if d in [1,2,3,5,6] else [GOLD,STRAW,STRAW,TILE,OAK])
        c=color(c,rand(.79,1.12))
        h=6+4*t['floors']
        if rand(0,1)<.72: im.roof(p,a+pi/2,w,l,c,h)
        else: im.roof(p,a,l,w,c,h)
    print('Housing',len(lots),counts,flush=True)

def reserve_services():
    # Back courts, bakers, brewhouses, bath yards and covered halls.
    for name,p,l,w in [
        ('Temple baths',(430,395),18,9),('Ward infirmary',(405,377),15,9),
        ('Maltings',(808,-457),19,9),('Granary',(435,-126),22,9),
        ('Market bakehouse',(516,170),14,7),('Upper bakehouse',(303,371),14,7),
        ('Coopers',(606,-120),14,8),('Wool hall',(347,110),18,9),
        ('Smiths’ charcoal store',(212,100),14,7),('Watch kitchen',(629,645),16,8),
        ('Pilgrim beds',(548,328),14,8),('Southbridge inn',(354,-119),17,8),
        ('Caravan kitchens',(52,-51),16,8),('Fulling shed',(1012,-348),16,8)]:
        for i in range(700):
            a=pick([0,.21,-.11,1.23,1.57])
            q=point(p,rand(0,pi*2),i*.068)
            if lot(q,a,l,w,2):
                extras.append(dict(name=name,xy=q,angle=a,l=l,w=w))
                break

def services():
    for site in extras:
        q,a,l,w,name=(site[k] for k in ('xy','angle','l','w','name'))
        im.roof(q,a,l,w,TILE if 'bake' in name else SLATE,16,True)
        if name=='Temple baths': im.pool(q,3)
    # Herb beds, orchards, coppice and enclosed kitchen gardens.
    from scipy.spatial import cKDTree
    fronts=cKDTree([t['xy'] for t in lots])
    for _ in range(3500):
        p=rand(180,770),rand(-160,508)
        if not value(district,p) or value(busy,p):continue
        dist,idx=fronts.query(p)
        if dist>18 or slope[round(860-p[1]),round(240+p[0])]>.26: continue
        a=lots[idx]['angle']
        if lot(p,a,8,6):
            im.box(p,a,8,6,OAK,2)
            im.box(p,a,7,5,(105,77,50),0)
            for j in [-1.7,-.55,.55,1.7]:
                c=pick([(91,110,52),(122,125,52),STRAW])
                im.box(point(p,a,0,j),a,6.5,.72,c,1)
                for k in range(-3,4): im.disc(point(p,a,k,j),.34,color(c,rand(.83,1.35)),2)
            im.tree(point(p,a,3,2),rand(1.1,2.1),1)
    for ps in lanes:
        for q,a in stations(ps,12):
            p=point(q,a,0,pick([-1,1])*4)
            if lot(p,a,3,2):
                im.box(p,a,3,2,OAK,3)
                im.box(p,a,2.2,1.4,STRAW,4)
    for _ in range(8000):
        p=rand(0,940),rand(-185,733)
        if not value(district,p) or value(busy,p):continue
        r=rand(1.6,4.3)
        if lot(p,0,2*r,2*r):
            im.tree(p,r,pick([0,0,1]))

def fields():
    # Clipped field parcels. Work on the dirt beneath the existing structures
    # so no furrow can overpaint a road, creek or town.
    cropmask=np.zeros_like(busy)
    cropmask[im.rgb[:,:,0]>0]=1
    cropmask|=busy
    cropmask|=bluff
    cropmask|=cv.resize((slope>.32).astype('uint8'),(W,H),interpolation=cv.INTER_NEAREST)
    for p,a,cols,rows,l,w in [((80,-414),.29,5,5,105,53),((362,-386),-.12,3,5,79,39),
                             ((696,-458),-.34,4,4,90,42),((923,-413),.34,3,4,61,33),
                             ((911,-114),.22,4,3,61,26),((-89,-177),-.47,3,4,66,34)]:
        for j in range(rows):
            for i in range(cols):
                q=point(p,a,(i-(cols-1)*.5)*l+rand(-8,8),(j-(rows-1)*.5)*w)
                if not (-200<q[0]<1030 and -555<q[1]<0): continue
                angle=a+rand(-.07,.07)
                col=pick([(141,114,64),(100,110,56),(184,144,66),(123,85,48),(155,149,74)])
                length=l*rand(.8,.99)
                width=w*rand(.78,.98)
                x,y=px(q)
                r=int(S*(length+width)*.65)
                roi=np.s_[max(y-r,0):y+r,max(x-r,0):x+r]
                before=im.rgb[roi].copy()
                im.box(q,angle,length,width,FIR)
                im.box(q,angle,length-2,width-2,col)
                for k in np.arange(2,width-2,1.65):
                    im.box(point(q,angle,0,k-width/2),angle,length-3,.64,color(col,rand(.67,.9)))
                sel=cropmask[roi]>0
                im.rgb[roi][sel]=before[sel]
                polygon(cropmask,corners(q,angle,length+1,width+1))
                for s in [-1,1]:
                    for k in range(6):
                        t=point(q,angle,rand(-length*.5,length*.5),s*width*.5)
                        if -236<t[0]<1256 and -556<t[1]<854 and lot(t,0,4,4): im.tree(t,1.65)
    # Windbreaks, willow banks and sparse tundra pines. Avoid a forested bluff.
    bank=cv.dilate(river.astype('uint8'),np.ones((37,37),np.uint8))
    for _ in range(410):
        p=rand(-230,1250),rand(-550,850)
        x,y=round(p[0])+240,860-round(p[1])
        if value(bluff,p) or value(edge,p):continue
        if not bank[y,x] and p[1]>0 and rand(0,1)<.56: continue
        for i in range(rng.randint(5,42)):
            t=point(p,rand(0,2*pi),rand(1,40))
            if not (-232<t[0]<1252 and -552<t[1]<852): continue
            if value(bluff,t) or value(edge,t) or value(busy,t) or value(cropmask,t): continue
            r=rand(1.2,4.7)
            if lot(t,0,r*1.65,r*1.65,0):
                im.tree(t,r,int(rand(0,1)<(.45 if bank[y,x] else .16)))
    # Scatter weathered talus along the scarps.
    for _ in range(50000):
        x,y=rng.randrange(6,1494),rng.randrange(6,1414)
        if slope[y,x]<.52 or busy[y*S,x*S] or im.rgb[y*S,x*S,0]: continue
        p=(x-240,860-y)
        r=rand(.3,1.95)
        im.disc(p,r,color(iron,rand(.8,1.5)),2)
        im.disc(point(p,2.35,r*.36),r*.65,color(limestone,rand(.72,1.28)),3)

def ledger():
    checks=[]
    for i,f in enumerate(wards['districts'],1):
        entries=[t for t in lots if i==t['ward']]
        gross=sum(t['l']*t['w']*1.44*t['floors'] for t in entries)
        share=.62 if i in (6,7,8,9,10,11) else .8
        cap=math.floor(gross*.78*share/50)
        checks.append(dict(id=f['id'],name=f['name'],target=f['pop_target'],roofs=len(entries),
            gross_m2=round(gross),housing_share=share,households=cap,people=math.floor(cap*.95)*5))
    loc=[]
    for f in sorted(wards['landmarks_26'],key=lambda x:x['num']):
        p=pins[str(f['num'])]
        loc.append(dict(num=f['num'],name=f['name'].split(' (')[0],xy=p,anchor=f['xy'],
                        offset_m=round(math.dist(p,f['xy'])*1.2,1),district=f['district']))
    # Retain the intended distribution as a test. Redistribute the shortfall
    # in whole five-person households across wards with spare screened floor.
    available=sum(w['people'] for w in checks)
    for w in checks:
        w['alternative']=min(w['target'],w['people'])
    remaining=min(10000,available)-sum(w['alternative'] for w in checks)
    while remaining>0:
        w=min((w for w in checks if w['alternative']<w['people']),
              key=lambda v:v['alternative']/v['people'])
        w['alternative']+=5
        remaining-=5
    return dict(landmarks=loc,wards=checks,homes=lots,services=extras,paths=alternates,lanes=lanes)

def publish(data):
    template=Path(__file__).with_name('whiterun_atlas.html.in')
    if not template.exists(): return
    info={k:data[k] for k in ['landmarks','wards','services','homes']}
    info['screen']=[]
    for route,(ps,_,_) in zip(traffic['roads'],roads):
        if route['id'] not in alternates: continue
        run=sum(math.dist(p,q) for p,q in zip(ps,ps[1:]))*1.2
        def z(p):
            return float(ground[round(860-p[1]),round(p[0]+240)])
        rise=z(ps[-1])-z(ps[0])
        info['screen'].append(dict(id=route['id'],run=round(run,1),rise=round(rise,1),
            mean=round(abs(rise)/run*100,1),limit=route['design_peak_grade_pct']))
    info['network']=[dict(name=r['name'],xy=r['pts']) for r in sewer['trunks']]
    info['water']=[r['pts'] for r in water['potable_runs']]
    info['roads']=[dict(id=r['id'],xy=catmull_rom(r['raw_pts'],6),length=r['len_m'],rise=r['rise_m'],
                        peak=r['terrain_peak_18m_pct'],limit=r['design_peak_grade_pct']) for r in traffic['roads']]
    html=template.read_text(encoding='utf8').replace('__ATLAS__',json.dumps(info,ensure_ascii=False))
    (urban/'Whiterun-Expanded.html').write_text(html,encoding='utf8')

if __name__=='__main__':
    if '--viewer' in sys.argv:
        publish(read(path))
    else:
        if not {'--late','--proof','--finish'}.intersection(sys.argv):
            base=land((blur(dem,2)[::-1]-6.2)*1.2,river)
            save(1,base)
        rivers()
        if not {'--late','--proof','--finish'}.intersection(sys.argv):
            save(2,base)
            del base
        graded=land(ground,river)
        stone()
        portals()
        save(3,graded)
        streets()
        save(4,graded)
        landmarks()
        save(5,graded)
        housing()
        save(6,graded)
        services()
        save(7,graded)
        fields()
        data=ledger()
        path.write_text(json.dumps(data,indent=1),encoding='utf8')
        publish(data)
        save(8,graded)

