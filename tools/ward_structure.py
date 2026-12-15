"""Cut a receiving room into the existing shell and support the loading and canopy spans.
Geometry for the film set only. No load ratings, rig simulation or construction specification.
"""
from ward_finish import *
from ward_survey import rows
FLOOR=67.351734
BAY=(273.91,276.09,103.,107.53,67.333,69.835)
BENTS=[(107.44,1.04,67.34),(110.33,1.64,64.96),(114.69,1.49,64.85)]
BACK=[251.51,266.49]
FRONT=[251.51,254.505,257.5,260.5,263.495,266.49]

def carve(tris,colors):
    # Retain the portion outside the aperture, once per clipped polygon.
    low=np.array(BAY[::2]); high=np.array(BAY[1::2])
    touch=((tris.max(1)>low)&(tris.min(1)<high)).all(1)
    kept=[]; shades=[]
    def clip(poly,axis,plane,sign):
        out=[]
        for a,b in zip(poly[-1:]+poly[:-1],poly):
            aa=(a[axis]-plane)*sign; bb=(b[axis]-plane)*sign
            if (aa<0)!=(bb<0):out.append(a+(b-a)*(aa/(aa-bb)))
            if bb>=0:out.append(b)
        return out
    for t,c in zip(tris[touch],colors[touch]):
        poly=list(t)
        for i in range(6):
            outside=clip(poly,i//2,BAY[i],1 if i%2 else -1)
            for j in range(2,len(outside)):
                kept.append([outside[0],outside[j-1],outside[j]])
                shades.append(c)
            poly=clip(poly,i//2,BAY[i],-1 if i%2 else 1)
            if len(poly)<3:break
    return np.concatenate([tris[~touch],kept]),np.concatenate([colors[~touch],shades])

def roof():
    # Existing lean-to rises 2.28 over 5.38. Return its outer ends to ground.
    box(259,115.60,70.97,15.43,.29,.324)
    for x in BACK:
        box(x,115.6,64.29,.66,.66,1.29,rock)
        box(x,115.6,65.58,.47,.47,.18,brick)
        box(x,115.6,65.76,.33,.33,5.21)
        sign=1 if x<259 else -1
        beam((x,115.6,69.77),(x+sign*1.29,115.6,71.06),.209)
        beam((x,115.6,69.57),(x,116.88,70.53),.207)
        beam((x,115.48,71.17),(x,120.31,69.123),.254,wood,.254)
        beam((x,119.03,69.7),(x,120.13,68.195),.18)
    finish('WardBearings')
    # The original edge timber lies beyond the posts. Bear on the post line.
    box(259,120.13,69.147,15.38,.304,.231)
    for x in FRONT:
        box(x,120.427,69.055,.175,.786,.152)
    finish('WardPlate')

def receiving():
    # Lined pocket in the solid set. The back and side walls close the cut.
    for x in [273.956,276.044]:
        box(x,105.11,67.27,.108,4.31,2.62)
    box(275,103.06,67.27,2.21,.139,2.61)
    box(275,105.08,69.77,2.21,4.22,.11)
    box(275,104.45,67.28,2.21,2.91,.306,brick)
    # Build a shallow internal ramp over the ground crest, flush with the outside slab.
    prism([(275+i*1.074,107.67 if j==1 else 105.9,
            (FLOOR+.006 if j==1 else 67.586) if top else 67.24)
           for top in [False,True] for i,j in corners],brick)
    for x in [274.05,275.95]:
        box(x,107.1,67.31,.279,.43,2.374)
    box(275,107.09,69.646,2.32,.425,.215)
    # A pair of open leaves, held back against the room walls.
    for x in [274.145,275.855]:
        box(x,106.52,67.59,.079,.83,2.03)
        for z in [67.81,69.39]:box(x,106.52,z,.109,.78,.068,metal)
    finish('WardIntake')

def gantry():
    # The load travels down the centreline between three braced frames.
    # Separate lower posts have their own stone feet. Upper posts bear on the landing.
    for y,r,z in BENTS:
        for s in [-1,1]:
            x=275+s*r
            if z<66:
                box(x,y,z,.421,.403,.931,rock)
                box(x,y,z+.931,.381,.364,.118,brick)
                z0=z+1.049
            else:z0=z
            box(x,y,z0,.215,.215,70.31-z0)
            beam((x,y,69.44),(x-s*min(.814,r*.55),y,70.41),.155)
        box(275,y,70.31,2*r+.44,.285,.291)
    for s in [-1,1]:
        for (y,r,_),(v,q,_) in zip(BENTS,BENTS[1:]):
            def p(t,z):
                return (275+s*(r+t*(q-r)),y+t*(v-y),z)
            beam(p(0,70.18),p(1,70.18),.197)
            beam(p(.0,69.17),p(.29,70.18),.156)
            beam(p(.71,70.18),p(1.,69.17),.156)
    box(275,111.04,69.978,.263,7.72,.332)
    for y,_,_ in BENTS:
        for s in [-1,1]:box(275+s*.156,y,69.919,.048,.113,.681,metal)
        box(275,y,69.919,.361,.113,.061,metal)
    # Stowed lifting block, separate from the test load path.
    box(275,113,69.817,.423,.524,.161,metal)
    for s in [-1,1]:
        box(275+s*.163,113,69.896,.060,.369,.439,metal)
        box(275+s*.123,113,69.441,.029,.034,.394,soot)
    box(275,113,70.3,.376,.367,.052,metal)
    box(275,113,69.227,.308,.209,.253)
    for j in range(10):
        def pt(i):
            t=i*pi*.157
            return (275+.119*sin(t),113,69.121+.119*cos(t))
        beam(pt(j),pt(j+1),.038,metal)
    finish('WardHoist')

if __name__=='__main__':
    current=json.loads((BASE/'ward.json').read_text())
    resurface('Warmaidens','WardOpenGuild',carve)
    roof()
    receiving()
    gantry()
    prev=[r for r in current if r['name'] not in {o['name'] for o in output}]
    output[:0]=prev
    save()


