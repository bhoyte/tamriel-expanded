"""Build the private camera review and validate its local dependencies."""
from episode_sites import root,plan,check,art
from PIL import Image
import json
from pathlib import Path
p=root/'pipeline/unreal'
out=p/'review'
intro={
'Gate':['Inside the gate','Follow the rise into the Plains District. Which deliveries should climb this road, and which should change hands at the stables?','Warmaidens'],
'Smith':['One frontage, two routes','Customers climb the steps between the troughs. Deliveries turn off the gate road beyond the tall house on the left. Compare the doorway and gable with the first layout.','Warmaidens'],
'Bench':['Under the work canopy','The open hearth occupies the west end. A covered bench and a pair of troughs flank the customer stair. The dark trough surfaces are still placeholders.','Warmaidens'],
'Yard':['Where wheels change hands','A cart can stop at the lower landing. The receiving door stands 1.92 m above the yard. Heavy freight still needs a lifting or transfer plan.','Warmaidens'],
'Ward':['Behind the frontage','The cart enters between the paired stone lines below, turns around the tall house and stops at the foot of the receiving stair. The outer terrain and wall remain rough.','Warmaidens'],
'House':['A house within the hill','The original door and planted steps stay in place. A narrower gable gives the neighboring home, lodging and woodshed room behind the street.','Breezehome'],
'Road':['The road to market','The road keeps its surveyed bend. Look for smaller shops beyond the slope and test the lane behind them. The faceted earth and flat colors are provisional.','WestTraders'],
'Market':['An inn above the square','The existing stair rises from the stalls. The inn now shares its terrace with a separate kitchen, lodging wing, cooperage and bakehouse. Trace goods up from the lower gallery next.','BanneredMare'],
'District':['Five sites, twenty-two roofs','The amber dots locate the proposed entrances. The long lighter line follows the gate road. Compare the shops with their rear stores and check which routes remain open.','EastTraders'],
'Skyline':['The tree and the keep','Check the visual order of the ridge, tree and lower roofs. Only the episode corridor has full street context. The distant valley and most upper district properties are absent.','']}
def build():
    assert not check()
    reg=json.loads((p/'transfer/register.json').read_text())
    assert len(reg)==len(plan['buildings'])==22
    assert len({r['site'] for r in reg})==5
    assert plan['origin_m']==[330,130,68]
    assert (p/'Whiterun/Content/EP01/Maps/GateToMarket.umap').stat().st_size>10000
    rows=sum([json.loads((p/('transfer/'+s+'.json')).read_text()) for s in ['context','estates']],[])
    assert len(rows)==20
    for row in rows:
        n=row['name']
        assert (p/f'Whiterun/Content/EP01/Set/{n}/{n}/StaticMeshes/SM_{n}.uasset').is_file()
    for key in intro:
        assert key in plan['cameras']
        with Image.open(out/(key+'.png')) as im:
            assert im.size==(1600,900)
            im.verify()
    routes=json.loads((art/'water/plan.json').read_text())
    assert routes['revision']==plan['route_lock']
    street=routes['routes'][0]['points']
    ward=json.loads((p/'transfer/ward.json').read_text())
    assert len(ward)==9
    for row in ward:
        n=row['name']
        assert (p/f'Whiterun/Content/EP01/Set/{n}/{n}/StaticMeshes/SM_{n}.uasset').is_file()
    access=json.loads((p/'transfer/ward_access.json').read_text())
    assert access['obstructions']==0 and len(access['trace'])==access['stations']
    assert (p/'before-ward/Smith.png').is_file()
    data=dict(plan=plan,register=reg,intro=intro,street=street,access=access)
    html=Path(__file__).with_suffix('.html.in').read_text(encoding='utf-8-sig')
    (out/'Gate-to-Market.html').write_text(html.replace('@DATA@',json.dumps(data,allow_nan=False)),encoding='utf8')
    print(len(rows)+sum('replaces' not in row for row in ward),'mesh groups,',len(reg),'buildings,',len(intro),'views')
if __name__=='__main__':build()
