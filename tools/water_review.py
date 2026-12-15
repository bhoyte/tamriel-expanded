"""Package a local review with no server or external scripts."""
from pathlib import Path
import json
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
W=ROOT/'pipeline/set/art/water'
def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def make():
    plan=load(W/'plan.json')
    report=load(W/'Flow04-check.json')
    plots=load(W/'Flow04-plots.json')
    assert plan['revision']==load(ROOT/'production/whiterun_routes.json')['plan_sha256']
    assert not any(p['bad'] for p in report['paths'].values())
    for tag,keys in [('Flow04','SWITCHBACK WEIR CARVING UPLAND RIDGELINE COURTYARD MARKETWAY LANES NETWORK'),
                     ('West03','WEIR UPLAND LANES NETWORK')]:
        for key in keys.split():
            with Image.open(W/f'{tag}-{key}.png') as im:
                assert im.width*9==im.height*16
                if tag=='Flow04':assert im.width==1920
                im.verify()
    with Image.open(W/'Flow04-WATERSTAIR.png') as im:
        assert im.size==(1080,1920)
        im.verify()
    with np.load(W/'reserve.npz') as f:
        mask=f['reserved']
        ox,oy=map(int,f['origin'])
    runs=[]
    for j,row in enumerate(mask):
        stops=np.r_[0,np.flatnonzero(np.diff(row))+1,len(row)]
        runs.extend([int(a+ox),int(b+ox),j+oy,int(row[a])] for a,b in zip(stops,stops[1:]) if row[a])
    data=dict(runs=runs,stairs=plan['stairs'],lanes=[r for r in plan['routes'] if r['kind']=='lane'],
              vacant=[load(W.parent/'plots.json')['plots'][idx][:2] for idx,*_ in plots['removed']],
              paths=len(report["paths"]),probes=sum(q['samples'] for q in report['paths'].values()),count=load(W/'placement.json')['clear'])
    template=Path(__file__).with_suffix('.html.in').read_text(encoding='utf-8-sig')
    out=W/'Water-Stair.html'
    out.write_text(template.replace('@DATA@',json.dumps(data,separators=(',',':'))),encoding='utf8')
    print(out,out.stat().st_size)

if __name__=='__main__':
    make()
