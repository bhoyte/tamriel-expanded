"""Check the local planning output against the documented review numbers."""
import json
from check_study import ROOT,load,check


def verify():
    check()
    case=load('urban_plan')['terrace_test']
    doc=json.loads((ROOT/case['results']).read_text(encoding='utf8'))
    assert doc['case']=={k:v for k,v in case.items() if k!='test_summary'}
    assert len(doc['survey']['cells'])==7
    assert sum(d>0 for _,_,d in doc['survey']['cells'])==3
    assert len(doc['survey']['points'])==41
    assert (ROOT/case['review']).is_file()
    for key,plan in doc['plans'].items():
        for outer in (False,True):
            homes=[b for b in plan['buildings'] if (b['d']=='Outskirts')==outer]
            assert all(b['relief']<=3.5 and len(b['cut']['raw'])==len(b['cut']['design'])==35 for b in homes)
            def capacity(sites):
                total=sum(min(case['household_cap_per_building'],int(b['area']//case['net_m2_per_household'])) for b in sites)
                return total,total*(100-case['vacancy_pct'])//100*case['people_per_household']
            units,people=capacity(homes)
            passed=[b for b in homes if b['work']<=case['screen_m']]
            flagged=len(homes)-len(passed)
            if outer:
                summary=dict(buildings=len(homes),units=units,people=people,flagged=flagged)
            else:
                summary=dict(buildings_inside=len(homes),units_inside=units,people_inside=people,
                             flagged_inside=flagged,screened_people_inside=capacity(passed)[1])
            assert summary==case['test_summary']['shared_approach' if outer else key],summary
    street=[b for b in doc['plans']['stepped']['buildings'] if b['lane']==0]
    assert len(street)==26 and all(b['work']>case['screen_m'] for b in street)
    print('Verified both local layouts, ground screens, market road, survey and capacity totals.')


if __name__=='__main__':
    verify()
