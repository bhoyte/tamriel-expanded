"""Read local Whiterun land overrides and static placement measurements in memory."""
import mmap
import struct
import numpy as np
from site_survey import MASTER, CITY, fields, records

def measure():
    names, bounds, cells, tiles = {}, {}, {}, {}
    placements=[]
    with MASTER.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        for tag,form,w,cell,raw in records(data,0,len(data)):
            if tag not in (b'CELL',b'LAND',b'REFR'):
                d=dict(fields(raw))
                names[form]=d.get(b'EDID',b'').rstrip(b'\0').decode(errors='replace')
                if b'OBND' in d: bounds[form]=struct.unpack('<6h',d[b'OBND'])
                continue
            world=names.get(w)
            if world not in ('WhiterunWorld','Tamriel'):continue
            if tag==b'CELL':
                xy=dict(fields(raw)).get(b'XCLC')
                if xy:cells[form]=struct.unpack('<ii',xy[:8])
            elif tag==b'LAND' and cell in cells:
                x,y=cells[cell]
                if not (2<=x<=9 and -5<=y<=3):continue
                v=dict(fields(raw))[b'VHGT']
                a=np.frombuffer(v[4:1093],np.int8).reshape(33,33).astype(float)
                a[:,0]=a[:,0].cumsum()+struct.unpack_from('<f',v)[0]
                tiles[world,x,y]=a.cumsum(axis=1)*8
            elif tag==b'REFR':
                d=dict(fields(raw))
                if b'DATA' not in d:continue
                x,y,z,_,_,theta=struct.unpack('<6f',d[b'DATA'])
                if not (13500<x<34000 and -19000<y<5000):continue
                base=int.from_bytes(d.get(b'NAME',b''),'little')
                key=names.get(base,'')
                if not key:continue
                scale=struct.unpack('<f',d[b'XSCL'])[0] if b'XSCL' in d else 1.
                placements.append((world,key,round(x),round(y),round(z),round(-np.degrees(theta),2),scale,bounds.get(base)))
    return tiles,placements

def reference():
    from scipy.ndimage import map_coordinates
    from site_survey import read_master,approach
    tiles,objects=measure()
    rev=CITY['planning_revision']
    scale=np.array(rev['scale_m_per_unit_xyz'])
    origin=np.array(rev['origin_game_xyz'])
    assert scale[0]==scale[1]==scale[2]
    shift=lambda pos: ((np.array(pos)-origin)*scale).round(2).tolist()
    refs={(row[0],row[1],*row[2:5]) for row in objects}
    for a in rev['additional_city_origins']:
        assert (a['world'],a['record'],*a['xyz']) in refs, a
    # Recheck editor names as well as base objects on the approach.
    _,base,_=read_master(MASTER)
    road=approach(base)[3][4:18]
    points={a['id']:shift(a['xyz']) for a in CITY['anchors']+rev['additional_city_origins']}
    groups={'walls':[],'doors':[],'water':[],'homes':[]}
    for w,n,x,y,z,angle,s,b in objects:
        if w=='Tamriel' and x<19350 and -9700<y<-3000 and n.startswith('WRWall') and 'LOD' not in n and 'Coll' not in n:
            groups['walls'].append([n,*shift([x,y,z]),float(angle)])
        if w!='WhiterunWorld' or 'Destroyed' in n: continue
        key=None
        if n.startswith(('WRWallCap','WRWallCurve','WRWallStr','WRWallTower01')) and 'CollPiece' not in n:key='walls'
        if n.startswith(('WRDragonDoor','WRCastleDoor')):key='doors'
        if n.startswith(('WRRapidRocks','WRPondStairs','FXWaterfall','WRTreeCircleWater','WRWaterPool','WRStairsStream','WRWallWaterGrate')):key='water'
        if n.startswith(('WRHouse','WRBreezehome','WRGuardHouse01','WRHallOftheDead','WRTempleOfK','WRJorvaskr01','WRCastleMainBuilding','WRCastleEntrance','WRSkyForge01','WRMarketStand')) and b and n not in ('WRSkyForge01Door01','WRGuardHouse01Arch01','WRJorvaskr01BackPorch01'):
            key='homes'
        if key:
            item=[n,*shift([x,y,z]),float(angle)]
            if key=='homes':
                # Registered bounds for context only. Some boxes enclose platforms or rocks.
                item.append((np.array([*b[:2],*b[3:5]])*s*scale[0]).round(1).tolist())
            groups[key].append(item)
    # Use both surfaces separately at seams. Never interpolate through cell boundaries.
    def merged(city):
        cols=[]
        for j in range(-5,4):
            row=[]
            for i in range(2,10):
                base=tiles['Tamriel',i,j]
                row.append(tiles.get(('WhiterunWorld',i,j),base) if city else base)
            cols.append(np.hstack(row))
        return np.vstack(cols)
    layers=[merged(False),merged(True)]
    changes=[]
    for w,i,j in tiles:
        if w!='WhiterunWorld':continue
        diff=tiles[w,i,j]-tiles['Tamriel',i,j]
        changes.append([*shift([4096*i,4096*j,origin[2]])[:2],round(float(np.max(abs(diff)))*scale[0],2)])
    def sample(x,y,city=True):
        a,b=np.broadcast_arrays(x,y)
        u=(a/scale[0]+origin[0])/128-64
        v=(b/scale[1]+origin[1])/128+160
        return (map_coordinates(layers[int(city)],[(v+np.floor(v/32)).ravel(),(u+np.floor(u/32)).ravel()],order=1,mode='nearest').reshape(a.shape)-origin[2])*scale[2]
    return dict(points=points,groups=groups,cells=changes,approach=[shift(rec[1:]) for rec in road]),sample
