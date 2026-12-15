"""Combine sampled layers, compare previous work and screen the two proposed layouts."""
from collections import Counter
import csv
import json
import cv2
import numpy as np
from whiterun_survey import DEST,ROOT,GRID,SHAPE,WORLDS,X,Y
from market_survey import OUT,CORNER,TYPES

def empty():
    return np.full(SHAPE,np.nan,'f4')


def stamp(a,sl,b):
    np.fmax(a[sl],b,out=a[sl])


def compare_reference(r,h,sl,baseline):
    if r['world']!=WORLDS[0] or r['name'] not in TYPES:return
    m=baseline[r['name']][::2,::2]
    y,x=np.subtract(CORNER[::-1],GRID[::-1])
    full=np.full_like(m,np.nan)
    y0,x0=max(y,sl[0].start),max(x,sl[1].start)
    y1,x1=min(y+m.shape[0],sl[0].stop),min(x+m.shape[1],sl[1].stop)
    full[y0-y:y1-y,x0-x:x1-x]=h[y0-sl[0].start:y1-sl[0].start,x0-sl[1].start:x1-sl[1].start]
    valid=np.isfinite(m)
    assert np.array_equal(valid,np.isfinite(full)),r['name']
    assert np.allclose(m[valid],full[valid],rtol=0,atol=.001),r['name']
    return int(valid.sum())


def figures(nav,ref,mask):
    ok=mask & np.isfinite(nav) & np.isfinite(ref)
    a=abs(nav[ok]-ref[ok])
    return dict(samples=int(ok.sum()),median=round(float(np.median(a)),3),
                p90=round(float(np.percentile(a,90)),3),within1=int((a<=1).sum()))


def screen(plan,layers,owner,inventory):
    rows=[]
    for key,variant in plan['plans'].items():
        for j,b in enumerate(variant['buildings']):
            p=np.array(b['p'])
            u,v=np.floor(p.min(0)).astype(int)-GRID
            hi=np.ceil(p.max(0)).astype(int)-GRID
            y,x=np.mgrid[v:hi[1]+1,u:hi[0]+1]
            mask=np.logical_and.reduce([dx*(Y[y]-b0)-dy*(X[x]-a)>=-1e-7
                  for (a,b0),(dx,dy) in zip(p,np.roll(p,-1,axis=0)-p)])
            ii=y[mask],x[mask]
            assert mask.any()
            surface=layers['base'][ii]
            valid=np.isfinite(surface)
            indices,cnt=np.unique(owner[ii],return_counts=True)
            top=sorted([(int(n),inventory[k-1]['name']) for k,n in zip(indices,cnt) if k],reverse=True)
            diff=round(float(np.median(surface[valid]-b['level'])),2) if valid.any() else None
            flags=int((owner[ii]>0).sum())
            rows.append(dict(variant=key,index=j,district=b['d'],frontE=b['front'][0],frontN=b['front'][1],
                samples=int(mask.sum()),structural=flags,overlapPct=round(100*flags/mask.sum(),1),
                objects=' | '.join(r[1] for r in top),minor=int(np.isfinite(layers['obstacle'][ii]).sum()),water=int(np.isfinite(layers['water'][ii]).sum()),
                platform=int(valid.sum()),medianAboveFloor=diff,previousLandGap=b['work']))
    return rows


def prepare():
    inventory=json.loads((DEST/'inventory.json').read_text())
    plan=json.loads((OUT/'terraces.json').read_text())
    terrain=json.loads((DEST/'terrain.json').read_text())
    inside=np.zeros(SHAPE,'uint8')
    cv2.fillPoly(inside,[np.int32(np.array(plan['wall'])-GRID)],1)
    inside=inside.astype(bool)
    with np.load(DEST/'terrain.npz') as src:
        land=np.where(inside,src['land'],src['exterior'])
        nav=np.where(inside,src['nav'],src['outsideNav'])
        sensitivity=np.percentile(src['diagonal'][inside],[50,95,100]).round(3).tolist()
    # City architecture can project beyond the earlier schematic wall. Keep exterior
    # gate structures and outworks, but suppress distant proxies and repeated placements.
    layers={k:empty() for k in ('base','structure','water','rock','obstacle','top')}
    owners=np.zeros(SHAPE,'uint16')
    cover=np.zeros_like(owners)
    base_owner=np.zeros_like(owners)
    checked={}
    with np.load(DEST/'projections.npz') as hits,np.load(OUT/'market-samples.npz') as market:
        for k,r in enumerate(inventory,1):
            if r['status']!='measured':continue
            x,y=r['offset']
            h=hits[r['id']]
            sl=np.s_[y:y+h.shape[0],x:x+h.shape[1]]
            n=compare_reference(r,h,sl,market)
            if n is not None:checked[r['name']]=n
            # Pick one mature tree for display. Keep all three alternatives in inventory.
            if r['disabled'] or r['name'] in ('TreeWRTempleSapling01','TreeWRTemple01'):continue
            group=r['group']
            is_city=r['world']==WORLDS[0]
            if not is_city:
                h[inside[sl]]=np.nan
            elif group in ('rock','road') or r['pivot'][0]>900:
                h[~inside[sl]]=np.nan
            if group in ('building','wall'):
                over=h>np.nan_to_num(layers['structure'][sl],nan=-np.inf)
                owners[sl][over]=k
                stamp(layers['structure'],sl,h)
            if group in ('water','rock','obstacle'):stamp(layers[group],sl,h)
            if group in ('road','platform','passage') or r['name']=='WRCastleEntrance01':
                floor=hits[r['id']+'-floor'] if r['id']+'-floor' in hits else h
                over=floor>np.nan_to_num(layers['base'][sl],nan=-np.inf)
                base_owner[sl][over]=k
                stamp(layers['base'],sl,floor)
            over=h>np.nan_to_num(layers['top'][sl],nan=-np.inf)
            cover[sl][over]=k
            stamp(layers['top'],sl,h)
        assert set(checked)==set(TYPES)
        y,x=np.subtract(CORNER[::-1],GRID[::-1])
        old=market['nav'][::2,::2]
        # Verify the city-only layer independently of the wall mask.
        with np.load(DEST/'terrain.npz') as t:
            assert np.allclose(old,t['nav'][y:y+old.shape[0],x:x+old.shape[1]],equal_nan=True,atol=.001)
    print('Market matches',len(checked),sum(checked.values()))
    valid=[r for r in inventory if r['status'] in ('measured','subgrid')]
    summary=dict(terrain=terrain,placements=len(valid),models=len({r['model'] for r in valid}),
        worlds=Counter(r['world'] for r in valid),categories=Counter(r['group'] for r in valid),
        narrow=sum(r['status']=='subgrid' for r in valid),conditional=sum(r['conditional'] for r in valid),
        tilted=sum(r['tilt'] for r in valid),marketMatch=checked,diagonalSensitivity=sensitivity,
        interior=figures(nav,layers['base'],inside),exterior=figures(nav,layers['base'],~inside),
        layout={})
    rows=screen(plan,layers,owners,inventory)
    for variant in plan['plans']:
        zones={}
        for d in ('Plains','Wind','Outskirts'):
            sub=[r for r in rows if r['variant']==variant and r['district']==d]
            zones[d]=dict(sites=len(sub),anyHit=sum(r['structural']>0 for r in sub),
                          halfOrMore=sum(2*r['structural']>=r['samples'] for r in sub),
                          minor=sum(r['minor']>0 for r in sub),water=sum(r['water']>0 for r in sub))
        summary['layout'][variant]=zones
    print('Differences',summary['interior'],summary['exterior'],sensitivity)
    print(summary['layout'])
    summary['points']=[]
    for name,x,y in [('Timber bridge',-9,224),('Drawbridge',115,257),('Inside gate',236,147),
                     ('Market',477,144),('Wind stair',484,220),('Temple approach',464,348),
                     ('Summit stair',485,410),('High bridge',593,558),('Hall approach',618,583)]:
        i,j=x-GRID[0],y-GRID[1]
        def num(g):
            return round(float(g[j,i]),2) if np.isfinite(g[j,i]) else None
        s=dict(name=name,x=x,y=y,land=num(land),surface=num(layers['base']),nav=num(nav),
               source=inventory[base_owner[j,i]-1]['name'] if base_owner[j,i] else None)
        print(s)
        summary['points'].append(s)
    with (DEST/'site-review.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (DEST/'findings.json').write_text(json.dumps(summary,indent=2,allow_nan=False))
    np.savez_compressed(DEST/'map.npz',land=land,nav=nav,base=layers['base'],top=layers['top'],
                        water=layers['water'],cover=cover,base_owner=base_owner)


if __name__=='__main__':
    prepare()
