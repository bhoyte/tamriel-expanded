"""Check the local wide pass, measure its housing assumptions and build the review."""
import json
from collections import Counter
from math import ceil
from pathlib import Path
import numpy as np
from PIL import Image

root=Path(__file__).resolve().parents[1]
art=root/'pipeline/set/art'
case=json.loads((root/'state/urban_plan.json').read_text())['terrace_test']
ledger=json.loads((art/'Wide01-floors.json').read_text())
plots=json.loads((art/'plots.json').read_text())
counts=Counter(row[3] for row in ledger)
assert counts['infill']==sum(row[-2] for row in plots['plots'])
assert counts['infill']+counts['outskirts']==len(plots['plots'])
assert counts['public']+counts['compound']==len(plots['landmarks'])
assert (art/'Whiterun-Wide01.blend').stat().st_size>100000
metrics={'counts':dict(counts),'trial_multiplier':9.70/2.10}
for k,kinds in [('inside',('infill','compound')),('outside',('outskirts',))]:
    gross=sum(w*f for _,w,f,c in ledger if c in kinds)
    homes=ceil(case['people_'+k]/case['people_per_household']/(1-case['vacancy_pct']/100))
    fraction=homes*case['net_m2_per_household']/case['usable_fraction']/gross
    metrics[k]=dict(gross=round(gross,1),homes=homes,residential_pct=round(100*fraction,1),
                    residential_pct_at_3x=round(100*fraction*(metrics['trial_multiplier']/3)**2,1))
with np.load(art/'base.npz') as f:
    x0,y0=f['origin']
    levels=[float(f['height'][y-y0,x-x0]) for x,y in [(185,142),(477,144),(484,327),(622,588)]]
    assert np.allclose(levels,[63.60,77.44,98.70,168.70],atol=.05)
    assert f['kind'][256-y0,115-x0]==4 and f['height'][256-y0,115-x0]<47
    metrics['surface_samples']=[round(h,2) for h in levels]
for key in ['CROWN','SW','SE','GATEWAY','SOUTH','RIDGE']:
    with Image.open(art/('Whiterun-'+key+'.png')) as im:
        assert im.size==(2560,1440)
        im.verify()
    if key in ['SW','SE']:
        with Image.open(art.parent/(key+'.png')) as im:
            assert im.size==(864,486)
            im.verify()
page=Path(__file__).with_suffix('.html.in').read_text(encoding='utf8')
for k in ('inside','outside'):
    for field,n in metrics[k].items():
        page=page.replace('@'+k+'_'+field+'@',f'{n:,}')
assert '@inside_' not in page and '@outside_' not in page
(art/'Wide01-checks.json').write_text(json.dumps(metrics,indent=2))
(art/'Whiterun-Wide.html').write_text(page,encoding='utf8')
print(metrics)
