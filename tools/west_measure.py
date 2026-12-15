"""West approach measurements in survey axes. Original route interpolation between fixed sections."""
from pathlib import Path
import json, numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator

root=Path(__file__).resolve().parents[1]
art=root/'pipeline/set/art'
out=art/'west'
city=root/'pipeline/survey/city'
items=json.loads((city/'inventory.json').read_text())
f=np.load(city/'map.npz')
proj=np.load(city/'projections.npz')
sections=np.load(out/'sections.npz')
for k,h,u,v in [('south',19,-7,16),('span',53,105.5,126.25),('gate',80,124.25,159.25)]:
    x,z=sections[k+'_origin']
    line=sections[k][(h-z)*4]
    a,b=int(4*(u-x)),int(4*(v-x))
    assert np.isfinite(line[a-1]) and np.isfinite(line[b]) and np.isnan(line[a:b]).all()
# Pixel picks on the supplied 1920 x 1080 exterior. Approximate, zero roll, centered.
markers=np.array([[182,159,66,1170,675],[182,124,66,1299,675],[183,142,86,1234,601],[169,171,99,1124,550],[169,111,99,1365,550],[181,102,116,1412,478],[98,92,97,1610,631],[89,241,94,745,620],[65,261,44,604,979],[70,223,62,833,872],[220,461,164,95,308],[191,263,124,735,448],[675,641,381,353,56]])
def project(par,p):
 x,y,z,pan,tilt,f=par
 d=p[:,:3]-[x,y,z];c,s=np.cos(pan),np.sin(pan)
 u,v=d[:,0]*c+d[:,1]*s,d[:,0]*s-d[:,1]*c
 a,b=np.cos(tilt),np.sin(tilt)
 return np.array([960,540])+f*np.array([v,u*b-d[:,2]*a]).T/(u*a+d[:,2]*b)[:,None]
def diff(par):return (project(par,markers)-markers[:,3:]).flatten()
sol=least_squares(diff,[-200,170,150,.16,-.12,1350],loss="soft_l1",f_scale=17).x

np.set_printoptions(precision=2,suppress=True)
# Short spans resolve the deck lips. Other controls follow LAND, road and navigation heights.
route=np.array([[66.72,-51.76,3.46],[34.6,-4.68,4.1],[28,12,5.8],[22,30,7.1],[15,55,9.3],[6,92,13.9],[4.5,105,14.6],[2.8,121,14.7],
 [-3.52,166.32,18.9],[-9,204,24.6],[-9,215,28.05],[-9,233,28.05],[-9,244,25.7],[-6,263,29.3],[9,287,33.35],
 [30,305,38.7],[56.6,315.98,44.4],[80,317,49],[94,311,50.4],[105,292,49.1],[115.6,274,48.95],
 [115.6,247.2,49.05],[115.6,232,49],[116,194,52],[115,161,54.9],[117,150,55.5],[127,144,56.6],[147,143,59.75],
 [156,142,62],[170,142,65.15],[182,142,66]])
t=np.r_[0,np.linalg.norm(np.diff(route[:,:2],axis=0),axis=1).cumsum()]
line=PchipInterpolator(t,route)(np.arange(0,t[-1],.25))
Y,X=np.mgrid[20:421,-100:211]
area=Y+801,X+429
land=f['land'][area].copy()
base=np.load(art/'base.npz')
ox,oy=base['origin']
old=base['height'][Y-oy,X-ox]
dist,idx=cKDTree(line[:,:2]).query(np.c_[X.ravel(),Y.ravel()])
dist=dist.reshape(X.shape)
x,y,h=line[idx].reshape(*X.shape,3).transpose(2,0,1)
atwood=(x<8)&(y>204)&(y<244)
atspan=(x>80)&(y>234)&(y<274)
road=np.clip((14-dist)/6,0,1)
surface=land*(1-road)+h*road
surface=np.where(atwood|atspan,land,surface)
# Preserve the channel and the rock beneath both freestanding decks.
bed=np.interp(X,[-100,-84,-68,-38,-9,40,65,90,144,172],[240,237,226,221,224,242,261,261,261,261])
level=np.interp(X,[-100,-84,-68,-9,40,66,91,144,172],[3.25,10.6,20.8,22.3,26.1,34,34.8,35.5,37])
half=np.interp(X,[-100,-9,35,66,86,145,172],[5,6,4,6,10.7,10.7,6])
drain=np.clip((half+4-abs(Y-bed))/4,0,1)*(X<174)
surface=surface*(1-drain)+(level-2)*drain
# The apron meets the outer door. The transition through the closed door is unresolved.
surface=np.where((X>=156)&(X<=183)&(abs(Y-142)<=24),np.minimum(surface,h-.23),surface)
edge=np.clip(np.minimum.reduce([X+100,185-X,Y-20,420-Y])/16,0,1)
edge=np.maximum(edge,np.clip((193-X)/10,0,1)*np.clip((44-abs(Y-142))/10,0,1))
ground=old*(1-edge)+edge*surface
# Sample top silhouettes only. New walls have independent thickness, footings and block rhythm.
def top(suffix,rect,axis):
    row=next(r for r in items if r['id'].endswith(suffix))
    g=proj[row['id']]
    x0,y0=np.array(row['offset'])-[429,801]
    x,y,r,s=rect
    a=g[y-y0:s-y0,x-x0:r-x0]
    z=np.where(np.isfinite(a),a,-999).max(axis=axis)
    z=np.interp(np.arange(len(z)),np.where(z>-900)[0],z[z>-900])
    return gaussian_filter1d(z,.85)
gate=top('5D2B9',(180,101,186,184),1)
low=top('42516',(-33,102,86,108),0)
spine=top('424E7',(65,193,77,272),1)
# Bedrock envelopes, distinct from bare terrain and wall crests.
rock=land.copy()
cliffs=[]
for r in items:
    if r['world']!='Tamriel' or r['group']!='rock' or r['id'] not in proj:continue
    i,j=np.array(r['offset'])-[429,801]
    if i>197 or j>400 or r['bounds'][3]<-89 or r['bounds'][4]<45:continue
    mask=proj[r['id']]
    row,col=np.where(np.isfinite(mask))
    valid=(row+j>=20)&(row+j<=420)&(col+i>=-100)&(col+i<187)
    row,col=row[valid],col[valid]
    np.maximum.at(rock,(row+j-20,col+i+100),mask[row,col])
    cliffs.append(r['id'])
rock=np.maximum(ground,gaussian_filter(rock,1.38))
rock=np.where((dist<11)|(drain>0),ground,rock)
np.savez_compressed(out/'measure.npz',ground=ground,edge=edge,dist=dist,rock=rock,gate=gate,low=low,spine=spine,
                    bed=bed[0],level=level[0],half=half[0],route=route,line=line,cam=sol)
report=dict(controls=route.tolist(),plan_length=round(t[-1],2),fit=sol.tolist(),landmarks=markers.tolist(),
            estimated_pixel_errors=np.round(np.linalg.norm(diff(sol).reshape(-1,2),axis=1),1).tolist(),
            cliffs=cliffs,apertures=[[-7,16],[105.5,126.25],[124.25,159.25]])
(out/'survey.json').write_text(json.dumps(report,indent=2))
print(len(cliffs),'rock projections, fit',sol,'gate profile',gate[::5])
