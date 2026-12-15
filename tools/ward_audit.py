"""Geometry regression checks for the two gate-ward buildings. No structural ratings."""
import numpy as np
from ward_structure import BENTS,FRONT,BACK
from ward_survey import Surface,local

def audit(path,lo,hi,ground):
    # Pull straight out handles first. Retain the same cart heading, sample intermediate
    # poses, and include a separate standing area behind the handles.
    rev=np.array(path[::-1])
    samples=np.linspace(0,len(rev)-1,4*(len(rev)-1)+1)
    poses=np.stack([np.interp(samples,np.arange(len(rev)),v) for v in rev.T],axis=1)
    keep=(lo[:,0]<286)&(hi[:,0]>272)&(hi[:,1]>111)&(lo[:,1]<139)
    low,high=lo[keep],hi[keep]
    def clear(ctr,half,normal,tangent,z,h):
        # Four separating axes between the rotated envelope and obstacle AABBs.
        axes=np.vstack([np.eye(2),normal,tangent])
        radius=abs(axes@normal)*half[0]+abs(axes@tangent)*half[1]
        hit=(low[:,2]<z+h)&(high[:,2]>z+.15)
        for ax,r in zip(axes,radius):
            q=ax@ctr
            far=high[:,:2]@np.maximum(ax,0)+low[:,:2]@np.minimum(ax,0)
            near=low[:,:2]@np.maximum(ax,0)+high[:,:2]@np.minimum(ax,0)
            hit&=(far>q-r)&(near<q+r)
        assert not hit.any(),(ctr,low[hit][0])
    for x,y,a in poses:
        n=np.array([np.cos(a),-np.sin(a)])
        d=np.array([np.sin(a),np.cos(a)])
        xy=np.array([x,y])
        clear(xy+.55*d,[.9,1.6],n,d,ground(x,y),2.2)
        p=xy+2.5*d
        assert ground(*p)>60
        clear(p,[.35,.35],n,d,ground(*p),1.95)

    def sheet(name):return Surface(local(name))
    terrain=sheet('Terrain')
    porch=sheet('WardPorch')
    back=sheet('WardBearings')
    front=sheet('WardPlate')
    hoist=sheet('WardHoist')
    stairs=sheet('WardReceiving')
    ramp=sheet('WardIntake')
    def contact(mesh,x,y,level):
        # Find a face at the expected elevation, even when concealed by another mesh.
        z=mesh(x,y,level+.003)
        assert abs(z-level)<.003,(x,y,level,z)
        return z

    for x in FRONT:
        contact(porch,x,120.13,63.37)
        assert terrain(x,120.13)>63.37
        assert contact(porch,x,120.13,69.23)>=contact(front,x,120.13,69.147)
        assert contact(front,x,120.13,69.378)>=contact(porch,x,120.13,69.309)
        contact(front,x,120.68,69.207)
        contact(porch,x,120.68,69.28)
    for x in BACK:
        contact(back,x,115.60,64.29)
        assert terrain(x,115.6)>64.29
        for z in [65.58,65.76,70.97]:contact(back,x,115.6,z)
        assert contact(back,x,115.6,71.294)>=contact(porch,x,115.6,71.228)
    for y,r,z in BENTS:
        for x in [275-r,275+r]:
            contact(hoist,x,y,z)
            if z<66:
                assert terrain(x,y)>z
                contact(hoist,x,y,z+1.049)
            else:
                assert stairs(x,y)>z
                assert terrain(x,y)>contact(stairs,x,y,64.9)
            contact(hoist,x,y,70.31)
        for level in [69.978,70.31,70.601]:contact(hoist,275,y,level)
    # Check a 1.1 m clear central strip into the bay and a discrete freight path.
    bay=Surface(np.concatenate([local(k) for k in ['WardOpenGuild','WardHoist','WardIntake',
        'WardReceiving','WardLane','WardCrossing','Terrain']]))
    def space(x,y,z,w,d,h):
        mask=((bay.lo<[x+w/2,y+d/2,z+h])&(bay.hi>[x-w/2,y-d/2,z])).all(1)
        assert not mask.any(),(x,y,z,bay.lo[mask][0])
    levels=[]
    for y in np.linspace(108.15,103.6,92):
        level=bay(275,y,68.)
        levels.append(level)
        assert 67.34<level<67.60,(y,level)
        space(275,y,67.60,1.1,.05,1.79)
        if y<107.6:
            for x in [274.45,275.,275.55]:
                assert ramp(x,y,68)>terrain(x,y)
    assert np.max(abs(np.diff(levels)))<.012
    # Lift, translate, lower to the landing, and pass into the room.
    # Static triangles with long tilted faces can give conservative false positives.
    for z in np.linspace(66.3,67.75,30):space(275,113,z,.68,.68,.65)
    for y in np.linspace(113,107.81,55):space(275,y,67.75,.68,.68,.65)
    for z in np.linspace(67.75,67.61,5):space(275,107.81,z,.68,.68,.65)
    for y in np.linspace(107.81,104,40):space(275,y,67.61,.68,.68,.65)
    return dict(canopy_stations=len(FRONT)+len(BACK),frame_feet=2*len(BENTS),
        return_poses=len(poses),return_mode='handles first, same alignment',handling_box_m=[.7,.7,1.95],
        cargo_m=[.68,.68,.65],cargo_stations=130,room_clear_strip_m=1.1,
        room_floor_m=round(float(levels[-1]),3),landing_m=round(float(levels[0]),3))
