"""Package the local comparison. Keep all references on disk, relative to the viewer."""
from pathlib import Path
import json
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]
west=root/'pipeline/set/art/west'
for name in ('EXTERIOR','THRESHOLD','PLATE','CIRCUIT','CROSSING'):
    for tag in ['Before','West03']:
        with Image.open(west/f'{tag}-{name}.png') as image:
            assert image.size==(1920,1080)
            image.verify()
p=json.loads((west/'survey.json').read_text())
controls=p['controls']
t=np.r_[0,np.linalg.norm(np.diff(np.array(controls)[:,:2],axis=0),axis=1).cumsum()]
assert len(controls)==31 and abs(t[-1]-687.37)<.05
assert not json.loads((west/'West03-section.json').read_text())['outliers']
assert len(json.loads((west/'West03-plots.json').read_text())['removed'])==13
page=Path(__file__).with_suffix('.html.in').read_text(encoding='utf8')
profile=np.column_stack([t,np.array(controls)[:,2]]).round(2).tolist()
page=page.replace('@profile@',json.dumps(profile)).replace('@points@',json.dumps(controls))
(west/'West-Approach.html').write_text(page,encoding='utf8')
print('Checked ten frames and built the western approach comparison.')
