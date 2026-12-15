"""Perspective ray intersections on local terrain or architectural triangles."""
import numpy as np
from height_grid import raster

W,H=864,486
focal=W/2/np.tan(np.deg2rad(76/2))

def project(grid,cam,world):
    # The registered aerials have a longer lens than the walking cameras.
    lens=cam.get('focal',focal)
    tri=(world-cam['eye'])@cam['matrix']
    # Check via half spaces to retain triangles intersecting a frustum corner.
    valid=tri[:,:,2].max(1)>.1
    for i,s in [(0,W),(1,H)]:
        for sign in (1,-1):
            valid &= (tri[:,:,2]*(s/2+1)/lens+sign*tri[:,:,i]).max(1)>=0
    tri=tri[valid]
    if not len(tri):return
    near=tri[:,:,2].min(1)<.1
    if near.any():
        extras=[]
        for face in tri[near]:
            points=[]
            for i,v in enumerate(face):
                u=face[i-1]
                if (u[2]<.1)!=(v[2]<.1):
                    points.append(u+(v-u)*((.1-u[2])/(v[2]-u[2])))
                if v[2]>=.1:points.append(v)
            for i in range(2,len(points)):extras.append([points[0],points[i-1],points[i]])
        tri=tri[~near]
        if extras:tri=np.concatenate([tri,extras])
    tri[:,:,2]=1/tri[:,:,2]
    tri[:,:,:2]*=tri[:,:,2:]*lens
    raster(grid,tri,[-W/2,-H/2],1.)
