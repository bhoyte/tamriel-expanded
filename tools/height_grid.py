import numpy as np

def raster(grid, triangles, origin, step):
    """Highest triangle intersection on a plan grid. Include slopes and overhangs."""
    p=triangles.copy()
    p[:,:,:2]=(p[:,:,:2]-origin)/step
    lo=np.maximum(np.ceil(p[:,:,:2].min(1)).astype(int),0)
    hi=np.minimum(np.floor(p[:,:,:2].max(1)).astype(int),np.array(grid.shape[::-1])-1)
    span=hi-lo+1
    keep=(span>0).all(axis=1)
    p,lo,span=p[keep],lo[keep],span[keep]
    # Limit the number of sampled rays per batch.
    cost=span.prod(1).cumsum()
    start=0
    while start<len(p):
        end=max(start+1,int(np.searchsorted(cost,cost[start]+250000)))
        sizes=span[start:end].prod(1)
        idx=np.repeat(np.arange(start,end),sizes)
        off=np.arange(len(idx))-np.repeat(sizes.cumsum()-sizes,sizes)
        x=lo[idx,0]+off%span[idx,0]
        y=lo[idx,1]+off//span[idx,0]
        a,b,c=p[idx].transpose(1,0,2)
        b,c=b-a,c-a
        dx,dy=x-a[:,0],y-a[:,1]
        det=b[:,0]*c[:,1]-b[:,1]*c[:,0]
        det[np.abs(det)<1e-10]=np.nan
        u=(dx*c[:,1]-dy*c[:,0])/det
        v=(dy*b[:,0]-dx*b[:,1])/det
        ok=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1.0000001)
        z=a[:,2]+u*b[:,2]+v*c[:,2]
        np.fmax.at(grid,(y[ok],x[ok]),z[ok])
        start=end
