"""Local street inventory, tile handoff and offline review. No game files leave pipeline."""
import json,sys
from pathlib import Path
from collections import Counter
import numpy as np

root=Path(__file__).resolve().parents[1]
base=root/'pipeline/set'
folder=base/'art/street'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
config=read(root/'production/whiterun.json')
tag=config['street']['revision']
def inventory():
    coverage=read(base/'coverage.json')
    plan=read(base/'art/water/plan.json')
    index=read(root/config['street']['index'])
    assert plan['revision']==index['revision']
    tiles={t:dict(objects=[],sites=[],routes=[],cameras=[],neighbours=[]) for t in coverage['tiles']+['Fringe']}
    for k,v in coverage['sites'].items():
        tiles[v['tile']]['sites'].append(config['locations'][k])
    door_report=read((root/config['street']['review']).parent/(tag+'-doors.json'))
    for r in index['objects']:
        if 'entry' in r:
            audit=door_report['entries'][r['object'].split(' / ')[1]]
            assert audit['passed']
            r['cross_fall_m']=audit['across']
            r['review_slope']=audit['across']>.12
        tiles[r['tile']]['objects'].append(r)
    for k,t in tiles.items():
        if k=='Fringe':continue
        x=(ord(k[0])-65)*100-200;y=(9-int(k[1:]))*100
        for r in plan['routes']:
            a=np.asarray(r['points'])[:,:2]
            d=np.r_[0,np.linalg.norm(np.diff(a,axis=0),axis=1).cumsum()]
            p=np.linspace(0,d[-1],int(d[-1])+2)
            e,n=[np.interp(p,d,v) for v in a.T]
            m=r['width']/2
            if np.any((e>=x-m)&(e<=x+100+m)&(n>=y-m)&(n<=y+100+m)):t['routes'].append(r['id'])
        for camera,view in coverage['views'].items():
            if view['pixels'].get(k,0):t['cameras'].append(camera)
        t['neighbours']=[n for n in coverage['tiles'] if n!=k and abs(ord(k[0])-ord(n[0]))<=1 and abs(int(k[1:])-int(n[1:]))<=1]
    for k,t in tiles.items():
        t['counts']=dict(Counter(o['kind'] for o in t['objects']))
        # Two landmark shells and their independent stair assemblies straddle the grid.
        paired={'E08':'E09','E09':'E08','F08':'F09','F09':'F08'}
        t['edit_tiles']=[k]+([paired[k]] if k in paired else [])
        t['command']=('python tools/set_copy.py streets episode-'+k.lower()+' --street '+' '.join(t['edit_tiles']) if t['objects'] and k!='Fringe' else 'python tools/set_copy.py streets episode-'+k.lower())
    return tiles

def package(tiles):
    from PIL import Image
    data=read(folder/(tag+'-check.json'))
    assert not any(r['bad'] for r in data['paths'].values())
    assert len(data['entries'])==68 and max(r['max_change'] for r in data['entries'])<=.32
    out=root/config['street']['review']
    slides=read(root/'production/facade_views.json')
    doors=read(out.parent/(tag+'-doors.json'))
    assert len(doors['entries'])==433 and all(e['passed'] for e in doors['entries'].values())
    assert not any(r['bad'] for r in doors['steps'].values())
    assert [r[0] for r in slides]==config['street']['cameras']
    before={}
    for key,_,_,_,tile,photo in slides:
        assert tile in tiles and (root/'pipeline/whiterun'/photo).is_file(),photo
        old='Street05-'+key+'.png'
        before[key]=old if (out.parent/old).exists() else '../street/'+old
        for source in [before[key],tag+'-'+key+'.png']:
            with Image.open(out.parent/source) as im:
                assert im.width*9==im.height*16
                if source.startswith(tag):assert im.size==(1600,900)
                im.verify()
    plan=read(base/'art/water/plan.json')
    d=dict(tiles=tiles,tag=tag,slides=slides,before=before,
           work='../../'+(root/config['street']['work']).relative_to(base).as_posix(),
           steps=sum(r['count'] for r in doors['steps'].values()),routes=plan['routes'],pools=plan['pools'],wall=read(base/'art/plots.json')['wall'],
           sites=read(base/'coverage.json')['sites'],checks=sum(p['count'] for p in data['paths'].values()))
    page=Path(__file__).with_suffix('.html.in').read_text(encoding='utf-8-sig')
    out.write_text(page.replace('@BOOK@',json.dumps(d,separators=(',',':'),allow_nan=False)),encoding='utf8')
    print(tag,len(tiles)-1,'tiles and fringe',sum(len(t['objects']) for t in tiles.values()),'objects')

if __name__=='__main__':
    tiles=inventory()
    if len(sys.argv)==1:package(tiles)
    else:
        key=sys.argv[1].upper()
        if key=='FRINGE':key='Fringe'
        if key not in tiles:raise SystemExit('Choose A01 through K11 or Fringe')
        print(json.dumps(dict(revision=tag,tile=key,**tiles[key]),indent=2))

