"""Review the 26 trade-road sites and a two-house alternative on the north bench."""
from market_survey import GROUPS,OUT,ROOT,SHAPE,CORNER,STEP
from pathlib import Path
import json
import numpy as np

G=json.loads((OUT/'terraces.json').read_text())
case=G['case']
with np.load(OUT/'market-samples.npz') as samples:
    layers={k:samples[k] for k in samples}
for k,ids in GROUPS.items():
    layers[k]=np.fmax.reduce([layers[n] for n in ids.split()])
layers['surface']=np.fmax(layers['base'],layers['road'])
layers['envelope']=np.fmax(layers['gate'],layers['house'])
Y,X=np.indices(SHAPE)*STEP
X+=CORNER[0]
Y+=CORNER[1]


def footprint(poly):
    p=np.array(poly)
    edges=np.roll(p,-1,axis=0)-p
    return np.logical_and.reduce([dx*(Y-y)-dy*(X-x)>=-1e-7 for (x,y),(dx,dy) in zip(p,edges)])


def rect(x,y,w,h):
    return [[x,y],[x+w,y],[x+w,y+h],[x,y+h]]


def point(k,p):
    i,j=np.rint((np.array(p)-CORNER)/STEP).astype(int)
    z=layers[k][j,i]
    return round(float(z),2) if np.isfinite(z) else None


def audit():
    records=[]
    for index,b in enumerate(G['plans']['stepped']['buildings']):
        if b['lane']!=0:continue
        mask=footprint(b['p'])
        assert mask.any() and all(177<x<547 and 75<y<210 for x,y in b['p'])
        delta=layers['surface'][mask]-b['level']
        pct=lambda k:round(100*float(np.isfinite(layers[k][mask]).mean()),1)
        records.append(dict(index=index,poly=b['p'],floor=b['level'],street=b['street'],front=b['front'],
            landGap=b['work'],cover=pct('surface'),overlap=pct('envelope'),navCover=pct('nav'),
            homes=min(case['household_cap_per_building'],int(b['area']//case['net_m2_per_household'])),
            diff=round(float(np.nanmedian(delta)),2) if np.isfinite(delta).any() else None,
            road=point('surface',b['street']),nav=point('nav',b['street'])))
    assert len(records)==26
    return records


def band(p):
    mask=footprint(p)
    surface=layers['surface'][mask]
    walk=layers['nav'][mask]
    assert np.isfinite(surface).all() and np.isfinite(walk).all()
    assert not np.isfinite(layers['envelope'][mask]).any()
    return dict(samples=int(mask.sum()),median=round(float(np.median(abs(surface-walk))),2),
                worst=round(float(np.max(abs(surface-walk))),2))


def plan():
    lane=rect(395,123,51,6)
    stair=rect(428.5,129.5,3,16.92)
    rear=rect(402,151.5,29,3)
    walk=rect(402,134.5,23.5,3.5)
    old=audit()
    lane_mask=footprint(lane)
    displaced=[r['index'] for r in old if (footprint(r['poly']) & lane_mask).any()]
    row=[]
    for x,y in [(405,138),(415,139)]:
        poly=rect(x,y,8.5,11.5)
        info=band(poly)
        # Measure the two thresholds independently. Fixed design floors share the same bench.
        cut=[[t]+[point(k,[x+4,t]) for k in ['land','surface','nav','house']] for t in np.arange(118.,161.,.5)]
        net=8.5*11.5*case['usable_fraction']
        row.append(dict(poly=poly,front=y,back=y+11.5,x=x+4,bench=info,cut=cut,
                        net=round(net,2),homes=2*int(net//case['net_m2_per_household'])))
    for poly in (stair,rear,walk):
        assert not np.isfinite(layers['envelope'][footprint(poly)]).any()
    # Plane fitted to both ends. Inspect worst regrading separately from source agreement.
    design=72.25+(X-395)*.082
    lane_stats=band(lane)
    lane_stats['adjustment']=round(float(np.max(abs((design-layers['surface'])[lane_mask]))),2)
    profiles=[]
    for y in np.arange(164,105,-.5):
        profiles.append([[point('surface',[x,y]),point('nav',[x,y]),point('envelope',[x,y])] for x in np.arange(389,454,.5)])
    report=dict(old=old,lane=lane,stair=stair,walk=walk,rear=rear,row=row,profile=profiles,
                displaced=displaced,roadTest=lane_stats,frontLevel=82.9,rearLevel=86.2)
    assert lane_stats['worst']<1 and set(displaced)=={13,14,461}
    print('Road',lane_stats,'displaced',displaced)
    print('Roof or gate intersections',[(r['index'],r['overlap']) for r in old if r['overlap']])
    print('Old floor below terrace',[(r['index'],r['diff']) for r in old if r['index'] in (9,10,11)])
    print('New footprints',[(r['bench'],r['homes']) for r in row])
    print('Front, rear',[(point('surface',[r['x'],r['front']]),point('surface',[r['x'],r['back']])) for r in row])
    print('Max nav divergence on original lane',max(abs(r['road']-r['nav']) for r in old if r['road'] and r['nav']))
    data=json.dumps(report,separators=(',',':'),allow_nan=False)
    (OUT/'market-block.json').write_text(data)
    template=Path(__file__).with_suffix('.html.in')
    if template.exists():
        (OUT/'Market-Block.html').write_text(template.read_text(encoding='utf8').replace('@data@',data),encoding='utf8')


if __name__=='__main__':
    plan()
