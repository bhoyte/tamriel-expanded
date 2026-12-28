"""Which village size pays its way, in ordinary years and bad ones? No building, just settled life.

python -m engine.sizes

Uses the same budget as engine.growth. Prints only.
"""

from engine.growth import *
city='riverwood'; out,src=atlas.paths(city); c,goods=load_yaml(src/'growth.yaml'),load_yaml(src/'goods.yaml'); spec=load_yaml(src.parent/'city.yaml'); log=load_yaml(src/'founding.yaml')['constants']['spare_log']
rows=books(city,c,spec); up=goods['upkeep']['additional_wood_m3']; mends={j['name']:j['additional_m3'] for j in goods['upkeep']['jobs']}; saw=sum(mends[n] for n in c['sawn_repairs'])
def go(label,wood=1,price=3.5,sled=0,gap=1,hands=0,guests=None):
    line=[]
    for r in rows:
        b=dict(r['guests'][3]); b['loss_d']*=gap; b['paid']=max(0,b['paid']-hands*r['workers'])
        q=dict(r); total=r['spare_m3']  # Near wood changes with the forest. Local use stays
        used=310.5-total; q['spare_m3']=310.5*wood-used; q['good_logs']=r['good_logs']*wood
        k=dict(c,board_price_d=price,sled=dict(c['sled'],logs=sled)); y=year(q,b,k,log,up*r['homes']/12,0,0,rows[-1]['homes'],0,saw*r['homes']/12)
        line.append(f"{r['people']}:{'yes' if y['ok'] else 'no ('+','.join(y['stops'])+')'}")
    print(f'{label:38s}','  '.join(line))
go('Our case, near woods only')
go('Same, sled allowed',sled=150)
go('Quarter less forest',wood=.75); go('Quarter more forest',wood=1.25); go('Half as much again',wood=1.5)
go('Boards at 3d',price=3); go('Boards at 4d',price=4)
go('Bills a fifth higher',gap=1.2); go('Poor harvest, bills x1.9',gap=1.9); go('Poor harvest, sled allowed',gap=1.9,sled=150)
go('Each worker ill 15 days more',hands=15)
