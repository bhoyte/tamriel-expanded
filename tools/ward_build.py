"""Gate ward scenery. Keep original actors' pivots when replacing their surface variants."""
from ward_survey import read,rows,local,Surface
from episode_mesh import make,BASE
import numpy as np
import json,random,math
from math import cos,sin,pi
rng=random.Random(148)
output=[]
def resurface(name,out,edit=None):
    t,c=read(name)
    if edit is not None:t,c=edit(t,c)
    mats=np.full(len(c),'trim',dtype='<U20')
    for slot,swatches in {
        'wood_plank':'533b2c 86613c 78573a 705239 3f352b 423028 694a2f 74644d 785636 956f42 936b47 3e312b 312823',
        'bricks':'545551 696156 5e594b 767166 83715c 877f72 77736e 8e8779 a89c86 6f6962 9a8b7b',
        'metal':'434140 343c3e',
        'wall_02':'a8875b b19b77 a58e6b 8b836c'
    }.items():
        for s in swatches.split():
            mats[(c==list(bytes.fromhex(s))).all(1)]=slot
    # Keep the custom ochre shingles and stained window colours.
    r=make(out,[(t,c/255.)],slots=mats,centre=rows[name]['centre'])
    r['replaces']=name
    output.append(r)

def save():
    (BASE/'ward.json').write_text(json.dumps(output,indent=2))
    print([(r['name'],r['faces']) for r in output])
