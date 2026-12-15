"""City and surrounding landscape measurements, registered to the existing atlas."""
from collections import Counter
import json
import mmap
import struct
import subprocess
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from market_survey import PY,MASTER,ROOT,UNIT,ORIGIN,records,fields,nav_faces
from height_grid import raster

DEST=ROOT/'pipeline/survey/city'
WORLDS=('WhiterunWorld','Tamriel')
# All integer design metre samples inside the selected complete exterior LAND cells.
GRID=[-429,-801]
SHAPE=(2253,2028)
X=np.arange(SHAPE[1])+GRID[0]
Y=np.arange(SHAPE[0])+GRID[1]
CELL=4096*UNIT
CELLS={(i,j) for i in range(2,11) for j in range(-6,4)}


def category(name,path):
    n=name.lower()
    if 'destroyed' in n or 'lod' in n or 'collpiece' in n:return None
    if n.startswith('wrrapidrocks'):return 'rock'
    if n.startswith('treewrtemple'):return 'tree'
    if path.startswith('water/') or n.startswith('fxwaterfall') and 'mist' not in n:return 'water'
    if path.startswith('landscape/roads/'):return 'road'
    if path.startswith(('landscape/rocks/','landscape/dirtcliffs/','landscape/mountains/','landscape/tundra/')):return 'rock'
    if not path.startswith('architecture/'):return None
    if n.startswith(('wrfence','fencewoven','wrwalltotem','wrwallrubblepile','wrwalltowerchunk')) and 'door' not in n:return 'obstacle'
    if n.startswith(('wrwall','wrpondwall','wrfence','fencewoven')) and 'door' not in n:return 'wall'
    if 'door' in n:return 'door'
    if 'river' in n or 'stream' in n or 'waterfall' in n or n in ('wrwaterpool01','wrtreecirclewater01act'):return 'water'
    if n.startswith('wrmainroad'):return 'road'
    if 'bridge' in n or 'stairs' in n or n.startswith(('wrscaframp','wrscafstr')):return 'passage'
    if n.startswith(('wrtercloud','wrterwind','wrtreecircle01','wrstableplat','sfarmhousewindmilldirt')) or 'platform' in n or 'base' in n:return 'platform'
    if n.startswith(('wrhouse','wrcastle','wrguardhouse','wrmarketstand','wrbreezehome','wrjorvaskr','wrhallofthedead','wrtempleofk','wrskyforge01','wrscafguardtower','farmhousewindmillwr','wrstable')):return 'building'
    return 'detail'


def collect():
    bases,tiles,cells,items={},{},{},[]
    nav={w:np.full(SHAPE,np.nan,'f4') for w in WORLDS}
    counts=Counter()
    seen={}
    with MASTER.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        for tag,form,w,c,raw,flags in records(data,0,len(data),nav=True,survey=True):
            if tag not in (b'LAND',b'CELL',b'NAVM',b'REFR'):
                d=dict(fields(raw))
                bases[form]=(d.get(b'EDID',b'')[:-1].decode(errors='replace'),
                             d.get(b'MODL',b'')[:-1].decode(errors='replace').lower().replace(chr(92),'/'))
                continue
            world=bases.get(w,('',))[0]
            if world not in WORLDS or flags&32:continue
            d=dict(fields(raw))
            if tag==b'CELL':
                if b'XCLC' in d:cells[form]=struct.unpack_from('<ii',d[b'XCLC'])
            elif tag==b'LAND':
                if c not in cells:continue
                ij=cells[c]
                if world==WORLDS[0]:assert ij in CELLS,ij
                if ij not in CELLS:continue
                v=d[b'VHGT']
                a=np.frombuffer(v[4:1093],np.int8).reshape(33,33).astype(float)
                a[:,0]=a[:,0].cumsum()+struct.unpack_from('<f',v)[0]
                tiles[world,*ij]=(a.cumsum(axis=1)*8-ORIGIN[2])*UNIT
            elif tag==b'NAVM' and b'NVNM' in d:
                if world=='Tamriel' and cells.get(c) not in CELLS:continue
                faces=nav_faces(d[b'NVNM'],w)
                raster(nav[world],faces,GRID,1.)
                counts[world+' nav records']+=1
            elif tag==b'REFR' and b'DATA' in d:
                pos=struct.unpack('<6f',d[b'DATA'])
                pivot=(np.array(pos[:3])-ORIGIN)*UNIT
                if world=='Tamriel' and not (X[0]-200<pivot[0]<X[-1]+200 and Y[0]-200<pivot[1]<Y[-1]+200):continue
                name,path=bases.get(int.from_bytes(d.get(b'NAME',b''),'little'),('',''))
                family=category(name,path)
                if not family or not path.endswith('.nif'):continue
                scale=struct.unpack('<f',d.get(b'XSCL',struct.pack('<f',1)))[0]
                # Negative intrinsic X, Y, Z. Verified against tilted exterior roads. All market anchors are yaw only.
                matrix=Rotation.from_euler('XYZ',-np.array(pos[3:])).as_matrix()*UNIT*scale
                key=(world,path,*pos,scale)
                rec=dict(id=f'{form:08X}',world=world,name=name,model='meshes/'+path,
                    group=family,matrix=matrix.tolist(),pivot=pivot.tolist(),conditional=b'XESP' in d,
                    disabled=bool(flags&0x800),tilt=max(abs(pos[3]),abs(pos[4]))>.0001)
                if key in seen:
                    counts[world+' coincident']+=1
                    index=seen[key]
                    if items[index]['disabled'] and not rec['disabled']:items[index]=rec
                else:
                    seen[key]=len(items)
                    items.append(rec)
    return items,nav,tiles,counts


def land_grid(tiles):
    # Project two triangles per native quad. Alternate diagonals and keep the other
    # diagonal as a sensitivity check. Never triangulate between different tiles.
    out={k:np.full(SHAPE,np.nan,'f4') for k in ['land','exterior','diagonal']}
    changes=[]
    joins=[]
    for i,j in sorted(CELLS):
        raw=tiles['Tamriel',i,j]
        a=tiles.get(('WhiterunWorld',i,j),raw)
        if ('WhiterunWorld',i,j) in tiles:
            changes.append([i,j,round(float(abs(a-raw).max()),2)])
        for u,v,edge,opp in [(i+1,j,a[:,-1],(slice(None),0)),(i,j+1,a[-1],(0,slice(None)))]:
            if (u,v) in CELLS:
                neighbor=tiles.get(('WhiterunWorld',u,v),tiles['Tamriel',u,v])
                gap=float(np.max(abs(edge-neighbor[opp])))
                if gap>.001:joins.append([i,j,u,v,round(gap,2)])
        bx,by=(np.array([i,j])*4096-ORIGIN[:2])*UNIT
        sl=np.s_[np.searchsorted(Y,by):np.searchsorted(Y,by+CELL),np.searchsorted(X,bx):np.searchsorted(X,bx+CELL)]
        x,y=np.meshgrid((X[sl[1]]-bx)/(128*UNIT),(Y[sl[0]]-by)/(128*UNIT))
        ix,iy=np.clip(x.astype(int),0,31),np.clip(y.astype(int),0,31)
        dx,dy=x-ix,y-iy
        def planes(z):
            a,b,c,d=z[iy,ix],z[iy,ix+1],z[iy+1,ix],z[iy+1,ix+1]
            plane=a+(b-a)*dx+(c-a)*dy
            diff=d-c-b+a
            p=plane+np.minimum(dx,dy)*diff
            q=plane+np.maximum(0,dx+dy-1)*diff
            return np.where((ix+iy)%2,p,q),abs(q-p)
        out['land'][sl],out['diagonal'][sl]=planes(a)
        out['exterior'][sl]=planes(raw)[0]
    assert all(np.isfinite(g).all() for g in out.values())
    return out,changes,joins


def main():
    DEST.mkdir(exist_ok=True,parents=True)
    items,nav,tiles,counts=collect()
    arrays,changes,joins=land_grid(tiles)
    print('Tiles',len(tiles),'city',changes,'seam differences',joins,flush=True)
    print(counts,len(items),Counter(r['group'] for r in items),flush=True)
    stats=dict(counts=counts,cells=changes,joins=joins,exteriorCells=len(CELLS),origin=GRID,shape=SHAPE)
    (DEST/'terrain.json').write_text(json.dumps(stats))
    np.savez_compressed(DEST/'terrain.npz',**arrays,nav=nav['WhiterunWorld'],outsideNav=nav['Tamriel'])
    job=dict(items=items,data=str(MASTER.parent),origin=GRID,shape=SHAPE)
    subprocess.run([PY,Path(__file__).with_name('city_mesh.py')],input=json.dumps(job),text=True,check=True)
    inventory=json.loads((DEST/'inventory.json').read_text())
    for w in WORLDS:print(w,Counter(r['status'] for r in inventory if r['world']==w))


if __name__=='__main__':
    main()
