"""Verify the offline set handoff, plot screen and stable tile inventory after a rebuild."""
from street_book import inventory,base,config,folder,read,root,tag
from route_check import Reserves
import math,re

def check():
    tiles=inventory()
    rows=[o for t in tiles.values() for o in t['objects']]
    assert len({o['object'] for o in rows})==len(rows)==545
    lots=read(folder/'sites.json')['lots']
    grid=Reserves()
    for site in lots:
        assert grid.check(*site['centre'],site['width'],site['depth'],math.degrees(site['angle']))['status']=='clear of routes',site
        assert any(o['object'].split(' / ')[1].split(' ')[0]==site['id'] for o in tiles[site['tile']]['objects'])
    phase=read(root/'state/shot_list.json')
    city=read(root/'state/city_manifest.json')['skyline']
    urban=read(root/'state/urban_plan.json')['architecture_test']
    assert len([o for o in rows if 'entry' in o])==urban['local_landings_passed']==433
    assert sum(o.get('review_slope',False) for o in rows)==urban['review_slope']==42
    assert sum(o.get('old_apron')==0 for o in rows)==207
    assert len([o for o in rows if ' / Compound ' in o['object']])==17
    prior={r['id']:r for r in read(base/'art/facade/candidates.json')}
    for r in rows:
        if r['kind']!='frontage':continue
        old=prior[r['object'].split(' / ')[1]]
        assert r['crest']==old['crest'] and math.dist(r['xy'],old['centre'])<.02
    assert city['architecture']['objects_total']==len(rows)
    assert city['revision']==urban['revision']==tag
    assert (root/city['library']).is_file()
    assert city['library']==config['shared_layers'][0]['path']
    page=root/config['street']['review']
    assert page.is_file() and (root/phase['current_viewer']).is_file()
    content=page.read_text(encoding='utf8')
    assert '@BOOK@' not in content
    for path in re.findall('href="([^"]+)"',content):
        if path.startswith('#'):continue
        assert (page.parent/path).is_file(),path
    for path in re.findall(r'\]\(([^)]+)\)',(root/'wiki/architecture.md').read_text(encoding='utf-8-sig')):
        assert (root/'wiki'/path).is_file(),path
    work=root/phase['set_work_copies']['architecture']
    assert work.is_file() and work==root/config['street']['work']
    assert config['street']['cameras']==phase['architecture_review']['frames']
    assert 'art/facade/Architecture.html' in (base/'Whiterun-Set.html').read_text(encoding='utf8')
    for tile,pair in [('E08','E09'),('F08','F09')]:
        assert tiles[tile]['command'].endswith(tile+' '+pair)
        assert tiles[pair]['command'].endswith(pair+' '+tile)
    packet=read(work.parent/'street.json')
    assert packet['source']==tag and packet['editable']==phase['architecture_review']['editable']
    recorded={o['object'] for o in packet['objects'] if o['tile'] in packet['editable']}
    assert recorded=={o['object'] for k in packet['editable'] for o in tiles[k]['objects']}
    assert len(recorded)==141
    print(tag,len(lots),'pads clear,',len(rows),'objects and',len(recorded),'editable objects verified.')

if __name__=='__main__':check()
