"""Test the reopened assembly, including entry approach, cross slope, headroom and door face."""
from pathlib import Path
import bpy,numpy as np,math,json,runpy
s=bpy.context.scene
D=Path(bpy.data.filepath).parent
tag=Path(bpy.data.filepath).stem.split('-')[-1]
dg=bpy.context.evaluated_depsgraph_get()
data=json.loads((D/'street'/(tag+'-index.json')).read_text())
entries={}
checks=0
for item in data['objects']:
    if item['kind']!='frontage':continue
    e=item['entry'];b=e['sill'];a=e['a'];l=e['depth'];t=math.sin(a);c=math.cos(a)
    def point(u,v,z):return (e['x']+u*c+v*t,e['y']+u*t-v*c,z)
    key=item['object'].split(' / ')[1]
    ob=s.objects[item['object']]
    assert abs(ob['crest']-item['crest'])<.001
    offsets=[-.405,0,.405]
    paths=[];bad=[];largest=0;foot=0
    for u in offsets:
        readings=[]
        for v in np.linspace(.43,l+.28,14):
            ok,p,n,_,o,_=s.ray_cast(dg,point(u,v,b+2.04),(0,0,-1),distance=4.3)
            z=round(float(p.z),4) if ok else -500.
            readings.append(z);checks+=1
            if abs(b-z)>.89:
                bad.append((u,round(v,2),o.name if ok else 'missing',round(z-b,3)))
        largest=max(largest,max(abs(np.diff(readings))))
        foot=max(foot,abs(readings[0]-b))
        paths.append(readings)
        ok,p,_,_,o,_=s.ray_cast(dg,point(u,.85,b+1.36),(-t,c,0),distance=1.12)
        if not ok or o!=ob or (p.x-e['x'])*t-(p.y-e['y'])*c>.36:bad.append(('door',u,o.name if ok else 'missing'))
    cross=max(np.ptp(np.array(paths)[:,:11],axis=0))
    passed=foot<=.074 and largest<=.217 and not bad and cross<=.24
    entries[key]=dict(passed=bool(passed),old=item['old_apron'],option=item['option'],shift=e['face'],sill=round(float(foot),4),
                      delta=round(float(largest),4),across=round(float(cross),4),bad=bad[:3],profiles=paths if not passed else None)
steps=runpy.run_path(str(Path(__file__).with_name('facade_steps.py')))['approach_tests']()
report=dict(samples=checks,entries=entries,steps=steps)
failed=[k for k,r in entries.items() if not r['passed']]
print('Landing screen',len(entries),checks,'failed',len(failed),failed,flush=True)
(D/'facade'/(tag+'-doors.json')).write_text(json.dumps(report,indent=1))
runpy.run_path(str(Path(__file__).with_name('check_street.py')))
assert not failed and len(entries)==433 and not any(r["bad"] for r in steps.values())
print('Verified',checks,'landing samples and',3*len(entries),'door rays')

