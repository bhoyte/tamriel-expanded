"""Local transfer of original set art only. No linked data or source textures."""
import json,struct,zlib
from pathlib import Path
import numpy as np
BASE=Path(__file__).resolve().parents[1]/'pipeline/unreal/transfer'
BASE.mkdir(parents=True,exist_ok=True)
origin=np.array([330.,130.,68.])
def u(i):return struct.pack('<I',i)
def png(rows):
    h,w,_=rows.shape
    b=lambda i:struct.pack('>I',i)
    def chunk(k,x):return b(len(x))+k+x+b(zlib.crc32(k+x))
    return bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',b(w)+b(h)+bytes([8,2,0,0,0]))+chunk(b'IDAT',zlib.compress(b''.join(bytes([0])+r.tobytes() for r in rows)))+chunk(b'IEND',b'')
def make(name,chunks,*,slots=None,centre=None):
    tri=np.concatenate([t for t,c in chunks]).astype('f4')
    col=np.concatenate([c for t,c in chunks])
    lo,hi=tri.min((0,1)),tri.max((0,1))
    pivot=np.round((hi+lo)/2,2)
    if centre is not None:pivot=np.array(centre,dtype='f4')
    if name=='AxisCheck':pivot[:]=0
    if name=='InnSteps':pivot[:]=[519.94,144,83.65]  # keep registered actor pivot after screen removal
    tri-=pivot
    verts=tri[:,:,[0,2,1]]*[1,1,-1]
    ab=verts[:,1]-verts[:,0];ac=verts[:,2]-verts[:,0]
    normals=np.cross(ab,ac);ln=np.linalg.norm(normals,axis=1)
    keep=ln>1e-8
    normals=normals[keep]/ln[keep,None];verts=verts[keep];col=col[keep]
    # One palette per part, bilinear sampling in the centre of each swatch.
    colors,idx=np.unique(np.clip(np.round(col*255),0,255).astype('u1'),axis=0,return_inverse=True)
    n=2**int(np.ceil(np.log2(max(2,np.sqrt(len(colors))))))
    atlas=np.resize(colors,(n,n,3)).repeat(16,0).repeat(16,1)
    idx=idx.ravel()
    uv=np.column_stack([idx%n+.5,idx//n+.5])/n
    uv=uv.repeat(3,0)
    if slots is not None:
        # Tile in metres on the dominant plane, retaining the colour atlas on trim.
        slots=np.asarray(slots)[keep]
        world=tri[keep]+pivot
        axis=np.argmax(abs(normals[:,[0,2,1]]),axis=1)
        for key,scale in [('wood_plank',2.1),('wall_brick',3.),('bricks',2.7),
                          ('wall_02',3.),('ground_street',4.),('metal',1.),('floor',2.)]:
            ids=slots==key
            for i,(a,b) in enumerate([(1,2),(0,2),(0,1)]):
                mask=ids & (axis==i)
                uv.reshape(-1,3,2)[mask]=world[mask][:,:,[a,b]]*[1,-1]/scale
    blob=bytearray();views=[];acc=[]
    def put(raw):
        views.append(dict(buffer=0,byteOffset=len(blob),byteLength=len(raw)))
        blob.extend(raw);blob.extend(bytes((-len(blob))%4))
        return len(views)-1
    for a in (verts.reshape(-1,3),normals.repeat(3,0),uv):
        a=a.astype('<f4')
        acc.append(dict(bufferView=put(a.tobytes()),componentType=5126,count=len(a),type='VEC'+str(a.shape[1]),min=a.min(0).tolist(),max=a.max(0).tolist()))
    acc.append(dict(bufferView=put(np.arange(verts.shape[0]*3,dtype='<u4').tobytes()),componentType=5125,count=verts.shape[0]*3,type='SCALAR'))
    mat=dict(name='MI_'+name,doubleSided=True,pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=.86))
    prim=dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),material=0,indices=3)
    doc=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name=name)],meshes=[dict(name=name,primitives=[prim])],materials=[mat],images=[dict(bufferView=put(png(atlas)),name='T_'+name,mimeType='image/png')],textures=[dict(source=0)],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(blob))])
    if slots is not None:
        doc['meshes'][0]['primitives']=[]
        acc.pop()
        for slot in np.unique(slots):
            if slot=='trim':mi=0
            else:
                mi=len(doc['materials'])
                doc['materials'].append(dict(name='Ward_'+slot,doubleSided=True,
                    pbrMetallicRoughness=dict(baseColorFactor=[.24,.17,.1,1],metallicFactor=0,roughnessFactor=.85)))
            ind=np.arange(len(verts)*3,dtype='<u4').reshape(-1,3)[slots==slot]
            doc['meshes'][0]['primitives'].append(dict(prim,material=mi,indices=len(acc)))
            acc.append(dict(bufferView=put(ind.tobytes()),componentType=5125,count=ind.size,type='SCALAR'))
        doc['buffers'][0]['byteLength']=len(blob)
    j=json.dumps(doc,separators=(',',':'),allow_nan=False).encode()
    j+=b' '*((-len(j))%4)
    (BASE/(name+'.glb')).write_bytes(b'glTF'+u(2)+u(28+len(j)+len(blob))+u(len(j))+b'JSON'+j+u(len(blob))+b'BIN\0'+blob)
    return dict(name=name,centre=pivot.tolist(),offset_m=(pivot-origin).round(3).tolist(),size=(hi-lo).tolist(),faces=len(verts))
if __name__=='__main__':
    # An off-centre calibration tetrahedron makes handedness and bounds measurable.
    v=np.array([[0,0,0],[2,0,0],[0,4,0],[0,0,3]],float)
    print(make('AxisCheck',[(v[[[0,2,1],[0,1,3],[0,3,2],[1,2,3]]],np.array([[.8,.2,.1]]*4))]))
