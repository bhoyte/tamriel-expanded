"""Check the hill comparison against source samples and the packaged viewer."""
from hill import *


def verify():
    tests=json.loads((work/'tests.json').read_text())
    paths=[np.array(p) for p in json.loads((work/'streets.json').read_text())]
    assert {(t['s'],t['z']) for t in tests}=={(s,z) for s in (1,1.25,1.5,1.75,2,2.25) for z in (1,s)}
    assert len(tests)==11 and len(paths)==35
    assert np.array_equal(paths[0][-1],paths[1][0])
    for p in paths:
        x,y=p.T
        assert path[y,x].all()
        assert np.all(np.abs(np.diff(p,axis=0)).max(1)==1)
        assert np.all(abs(np.diff(nav[y,x]))<=1.25*np.hypot(np.diff(x),np.diff(y)))
    assert tests[0]['touched']==load('urban_plan')['mesh_review']['stepped_inside']['overlap']
    assert tests[0]['severe']==load('urban_plan')['mesh_review']['stepped_inside']['half_or_more']
    for t in tests:
        s,z=t['s'],t['z']
        height,free,historic,_,support=terrain(s,z)
        impact=old_conflicts(s,historic|(scaled(wall.astype('uint8'),s)>0))
        assert impact==(t['touched'],t['severe'],t['overlaps'])
        assert len(t['overlaps'])==336
        roads=draw_network(s,paths)
        used=np.zeros_like(roads)
        assert len(t['sites'])==t['candidates']
        assert sum(r[-1] for r in t['sites'])==t['rear']
        for q,m,i,rear in t['sites']:
            q=np.array(q)
            assert i not in (1,2)
            assert np.allclose(np.linalg.norm(np.roll(q,1,axis=0)-q,axis=1),[12,8,12,8],atol=.02)
            key=coords(q)
            assert free[key].all() and not used[key].any() and not roads[key].any()
            assert np.ptp(height[key])<=3.5
            used[key]=True
            # Rounded street centre must be close to its original sample.
            assert np.min(np.linalg.norm(paths[i]*s-m,axis=1))<6
        for q,m,i,rear in t['sites']:
            q=np.array(q)
            a=(q[0]+q[1])/2
            key=coords(q)
            used[key]=False
            assert abs(np.linalg.norm(a-m)-(6.5 if i==0 else 4.5)-14*rear)<.025
            # Test centreline up to the front edge, allowing for .01 m serialisation.
            line=np.linspace(m,a,int(4*np.linalg.norm(a-m)))[:-5]
            x,y=np.rint(line).astype(int).T
            assert not used[y,x].any() and support[y,x].all() and not historic[y,x].any()
            used[key]=True
        for p,(distance,rise) in zip(paths,t['streets']):
            assert abs(distance-s*np.hypot(*np.diff(p,axis=0).T).sum())<.006
            assert abs(rise-z*(nav[tuple(p[-1,::-1])]-nav[tuple(p[0,::-1])]))<.006
    viewer=(OUT/'Whiterun-Hill.html').read_text(encoding='utf8')
    assert '@data@' not in viewer and 'Whiterun-Hill.html' in Path(__file__).with_name('hill_view.html').read_text(encoding='utf8')
    data=json.JSONDecoder().raw_decode(viewer.split('const D=',1)[1])[0]
    for t in tests:
        t['sites']=[q for q,*_ in t['sites']]
    assert tests==data['cases'] and len(data['old'])==336 and len(data['stamps'])==37
    manifest=load('city_manifest')['terrain_trial']
    assert data['calibration']==dict(breeze=manifest['breezehome_sample_span_m'],
            height=manifest['median_mesh_height_m'],doors=manifest['door_samples'])
    record=load('urban_plan')['hill_test']
    slopes=[t for t in tests if t['z']==t['s']]
    assert record['width_factors']==[t['s'] for t in slopes]
    assert record['earlier_336_overlaps']==[t['touched'] for t in slopes]
    assert record['sites_keep_slopes']==[t['candidates'] for t in slopes]
    assert record['sites_keep_height']==[t['candidates'] for t in tests if t['z']==1]
    sites=next(t['candidates'] for t in slopes if t['s']==record['reference_for_comparison'])
    for count,name in [(2,'two'),(3,'three')]:
        assert record[f'inside_people_at_{name}_homes']==sites*count*(100-data['reserve'])//100*data['people']
    assert (ROOT/load('shot_list')['hill_viewer']).read_text(encoding='utf8')==viewer
    print('Verified',len(tests),'hill cases,',sum(t['candidates'] for t in tests),'test sites and offline data.')


if __name__=='__main__':
    verify()
