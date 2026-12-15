"""Finish the sill and verge. Leave the locked main road at the same pivot and grade."""
from ward_detail import *

def finish_ward():
    t,c=read('Setts')
    materials=np.full(len(c),'bricks',dtype='<U20')
    materials[(c==[67,65,64]).all(1)]='metal'
    r=make('WardRoad',[(t,c/255.)],slots=materials,centre=rows['Setts']['centre'])
    r['replaces']='Setts'
    output.append(r)
    # Level the toe of the stair. Continue the approach with dressed stone.
    for j in range(3):
        for i in range(6):
            box(257.35+i*.66,126.25+j*.349,64.26,.660,.349,.341-j*.006,rock)
    # Dark lining and mitred edges on the two existing troughs.
    for x in [254.71,263.29]:
        box(x,122.53,66.031,2.167,1.1,.009,'213b3e')
        for sg in [-1,1]:
            box(x+sg*1.143,122.53,65.965,.16,1.391,.137,rock)
            box(x,122.53+sg*.625,65.965,2.128,.157,.137,rock)
        box(x,124.66,65.523,2.09,.618,.046,'413222')
        for j in range(48):
            a=rng.random()*2*pi
            px=x+rng.uniform(-.957,.957);py=124.66+rng.uniform(-.23,.23)
            for n in range(6):
                a+=2.4;h=rng.uniform(.09,.343)
                u,v=cos(a),sin(a);w=rng.uniform(.026,.052)
                face(rng.choice(['4d5425','606031','939044','777435','434728']),
                    (px,py,65.55),(px+.104*u-w*v,py+.104*v+w*u,65.564+h*.69),
                    (px+.192*u,py+.192*v,65.55+h),(px+.104*u+w*v,py+.104*v-w*u,65.564+h*.69))
    # A broken, capped verge along the drop west of the hearth.
    for j in range(8):
        y=124.5+j*.929
        for k in range(3):
            box(251.1,y,63.15+k*.37,.437,.925,.369,rock)
        box(251.1,y,64.26,.52,.92,.126,brick)
        if j in (0,3,7):
            box(251.1,y,63.2,.65,.637,1.46,rock)
            box(251.1,y,64.66,.716,.709,.13,brick)
    # An open timber rail and a stockpile at the outer edge of the receiving bank.
    for x,y in [(284.16,116),(284.16,118.5),(284.16,121)]:
        box(x,y,65.24,.164,.164,1.548)
        box(x,y,66.68,.175,.175,.077,metal)
    for z in [66.13,66.57]:box(284.16,118.5,z,.089,5.1,.119)
    for j in range(3):
        for i in range(5-j):
            x=284.53+i*.248+j*.124
            beam((x,117.3,66.076+j*.221),(x,119.63+rng.uniform(-.18,.18),66.076+j*.221),.225)
    finish('WardTrim')
    crossing()



def crossing():
    # One additional step at the receiving yard. The bottom landing stays outside the cart sweep.
    box(275,111.552,65.296,2.62,.36,.263,brick)
    box(275,111.701,65.486,2.65,.079,.074,rock)
    # Shallow crown between the two wheel tracks. Feather into grade beyond the turn.
    def point(x,y):
        z=np.interp(y,[114,116,118,122,126,130,132,135,138],
                    [65.47,65.56,65.62,65.723,65.879,66.036,66.103,66.142,65.86])
        dx=x-281
        return (x,y,z+.032*dx-.011*dx*dx)
    for x in np.arange(278.75,283.25,.25):
        for y in np.arange(114,138,.5):
            face('ground_street',point(x,y),point(x+.25,y),point(x+.25,y+.5),point(x,y+.5))
    for x in [278.75,283.25]:
        for y in np.arange(114,138,.5):
            a=point(x,y);b=point(x,y+.5)
            face(rock,a,(x,y,a[2]-.34),(x,y+.5,b[2]-.34),b)
    # Low kerb to retain the steeper edge at the turn, outside the swept path.
    for y in np.arange(116,129.9,.5):
        x=278.71
        beam(point(x,y),point(x,y+.487),.18,rock,.172)
    finish('WardCrossing')

if __name__=='__main__':
    for name,out in [('WorkApron','WardPorch'),('Warmaidens','WardGuild'),('WestRoofs','WardNeighbors')]:
        resurface(name,out)
    yard()
    pave()
    finish_ward()
    save()
    (BASE/'ward_props.json').write_text(json.dumps(dressing,indent=1))
