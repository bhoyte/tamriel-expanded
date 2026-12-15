"""Regression checks for coverage, episode changes and linked work handoffs."""
import json
import subprocess
import numpy as np
from set_index import SET,ROOT,TILES,CFG,tile
from check_study import check,load
from sight_grid import project,W,H


def check_aerial_lens(cam):
    # A feature 0.3 units right at unit depth must land 0.3 focal lengths right.
    tri=np.array([[[.29,-.01,1.],[.31,-.01,1.],[.30,.02,1.]]])
    z=np.full((H,W),np.nan,'f4')
    project(z,cam,tri@np.array(cam['matrix']).T+cam['eye'])
    assert np.isfinite(z[H//2,round(W/2+.3*cam['focal'])])


def run():
    check()
    data=json.loads((SET/'coverage.json').read_text())
    assert data['revision']==CFG['revision'] and data['tiles']==TILES
    assert len(data['sites'])==22 and len(data['views'])==8
    for k,r in data['sites'].items():
        assert r['tile']==tile(*r['xyz'][:2]) and r['name']==CFG['locations'][k][0]
    for k,v in data['views'].items():
        if k in ('SW','SE'):check_aerial_lens(v)
        assert sum(v['pixels'].values())+v['offGrid']+v['empty']==864*486
        assert set(v['pixels'])<=set(TILES) and (SET/(k+'.png')).exists()
        assert v['target'] is None or data['sites'][v['target']]['tile'] in v['pixels']
    with np.load(SET/'relief.npz') as f:
        assert f['height'].shape==(1101,1101) and np.isfinite(f['height']).all()
        assert np.all(f['height']>=f['land'])
    for p in ['Reference-'+data['revision']+'.blend','Whiterun-Set.blend']:
        assert (SET/p).stat().st_size>10000
    viewer=(SET/'Whiterun-Set.html').read_text(encoding='utf8')
    assert '@data@' not in viewer and '@logic@' not in viewer
    assert (ROOT/'tools/set_plan.js').read_text(encoding='utf8') in viewer
    assert (ROOT/load('shot_list')['current_viewer']).is_file()
    subprocess.run(['node',ROOT/'tools/check_set_plan.js'],check=True)
    print('Verified survey height bounds, 121 tile IDs, 22 locations, 8 projected views and set files.')


if __name__=='__main__':
    run()
