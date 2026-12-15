"""Measure original road, walkable areas and model envelopes on a shared local grid."""
import json
import mmap
import os
import struct
import subprocess
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from site_survey import MASTER,ROOT,CITY,fields,records
from height_grid import raster
from city_survey import reference

OUT=ROOT/'pipeline/urban'
PY=Path(os.getenv('WHITERUN_BLENDER_PYTHON',r'C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe'))
ORIGIN=np.array(CITY['planning_revision']['origin_game_xyz'])
UNIT=CITY['planning_revision']['scale_m_per_unit_xyz'][0]
CORNER=[177,75]
STEP=.5
SHAPE=(271,741)
GROUPS={
 'road':'WRMainRoadPlains WRMainRoadPlains02 WRMainRoadMarket',
 'base':'WRGreyManeBase WRDrayGoodsBase WRDrunkenHuntsmanBase WRArcadiaBase01 WRBlackSmithBase WRBreezeBase WRStairsWater01',
 'house':'WRHouseGreyMane01 WRHouse02 WRHouseStores01 WRHouseStores02 WRBreezehome01 WRHouseBlackSmith01 WRHouseBanneredMare01 WRGuardHouse01 WRMarketStand01 WRMarketStand02 WRMarketStand03',
 'gate':'WRWallMainGate01',
}
TYPES={n:g for g,names in GROUPS.items() for n in names.split()}


def nav_faces(buf,world):
    # Skyrim v12 NVNM, as documented in xEdit's wbDefinitionsTES5.
    version,_,parent,_,_,n=struct.unpack_from('<IIIhhI',buf)
    assert version==12 and parent==world
    vertices=np.frombuffer(buf,'<f4',3*n,20).reshape(n,3)
    count=struct.unpack_from('<I',buf,20+12*n)[0]
    index=np.frombuffer(buf,'<u2',8*count,24+12*n).reshape(-1,8)[:,:3]
    assert (index<n).all()
    return ((vertices-ORIGIN)*UNIT)[index]


def survey():
    names={}
    chosen=[]
    nav=np.full(SHAPE,np.nan,dtype=np.float32)
    with MASTER.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        for tag,form,w,cell,raw in records(data,0,len(data),nav=True):
            if tag in (b'LAND',b'CELL'):continue
            if tag not in (b'REFR',b'NAVM'):
                d=dict(fields(raw))
                names[form]=(d.get(b'EDID',b'')[:-1].decode(errors='replace'),d.get(b'MODL',b'')[:-1])
                continue
            if names.get(w,('',))[0]!='WhiterunWorld':continue
            d=dict(fields(raw))
            if tag==b'NAVM':
                if b'NVNM' in d:raster(nav,nav_faces(d[b'NVNM'],w),CORNER,STEP)
                continue
            name,path=names.get(int.from_bytes(d.get(b'NAME',b''),'little'),('',b''))
            if name not in TYPES:continue
            x,y,z,rx,ry,rz=struct.unpack('<6f',d[b'DATA'])
            pivot=(np.array([x,y,z])-ORIGIN)*UNIT
            scale=struct.unpack('<f',d.get(b'XSCL',struct.pack('<f',1)))[0]
            assert max(abs(rx),abs(ry))<.0001,(name,rx,ry)
            matrix=Rotation.from_euler('z',-rz).as_matrix()*scale*UNIT
            chosen.append(dict(id=name,model='meshes/'+path.decode().lower().replace(chr(92),'/'),
                               pivot=pivot.tolist(),matrix=matrix.tolist(),conditional=b'XESP' in d))
    ids=[r['id'] for r in chosen]
    assert set(ids)==set(TYPES) and len(ids)==len(TYPES),ids
    job=dict(records=chosen,shape=SHAPE,step=STEP,origin=CORNER,data=str(MASTER.parent))
    subprocess.run([PY,Path(__file__).with_name('market_mesh.py')],input=json.dumps(job),text=True,check=True)
    with np.load(OUT/'market-samples.npz') as samples:
        layers={k:samples[k] for k in ids}
    layers['nav']=nav
    _,terrain=reference()
    y,x=np.indices(SHAPE)*STEP
    layers['land']=terrain(x+CORNER[0],y+CORNER[1])
    np.savez_compressed(OUT/'market-samples.npz',**layers)
    for k,a in layers.items():
        j,i=np.where(np.isfinite(a))
        if len(i):print(k,*(i.min()*STEP+177,i.max()*STEP+177,j.min()*STEP+75,j.max()*STEP+75),np.nanmin(a).round(1),np.nanmax(a).round(1))
    print('Conditional references', [r['id'] for r in chosen if r['conditional']])


if __name__=='__main__':
    survey()
