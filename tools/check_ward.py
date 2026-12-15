"""Screen one candidate handcart approach against local triangle bounds and prop boxes."""
import math,json
import numpy as np
from ward_survey import BASE,read,rows,local,Surface
rows.update({r['name']:r for r in json.loads((BASE/'ward.json').read_text())})
solids=['WestRoofs','WardOpenGuild','WardIntake','WardHoist','WardBearings','WorkApron','WardHearth','WardReceiving','WardTrim','SquareAndYards','Ramparts']
def surface(names):
    return Surface(np.concatenate([local(n) for n in names]))
g=surface(['Terrain','Setts','ChannelsAndLanes','WardLane','WardCrossing'])
ob=surface(solids)
section=surface(['Terrain','WorkApron','WardOpenGuild','WardIntake','WardLane','WardReceiving','WardTrim','WardCrossing','ChannelsAndLanes'])
lane=local('WardLane')
high=lane[np.ptp(lane[:,:,2],axis=1)>.71]
# Include above-grade fixed posts. Vertical retaining faces below deck don't obstruct.
posts=high[high[:,:,2].max(1)>66]
lo=np.concatenate((ob.lo,posts.min(1)))
hi=np.concatenate((ob.hi,posts.max(1)))
bounds=json.loads((BASE/'ward_bounds.json').read_text(encoding='utf-8-sig'))
for key,x,y,z,yaw,scale in json.loads((BASE/'ward_props.json').read_text()):
    b=np.array(bounds[key.replace('/SM_','/')])*scale/100.
    radius=math.hypot(max(-b[0],b[3]),max(-b[1],b[4]))
    lo=np.vstack((lo,[x-radius,y-radius,z+b[2]]))
    hi=np.vstack((hi,[x+radius,y+radius,z+b[5]]))
# 1.8 by 3.2 m envelope. The cart's long handles point back toward the street.
path=[(281.,y,0.) for y in np.linspace(135,116.5,75)]
path.extend((277.5+3.5*math.cos(t),116.5-3.5*math.sin(t),t) for t in np.linspace(0,math.pi/2,27)[1:])
path.extend((x,113.,math.pi/2) for x in np.linspace(277.5,275.,12)[1:])
records=[];hits=[]
for x,y,a in path:
    z=g(x,y)
    # Conservative axis-aligned bounds around the rotated cart at each station.
    direction=np.array([math.sin(a),math.cos(a)])
    normal=np.array([math.cos(a),-math.sin(a)])
    xy=np.array([x,y])
    corners=np.array([xy+q*direction+l*normal for q in [-1.05,2.15] for l in [-.9,.9]])
    mask=(lo[:,:2]<=corners.max(0)).all(1)&(hi[:,:2]>=corners.min(0)).all(1)&(hi[:,2]>z+.15)&(lo[:,2]<z+2.2)
    if mask.any():hits.append([x,y,lo[mask][0].round(2).tolist()])
    wheels=[g(*(xy+normal*l)) for l in [-.737,.737]]
    records.append([x,y,z,*wheels])
a=np.array(records)
dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a[:,:2],axis=0),axis=1))]
grade=np.abs(np.diff(a[:,2])/np.diff(dist))
cross=abs(a[:,3]-a[:,4])/1.474
assert a[:,2:].min()>60
def stair(x,y0,y1):
    y=np.arange(y0,y1,-.015)
    z=np.array([section(x,Y,68) for Y in y])
    return dict(rise_m=round(z[-1]-z[0],3),largest_step_m=round(np.abs(np.diff(z)).max(),3))
report=dict(envelope_m=[1.8,3.2,2.2],radius_m=3.5,stations=len(path),length_m=round(dist[-1],2),
    obstructions=len(hits),peak_sampled_grade_pct=round(100*grade.max(),1),peak_crossfall_pct=round(100*cross.max(),1),
    customer=stair(259,134.5,116.92),receiving=stair(275,113,107.55),
    trace=a[:,:3].round(3).tolist())
print({k:v for k,v in report.items() if k!='trace'},hits[:3])
print('Steepest interval',a[grade.argmax()],a[grade.argmax()+1])
assert not hits
assert all(report[k]['largest_step_m']<=.18 for k in ['customer','receiving'])
if __name__=='__main__':
    from ward_audit import audit
    report['structure']=audit(path,lo,hi,g)
    print(report['structure'])
    (BASE/'ward_access.json').write_text(json.dumps(report,indent=1))



