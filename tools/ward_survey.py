"""Read only authored EP01 triangles in survey metres. Used for set dressing and access checks."""
from episode_mesh import BASE
import json,struct,io
import numpy as np
from PIL import Image
rows={r['name']:r for f in ['context','estates'] for r in json.loads((BASE/(f+'.json')).read_text())}

def read(name):
    raw=(BASE/(name+'.glb')).read_bytes()
    n=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+n])
    def get(i):
        v=doc['bufferViews'][i]
        a=28+n+v['byteOffset']
        return raw[a:a+v['byteLength']]
    verts=np.frombuffer(get(0),'<f4').reshape(-1,3,3)[:,:,[0,2,1]]*[1,-1,1]+rows[name]['centre']
    if name.startswith('Ward'):return verts,None
    atlas=np.asarray(Image.open(io.BytesIO(get(doc['images'][0]['bufferView']))))
    uv=(np.frombuffer(get(2),'<f4').reshape(-1,3,2)[:,0]*len(atlas)).astype(int)
    return verts,atlas[uv[:,1],uv[:,0]]

def local(name):
    t,c=read(name)
    keep=((t.max(1)[:,:2]>[232,67]) & (t.min(1)[:,:2]<[303,151])).all(1)
    return t[keep]

class Surface:
    def __init__(self,t):
        self.t=t
        self.lo=t.min(1)
        self.hi=t.max(1)
    def __call__(self,x,y,limit=1000):
        ids=np.flatnonzero((self.lo[:,0]<=x)&(x<=self.hi[:,0])&(self.lo[:,1]<=y)&(y<=self.hi[:,1])&(self.lo[:,2]<limit))
        a,b,c=self.t[ids].transpose(1,2,0)
        b=b-a;c=c-a
        d=b[0]*c[1]-c[0]*b[1]
        with np.errstate(invalid='ignore',divide='ignore'):
            u=((x-a[0])*c[1]-(y-a[1])*c[0])/d
            v=((y-a[1])*b[0]-(x-a[0])*b[1])/d
            z=a[2]+b[2]*u+c[2]*v
            return np.max(z[(u>=-1e-6)&(v>=-1e-6)&(u+v<1.000001)&(z<limit)],initial=-999.)
if __name__=='__main__':
    for name in ['Warmaidens','WorkApron']:
        t,c=read(name)
        print(name,rows[name]['centre'])
        for col in np.unique(c,axis=0):
            f=t[(c==col).all(1)]
            print(bytes(col).hex(),len(f),f.min((0,1)).round(1),f.max((0,1)).round(1))
    for name in rows:
        t=local(name)
        if len(t):print(name,len(t),t.min((0,1)).round(1),t.max((0,1)).round(1))

