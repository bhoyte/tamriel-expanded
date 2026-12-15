"""Rebuild the summit from the WR-wide-01 planning file. Original local geometry."""
import sys, random
from pathlib import Path
from math import pi,cos,sin,sqrt,ceil
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sky_architecture as A

rand=random.Random(4464)
T=A.frame(618,584,-pi/4)
both=(-1,1)
wood='Pitch oak'
rim='Edge'
dark='Heart'
bronze='Chased brass'
rock='Basalt'
shadow='Recess'
lead='Lead glass'
def materials():
    for key,c,d,f in [
        (wood,'201819','69472d',.85),(rim,'694936','be955e',1.8),
        (dark,'110e0d','39281f',1.6),(bronze,'795b2c','ccac66',1.75),
        (rock,'2c2c2b','56524c',.41),(shadow,'141518','343334',.39),
        ('Flint','363634','70695a',.84),('Grey','272827','514e49',.79),
        ('Gilded pine','674322','b79444',.94),('Gilt','76623e','baa65e',1.7),
        ('Lichen','5c4829','ab9141',1.4),('Smoked','5a472a','92723a',1.4),
        ('Board','3f3028','795d43',1.25),('Gesso','484538','827656',.65),
        ('Cladding','362923','705138',1.8),('Shale','38382e','7f765c',.98)]:
        A.mat(key,c,d,f)
    for m in ['Gilt','Gilded pine','Lichen','Smoked',bronze]:
        bs=A.palette[m].node_tree.nodes.get('Principled BSDF')
        bs.inputs['Metallic'].default_value=.37 if m==bronze else .18
        bs.inputs['Roughness'].default_value=.43
    A.mat(lead,'160f12','4b1e16',.44,.39)
    A.mat('Honey','ec9e48',shine=1.7)
    A.mat('Coals','ffbf66',shine=6)

class Bay:
    """Horizontal coordinates along the eave and into the building."""
    def __init__(self,x=0,y=0,a=0):
        self.a=a-pi/4
        self.P=A.frame(*T(x,y,0)[:2],self.a)
    def box(self,x,y,z,w,d,h,m):
        A.box(*self.P(x,y,z),w,d,h,m,self.a)
    def face(self,p,m):
        A.face([self.P(*v) for v in p],m)
    def line(self,p,q,w,m,t=None,n=8):
        A.rod(self.P(*p),self.P(*q),w,m,t,n)
    def trace(self,pts,w,m,n=7):
        for p,q in zip(pts,pts[1:]):self.line(p,q,w,m,n=n)
    def beam(self,p,q,w,d,m):
        # Rectangular timber with its broad face parallel to the gable.
        x,y,z=p;u,v,h=q
        s=w*.5/max(.001,((u-x)**2+(h-z)**2)**.5)
        pts=[self.P(a+(h-z)*i*s,b+j*d/2,c-(u-x)*i*s) for a,b,c in (p,q)
             for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        A.part(pts,A.cube,m)
    def dragon(self,x,y,z,sign,size=1):
        # Swept carved neck, hooked muzzle and small swept-back ear.
        path=[(-4,-1,1.6),(-1,.2,1.95),(1,2,1.85),(1.6,4.3,1.64),(2.2,6.5,1.53),
              (3.6,7.6,1.7),(5.25,6.55,1.32),(6,5.1,.83),(5.4,4.2,.25)]
        def Q(u,v,j=0):return (x+sign*u*size,y+j*size,z+v*size)
        for (u,v,r),(a,b,s) in zip(path,path[1:]):
            self.line(Q(u,v),Q(a,b),r*size,wood,s*size)
            for side in both:
                self.line(Q(u,v,side*r*.9),Q(a,b,side*s*.9),size*.26,bronze,size*.22)
        self.line(Q(3.2,7.5),Q(.1,10.1),1.27*size,rim,.09*size)
        self.line(Q(3.8,7.6,-1.75),Q(3.8,7.6,1.75),.46*size,bronze)
        self.line(Q(4.1,6.35),Q(5.25,4.45),.5*size,wood,.1*size)
    def tiles(self,w,d,b,h,tiled=True,fang=True,crest=True):
        # Valley-to-ridge rows of overlapping rounded shingles, flared at gable ends.
        r=w/2;l=d/2
        for sign in both:
            def point(t,v,lift=0):
                return (sign*r*(1-t),v,b+(h-b)*t+lift)
            self.face([point(0,-l),point(0,l),point(1,l),point(1,-l)],'Smoked' if tiled else 'Shale')
            if tiled:
                n=ceil(((h-b)**2+r*r)**.5/1.2)
                cols=max(3,round(d/1.64));step=d/cols
                for k in range(n):
                    for j in range(cols+1):
                        v=(j-cols*.5+(k%2)*.5)*step
                        if v>l+.1:continue
                        def sh(t,u):return point(max(-.015,(k+t)/n),min(l,max(-l,v+u*step)),.19+.26*(1-t))
                        m=rand.choice(['Gilded pine','Gilt','Gilt','Lichen','Smoked','Gilded pine'])
                        self.face([sh(1,-.49),sh(.18,-.49),sh(-.08,-.31),sh(-.22,0),sh(-.08,.31),sh(.18,.49),sh(1,.49)],m)
            else:
                for i in range(1,16):self.line(point(i/16,-l),point(i/16,l),.17,rock)
            self.box(sign*(r-.5),0,b-1.6,1.65,d+1.5,2,wood)
            self.line(point(0,-l,.24),point(0,l,.24),.43,rim)
            for side in both:
                v=l*side
                self.beam(point(0,v,-1),point(1,v,.5),max(1.5,w*.045),2.1,wood)
                for offset,rad,material in [(1.45,.36,bronze),(-.67,.22,rim)]:
                    self.line(point(0,v+side*1.13,offset),point(1,v+side*1.13,offset),rad,material)
        self.box(0,0,h-1.1,2,d+.8,2,wood)
        if crest:
            for i in range(int(d/3.5)):
                y=-l+1.75+i*3.5
                for side in both:self.face([(side*.83,y-1.67,h+.7),(side*.83,y+1.67,h+.7),(0,y,h+3.5)],rim)
        U=Bay()
        U.P=lambda u,v,z:self.P(-v,u,z)
        if fang:
            for side in both:
                U.dragon(side*l,0,h,side,1.15)
                for sign in both:
                    self.trace([(sign*1.12,side*(l-10+12*i/10),h+.18+3*(i/10)**3) for i in range(11)],.58,rim)
    def roundel(self,y,z,r):
        self.line((0,y+.6,z),(0,y-1,z),r,lead,n=48)
        for rad,m,thick in [(r+1.2,wood,.93),(r,dark,.74),(r-.72,rim,.24),(r+1.94,bronze,.21)]:
            self.trace([(rad*cos(i*pi/32),y-1.35,z+rad*sin(i*pi/32)) for i in range(65)],thick,m)
        for sign in both:
            for i in range(-6,7):
                f=i*r/7
                g=sqrt((r-.5)**2-f*f)/sqrt(2)
                self.line((f*.707-g,y-1.15,z+sign*(f*.707+g)),(f*.707+g,y-1.15,z+sign*(f*.707-g)),.14,dark)
        self.box(0,y-2,z-r-2,1.75,1.82,2*r+4,wood)
    def hall(self,w,d,z,b,h,eye=None,fang=True,tiled=True,panels=False,crest=True):
        r=w/2;l=d/2
        self.box(0,0,z, w-6,d-5,b-z, 'Cladding' if eye else 'Gesso')
        for side in both:
            y=side*(l-2.4)
            self.face([(-r+2,y,b-1),(r-2,y,b-1),(0,y,h)],'Board' if panels else 'Cladding')
            for i in range(1,round((h-b)/1.26)):
                a=(r-2)*(1-i*1.26/(h-b))
                self.box(0,y,b+i*1.26,2*a,.38,.16,dark)
            self.box(0,y,b-1,w-4,2,2.2,wood)
            self.box(0,y,z,w-4,2.2,1.9,wood)
            for i in (-1,0,1):
                self.box(i*(r-3.5),y,z,1.86,2,b-z,wood)
            # Deep window openings and carved uprights.
            if panels:
                for i in [-1,1]:
                    self.box(i*(r-3)*.5,y+side*.37,z+2,(r-3)*.73,1,b-z-3,lead)
                    for k in range(5):
                        self.box(i*(r-3)*(.22+k*.14),y+side*1.03,z+2,.23,.41,b-z-3,dark)
            if eye:
                p,rad=eye
                self.roundel(y+side*1.2,p,rad)
                sill=p-rad-2.3
                half=r*(1-(sill-b)/(h-b))
                self.box(0,y,sill-1,2*half,2.6,1.7,wood)
                self.box(0,y,sill,2*half,2.85,.39,rim)
                for i in both:
                    self.box(i*half*.78,y,z,1.5,2.5,sill-z,wood)
                    self.beam((i*(r-4),y,b-1),(0,y,sill),2,2.5,wood)
                    self.beam((i*(r-2),y,b),(0,y,h),1.6,2,wood)
                self.box(0,y,sill,1.76,2.4,h-sill,wood)
        for sign in both:
            n=max(2,round(d/8))
            for j in range(n):
                v=(j+.5)*((d-5)/n)-l+2.5
                self.box(sign*(r-3),v,z+2,1,(d-5)/n*.59,b-z-4,lead)
                self.box(sign*(r-3),v-(d-5)/n*.5,z,2.55,1.4,b-z,wood)
            self.box(sign*(r-3),0,z,2,d,2.5,wood)
        self.tiles(w,d,b,h,tiled,fang,crest)

P=Bay()

def arch(B,x,y,z,span,top):
    r=span/2;spring=top-r
    B.box(x,y,z,span,2,spring-z,shadow)
    for i in range(14):
        def pt(j,rad,v=0):
            a=pi*j/14
            return x+rad*cos(a),y+v,spring+rad*sin(a)
        B.face([(x,y-1,spring),pt(i,r,-1),pt(i+1,r,-1)],shadow)
        B.face([pt(i,r,-1.3),pt(i+.96,r,-1.3),pt(i+.96,r+1.8,-1.3),pt(i,r+1.8,-1.3)],'Flint')
        B.line(pt(i,r,-1.5),pt(i+1,r,-1.5),.53,rock)
    for s in both:
        B.box(x+s*(r+.85),y-1,z,1.9,1.8,spring-z+.1,'Flint')
        B.box(x+s*(r+.85),y-1,spring-1.1,3.4,2,1.4,rock)

def stone(B,x,y,z,width,height,step=1.55):
    for row in range(ceil(height/step)):
        a=-width/2
        while a<width/2-.13:
            w=min(width/2-a,rand.uniform(2,5.3))
            B.box(x+a+w*.5,y,z+row*step,w-.085,rand.uniform(.39,.77),step-.095,rand.choice([rock,rock,'Grey','Flint']))
            a+=w

def tower():
    # The masonry is in three returns. The receding outer bays carry lean-to roofs.
    P.box(0,157,134,90,84,168,rock)
    for side in both:
        P.box(side*55,162,139,23,63,152,rock)
        P.box(side*32,142,161,25,58,140,rock)
        stone(P,side*55,130.36,165,22,125)
        stone(P,side*32,112.8,202,25,98)
        arch(P,side*55,129.8,216,14,282)
        arch(P,side*33,112.3,220,13,294)
        for i in [21,44,66]:
            y=111 if i<50 else 128
            P.box(i*side,y,160,3,5,140 if i<50 else 130,'Flint')
            P.box(i*side,y,226,4,6,2,rock)
        for z in [233,290]:
            P.box(side*55,161,z,25,66,1.8,'Flint')
        P.face([(side*43,128,302),(side*68,128,291),(side*68,196,291),(side*43,196,302)],'Shale')
        for i in range(19):
            v=128+i*3.7
            P.line((side*43,v,302.3),(side*68,v,291.3),.22,rock)
        flank=Bay(side*66.5,162,side*pi/2)
        stone(flank,0,0,148,63,142,1.85)
        for i in (-1,0,1):
            arch(flank,i*20,-.6,179,12,282 if i else 269)
            for h in (188,205,221):
                flank.box(i*20,-1.8,h,2.65,1,8,dark)
        for i in (-30,-10,10,30):
            flank.box(i,-.87,144,2,4,146,'Flint')
    P.box(0,155,299.5,92,92,3.2,'Flint')
    P.box(0,155,302,94,94,1.5,rock)
    # Narrow twin gables project from the front of a long steep roof.
    Bay(0,155).hall(91,87,303,326,359,None,True,False,True)
    for side in both:
        Bay(side*29,118).hall(33,15,303,325,348,None,False,True,True,False)
        for i in range(13):
            P.box(42*side,116+i*6.45,303,2.7,1.28,25,wood)
            P.box(43*side,116+i*6.45,303,.85,.49,23,rim)
        for j in range(9):
            P.box(side*(10+4*j),110,296,2,4,5,rock)
        if side==1:P.box(0,155,291,42,85,3,'Flint')
    # Rear return below the main roof.
    P.box(0,218,132,97,47,121,rock)
    P.box(0,218,250,103,53,4,'Flint')
    for side in both:
        B=Bay(side*48.5,220,side*pi/2)
        for j in (-13,0,13):arch(B,j,0,186,10,243)
        B.box(0,0,248,46,6,4,rock)
    A.flush('I03 | Keep • recessed arcades and paired gables')

def peak():
    # Square lantern, four steep faces and the narrow crosswise ridge cap.
    P.box(0,80,282,22,23,40,'Board')
    for i in range(4):
        B=Bay(0,80,i*pi/2)
        B.box(0,-11,288,26,4,3,wood)
        B.box(0,-11,307,32,4,3,dark)
        B.box(0,-12,308,32,4,.7,rim)
        for u in [-10,-5,0,5,10]:
            B.box(u,-12,288,2.35,3,21,wood)
            B.box(u,-13.6,289,.49,.28,19,rim)
            B.beam((u,-13,291),(u,-17,302),1.6,1.3,wood)
            if u<10:B.box(u+2.5,-11.8,291,2.8,.9,16,lead)
        for z in [285,289,302]:
            B.box(0,-12,z,25,5,1.2,wood)
        B.box(0,-15.8,301,31,4,1.62,'Board')
        for u in range(-15,16,2):B.box(u,-17,301,.54,.56,6.37,wood)
        B.box(0,-17,306,31,.7,.69,rim)
        B.face([(-16,-16,309),(16,-16,309),(0,-16,350)],'Board')
        for j in range(19):
            B.box(0,-16.2,309+j*2,31-j*1.48,.4,.26,dark)
        B.box(0,-16.85,309,1.63,1.4,41,wood)
        for s in both:
            B.beam((s*16.2,-16,308),(0,-16,351),2.6,2,wood)
            B.line((s*16.2,-17.2,308),(0,-17.2,351),.42,rim)
            B.face([(s*16,-16,308),(s*16,0,349.7),(0,-16,350)],'Gilded pine')
            B.face([(s*16,0,350),(0,0,350),(0,-16,350)],'Gilded pine')
            B.line((s*16,-16,308),(s*16,0,349.7),1.2,wood)
            if s==1:B.box(0,-8,347,32,16,2.7,'Smoked')
        B.box(0,-15,346,32,2,1,bronze)
        B.trace([(18*(j-8)/8,-16,349+5*((j-8)/8)**6) for j in range(17)],1.32,wood)
        if i==0:
            for sign in both:B.dragon(16*sign,-16,349,sign,1.18)
    P.box(0,80,346,12,12,19,'Cladding')
    for x in [-5,5]:
        for y in [-5,5]:P.box(x,80+y,348,2,2,17,dark)
    Bay(0,80,pi/2).hall(20,16,359,360,381.2,None,False,False,False,False)
    for side in both:
        P.line((side*8,70,359),(side*8,80,381.2),.69,wood)
        P.line((side*8,90,359),(side*8,80,381.2),.69,wood)
    A.flush('I03 | Crown • timber lantern and returning finials')

def hall():
    # Cross nave with a saddle, projecting windows and a deep stone footing.
    P.box(0,81,148,148,48,33,rock)
    P.box(0,81,179,150,49,3,'Flint')
    Bay(0,80,pi/2).hall(48,150,182,192,234,None,True,True,True)
    for side in both:
        Bay(side*53,70).hall(28,22,182,201,223,None,False,True,True,False)
        Bay(side*31,80,side*pi/2).hall(46,24,182,193,234,(222,5.7),True,True)
        for i in range(8):
            u=(35+i*5.35)*side
            P.box(u,57.5,180,1.48,2,13,wood)
            P.box(u,56.7,180,.34,.72,13,rim)
        P.box(side*56,56,180,35,2,1.2,rim)
        stone(P,side*54,56,162,40,18)
    Bay(0,80).hall(66,69,180,217,283,(262,7.4))
    Bay(0,85,pi/2).hall(46,46,237,266,285,None,False,True,True,False)
    for side in both:
        P.box(side*20,60,225,2,4,41,wood)
        P.box(side*17.5,56,221,4,4,27,wood)
    # Arch and blind arcade under the upper rose.
    for y,z,rad in [(47,226,23),(-3.6,183,19)]:
        for i in both:
            P.trace([(i*rad*cos(j*pi/32),y,z+rad*.91*sin(j*pi/32)) for j in range(17)],1.27,wood)
            P.trace([(i*(rad-1)*cos(j*pi/32),y-.95,z+(rad-1)*.91*sin(j*pi/32)) for j in range(17)],.26,rim)
        P.box(0,y,z-2,rad*2,3,1.6,wood)
    A.flush('I03 | Great hall • wings and high rose')
    P.box(0,22,157,64,50,12,rock)
    Bay(0,23).hall(67,57,169,181,240,(214,7.2))
    for side in both:
        Bay(19*side,24,side*pi/2).hall(38,28,169,185,211,None,False,True,True,False)
        P.box(side*27,-3.45,169,3,2.65,13,wood)
        P.box(side*25,-3.45,171,5,1.6,9,'Gesso')
        P.box(side*19,-3.4,167,2,2,21,dark)
        P.box(4*side,-6,169,7.9,1,18,'Board')
        for j in range(9):
            P.box(side*(.48+j*.86),-6.63,169,.09,.28,18,dark)
        for h in [170,174,181,186]:
            P.box(side*4,-6.9,h,7.7,.65,.56,'Iron')
            for j in range(4):P.line((side*(1+1.8*j),-7.1,h+.3),(side*(1+1.8*j),-7.4,h+.3),.15,bronze)
        P.box(side*9,-6,168,2.6,3,20,wood)
        P.box(side*9,-7.75,169,.41,.49,19,bronze)
        P.beam((side*9,-6,187),(0,-6,198),2.6,2,wood)
    P.box(0,-6.3,187,21,3,2.45,wood)
    for j in range(6):P.box(0,-7.6-j*.9,165,19,.92,4.2-j*.27,'Flint')
    A.flush('H04 | Entry • carved portal and lower rose')

def bridge():
    P.box(0,-41.5,164,24,65,3.55,rock)
    for j in range(48):
        y=-74+j*1.38
        P.box(0,y,167.54,23,1.33,.34,rand.choice(['Board','Cladding',wood]))
        for s in both:P.box(s*10,y,167.89,.26,.3,.05,'Iron')
    for side in both:
        B=Bay(side*12.2,-36.7,side*pi/2)
        B.box(0,0,166,60,2.3,2.3,wood)
        B.box(0,0,193,60,1.7,2.1,wood)
        B.box(0,0,213,60,1.7,2.35,wood)
        B.box(0,-.95,213,61,.32,.42,bronze)
        for i in range(4):
            u=-21+14*i
            for v in (194,214):
                for s in both:
                    B.trace([(u+s*6.77*cos(j*pi/24),0,v-6.64+6.3*sin(j*pi/24)) for j in range(13)],.82,wood)
                    B.trace([(u+s*6.57*cos(j*pi/24),-.72,v-6.64+6.16*sin(j*pi/24)) for j in range(13)],.21,rim)
            B.trace([(u+6.38*cos(j*pi/16),0,203.6+9*sin(j*pi/16)) for j in range(33)],.61,wood)
        B.box(0,0,171,59,1,.9,wood)
        B.box(0,0,174,59,1,.85,wood)
        for j in range(48):
            u=j*1.2-28
            B.box(u,0,168,.72,.71,7.5,wood)
            B.line((u,0,175.4),(u,0,177.8),.56,bronze,.06)
        B.box(-28*side,0,212,3.2,3.2,1.2,wood)
    for k in range(5):
        y=-65+14*k
        for s in both:
            P.box(s*12.25,y,166,2.6,2.6,36,wood)
            for j in range(5):
                P.box(s*12.25,y-1.43,169+5*j,1.72,.22,.47,rim)
                P.line((s*12.25,y-1.56,171+5*j),(s*12.25,y-1.75,171+5*j),.48,bronze)
            for k1 in (-1,1):
                P.box(s*(12.25+k1*1.12),y-1.32,168,.23,.25,34,rim)
            # Rounded pointed arch returning into the ridge.
            def curve(j):
                t=j/16
                return 12.23*(1-t**1.65),201+13*t
            for j in range(16):
                a,b=curve(j);u,v=curve(j+1)
                P.beam((s*a,y,b),(s*u,y,v),2.38,2.52,wood)
                P.line((s*a,y-1.36,b),(s*u,y-1.36,v),.29,bronze)
            P.beam((s*12.3,y,192),(0,y,210),1.2,1.4,wood)
            P.line((s*12.25,y,202),(s*12.25,y,214),1.32,wood,.6)
        P.box(0,y,210,.85,1.83,11,wood)
    P.box(0,-37,214,2,58,1.95,wood)
    for i in range(21):
        y=-65+i*2.8
        P.line((0,y,215),(0,y,218.5),1.2,rim,.1,4)
    U=Bay(0,0,pi/2)
    U.dragon(-65,0,215,-1,1.25)
    for s in both:
        for y in (-65,-9):
            x=s*12.25
            P.line((x,y,204),(x,y,205.6),1.22,'Iron',2.37)
            P.line((x,y,205.6),(x,y,206),2.21,'Coals')
    A.flush('H04 | Timber bridge • four open bays')
    # Return stairs to water and exposed footings under the outer ranges.
    for side in both:
        for i in range(37):
            y=-73+i*.71
            h=167.9-i*.375
            P.box(side*39,y,149,12,.75,h-149,'Flint')
        for j in range(2):
            u=(32+14*j)*side
            P.line((u,-73,169),(u,-46,155),1.15,rock)
            A.strip(T(u,-73,169),T(u,-46,155),2.5,9,rock)
        for v in range(6,58,3):
            for i in range(6):
                x=side*rand.uniform(37,76)
                a,b,_=T(x,v,0)
                r=rand.uniform(2,7)
                A.ball(a,b,A.z(a,b)-1,r*1.4,r,r*.78,rand.choice(['Cliff','Granite','Rubble']))
        for j in range(20):
            x=side*(13+j*2.31)
            P.box(x,-75,155,2.45,4,12.5,rock)
            P.box(x,-75,166.4,2.55,4.48,1.52,'Flint')
            if j>4:
                P.line((x,-75,167.3),(x,-75,175+rand.uniform(-.8,1.2)),.97,wood,.24,5)
    A.flush('H04 | Water stairs and courtyard rocks')

def lens(key,pos,aim,mm):
    data=bpy.data.cameras.new(key)
    data.lens=mm
    data.clip_end=12000
    ob=bpy.data.objects.new(key,data)
    A.s.collection.objects.link(ob)
    ob.location=T(*pos)
    ob.rotation_euler=(Vector(T(*aim))-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob

def finish_front():
    # The two red windows sit inside rings of dark oak and leaded diamond panes.
    for y,z,r in [(-8.25,214,6.64),(43,262,6.96)]:
        P.line((0,y,z),(0,y+.4,z),r+1.55,dark,n=48)
        P.line((0,y-.1,z),(0,y,z),r,lead,n=48)
        for side in both:
            for i in range(-5,6):
                f=i*r/6
                g=sqrt((r-.23)**2-f*f)*.707
                P.line((.707*f-g,y-.23,z+side*(.707*f+g)),(.707*f+g,y-.23,z+side*(.707*f-g)),.185,dark)
        for rad,w,m in [(r,.46,wood),(r+.87,.36,rim),(r+1.78,.34,wood)]:
            P.trace([(rad*cos(j*pi/32),y-.27,z+rad*sin(j*pi/32)) for j in range(65)],w,m)
        P.box(0,y-.55,z-r-2,1.31,1.2,r*2+4,wood)
        P.box(0,y-1.26,z-r-2,.24,.17,r*2+4,rim)
    for s in both:
        # Recessed casements cut across the projected eaves.
        x=s*53
        P.box(x,57,181,17,8,20,'Board')
        P.box(x,52.55,181,18,1.6,1.7,wood)
        for u in [-3.9,3.9]:
            P.box(x+u,52.7,183,5.82,1.4,16,lead)
            for j in range(6):
                P.box(x+u-2.55+j,51.77,183,.29,.46,16,dark)
            for j in range(12):P.box(x+u,51.85,183+j*1.35,6,.28,.22,dark)
        P.face([(x-12,53,200),(x+12,53,200),(x,53,222)],'Gesso')
        P.box(x,52.1,199,23,2,1.6,wood)
        for u in [-8,0,8]:
            P.box(x+u,52.13,181,1.8,2.5,40-abs(u)*1.83,wood)
            P.box(x+u,50.79,181,.32,.28,19,rim)
        for j in both:
            P.beam((x+j*9,52,200),(x,52,210),1.56,2,wood)
            P.beam((x+j*13,51.5,199),(x,51.5,222),2.12,2,wood)
            P.line((x+j*13,50.3,199),(x,50.3,222),.35,rim)
            P.face([(x+j*14,51,200),(x+j*14,68,200),(x,68,222),(x,51,222)],'Lichen')
        P.box(x,51.9,211,11,1.9,1.39,wood)
        # Upper twin dormers. Pale framing and deep shadow separate the peaks.
        x=s*29
        P.face([(x-13,110,325),(x+13,110,325),(x,110,346)],'Gesso')
        P.box(x,109,324,27,2,1.55,wood)
        P.box(x,109,334,16,2,1.38,wood)
        for j in [-1,0,1]:
            P.box(x+j*9.3,110,303,2.2,3.7,42-abs(j)*13,wood)
            P.box(x+j*9.3,108,303,.52,.43,22,rim)
        for j in both:
            P.beam((x+j*14,109,323),(x,109,346),2.4,2,wood)
            P.box(x+j*4.8,110.1,304,6.2,2,19,shadow)
        # Deep timber grid below both gable windows.
        for y,b,w,top in [(43,216,28,253),(-7,181,29,205)]:
            for u in (.37,.79):
                h=top-(5 if u>.5 else 0)
                P.box(s*w*u,y,b,1.8,2,h-b,wood)
                P.box(s*w*u,y-1.16,b,.39,.34,h-b,rim)
            P.box(s*w*.5,y,b-.5,w,2,1.9,wood)
            P.box(s*w*.5,y-1.3,b+1,w,.42,.41,rim)
            P.box(s*w*.5,y,b+6,w*.91,2,1.22,wood)
        P.box(s*15,43,236,1.6,3,15,wood)
        # Darker, slimmer weatherboard edge against the crown.
        P.beam((s*15.5,62,309),(0,62,350),2.25,2.7,dark)
        P.beam((s*12,62,309),(0,62,340),1.46,1.5,wood)
        P.box(s*7,62,319,12,2.25,1.7,wood)
        P.box(s*4,62,331,8,2.25,1.7,wood)
        P.box(s*7,61.8,309,1.66,2.7,10,wood)
        P.box(s*7,60.23,309,.32,.4,10,rim)
        # Gallery under the lantern.
        for u in (3.3,9.5):
            P.box(s*u,64.4,289,4.3,1.3,16,shadow)
        for u in (0,6,12):
            P.box(s*u,63.3,289,1.9,2.75,17,wood)
            P.box(s*u,61.74,289,.28,.48,17,rim)
    A.flush('I03 | Frames • clerestory, lantern, casements')

def court():
    for s in both:
        # Close the triangular return where the pitched skirt meets the keep.
        for j in range(12):
            w=25*(1-j/12)
            P.box(s*(43+w*.5),129,290+j*.95,w,1.65,.93,'Grey')
        P.line((43*s,127.72,302),(68*s,127.72,291),.62,'Flint')
        P.box(s*55,128,289.5,25,2,1.2,rock)
        P.box(s*55,128,232.5,26,2,1.75,'Flint')
        for x,y,z in [(55,127.62,282),(33,110.4,294)]:
            # Narrow internal masonry joints inside the arch recesses.
            for j in range(29):
                b=z-10-j*1.78
                P.box(s*x,y,b,12,.4,.12,dark)
                for u in range(3):P.box(s*(x-5+u*4+(j%2)*2),y,b,.115,.4,1.77,dark)
        # Visible courtyard treads and coping. Retain clear water next to the bridge.
        P.box(s*46,-27,147,9,56,21.6,rock)
        P.box(s*46,-27,168,10,56,1.1,'Flint')
        P.box(s*41,-59,157,21,16,11.43,rock)
        for i in range(31):
            y=-51+i*.828
            P.box(s*34,y,153,11,.86,15.47-i*.378,'Grey')
            P.box(s*34,y-.35,168.36-i*.378,11,.24,.21,'Flint')
        for x in (28,40):
            A.strip(T(s*x,-51,169.2),T(s*x,-25,157.4),1.61,10,'Flint')
        P.box(s*29,-4,148,23,9,12,rock)
        # Brackets, chips of reflective metal and interlace on the ribs.
        for y in (-65,-51,-37,-23,-9):
            x=12.22*s
            for k in both:
                P.trace([(x+k*.72*sin(i*pi/8),y-1.61,168.4+i*.46) for i in range(73)],.095,bronze,5)
            P.box(x,y,166.1,3.55,3.58,3.41,rock)
            P.box(x,y,169.5,3.12,3.21,.58,bronze)
            for i in (0,1):
                P.box(x,y,193.7+i*6.43,3.24,3.1,.56,rim)
            P.line((x,y,213),(x,y,214.3),1.39,dark,2.08)
            P.line((x,y,214.31),(x,y,214.7),1.95,'Coals')
            for j in range(10):
                a=j*pi/5
                P.line((x+1.25*cos(a),y+1.25*sin(a),213),(x+2.03*cos(a),y+2.03*sin(a),215.1),.14,bronze)
        for y in (-65,-9):
            x=12.22*s
            P.beam((x,y,199),(s*6,y,207),1.35,2,wood)
        # Weathered threshold, bronze door knobs and warm narrow sidelights.
        for x in (8.5,15):
            P.box(s*x,-8,169,1.26,1.43,14.8,wood)
            P.box(s*x,-8.77,170,.25,.24,12,rim)
        for b in (171,177,183):
            P.box(s*10.75,-8.46,b,1.14,.3,2.27,'Honey')
            P.box(s*10.75,-8.64,b+.91,1.4,.14,.18,wood)
        P.line((s*1.75,-7.5,177),(s*1.75,-8.2,177),.46,bronze)
        stone(P,s*21,-4,156.8,20,9.8,1.13)
        # Valleys meet the uphill post through a short beam.
        P.box(s*22,46,215,2.4,6,10,wood)
        P.box(s*27,-3.36,180,2.45,4.4,8,wood)
        
    for i in both:
        for u in (16,23,30):
            P.box(u*i,-4,156,2,4,12,'Grey')
        for j in range(16):
            x=i*(12.8+1.17*j)
            P.box(x,-77,159,1.22,3,9,'Flint')
            P.box(x,-77,167.5,1.22,3.4,1,'Flint')
    A.flush('H04 | Finish • interlace, steps and arcade returns')

def sky():
    # Separate the visible cloud layer from the illumination of the hall.
    scene=A.s
    world=scene.world
    N=world.node_tree.nodes;L=world.node_tree.links
    def node(kind,x,y):
        ob=N.new('ShaderNode'+kind);ob.location=(x,y);return ob
    def link(a,out,b,inp):L.new(a.outputs[out],b.inputs[inp])
    bg=N['Background']
    bg.inputs[1].default_value=.59
    sun=scene.objects['Raking daylight']
    sun.rotation_euler=Vector((.38,1,-.52)).to_track_quat('-Z','Y').to_euler()
    sun.data.color=(1,.876,.72)
    sun.data.energy=4.75
    sun.data.angle=.085
    out=next(n for n in N if n.type=='OUTPUT_WORLD')
    co=node('TexCoord',-1230,420)
    stretch=node('VectorMath',-995,450);stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=(1,1,2.4)
    link(co,'Normal',stretch,0)
    tex=node('TexNoise',-745,510)
    tex.inputs['Scale'].default_value=4.65
    tex.inputs['Detail'].default_value=8
    tex.inputs['Roughness'].default_value=.63
    tex.inputs['Distortion'].default_value=.36
    link(stretch,0,tex,0)
    ramp=node('ValToRGB',-495,510)
    stops=ramp.color_ramp.elements
    stops[0].position=.28;stops[0].color=(.19,.32,.48,1)
    stops[1].position=.71;stops[1].color=(1.9,2,2,1)
    for a,c in [(.44,(.48,.72,.9,1)),(.53,(1.1,1.24,1.34,1)),(.59,(1.5,1.54,1.51,1))]:
        stops.new(a).color=c
    link(tex,0,ramp,0)
    clouds=node('Background',-140,450)
    link(ramp,0,clouds,0)
    test=node('LightPath',-120,780)
    mix=node('MixShader',230,330)
    link(test,0,mix,0);link(bg,0,mix,1);link(clouds,0,mix,2);link(mix,0,out,0)
    out.location=(480,320)
    for name,material in A.palette.items():
        if name not in ('Snow','Mountains','Moor','Heath','Ochre','Pine','Spruce','Tip'):continue
        for n in material.node_tree.nodes:
            if n.type=='EMISSION':n.inputs[0].default_value=(.62,.81,.95,1)
            if n.type=='MAP_RANGE':
                n.inputs[2].default_value=3510
                n.inputs[4].default_value=.89
    for key in list(scene.timeline_markers):scene.timeline_markers.remove(key)
    for i,name in enumerate(['PORTRAIT','QUARTER','RIBS','CITY','ASCENT'],1):
        mark=scene.timeline_markers.new(name,frame=i)
        mark.camera=next(o for o in scene.objects if o.name.split(' ')[0]==name)
    scene.frame_end=5
    scene.render.resolution_x=1080
    scene.render.resolution_y=1920
    scene.camera=scene.objects['PORTRAIT']

def summit():
    materials()
    tower();peak();hall();bridge();finish_front();court()
    lens('PORTRAIT',(0,-367,312),(0,54,264),43)
    lens('QUARTER',(162,-395,246),(0,71,253),41)
    lens('ASCENT',(-81,-640,242),(0,30,218),49)
    lens('CITY',(132,-1290,410),(0,-302,158),49)
    lens('FRONT',(0,-367,306),(0,55,255),28)
    lens('RIBS',(-32,-124,176),(0,37,243),22)
    A.city['summit']='Refitted elevation • entrance, hall, lantern, bridge, tower'
    A.city['extent']='Trial elevations. No revisions to dwelling supply.'

if __name__=='__main__':A.stage(summit,sky)
