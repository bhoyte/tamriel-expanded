"""Local consistency checks for the city survey, older market slice and viewer links."""
import csv
import json
from pathlib import Path
import numpy as np
from whiterun_survey import DEST,GRID,SHAPE,ROOT
from market_survey import OUT
from check_study import load,check


def verify():
    check()
    record=load('city_manifest')['city_mesh_survey']
    review=load('urban_plan')['mesh_review']
    shots=load('shot_list')
    result=json.loads((ROOT/record['measurements']).read_text())
    rows=json.loads((ROOT/record['inventory']).read_text())
    assert len({r['id'] for r in rows})==len(rows)
    assert all(r['status'] in ('subgrid','measured','outside') for r in rows)
    assert all(r['fineSamples']>0 for r in rows if r['status']=='subgrid')
    assert all(r['status']!='outside' for r in rows if r['world']=='WhiterunWorld')
    assert {r['name'] for r in rows if r['status']=='measured'}>={
        'WRCastleMainBuilding01','WRMainRoadMarket','WRDrawBridge01','WRWoodBridge01',
        'WRSkyForge01','WRJorvaskr01','WRTreeCircle01','WRWallTierDivide01','WRHouseStables01'}
    assert result['worlds']==record['placements'] and result['models']==record['models']
    assert result['narrow']==record['narrow_detail_checks']
    assert len(result['terrain']['joins'])==record['terrain_seams']
    assert len(result['terrain']['cells'])==record['city_land_overrides']
    assert result['terrain']['exteriorCells']==record['exterior_land_cells']
    assert sum(result['marketMatch'].values())==record['cross_check']['market_common_hits']
    for k,word in [('inside','interior'),('outside','exterior')]:
        assert result[word]['median']==record['cross_check'][k+'_median_abs_nav_difference_m']
    with np.load(DEST/'map.npz') as f:
        assert all(f[k].shape==SHAPE for k in f.files)
        assert np.isfinite(f['land']).all()
        base,nav=f['base'],f['nav']
        for pin in result['points']:
            x,y=np.array([pin['x'],pin['y']])-GRID
            assert abs(base[y,x]-nav[y,x])<1,pin
        for x,y,height in [(115,257,48.73),(593,558,167.56)]:
            assert abs(base[y-GRID[1],x-GRID[0]]-height)<.01
    with (ROOT/review['data']).open() as f:
        plots=list(csv.DictReader(f))
    for variant in ['stepped','broad']:
        for outside in (False,True):
            sub=[r for r in plots if r['variant']==variant and (r['district']=='Outskirts')==outside]
            key='shared_outskirts' if outside else variant+'_inside'
            assert len(sub)==review[key]['plots']
            assert len({r['index'] for r in sub})==len(sub)
            assert sum(int(r['structural'])>0 for r in sub)==review[key]['overlap']
            assert sum(2*int(r['structural'])>=int(r['samples']) for r in sub)==review[key]['half_or_more']
    assert (ROOT/shots['survey_viewer']).is_file()
    for template,output in [('market_block','Market-Block'),('terraces','Whiterun-Atlas'),('survey_atlas','Whiterun-Survey')]:
        launch=(ROOT/'tools'/(template+'.html')).read_text(encoding='utf8')
        assert '../pipeline/urban/'+output+'.html' in launch
        assert '@data@' not in (OUT/(output+'.html')).read_text(encoding='utf8')
    assert not list((ROOT/'pipeline/modtools').glob('city-*'))
    print('Verified city inventory, terrain coverage, deck levels, site screens and viewer targets.')


if __name__=='__main__':
    verify()
