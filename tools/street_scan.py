"""Sample the assembled Flow04 set, omitting market props that will be replaced."""
import bpy,json,numpy as np
from pathlib import Path
s=bpy.context.scene
root=Path(bpy.data.filepath).parent
assert Path(bpy.data.filepath).stem=='Whiterun-Flow04'
out=root/'street'
out.mkdir(exist_ok=True)
mesh=s.objects['Valley | registered hill and distant ranges'].data
v=np.empty((len(mesh.vertices),3),'f4');mesh.vertices.foreach_get('co',v.ravel())
width=np.count_nonzero(v[:,1]==v[0,1])
assert width**2==len(v)
g=v.reshape(width,width,3)
print(g[0,0],g[-1,-1],flush=True)
s.objects['Market and stables'].hide_set(True)
dg=bpy.context.evaluated_depsgraph_get()
names={'':0}
x0,y0=-200,-260
z=np.full((820,1101),-999.,'f4')
ids=np.zeros_like(z,'i2')
for j in range(z.shape[0]):
    for i in range(z.shape[1]):
        hit,pt,_,_,ob,_=s.ray_cast(dg,(i+x0,j+y0,380),(0,0,-1),distance=600)
        if hit:
            z[j,i]=pt.z
            ids[j,i]=names.setdefault(ob.name,len(names))
np.savez_compressed(out/'survey.npz',z=z,ids=ids,names=list(names),origin=(x0,y0),terrain=g[:,:,2],lo=g[0,0,0])
print(len(names),flush=True)
