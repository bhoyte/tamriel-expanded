"""Regression checks for human-scale comparisons, measurements and the archived trial."""
import json
import numpy as np
from check_study import load,check
from human_scale import measure
from selective import dest,ROOT,out,warp,GRID


def verify():
    check()
    plan=load('urban_plan')
    physical=load('city_manifest')['architectural_calibration']
    shots=load('shot_list')
    original=json.loads((ROOT/physical['measurements']).read_text())
    sample=measure()
    assert sample==json.loads((ROOT/plan['human_scale']['data']).read_text())
    assert plan['human_scale']['adopted_multiplier'] is None
    assert [v['height'] for v in original['entries'][:4]]==physical['sampled_centre_height_at_atlas_scale']
    assert np.isclose(original['unit'],physical['reference_m_per_game_unit'])
    assert all(v['samplingDelta']<=.051 for v in original['entries'])
    assert [v['count'] for v in original['stairs']]==physical['market_and_upper_stair_rises_sampled']
    assert np.isclose(sample['unit']*9.7,physical['assumed_ordinary_door_m'])
    assert sample['stream']==[[461,469]]*3 and sample['pool']==[[436,550]]*3
    assert round((original['entries'][5]['sill']-original['entries'][4]['sill'])*sample['unit'],2)==physical['gate_floor_disagreement_m_at_reference']
    archive=plan['selective_trial']
    assert not original['moved'] and original['anchorCount']==archive['fixed_placements_checked']
    assert len(original['views'])==6
    with np.load(dest/'views.npz') as readings:
        for i,v in enumerate(original['views']):
            before,after=[readings[f'k{i}_{level}'] for level in (0,1)]
            subject=before==(list(readings['keys']).index(v['group'])+1)
            assert int(subject.sum())==v['original']>0
            assert int((subject&(before!=after)).sum())==v['obscured']==0
    for i,k in enumerate(['before','after']):
        assert [a['gentle'] for a in original['options'][i][1:]]==archive[f'gentle_area_ha_{k}']
        with np.load(dest/f'ground-{i}.npz') as g:
            x,y=warp(g['source_e'],g['source_n'],i)
            assert np.nanmax(abs(x*original['factor']-g['east_m']))<.001
            assert np.nanmax(abs(y*original['factor']-g['north_m'][:,None]))<.001
            assert np.isfinite(g['height_m'][g['zones']>0]).all()
    for key,name in [('human_scale_viewer','human_scale'),('calibration_viewer','court_view')]:
        page=ROOT/shots[key].split('#')[0]
        assert page.name in (ROOT/'tools'/f'{name}.html').read_text(encoding='utf8')
        html=page.read_text(encoding='utf8')
        assert '@data@' not in html and 'data:image/png;base64,' in html
    print('Verified 6 facade scans, 38 rises, 6 visibility checks, terrain registration and both offline companions.')


if __name__=='__main__':
    verify()
