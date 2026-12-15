"""Whiterun terrain feasibility study. Read local base-master measurements only."""
from pathlib import Path
import argparse
import json
import mmap
import struct
import zlib
import numpy as np
import cv2
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
from whiterun import district_model, load, ROOT

DEST = ROOT/'pipeline'/'survey'
MASTER = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Skyrim Special Edition\Data\Skyrim.esm')
H, V = .055, .032
ORIGIN = np.array([16000, -10000, -4800])
STEP = 2
MIN = -600
MAX = 1400
CITY = load('city_manifest')


def records(data, start, end, world=0, cell=0, nav=False, survey=False):
    while start < end:
        tag, size, flags, form = struct.unpack_from('<4sIII', data, start)
        extra = (b'TREE',b'FLOR',b'SCOL') if survey else ()
        if tag == b'GRUP':
            if form != 0 or data[start+8:start+12] in (b'WRLD',b'STAT',b'ACTI',b'DOOR',b'MSTT')+extra:
                yield from records(data,start+24,start+size,flags if form==1 else world,
                                   flags if form==6 else cell,nav,survey)
            start += size
            continue
        start += 24
        if tag in (b'WRLD',b'STAT',b'ACTI',b'DOOR',b'MSTT',b'REFR',b'CELL',b'LAND')+extra or (nav and tag==b'NAVM'):
            raw = data[start:start+size]
            if flags & 0x40000:
                raw = zlib.decompress(raw[4:])
            if survey:
                yield tag, form, world, cell, raw, flags
            else:
                yield tag, form, world, cell, raw
        start += size


def fields(raw):
    i=0
    while i+6<=len(raw):
        tag,n=struct.unpack_from('<4sH',raw,i)
        i+=6
        if tag==b'XXXX':
            n=struct.unpack_from('<I',raw,i)[0]
            tag=raw[i+4:i+8]
            i+=10
        yield tag,raw[i:i+n]
        i+=n


def read_master(path):
    cells, terrain, names, sizes = {}, {}, {}, {}
    refs = set()
    with path.open('rb') as handle, mmap.mmap(handle.fileno(),0,access=mmap.ACCESS_READ) as data:
        for tag,form,w,cell,raw in records(data,0,len(data)):
            if tag not in (b'CELL',b'LAND',b'REFR'):
                d=dict(fields(raw))
                name=d.get(b'EDID',b'').rstrip(b'\0').decode(errors='replace')
                names[form]=name
                if b'OBND' in d:
                    sizes[name]=struct.unpack('<6h',d[b'OBND'])
                continue
            if names.get(w) not in ('Tamriel','WhiterunWorld'):
                continue
            if tag==b'CELL':
                xy=dict(fields(raw)).get(b'XCLC')
                if xy:
                    cells[form]=struct.unpack('<ii',xy[:8])
            elif tag==b'LAND' and names[w]=='Tamriel' and cell in cells:
                x,y=cells[cell]
                if not (1<=x<=10 and -6<=y<=4):
                    continue
                v=dict(fields(raw))[b'VHGT']
                h=np.frombuffer(v[4:1093],np.int8).reshape((33,33)).astype(float)
                h[:,0]=h[:,0].cumsum()+struct.unpack('<f',v[:4])[0]
                terrain[x,y]=h.cumsum(axis=1)*8
            elif tag==b'REFR':
                d=dict(fields(raw))
                if b'DATA' not in d:
                    continue
                pos=tuple(round(x) for x in struct.unpack('<3f',d[b'DATA'][:12]))
                if 14000<=pos[0]<=34000 and -19000<=pos[1]<=5000:
                    for key in (names.get(int.from_bytes(d.get(b'NAME',b''),'little')),
                                d.get(b'EDID',b'')[:-1].decode(errors='replace')):
                        refs.add((names[w],key,pos))
    for (x,y),h in terrain.items():
        for neigh,edge,other in [((x+1,y),h[:,-1],(slice(None),0)),((x,y+1),h[-1,:],(0,slice(None)))]:
            if neigh in terrain and not np.array_equal(edge,terrain[neigh][other]):
                raise ValueError(f"Exterior terrain seam at {x},{y}")
    for a in CITY['anchors']:
        if (a['world'],a['record'],tuple(a['xyz'])) not in refs:
            raise ValueError("Recheck anchor "+a['id'])
    raw=np.block([[terrain[x,y][:-1,:-1] for x in range(1,11)] for y in range(-6,5)])
    return raw,refs,sizes


# Reference origins order the road. Extra points are proposed curves and deck levels.
def approach(refs):
    trace=[
        ('',17300,-17400,-4750),('',17400,-14100,-4775),
        ('RoadCurve90R01',17567,-13341,-4757),('RoadStraight02',17372,-12285,-4727),
        ('RoadCurveLong45R01',17213,-10941,-4737),('RoadChunkL01',16629,-10085,-4742),
        ('RoadCurveLong45R01',16259,-8852,-4618),('RoadCurveLong45R01',15936,-6976,-4460),
        ('WRWoodBridge01',15840,-5920,-4288),('RoadCurveLong45R01',16162,-4773,-4195),
        ('RoadStraight02',17029,-4255,-3966),('RoadChunkL03',17773,-4258,-3881),
        ('RoadChunkL03',17933,-4699,-3911),('WRDrawBridge01',18096,-5330,-3802),
        ('RoadStraight02',18110,-6479,-3828),('RoadChunkL03',18050,-7248,-3800),
        ('RoadStraight02',18673,-7397,-3687),('WhiterunMainGateRef',19312,-7424,-3520),
        ('',20300,-7424,-3500),('',22659,-7615,-3470),('',24675,-7391,-3380)]
    for key,*pos in trace:
        if key and ('Tamriel',key,tuple(pos)) not in refs:
            raise ValueError(key)
    p=(np.array([v[1:] for v in trace])-ORIGIN)*[H,H,V]
    # Road objects have different pivots. Smooth the switchback and grade the approach.
    p[2:6,2]=[-.2,1.2,1.7,2.9]
    p[11:16,2]=[28.7,29.3,30.5,31.5,33.]
    p[11,:2]=[95,310]
    p[12,:2]=[112,291]
    p[15,:2]=[118,161]
    chain=np.r_[0,np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1).cumsum()]
    t=np.unique(np.r_[np.arange(0,chain[-1],1.5),chain])
    route=np.c_[CubicSpline(chain,p[:,:2])(t),PchipInterpolator(chain,p[:,2])(t)]
    distance=np.r_[0,np.linalg.norm(np.diff(route[:,:2],axis=0),axis=1).cumsum()]
    station=distance[np.searchsorted(t,chain)]
    return route, distance, station, trace


def zone_poly(z):
    return np.array(z['polygon'])*[1.1,-1.1]+[0,770]


def height(grid,xy):
    return map_coordinates(grid,((np.asarray(xy)-MIN)/STEP).T[::-1],order=1,mode='nearest')


def layout(raw,refs,sizes):
    route,dist,stations,trace=approach(refs)
    zones=district_model(CITY,load('urban_plan'))
    # Evaluate the prior allocation on exterior ground before any proposed grading.
    grades=np.hypot(*np.gradient(raw))*V/(128*H)
    audit=[]
    for z in zones:
        mask=np.zeros(raw.shape,np.uint8)
        q=(zone_poly(z)/H+ORIGIN[:2]-[4096,-24576])/128
        cv2.fillPoly(mask,[np.rint(q).astype(np.int32)],1)
        values=grades[mask>0]
        audit.append(dict(district=z['name'],below15=round(100*(values<=.15).mean(),1),
                          below25=round(100*(values<=.25).mean(),1),housing_share=z['plot_share_pct']))
    # Design an independent landscape from 50 m neighbourhoods, then terrace the streets.
    rng=np.random.default_rng(403)
    yy,xx=np.mgrid[MIN:MAX+1:STEP,MIN:MAX+1:STEP]
    sample=gaussian_filter(raw,3.6)[::7,::7]
    g=map_coordinates(sample,[(yy/H+14576)/(128*7),(xx/H+11904)/(128*7)],mode='nearest')
    g=(g+4800)*V
    for size,amplitude in [(30,1.6),(90,.45),(255,.12)]:
        g+=cv2.resize(rng.standard_normal((size,size)),g.shape,interpolation=cv2.INTER_CUBIC)*amplitude
    def pad(x,y,z,r,falloff):
        a=np.clip(1-(np.hypot(xx-x,yy-y)-r)/falloff,0,1)
        g[:]+=a*a*(3-2*a)*(z-g)
    pad(677,645,115,68,72)
    pad(592,554,95,22,40)
    pad(484,327,56,25,20)
    pad(437,386,69,22,28)
    pad(107,-4,5.9,21,25)
    pad(201,142,41,30,34)
    pad(477,144,45.4,37,27)
    # Secondary roads outside the walls and up through the civic terraces.
    extra=[[[75,-201],[234,-286],[416,-299],[670,-258],[949,-122],[1170,151]],
           [[479,143],[484,327],[485,411],[590,554],[677,645]]]
    roads=[route]
    for p in extra:
        p=np.array(p)
        chain=np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
        xy=CubicSpline(chain,p)(np.linspace(0,chain[-1],round(chain[-1])))
        roads.append(np.c_[xy,gaussian_filter(height(g,xy),5)])
    for i,path in reversed(list(enumerate(roads))):
        d,idx=cKDTree(path[:,:2]).query(np.c_[xx.ravel(),yy.ravel()])
        d=d.reshape(g.shape)
        idx=idx.reshape(g.shape)
        a=np.clip(1-(d-(6 if i==0 else 5))/13,0,1)
        g+=a*a*(3-2*a)*(path[idx,2]-g)
        if i==0:
            for j,length in [(8,13),(13,18)]:
                channel=np.clip(1-(abs(dist[idx]-stations[j])-(length-5))/6,0,1)
                g-=channel*np.clip((30-d)/10,0,1)*(3.8 if j==8 else 8.5)
    docks=[(stations[j],length) for j,length in [(8,13),(13,18)]]
    approach_len=stations[17]-stations[4]
    rise=route[np.searchsorted(dist,stations[17]),2]-route[np.searchsorted(dist,stations[4]),2]
    summary=dict(anchors_checked=len(CITY['anchors']),exterior_cells=110,
                 horizontal=H,vertical=V,slope_screen=audit,road_stations=[
                     dict(source=key or 'design',game_xyz=pos,chain_m=round(stations[j],1),
                          deck_z_m=round(route[np.searchsorted(dist,stations[j]),2],2))
                     for j,(key,*pos) in enumerate(trace)],
                 approach_m=round(approach_len,1),rise_m=round(rise,1),
                 bounds={n:sizes[n] for n in ('WRWallMainGate01EXT','WRHouseStables01','WRDoorMainGate01',
                        'WRWallTower01','WRCastleMainBuilding01LOD','WRWallGateDrawBridge01')})
    np.savez_compressed(DEST/'land.npz',land=g.astype('f'),main=route,chain=dist,bridges=docks,outer=roads[1],civic=roads[2])
    (DEST/'measurements.json').write_text(json.dumps(summary,indent=2))
    print(audit,round(approach_len),round(rise,1))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--master',type=Path,default=MASTER)
    DEST.mkdir(parents=True,exist_ok=True)
    layout(*read_master(parser.parse_args().master))
