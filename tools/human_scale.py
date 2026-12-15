"""Fixed Whiterun geometry, with independently dimensioned construction details."""
from pathlib import Path
import json
import cv2
import numpy as np
from selective import DEST, dest, out, GRID
from court_view import perspective, pack


def measure():
    study=json.loads((dest/'study.json').read_text())
    refs={r['id']:r for r in json.loads((DEST/'inventory.json').read_text())}
    f=study['factor']
    gate=study['entries'][-1]
    assert gate['name']=='Outer gate'
    plan=json.loads((out/'terraces.json').read_text())
    with np.load(DEST/'projections.npz') as samples:
        def section(key,ys):
            r=refs[key]
            west,south=np.array(r['offset'])+GRID
            spans=[]
            for y in ys:
                x=np.where(np.isfinite(samples[key][y-south]))[0]+west
                assert (np.diff(x)==1).all()
                spans.append([int(x.min()),int(x.max())])
            return spans
        stream=section('00086007',[390,405,420])
        pool=section('00085FCB',[452,460,467])
        # Front elevation from the west. North is on the viewer's left.
        a=samples[gate['body']]
        n0=refs[gate['body']]['offset'][1]+GRID[1]
        lintel=gate['sill']
        top=[]
        for i,row in enumerate(a):
            if np.isfinite(row).any() and np.nanmax(row)>lintel+10:
                top.append([float(141.68-n0-i),round(float(np.nanmax(row))-lintel,3)])
        top.reverse()
    tree=refs['000461CE']['bounds']
    return dict(unit=f,gate=gate,top=top,stream=stream,pool=pool,tree=round(tree[5]-tree[2],3),
        area=cv2.contourArea(np.int32(plan['wall']))/10000,
        breeze=study['entries'][0]['span'],stairs=study['stairs'][0]['rise'],
        street=sum(p[0] for p in json.loads((dest.parent/'terrain-study/tests.json').read_text())[0]['streets']))


def make():
    data=measure()
    (dest/'human-scale.json').write_text(json.dumps(data,indent=2,allow_nan=False))
    with np.load(dest/'views.npz') as frames:
        data['survey']=pack(perspective(frames,0,0))
    template=Path(__file__).with_suffix('.html.in').read_text(encoding='utf8')
    page=out/'Whiterun-Scale.html'
    page.write_text(template.replace('@data@',json.dumps(data,separators=(',',':'))),encoding='utf8')
    print(page.name,page.stat().st_size)


if __name__=='__main__':
    make()
