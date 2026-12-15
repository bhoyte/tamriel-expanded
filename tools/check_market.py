"""Recheck sample selection, projection, frontages and saved market proposal."""
import json
import numpy as np
from height_grid import raster
from market_survey import OUT,TYPES,ROOT
from check_study import load


def verify():
    # Both windings, a vertical triangle, a clipped edge and a second higher surface.
    triangles=np.array([[[-1,0,0],[2,0,3],[0,3,4]],[[0,0,7],[0,1,7],[1,0,7]],
                        [[0,1,8],[0,1,22],[0,2,8]]],dtype=float)
    for tri in (triangles,triangles[:,::-1]):
        a=np.full((4,4),np.nan)
        raster(a,tri,[0,0],1.)
        assert a[0,0]==7 and np.isclose(a[1,1],3) and np.isnan(a[-1,-1])
    doc=load('urban_plan')['market_block']
    manifest=load('city_manifest')['market_survey']
    data=json.loads((ROOT/doc['data']).read_text())
    assert len(TYPES)==manifest['selected_references']
    with np.load(OUT/'market-samples.npz') as samples:
        assert set(samples.files)==set(TYPES)|{'land','nav'}
        delta=abs(samples['WRDrunkenHuntsmanBase']-samples['nav'])
        assert np.nanmedian(delta)<.5, 'Check root transform'
    old={r['index']:r for r in data['old']}
    assert len(old)==doc['trade_plots']
    assert [i for i,r in old.items() if r['overlap']]==doc['building_projection_conflicts']
    assert [old[i]['diff'] for i in doc['north_atlas_indices']]==doc['median_platform_above_floor_m']
    assert data['displaced']==doc['freight_strip_indices']
    delta=sum(r['homes'] for r in data['row'])-sum(old[i]['homes'] for i in doc['north_atlas_indices']+data['displaced'])
    assert delta==doc['net_homes_delta_on_six_plots']
    assert data['roadTest']['samples']==doc['road_samples']
    assert data['roadTest']['worst']==doc['max_road_nav_difference_m']
    assert data['roadTest']['adjustment']==doc['max_vertical_adjustment_m']
    assert all((OUT/f).stat().st_size>10000 for f in ('Market-Block.html','Market-pair.blend','Market-pair.png','Market-court.png'))
    assert not list((ROOT/'pipeline/modtools').glob('measure-*'))
    print('Verified market measurements, transforms, site counts and local outputs.')


if __name__=='__main__':
    verify()
