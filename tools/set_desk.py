"""Package a self-contained, private production desk. No scene writes."""
import base64,json
from set_index import ROOT,SET,CFG,build
from pathlib import Path
import sys


def make():
    if '--index' in sys.argv:
        build()
    index=json.loads((SET/'coverage.json').read_text(encoding='utf8'))
    assert index['revision']==CFG['revision']
    for k,v in index['views'].items():
        v['photo']='data:image/png;base64,'+base64.b64encode((SET/(k+'.png')).read_bytes()).decode()
    for tile,r in CFG['production'].items():
        assert tile in index['tiles'] and r['level'] in (1,2,3)
        assert r['views'] and all(k in index['views'] for k in r['views'])
        assert r['evidence'].startswith('pipeline/') and (ROOT/r['evidence']).is_file()
    for k,r in CFG['locations'].items():
        index['sites'][k].update(name=r[0],district=r[1],note=r[2])
    data=dict(config=CFG,index=index,map=(SET/'plan.txt').read_text())
    template=Path(__file__).with_suffix('.html.in').read_text(encoding='utf8')
    logic=Path(__file__).with_name('set_plan.js').read_text(encoding='utf8')
    page=SET/'Whiterun-Set.html'
    page.write_text(template.replace('@logic@',logic).replace('@data@',json.dumps(data,allow_nan=False,separators=(',',':')).replace('</','<\\/')),encoding='utf8')
    print(page.name,page.stat().st_size)


if __name__=='__main__':
    make()
