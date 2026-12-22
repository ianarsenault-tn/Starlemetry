"""Original parametric chassis for Starlemetry's ground holograms.

Draft in a 100-unit longitudinal envelope (height for exosuits). +Y up,
+Z aft. The source register for the orthographic studies is vehicle-references.json.
The geometry and the surface finishes below are independent of the CTM files.
"""
import math

SIDES=(-1,1)
GLASS=.29
DARK=.45
TRIM=.72
LIGHT=1.7


def body(v,stations,x=0,curve=.32,level=1):
    """Loft stations (distance aft, half beam, floor, roof) along the spine."""
    v.finish(level,v.shell,[(z,x,(lo+hi)/2,w,(hi-lo)/2) for z,w,lo,hi in stations],curve,16)


def blade(v,x,w,outline,level=1):
    v.finish(level,v.plate,x,w,outline)


def pivot(v,x,y,z,r,thickness):
    for scale,d,level in ((1,1,TRIM),(.73,1.1,1),(.41,1.2,DARK)):
        v.finish(level,v.bar,(x-d*thickness/2,y,z),(x+d*thickness/2,y,z),scale*r,18)


def lamp(v,x,y,z,w,h):
    v.panel(x,y,z,w+1.2,h+1,.95,DARK)
    v.panel(x,y,z-.55,w,h,.44,LIGHT)


def louvre(v,x,y,z,w,h,count=5):
    v.panel(x,y,z,w,h,1,GLASS)
    for i in range(count):
        v.rib(x,y+h*((i+.5)/count-.5),z-.58,w*.91,h*.43/count,.43)


def steps(v,x,y,z,length,count):
    for j in range(count):
        v.panel(x,y,z+length*((j+.5)/count-.5),1.1,1.1,length/count*.72,TRIM)


def windshield(v,y,z,top,end,w,upper):
    """Sloped glass with mullions and gasket on both edges."""
    body(v,[(z,w,y-.6,y+.45),(end,upper,top-1.2,top)],curve=.28,level=GLASS)
    for s in SIDES:
        v.bar((s*w,y,z),(s*upper,top,end),.58)
    for w0,h,d in ((w,y,z),(upper,top,end)):
        v.bar((-w0,h,d),(w0,h,d),.56)


def bumper(v,y,z,w):
    v.rail([(-w,y+4,z+1),(-w*.87,y,z),(w*.87,y,z),(w,y+4,z+1)],.71)
    for s in SIDES:
        v.bar((s*.66*w,y,z),(s*.73*w,y+3,z+2),.56)


def anvil(v,key):
    # Low, long 8x8 frame with an underslung transfer case and shallow bow.
    passenger=key=='spartan'
    v.running([19,32,73,86],16.4,6.35,6.2,'cover')
    body(v,[(0,6,16,19),(4,8,12,19),(10,9,7,20),(18,11,4,19),
            (46,12,3,19),(56,10,3.4,16),(64,10,4,11),(89,10,6,13),(98,9,9,13)])
    body(v,[(0,7,16,19),(6,10,15,20),(20,16,14,21),(34,15,15,23),
            (46,15,14,23),(55,11,12,22),(61,9,8,12)])
    windshield(v,19.3,.1,21.8,19,6.6,9.2)
    v.bar((0,19.5,.2),(0,22,19),.39)
    body(v,[(19,9,20.4,21.9),(23,11,20.6,22.6),(32,11,21,23.1)])
    v.rib(0,22.7,26,7,1,9)
    for s in SIDES:
        v.slats(s*7,22.75,25,4.7,6,4)
        v.rail([(s*6.4,19.7,2),(s*8.7,21.9,19),(s*10.8,23,24),(s*11,23.4,31)],.41)
    v.panel(0,15,.6,11,2,.8,DARK)
    louvre(v,0,10.7,6.4,9,3,3)
    bumper(v,7.4,7,8)
    v.rib(0,21.8,41,19,4,17)
    v.slats(0,24,44,12,6,4)
    for s in SIDES:
        # Shoulder armor flares around the axles, leaving the wheel pairs exposed.
        blade(v,s*13,4,[(7,17),(21,21.7),(35,22.8),(40,19),(36,16),(14,15)])
        v.rail([(s*7,19,0),(s*13,22,20),(s*12,22.6,33),(s*15,20,40)],.72)
        lamp(v,s*9.6,16.8,6,3.2,.92)
        v.bar((s*9,8,8),(s*15,12,13),.65)
        for z in (19,32,73,86):
            blade(v,s*16.3,6.1,[(z-7,12),(z-5,14.4),(z+5,14.4),(z+7,12),(z+4.5,13),(z-4.5,13)],TRIM)
            v.rib(s*17,14.55,z,5,.45,8)
        v.rib(s*13,12.6,47,5.2,19.6,13,1.7)
        v.panel(s*15.6,12.6,47,1.4,16.6,10.3,DARK)
        v.rib(s*16.4,13.3,47,.8,14,9,1)
        v.panel(s*16.9,16.2,47,.8,1.5,6,.38)
        v.panel(s*16.7,7,47,1.2,1.1,7)
        v.bar((s*16,5,41),(s*16,20,41),.48)
        steps(v,s*12,5.7,59,9,5)
        v.bar((s*13.8,20,31),(s*16.8,23,31),.48)
        v.panel(s*17,23,31,1.2,2.8,2.2)
    if passenger:
        body(v,[(48,11,7,21),(56,13,5,23),(62,17,9,25),(86,17,9,25),
                (96,14,10,23),(100,10,12,21)])
        v.disk(0,23,33,5,1.5)
        v.rib(0,25,74,14,1,34)
        v.disk(0,25.7,80,8,1.6)
        v.disk(0,26.7,80,6,.6)
        for s in SIDES:
            for j in range(4):
                z=65+j*7.4
                blade(v,s*16.8,3.7,[(z-3,17),(z-2,22),(z+3,22),(z+2,17)])
                v.panel(s*18.6,20,z,.6,1.4,4,GLASS)
            v.bar((s*13,23,63),(s*13,23,93),.6)
            v.panel(s*4,16.4,100,7.5,9,.76)
        return
    # Small forward mount, aft slewing ring, asymmetric access panels.
    v.disk(0,23,35,5.5,1.55)
    v.rib(0,25,36,7,3.7,7)
    for s in SIDES:v.barrel(s*3.6,25,34,10.5,.49,.4)
    v.rib(0,11.3,80,30,5.6,35)
    v.rib(0,14.5,80,36,1.6,30)
    v.disk(0,16,80,11,3.1)
    v.disk(0,18.1,80,9.7,1.3)
    body(v,[(64,4,19,22),(70,7,17,26),(89,7,18,28),(96,4,19,24)])
    v.disk(0,27.3,81,5.4,1.6)
    v.disk(0,28.6,81,4.7,1)
    for s in SIDES:
        v.slats(s*12,15.3,77,6,23,10)
        v.bar((s*10,16,80),(s*11,24,80),1.25)
        pivot(v,s*9,23,81,4.5,5)
        if key=='ballista':
            # Four outboard missiles on each side plus the two heavier inner rounds.
            for x,y,z,r,d in [(8.1,23,58,2.25,41),(12.3,20.3,68,1.58,30),
                              (17,20.3,68,1.58,30),(12.3,29,68,1.58,30),(17,29,68,1.58,30)]:
                body(v,[(z,.18,y-.18,y+.18),(z+5,r,y-r,y+r),(z+d-1,r,y-r,y+r),
                        (z+d,r*.7,y-r*.7,y+r*.7)],s*x,.92)
                for zz in (z+9,z+d-5):
                    v.bar((s*x,y,zz),(s*x,y,zz+.8),r*1.15,12)
                blade(v,s*x,.5,[(z+d-6,y),(z+d-2,y+3),(z+d,y+3),(z+d,y)])
                v.rib(s*x,y,z+d-3,5.8,.5,4)
            v.rib(s*14.8,24.4,84,9,5.5,15)
            v.panel(s*19,24,84,1.1,3.2,12)
        else:
            for y in (20,27):
                x=s*14
                v.rib(x,y,88,7.4,5.1,18)
                v.panel(s*17.9,y,88,.94,2,11)
                lift=2.1 if y==27 else .8
                v.barrel(x,y,85,22,.91,lift)
                for dx in SIDES:v.bar((x+dx*.81,y,83),(x+dx*.81,y+lift*.9,65),.41)
                v.rib(x,y+1.7,83,4,2.4,14)
                v.slats(x,y+2.8,88,3.4,7,5)
            v.rib(s*10,24,86,3.3,11,9)
            v.panel(s*11,29,89,2.3,2.4,5)


def belt(v,x,outline,w,axles,y,r):
    # Full return run and individual cleats follow the incline of each end.
    s=math.copysign(1,x)
    blade(v,x,w,outline,DARK)
    for z in axles:
        pivot(v,x+s*w*.34,y,z,r,w*.45)
    for p,q in zip(outline,outline[1:]+outline[:1]):
        n=max(1,round(math.dist(p,q)/2.3))
        for i in range(n):
            t=(i+.5)/n
            z=(1-t)*p[0]+t*q[0]
            h=(1-t)*p[1]+t*q[1]
            v.bar((x-w*.54,h,z),(x+w*.54,h,z),.6,6)
            v.panel(x,h+.32,z,w*.56,1.25,1.3)


def tank(v,key):
    if key=='nova':
        body(v,[(18,8,8,9),(31,14,3,13),(55,15,3,17),(89,16,3,18),(99,14,10,14)])
        for s in SIDES:
            x=s*17.7
            belt(v,x,[(17,7),(21,11),(85,11),(95,7),(86,1),(30,1)],8,range(32,89,7),4,3.5)
            blade(v,x,10,[(18,8),(28,13),(66,19),(91,18),(98,14),(86,4),(30,4)])
            blade(v,s*22.5,1.55,[(24,7),(32,12),(64,17),(58,7)],TRIM)
            blade(v,s*22.5,1.4,[(59,7),(67,18),(89,18),(93,15),(86,5),(66,5)])
            v.rail([(s*22.8,7,22),(s*22.8,13,37),(s*22.8,17.8,67),(s*22.8,17.7,90)],.46)
            for j in range(5):v.panel(s*18,13.2+j*.48,28+j*3,6,.8,1.8)
            v.rail([(s*12,9.5,23),(s*12.5,13.7,36),(s*12.5,17.3,58)],.49)
            blade(v,s*9,4,[(26,10),(37,14),(44,15.3),(44,13),(28,9)])
            for z in (44,47,50):v.panel(s*8,15.7+(z-44)*.16,z,5,.75,1.65,TRIM)
            v.slats(s*18,18,79,6.3,16,8)
            lamp(v,s*14,9,21,4,1.2)
        v.disk(0,18.6,72,10,2.8)
        body(v,[(37,4,26,27),(48,8,21,29),(61,11,20,30),(82,13,21,30),(99,8,22,25)])
        for s in SIDES:
            blade(v,s*10,6,[(47,25),(59,30),(79,30),(84,28),(78,22),(56,22)])
            pivot(v,s*13,25,77,3.3,1)
            v.slats(s*7,29,82,6,10,6)
            v.panel(s*8,23,92,6,3.5,11)
        # The long cannon sits just off the centerline.
        v.barrel(-6.4,25.6,57,56.3,.92)
        v.rib(-6.4,26,48,5,4.5,18)
        v.rib(-6.4,25.6,2,2.6,2.6,4)
        v.disk(6,30,64,4,1.6)
        v.barrel(6,31.5,64,12,.42)
        return
    body(v,[(7,7,7,13),(16,14,6,17),(39,18,3,23),(74,16,5,20),(82,11,10,17)])
    windshield(v,14,10,21,35,6,12)
    for s in SIDES:
        # Four independently faired track bogies, angled waist and exposed struts.
        v.bar((s*11,11,44),(s*29,13,44),5)
        for a,b,h in [(1,45,21),(44,99,24)]:
            x=s*25
            belt(v,x,[(a,6),(a+3,13),(b-4,13),(b,7),(b-9,1),(a+10,1)],9,
                 [a+10,(a+b)/2,b-10],4,4)
            mid=(a+b)/2
            crest=a+(.78 if a==1 else .32)*(b-a)
            blade(v,x,16,[(a,7),(a+6,14),(crest,h),(b-5,h-3),(b,9),(b-9,3),(a+11,3)],TRIM)
            blade(v,s*33.2,6,[(a+3,8),(a+9,15),(crest,h),(b-4,14),(b-9,6),(a+12,4)])
            blade(v,s*36,1.9,[(a+8,10),(a+15,14),(crest,h-2),(b-9,13),(b-14,7),(a+16,6)],TRIM)
            v.rail([(s*35,13,a+8),(s*33,h,crest),(s*34,13,b-6)],.7)
            v.rail([(s*19,14,a+6),(s*19,h,crest),(s*19,h-3,b-5)],.52)
            v.rail([(s*31,14,a+6),(s*31,h,crest),(s*31,h-3,b-5)],.52)
            for j in range(4):
                v.panel(x,h-1.1+j*.42,crest-5+1.5*j,8,1.1,.86,TRIM)
            v.panel(s*37,10,a+17,.9,2.2,8,DARK)
            v.rib(x,16,mid,10,4,11)
            v.slats(x,18.4,mid,7,7,4)
        lamp(v,s*25,10,3,5,1.4)
        v.slats(s*8,20,66,8,17,9)
    if key=='storm-aa':
        body(v,[(41,12,22,36),(49,12,21,34),(78,9,19,26),(80,7,20,24)])
        for j in range(-4,5):
            for k in range(3):
                r=1.22 if abs(j)<2 else .83
                v.bar((j*2.53,25+3*k,44),(j*2.53,26+3*k,40),r,12)
                v.finish(GLASS,v.bar,(j*2.53,26+3*k,40),(j*2.53,26+3*k,39.5),r*.72,12)
        v.panel(0,31,57,11,3,15)
    else:
        v.disk(0,22,46,6,3)
        v.bar((0,20,46),(0,31,44),2.2)
        body(v,[(30,2,31,34),(39,5,29,35),(47,5,30,35),(56,1,33,34)])
        v.barrel(0,32.5,35,18,.88)
        for s in SIDES:
            pivot(v,s*5,32,42,2.6,1.6)
            v.panel(s*4,34,45,3,1,8)


def flotation(v,x,z,r,w):
    # Rounded twin bladders and rows of staggered studs instead of road tires.
    s=math.copysign(1,x)
    def turn(profile,level):
        i=len(v.vertices)
        v.finish(level,v.shell,[(k*w,0,0,t*r,t*r) for k,t in profile],1,32)
        v.vertices[i:]=[(x+s*d,y+r,z+u) for u,y,d in v.vertices[i:]]
    turn([(-.5,.48),(-.49,.69),(-.37,.88),(-.21,.975),(-.04,.99),(0,.95),
          (.04,.99),(.21,.975),(.37,.88),(.49,.69),(.5,.48),(.4,.45)],.57)
    turn([(.4,.38),(.47,.43),(.51,.5),(.48,.54),(.39,.51),(.35,.42)],1)
    pivot(v,x+s*.35*w,r,z,r*.34,w*.19)
    for j in range(16):
        for k,t in ((-.25,.95),(.13,.98),(.33,.90)):
            a=math.tau*(j+k*2)/16
            c,b=math.cos(a)*r,math.sin(a)*r
            v.bar((x+k*w,r+c*(t-.04),z+b*(t-.04)),
                  (x+k*w,r+c*(t+.045),z+b*(t+.045)),.067*r,7)
    v.bar((0,r,z),(x,r,z),.18*r)
    for side in SIDES:
        v.bar((.28*x,r+1,z+side*.53*r),(.79*x,r,z),1)
    v.bar((.4*x,r*1.9,z+1),(.8*x,r,z),1.45)


def miner(v,key):
    # The two mining rigs have different wheelbases and different tool stations.
    ds=key=='roc-ds'
    y,z=(25,46) if ds else (17,51)
    for axle in ([11,65,89] if ds else [39,91]):
        for s in SIDES:
            flotation(v,s*(28.5 if ds else 20.6),axle,10.7 if ds else 9.3,16 if ds else 8.5)
    v.rib(0,12,56 if ds else 64,12,9,87 if ds else 52)
    body(v,[(z-12,6,10,y-6),(z,10,8,y+1),(58,13,11,y+3),(84,13,16,y+4),(92,9,18,y+6)])
    v.rib(0,y,56,20,4,26)
    v.seats(56,y+2,0)
    h=y+20
    # Tubular cockpit frame with open footwell and a separate high lamp bar.
    for s in SIDES:
        x=s*9
        v.rail([(x,y,z+1),(x,h-3,z-2),(x,h,z+7),(x,h,66),(x,y+1,71)],.96)
        v.bar((x,y,48),(x,y+7,68),1.26)
        blade(v,x,3,[(z-1,y+6),(54,y+1),(67,y+9),(68,y-1),(57,y-3),(z+1,y+2)],TRIM)
        v.panel(s*8.5,h,68,1.3,4,4)
        v.bar((s*7,12,z-10),(s*11,15,48),1.6)
        v.panel(s*6,y-4,z-9,3,3,4)
        lamp(v,s*6,y-4,z-11,2.3,1.4)
        # Splayed rear suspension and external coolant hoses.
        v.rail([(s*11,y+4,67),(s*13,y+11,77),(s*12,y+9,90)],1.05)
        v.bar((s*12,y+3,83),(s*19,10,90),1.7)
        v.bar((s*9,y,85),(s*16,12,83),.67)
    v.rib(0,h,60,17,1.5,17)
    lamp(v,0,h-.5,z-2,15,1.35)
    v.bar((-10,h+2,66),(10,h+2,66),.65)
    v.rib(0,h+2,66,4.3,2,2.8)
    body(v,[(66,10,y-1,h-2),(69,13,y-3,h),(85,11,y+4,h-1),(93,9,y+8,h-4)])
    v.slats(0,h,73,16,8,6)
    v.panel(0,h-.7,82,12,1.4,8)
    v.panel(0,y+11,93,14,5,1.4,DARK)
    for s in SIDES:
        v.bar((s*7,y+1,68),(s*7,y+1,80),1.65)
        v.rib(s*13,y+3,74,4,9,11)
    if ds:
        windshield(v,y+6,38,h-1,48,10,10)
        body(v,[(34,6,25,30),(38,10,21,32),(51,12,20,30)])
        # Enclosed driver with a second, outboard mining station.
        v.rib(0,15,33,21,5,16)
        for s in SIDES:
            blade(v,s*6,3,[(10,10),(15,15),(46,22),(44,12),(12,9)])
            v.bar((s*11,20,37),(s*24,11,11),1.36)
            v.rail([(s*10,24,38),(s*10,32,38),(s*10,46,48),(s*10,47,58)],1.08)
            blade(v,s*10,2,[(39,33),(49,44),(65,44),(63,31)],.38)
        lamp(v,0,46,47,15,1)
        v.bar((10,22,43),(26,22,40),2.6)
        v.rib(26,20,38,13,4,22)
        start=len(v.vertices)
        v.seats(38,24,0)
        v.vertices[start:]=[(dx+26,dy,dz) for dx,dy,dz in v.vertices[start:]]
        for s in SIDES:
            v.rail([(26+s*6,22,30),(26+s*6,26,30),(26+s*6,28,43)],.88)
        v.rail([(20,28,42),(20,43,46),(20,47,39),(20,47,32)],.82)
        v.rib(26,47,36,13,1.1,16)
        x=17
        v.rail([(10,18,41),(x,23,47),(x,27,39)],2.2)
        v.bar((x,23,47),(x,31,40),2)
        v.bar((x,31,40),(x,39,31),2.3)
        v.rail([(x+2,24,48),(x+2,32,39),(x+2,39,31)],.7)
        y,z=39,31
        v.bar((23,39,31),(x,39,31),1.7)
    else:
        x=13
        v.rail([(8,17,75),(x,21,72),(x,21,39),(x,34,29)],1.65)
        v.bar((x+2,21,65),(x+2,21,39),.88)
        v.bar((x,20,39),(x,29,34),2.1)
        pivot(v,x,21,38,2.4,4.4)
        y,z=35,29
    pivot(v,x,y,z,3.55,6)
    blade(v,x,4.3,[(z-17,y+1),(z,y+3),(z,y-3.3),(z-13,y-1.3)])
    v.bar((x,y-2,z),(x,y-.5,z-17),1.1)
    v.rail([(x+1,y+2,z+1),(x+1,y+3.3,z-6),(x+1,y+2,z-14)],.53)
    v.bar((x,y+1,z-13),(x,y+1,z-23),1.22,14)
    for j in (14,16,20,21.7):
        v.bar((x,y+1,z-j),(x,y+1,z-j-.9),1.76,12)
    v.barrel(x,y+1,z-22,6,.63,.35)


def utility(v,key):
    if key=='mule':
        # Six-wheel pallet handler. Forks are folded against the cab.
        v.running([21,51,82],29,13.6,12.4)
        body(v,[(2,15,17,25),(8,17,11,34),(35,20,10,37),(92,19,11,36),(98,14,17,31)])
        body(v,[(6,13,28,43),(11,15,28,55),(40,21,29,59),(53,21,29,55)])
        windshield(v,39,9,55,4,13,17)
        v.rib(0,56,20,31,2.2,31,2)
        v.panel(0,57,10,24,1.5,12)
        v.rib(0,58.5,41,26,3.4,20)
        v.slats(0,60.6,40,19,13,7)
        louvre(v,0,28,6,21,8)
        v.rib(0,16,5,26,6,6)
        for s in SIDES:
            v.rib(s*14,22,3,4,23,5)
            v.rib(s*14,13,2,4,3,5)
            v.bar((s*12,12,9),(s*14,31,2),.95)
            blade(v,s*16.4,2.4,[(4,54),(11,39),(32,40),(31,56)],GLASS)
            v.rail([(s*14,38,9),(s*17,55,4),(s*19,57,30),(s*20,31,33)],1.18)
            v.panel(s*20,45,41,3,22,14)
            v.panel(s*21.6,46,41,1,18,12,DARK)
            v.rib(s*22.3,47,41,1,15,10)
            v.bar((s*20,53,28),(s*20,53,48),.85)
            lamp(v,s*13,53,3,5,1.8)
            v.rib(s*25,30,56,16,2.5,82)
            # Open cargo cages with transverse ribs and raised end gates.
            for x in [s*18,s*33]:
                for y in (34,44,54):v.bar((x,y,55),(x,y,96),.85)
                for z in (55,68,82,96):v.bar((x,31,z),(x,54,z),.9)
            for z in (55,96):
                for y in (34,44,54):v.bar((s*18,y,z),(s*33,y,z),.9)
            for z in (61,75,89):
                v.panel(s*25,36,z,14,9,12,.56)
                v.panel(s*25,46,z,14,8.5,12,.76)
        body(v,[(49,18,30,53),(56,18,32,56),(94,18,32,56),(98,14,32,49)])
        for z in [57,71,85,95]:v.rib(0,56,z,35,1.2,1.7)
        v.panel(0,43,98,26,12,2)
        return
    # CSV-SM. A narrow center cab between two armored suspension outriggers.
    v.running([30,70],26.5,12.7,14)
    body(v,[(2,15,12,19),(18,17,9,22),(42,18,10,29),(55,20,10,25),(95,20,11,24)])
    v.rib(0,18,5,30,8,9)
    louvre(v,0,18,1,14,5)
    body(v,[(12,9,22,29),(14,10,21,43),(34,11,22,45),(48,10,22,43),(54,9,24,32)])
    windshield(v,22,12,44,14,10,10)
    v.rib(0,45,31,22,2,37)
    v.slats(0,46,42,16,8,5)
    v.rib(0,25,76,45,5,46)
    v.panel(0,27.6,76,41,1,40,DARK)
    for j in range(9):v.panel(0,28,57+j*4.6,39,1.2,3.7)
    for s in SIDES:
        lamp(v,s*12,18,1,4,2.5)
        blade(v,s*11,1.6,[(15,24),(15,44),(32,44),(32,34)],GLASS)
        v.rail([(s*10,22,12),(s*10,45,13),(s*11,45,34),(s*11,38,46)],.9)
        v.bar((s*9,44,16),(s*9,48,8),.39)
        blade(v,s*16,10,[(.8,18),(9,26),(38,33),(50,32),(48,27),(27,25),(11,19)],TRIM)
        blade(v,s*17,9,[(9,24),(22,31),(41,34),(45,31),(28,29),(15,25)])
        v.rib(s*19,24,49,8,15,11)
        steps(v,s*23,18,49,10,4)
        v.rib(s*14,13,52,7,5,13)
        v.rib(s*21.7,29,76,2.5,4,45)
        v.rail([(s*17,27,57),(s*17,32,60),(s*17,32,90),(s*17,28,93)],.62)
        blade(v,s*17,8,[(74,25),(98,25),(95,16),(86,16)])


def greycat(v,key):
    cargo=key=='mtc'
    v.running([17,80],29.8,12,11.3)
    body(v,[(0,9,20,26),(5,17,12,33),(19,20,9,32),(33,21,7,30),
            (56,21,8,33),(72,20,16,26),(96,18,13,24),(99,13,17,22)])
    body(v,[(4,12,24,30),(27,16,22,45),(57,16,21,45),(73,16,23,31)])
    windshield(v,31,4,45,27,11,12)
    v.rib(0,45,42,27,2,32)
    v.panel(0,46.1,48,16,1.3,13)
    v.rib(0,22,2,20,8,5)
    louvre(v,0,24,0,16,6)
    bumper(v,17,1.4,11)
    for s in SIDES:
        # Sloped side doors, stepped sills and recessed triangular windows.
        blade(v,s*19,5,[(16,34),(30,44),(54,44),(69,27),(50,13),(32,13),(32,27)])
        blade(v,s*19.9,4,[(25,33),(31,42),(48,42),(53,32)],GLASS)
        blade(v,s*20,4,[(10,33),(25,41),(28,41),(28,32)],GLASS)
        v.rail([(s*18,29,6),(s*18,43,28),(s*19,43,55),(s*21,28,68),(s*21,14,50),(s*21,14,33)],1.1)
        v.panel(s*22,24,42,1,10,18)
        v.panel(s*23,27,49,1,1.6,5,DARK)
        v.rib(s*21,10,41,5,3,20)
        pivot(v,s*20.7,14,63,4.6,4)
        for z in (17,80):
            blade(v,s*26,10,[(z-16,21),(z-12,28),(z+11,28),(z+16,21),(z+9,25),(z-10,25)])
            v.panel(s*26,28,z,9,1.2,19)
        v.rib(s*21,27,9,9,10,10)
        for j in range(3):lamp(v,s*(18+2.6*j),27,3.5,1.58,2)
        v.bar((s*13,15,4),(s*21,19,4),1.2)
        v.panel(s*16,19,3.5,6,2,1,LIGHT)
    if cargo:
        body(v,[(57,20,26,42),(65,23,22,46),(86,23,21,46),(99,18,26,39)])
        v.slats(0,46.3,74,23,16,8)
        for s in SIDES:
            blade(v,s*21,6,[(57,44),(89,44),(99,40),(94,31),(70,31)])
            v.panel(s*24,38,81,1.6,6,21)
            v.bar((s*17,47,64),(s*17,47,87),.84)
        v.disk(0,46,73,10,3)
        v.rib(0,50,76,18,5,18)
        for s in SIDES:
            for x in (3,8):
                v.barrel(s*x,52,73,21,.89)
                v.rib(s*x,53,77,4,4,15)
        v.panel(0,55,74,8,2,7)
    else:
        v.rib(0,26,81,42,4,30)
        v.disk(0,29,83,15,3)
        v.disk(0,32,83,11,3)
        body(v,[(71,6,33,41),(82,10,31,45),(91,8,33,42)])
        v.barrel(0,39,80,18,1.71,2)
        for s in SIDES:
            v.barrel(s*3,39,78,14,.72,1.6)
            v.rib(s*15,34,79,8,12,21)
            v.slats(s*15,40,79,6,16,6)
            v.rail([(s*19,27,71),(s*22,35,73),(s*22,35,92),(s*17,29,98)],.69)
            pivot(v,s*10,38,83,3,3)
        v.disk(0,46,85,3,3)
        v.disk(0,49,85,2,4)


def rsi_rover(v,key):
    luxury=key=='lynx'
    # Long wheelbase with a tight tandem pair under the rear overhang.
    v.running([20,61,88],30.5,11.4 if luxury else 12.05,8.6,'cover')
    body(v,[(0,11,23,26),(6,16,13,28),(23,18,9,32),(40,21,8,31),
            (87,21,9,29),(98,15,11,27)])
    body(v,[(0,12,21,25),(12,16,17,37),(32,20,15,40),(41,22,14,41),
            (86,21,15,40),(99,14,15,34)])
    windshield(v,25.3,.2,38.6,13,12.5,14.5)
    v.rib(0,22,2,26,4,3)
    v.rib(0,16,4,29,5,4)
    louvre(v,0,17,1.8,10,6,3)
    bumper(v,12,2.2,15)
    v.rib(0,39.5,26,24,1.7,24)
    v.panel(0,40.5,30,17,1,11)
    for s in SIDES:
        # Outriggers link the wheel pods to the narrow belly.
        for z in (20,61,88):
            v.bar((s*13,20,z-6),(s*28,12,z),1.45)
            v.bar((s*14,11,z+5),(s*28,12,z),.89)
            blade(v,s*30,9,[(z-10,24),(z-6,27),(z,28),(z+9,25),(z+5,25),(z-5,25)],TRIM)
            v.panel(s*31,27,z,6,1,9)
            v.bar((s*17,22,z),(s*32,26,z),1)
            if luxury:pivot(v,s*34.8,11.4,z,6,1.5)
        lamp(v,s*10,18,2,5.7,2.1)
        v.panel(s*13.5,22.5,3,2.4,2.2,3)
        blade(v,s*17,2,[(3,25),(14,37),(31,38),(30,28)],GLASS)
        v.rail([(s*12.5,25,0),(s*15,38,13),(s*19,39,30),(s*20,27,33)],1)
        v.rail([(s*13,21,1),(s*19,24,12),(s*21,24,35)],1.1)
        v.rib(s*21,24,40,4,30,11,1.6)
        v.panel(s*23,23,40,1.5,26,9,.37)
        v.rib(s*24,23,40,1.3,23,7.8)
        v.bar((s*24,11,35),(s*24,37,35),.65)
        v.bar((s*24,10,45),(s*24,37,45),.65)
        for y in (15,20,26,32):v.bar((s*25,y,36),(s*25,y,44),.57)
        v.panel(s*22,9,40,5,1.4,11)
    if luxury:
        body(v,[(42,20,25,40),(60,25,23,41),(79,29,23,39),(90,24,23,38),(98,15,25,36)],curve=.58)
        body(v,[(43,17,39,41),(60,21,38,42),(83,24,37,40),(95,14,35,38)],level=TRIM)
        for s in SIDES:
            blade(v,s*24,8,[(50,34),(66,37),(86,36),(94,30),(85,28),(58,28)],GLASS)
            v.rail([(s*18,40,45),(s*27,38,69),(s*28,37,82),(s*17,35,95)],.94)
            v.rail([(s*20,27,45),(s*27,26,68),(s*28,26,81),(s*17,23,98)],1.2)
            v.panel(s*25,33,82,4,10,2)
            v.bar((s*15,14,1),(s*17,23,3),.76)
        v.panel(0,40.9,73,18,1.4,27,.26)
        v.panel(0,31,98,25,7,2,GLASS)
        return
    for s in SIDES:
        blade(v,s*21,8,[(51,32),(55,39),(83,41),(94,38),(89,32)])
        v.rib(s*24,32,73,4,3,39)
        for j in range(5):
            v.panel(s*25,35,56+j*6,1.5,4.8,4,.41)
            v.rib(s*19,40,60+j*4,8,1.1,2.7)
        v.rail([(s*10,41,53),(s*11,42,83),(s*10,40,94)],.51)
        v.panel(s*7,23,98,13,18,2)
        v.bar((s*19,36,89),(s*19,43,89),.55)
    v.slats(0,40.9,85,16,9,5)
    # Shallow, retracted roof assembly keeps the Ursa clear of low hangars.
    v.disk(0,41,34,5,.95)
    v.rib(0,42,34,6.4,2,8)
    for s in SIDES:v.barrel(s*3,42,32,10,.53)
    if key=='medivac':
        v.panel(0,41,64,20,1.2,23,.36)
        v.panel(0,42,64,13,1.1,4,LIGHT)
        v.panel(0,42,64,4,1.1,13,LIGHT)
        for s in SIDES:
            v.panel(s*25.6,34,71,1,8,3,LIGHT)
            v.panel(s*25.6,34,71,1,3,10,LIGHT)
    else:
        v.disk(0,41.6,65,6.3,1.4)
        v.disk(0,42.5,65,5,.6)
        v.rib(0,43,65,7,1,1.4)


def sport(v,key):
    # Open roadster with a raked screen and inclined spare.
    v.running([21,86],26.2,11.5,10.5)
    body(v,[(6,12,14,22),(10,20,11,27),(29,21,9,29),(45,17,8,15),
            (65,17,8,14),(77,21,12,27),(96,19,18,25)])
    body(v,[(8,14,20,26),(14,19,24,30),(28,20,24,32),(36,19,20,31)],curve=.56)
    windshield(v,30,33,45,50,20,18)
    v.bar((-18,46,50),(18,46,50),.7)
    v.seats(59,16,9)
    v.rib(0,26,85,41,4,28)
    v.panel(0,28,85,34,1,24,.33)
    louvre(v,0,20,6,21,7)
    bumper(v,10,1,15)
    for s in SIDES:
        v.rib(s*14,22,7,9,6,5)
        lamp(v,s*14,22,5,6,2)
        v.bar((s*12,27,12),(s*15,32,32),.81)
        blade(v,s*23,11,[(9,26),(17,30),(31,31),(44,14),(37,14),(28,25)])
        blade(v,s*23,11,[(64,12),(76,30),(97,29),(99,24),(80,25),(70,12)])
        v.rail([(s*20,27,12),(s*21,29,28),(s*21,10,42),(s*21,10,65),(s*21,28,79),(s*22,28,97)],1.4)
        v.rail([(s*19,21,31),(s*18,14,42),(s*18,14,65),(s*18,30,74)],1.12)
        v.rib(s*17,23,72,5,19,4)
        v.bar((s*22,29,75),(s*20,31,95),.9)
        v.bar((s*15,14,2),(s*14,17,10),1.1)
        v.bar((s*10,10,1),(s*12,14,9),1.1)
        v.rail([(s*16,23,67),(s*16,36,68),(s*13,39,69),(s*6,39,69),(s*3,36,68),(s*3,23,67)],1.15)
        v.bar((s*16,36,68),(s*19,29,85),.96)
        v.bar((s*10,28,77),(s*3,35,87),1.3)
    # Rotate a separate wheel around its axle mount, clear of the two seats.
    start=len(v.vertices)
    v.wheel(0,0,0,11,10)
    v.vertices[start:]=[(z,36+.91*x-.41*y,88+.41*x+.91*y) for x,y,z in v.vertices[start:]]
    v.bar((0,28,84),(0,36,88),2.6)


def cyclone(v,key):
    # The cab is cantilevered from the rear roll hoop, open ahead of the seats.
    wide=key in ('cyclone','cyclone-mt')
    tread=26.6 if wide else 23
    radius=12.8
    for x in SIDES:
        for z in (14,87):
            v.wheel(x*tread,13,z,radius,12.6 if wide else 10.4)
            # High-travel hub with three protective braces.
            pivot(v,x*tread,12,z,4.8,13 if wide else 11)
            for angle in (-.7,1.39,3.49):
                v.bar((x*(tread+5),12,z),(x*(tread+5.5),13+8*math.cos(angle),z+8*math.sin(angle)),.94)
            for d in SIDES:
                v.bar((x*10,11,z+d*9),(x*tread,12,z),1.05)
                v.bar((x*14,21,z+d*4),(x*(tread-4),12,z),1.3)
    body(v,[(0,6,21,24),(5,10,14,25),(26,13,8,24),(35,16,7,14),
            (55,16,7,14),(67,17,9,23),(78,12,11,19),(91,9,12,17)])
    # Stepped hood and protective grille between the wheels.
    body(v,[(0,9,22,24),(9,13,22,27),(18,16,20,30),(27,16,19,30),(32,12,16,23)])
    v.panel(0,28,15,14,2,15)
    louvre(v,0,20,3,15,5,4)
    bumper(v,16,2,10)
    v.seats(46,15,8)
    v.rib(0,15,42,5,5,19)
    v.rib(0,25,58,28,17,4)
    body(v,[(40,6,37,38),(43,9,37,39),(60,20,37,40),(66,19,36,40)])
    v.panel(0,40,56,16,1,10)
    for s in SIDES:
        blade(v,s*15,3,[(2,21),(19,30),(28,29),(39,18),(35,14),(23,24),(15,25)])
        v.rail([(s*10,20,1),(s*16,28,18),(s*18,28,24),(s*18,14,38),(s*18,14,49),
                (s*20,38,61),(s*19,38,76)],1.35)
        v.rail([(s*16,23,24),(s*15,10,39),(s*16,10,52),(s*18,20,59)],1.5)
        blade(v,s*17.5,5,[(50,13),(61,39),(73,40),(95,34),(93,29),(78,29),(72,20),(56,19)])
        blade(v,s*19,3,[(60,24),(65,36),(78,36),(93,33),(89,29),(74,29),(71,23)],TRIM)
        v.bar((s*19,39,61),(s*8,38,43),1.4)
        v.bar((s*18,11,52),(s*17,14,72),1)
        v.bar((s*15,18,71),(s*tread,12,86),1.5)
        v.rib(s*16,32,78,6,6,33)
        v.rib(s*19,10,46,4,2,15)
        v.rib(s*18,29,91,7,3,6)
        v.panel(s*18,29,94,5,1.5,1,LIGHT)
        v.bar((s*11,24,1),(s*15,29,19),.53)
        lamp(v,s*11,23,4,4.7,1.4)
    v.rib(0,19,75,32,4,27)
    v.panel(0,21,75,26,1,27,DARK)
    for z in range(64,87,4):v.rib(0,22,z,24,.75,1.5)
    if key=='cyclone':
        # Open cargo well, rear lip and raised runners.
        v.rib(0,19,89,29,3,3)
        for s in SIDES:
            v.rail([(s*13,21,60),(s*13,24,69),(s*13,24,86),(s*13,19,90)],.8)
        return
    if key=='cyclone-rc':
        body(v,[(61,16,22,40),(77,17,22,40),(92,15,23,36),(98,12,25,32)])
        v.panel(0,40,73,10,1.6,24)
        for j in range(3):v.rib(0,40-j*1.5,80+j*5,27,1.3,2.5)
        for s in SIDES:
            v.panel(s*12,35,94,5,5,5)
            v.jet(s*8,27,94,3,10)
        return
    if key=='cyclone-mt':
        v.disk(0,30,71,12,17)
        v.disk(0,39,71,10,3)
        v.rib(0,43,62,14,6,20)
        v.barrel(0,46,57,34,.86)
        pivot(v,0,46,62,4.6,18)
        for s in SIDES:
            v.bar((s*6,45,62),(s*14,49,66),2.4)
            v.rib(s*15,47,68,11,7,21)
            for j in SIDES:
                for h in (46,50):
                    x=s*(15+j*2.3)
                    v.bar((x,h,80),(x,h+4,56),2.25,12)
                    v.finish(GLASS,v.bar,(x,h+4,56),(x,h+4.1,55),1.7,12)
        v.bar((9,46,72),(9,68,89),.28)
        return
    body(v,[(60,14,21,39),(75,16,22,39),(94,13,22,33),(97,10,24,32)])
    if key=='cyclone-tr':
        v.disk(0,39,69,12,3)
        v.disk(0,42,69,6,4)
        v.rib(0,45,64,9,5.3,13)
        pivot(v,0,46,62,3.5,13)
        v.barrel(0,47,62,29,.69)
        for s in SIDES:v.panel(s*6,47,63,3,4.5,9)
    elif key=='cyclone-rn':
        v.disk(0,39,67,15.5,2.2)
        v.disk(0,40.7,67,14,1.6)
        v.disk(0,42,67,8,1.1)
        v.disk(0,42.7,67,4,.86)
        for s in SIDES:
            v.slats(s*6,37,87,8,11,7)
            v.bar((s*13,27,91),(s*13,43,94),.22)
    else:
        v.disk(0,39,60,7,2.4)
        v.slats(0,37,85,13,14,5)
        for s in SIDES:
            v.rib(s*10,39,78,7,5,21)
            body(v,[(61,.2,45,45.5),(67,1.95,42,46),(89,2,36,40)],s*10,.94)
            v.bar((s*10,38,88),(s*10,42,74),1.3)
            for z in (73,83):v.rib(s*10,43-(z-72)*.26,z,5,.8,1)


def suit(v,key):
    # The suit is a hundred units tall. The pilot sits inside the roll cage,
    # forward of the backpack and between the elevated shoulder trunnions.
    geo=key=='atls-geo'
    v.rib(0,60,54,20,10,17)
    v.rib(0,76,60,15,35,10)
    v.panel(0,72,54,12,24,3,.38)
    v.panel(0,62,48,13,4,15,.4)
    v.rib(0,81,55,9,6,3)
    v.rib(0,94,56,18,4,9)
    v.rib(0,97,61,19,4,10)
    v.rib(0,51,55,16,7,11)
    v.bar((-15,56,58),(15,56,58),3.4,16)
    v.slats(0,99,61,12,8,5)
    if geo:
        body(v,[(61,10,55,98),(71,15,50,99),(83,13,55,92),(90,10,65,82)])
        v.panel(0,76,90,17,14,1.4,DARK)
        for y in range(70,83,2):v.rib(0,y,91,15,.83,1.2)
        v.slats(0,98,74,16,11,7)
        for s in SIDES:
            blade(v,s*13,3.5,[(66,86),(69,97),(82,89),(87,75),(80,61),(71,60)])
            v.rail([(s*11,56,71),(s*11,63,86),(s*11,79,91),(s*11,92,81)],1.12)
            v.rib(s*13,67,78,4,11,7)
    else:
        v.rib(0,77,65,18,27,5)
        for i in range(7):v.panel(0,67+i*3,68,13,.94,1.4)
    for s in SIDES:
        x=s*8
        v.rail([(x,56,52),(x,63,31),(x,85,37),(x,92,44),(x,92,58)],.96)
        v.bar((x,91,44),(x,83,51),.77)
        v.rail([(x,65,49),(x,73,43),(s*5,75,42)],.69)
        v.bar((x,64,31),(x,69,34),1.15)
        v.bar((s*7,92,56),(s*23,94,61),3.16,12)
        v.bar((s*8,80,56),(s*18,94,62),1.49)
        # Canted upper limb, segmented shin, hydraulic return and split foot.
        pivot(v,x,52,59,5.25,13)
        v.bar((x,52,59),(x,30,37),4.8,12)
        blade(v,x,9,[(61,54),(62,49),(44,29),(37,34),(50,49)])
        v.bar((s*13,51,57),(s*13,28,35),1.7)
        v.bar((s*13,51,57),(s*13,40,46),2.63)
        v.bar((s*6,55,48),(s*6,42,33),1.3)
        blade(v,x,13,[(25,46),(38,51),(42,47),(48,20),(34,16),(29,28)])
        blade(v,s*14,2.2,[(27,45),(35,48),(42,24),(35,21),(29,35)],TRIM)
        v.panel(x,34,28,9,9,3,.52)
        pivot(v,x,31,41,4.2,14)
        pivot(v,x,19,44,3.8,12)
        v.bar((x,19,43),(x,6,48),3.1,12)
        v.bar((s*11,18,40),(s*11,6,45),1.26)
        pivot(v,x,7,47,3.3,12)
        blade(v,x,12,[(31,1),(34,5),(44,8),(46,1)])
        blade(v,x,11,[(47,1),(49,8),(57,5),(60,1)])
        for j in (-4,0,4):
            v.rib(x+j,1,37,3.4,2,13)
            v.rib(x+j,1,55,3.4,2,9)
        # Broad shield over the upper arm and a separate underslung wrist.
        x=s*20
        blade(v,x,8,[(52,91),(55,97),(66,98),(62,80),(61,61),(52,57),(51,77)])
        blade(v,s*23.5,3,[(53,91),(63,92),(59,65),(53,64)],TRIM)
        pivot(v,x,93,60,6.1,13)
        v.rib(x,98,61,11,4,14)
        v.panel(x,99.8,61,6,1,9)
        v.bar((s*24,89,61),(s*24,64,57),1.16)
        v.bar((s*17,88,56),(s*17,71,51),1.35)
        pivot(v,x,61,56,6.1,14)
        body(v,[(21,3,59,64),(24,5,57,65),(43,5,56,65),(55,7,56,67)],x)
        v.bar((x,61,25),(x,61,52),3,16)
        v.rib(x,65,39,7,1.7,18)
        for z in (25,31,45,50):v.rib(x,61,z,11.8,10,1.45)
        pivot(v,x,62,23,3.5,10.4)
        if s>0:
            v.bar((x,61,23),(x,68,14),2.4)
            v.rib(x,68,12,10,8,9)
            for j in (-3,0,3):
                v.rail([(x+j,70,12),(x+j,72,5),(x+j,70,2)],1.08)
                v.bar((x+j,65,11),(x+j,65,4),.85)
        else:
            end=0 if geo else 15
            v.bar((x,61,23),(x,61,end),2.52,16)
            for k,r in [(3,4),(7,3.5),(10,4.4)]:
                v.bar((x,61,end+k),(x,61,end+k+1.9),r,16)
            if geo:
                for j in SIDES:
                    v.rail([(x+3*j,61,16),(x+6*j,61,10),(x+5*j,61,1)],.95)
                v.rib(x,65,10,5,3,6)
            else:
                v.disk(x,58,20,5,1.3)
            lamp(v,x,61,end,3,2)
    v.bar((-8,92,44),(8,92,44),.88)
    v.bar((-8,63,31),(8,63,31),.88)
    lamp(v,0,92,43,11,1)


def cockpit(v,z,y,width,reach,seat):
    """Handlebar, instrument nacelle and recessed saddle."""
    v.rib(0,y,z,5,2,3,1)
    v.panel(0,y+1.15,z,3.6,.4,1.6,GLASS)
    for s in SIDES:
        v.bar((s,y,z),(s*width,y+1,z+reach),.48)
        v.finish(DARK,v.bar,(s*width*.73,y+.75,z+reach*.7),(s*width,y+1,z+reach),.85)
    v.finish(GLASS,v.shell,[(z+3,0,y-2.6,2,1),(z+8,0,y-3.2,4,1.6),
                            (seat,0,y-3,4.5,1.6),(seat+4,0,y-1,3.6,1.1)],.66)


def nox(v,key):
    # Shrike-like, deep hooked prow with separate swept dorsal shields.
    body(v,[(0,.6,0,2),(2,3.7,.4,13),(9,5,2,15),(24,7.8,6,19),
            (37,8.6,10,23),(47,6,9,18),(59,5,5,19),(72,6,6,17),(82,3,10,15)],curve=.78,level=TRIM)
    body(v,[(2,2,6,15),(11,4.8,9,17),(27,7.2,14,22),(39,8.6,19,26),
            (47,6,26,28)],curve=.65)
    body(v,[(31,3,21,23),(40,6.7,21,26.9),(50,3.2,27,29)],curve=.74,level=GLASS)
    lamp(v,0,8.4,2.1,1.7,6)
    cockpit(v,44,22,7.2,5,54)
    body(v,[(52,4,15,20),(60,7,13,17),(74,6.2,13,18),(93,3.4,13,18),(100,.2,14,14.6)],curve=.76)
    for s in SIDES:
        v.wing(s,[(1,3,40,10,3.3),(5,8,45,13.3,3),(8,23,42,17,2.5),(8.8,35,40,19,.6)])
        v.rail([(s*3,7,2),(s*6,12,19),(s*8.3,16,30),(s*8.4,16,39),(s*7.5,14,48)],.42)
        v.rail([(s*4,6,21),(s*6,10,34),(s*5,8,50),(s*6,6,58),(s*5,7,70)],.92)
        for i in range(6):v.bar((s*5,8,39+i*2.4),(s*6.6,13,42+i*2.4),.59)
        v.rib(s*6,5,57,3.1,1.2,6)
        # Open channel between the lower vanes and the elevated, recurved tail blades.
        v.shell([(57,s*4,9,1.6,2),(65,s*8,8.6,2.5,2.1),(73,s*10,9,2.6,2.7),
                 (87,s*8,11,1.6,1.8),(97,s*4,13,.3,.4)],.64)
        v.shell([(59,s*4.6,24,1,.6),(67,s*5,19,2.5,3.4),(72,s*6.2,19,2.3,3.6),
                 (85,s*5.7,20,1.5,2.6),(99,s*3,22,.3,.5)],.76)
        v.shell([(62,s*1.5,29,.5,.22),(68,s*2,27,2,1.1),(78,s*3.2,24,2.2,2.3),
                 (91,s*3.5,23,1.7,1.1),(99,s*3,22,.3,.4)])
        v.rail([(s*6,13,65),(s*6,19,72),(s*6,17,82),(s*5,16,92)],.75)
        v.rail([(s*4,10,62),(s*10,10,72),(s*8,11,85)],.77)
        v.jet(s*4.5,14,80,1.85,15)


def dragonfly(v,key):
    # Tandem rider positions suspended between two pairs of industrial nacelles.
    body(v,[(22,3,3,12),(30,3.7,5,13),(43,3.9,8,14),(52,3.8,9,14),
            (62,2.6,7,11),(70,4,4,12),(89,3,6,12),(91,2,6,9)])
    v.rib(0,8,81,8,4,12)
    v.rib(0,4,33,7.4,4,18)
    v.rib(0,15,44,8.6,3.2,6)
    v.panel(0,16.7,44,5.8,.6,4,GLASS)
    v.bar((0,14,80),(0,20,81),.31)
    v.panel(0,10,31,4,1,16)
    lamp(v,0,9,22,3.4,1.8)
    cockpit(v,47,15,6.4,4,59)
    v.rib(0,12.3,68,8,2,6)
    v.panel(0,13.5,68,7,.6,4,GLASS)
    v.panel(0,11.9,76,6,1.4,10,GLASS)
    v.rib(0,12,85,8,4,8)
    v.slats(0,14,85,5,5,4)
    for s in SIDES:
        blade(v,s*3.4,1.6,[(22,12),(27,9),(42,11),(48,15),(44,15.6)],TRIM)
        v.bar((s*2,13,39),(s*4.4,17.6,51),.45)
        v.rail([(s*3,10,57),(s*4,5,66),(s*4,4,70),(s*4,8,73)],.79)
        v.rail([(s*3,13,70),(s*4,16,78),(s*4,17,90)],.37)
        for z in (71,80):v.bar((s*3,11,z),(s*4,16,z+2),.41)
        for z in (36,84):
            v.bar((s*2,7,z),(s*10,4,z),1.7)
            v.bar((s*2,8,z+3),(s*11,5,z+2),1)
            pivot(v,s*6,6,z,2.9,4)
            v.disk(s*11,6,z,3,1.4)
        # Long cowls have a swept outside edge. The rear pair terminate in open yokes.
        v.shell([(0,s*12,4,4.6,3.3),(3,s*12,4,4.55,3.4),(23,s*11.3,4,4,3.1),
                 (31,s*11,5,3.1,2.9),(39,s*11,5,3,2),(42,s*11,5,2.5,1.5)],.32)
        v.rail([(s*16.6,5,0),(s*15.2,5,23),(s*14,6,31)],.38)
        v.panel(s*12,7.4,14,6.6,.45,21,TRIM)
        v.slats(s*12,7.72,18,4,9,7)
        v.panel(s*16,3.8,12,.8,3,18,DARK)
        for j in range(10):
            v.bar((s*16.5,2.8,5+1.6*j),(s*16.5,4.5,5.5+1.6*j),.33)
        v.rail([(s*4,8,23),(s*5,11,26),(s*5,12,39),(s*3,14,43)],.58)
        v.panel(s*4,10,31,1,2,9,DARK)
        lamp(v,s*12,4,.23,6.4,1.7)
        for z in (30,33,36):
            v.rib(s*13.3,4,z,5.8,6.2,2)
            v.panel(s*13.4,7.2,z,5,.45,1.4,TRIM)
        v.barrel(s*5.6,8,31,21,.58)
        v.bar((s*3,8,30),(s*6,8,30),.89)
        body(v,[(77,3.6,2,8),(80,3.4,1,7),(90,3.5,1,7),(96,3.4,4,6.8),(100,2.6,6,6.6)],s*11.4)
        v.jet(s*11,3,89,2.3,11)
        blade(v,s*14,1.5,[(77,8),(80,6),(98,6.5),(92,8)])
        v.rib(s*15.7,3.4,84,2.6,3.7,9.5)
        for z in (32,84,90):v.disk(s*11,.8,z,3,.9)
    # The pod tops cant down toward their outboard edges.
    v.vertices[:]=[(x,y-max(0,abs(x)-8)*.31,z) for x,y,z in v.vertices]


def hoverquad(v,key):
    # Four arrowhead nacelles and independent skids, exposed frame around rider's feet.
    body(v,[(3,3,11,15),(14,10,9,19),(25,12,7,22),(37,11,6,24),
            (48,8,8,21),(54,5,10,15),(68,4,11,16),(76,9,8,20),
            (84,12,9,20),(94,8,10,17),(96,7,11,16)],curve=.54)
    body(v,[(4,2,14,15),(22,7,17,22),(32,5,21,24),(38,2,23,24)],level=TRIM)
    body(v,[(1,2,11,14),(5,4,9,15),(20,6,8,13),(27,4,9,11)],level=DARK)
    lamp(v,0,12.6,1.1,3,1.4)
    cockpit(v,47,19,10,1.5,68)
    v.bar((0,22,31),(0,27,29),.32)
    v.rib(0,22.8,28,8,3,8,2.5)
    v.slats(0,24.4,26,5,4,3)
    body(v,[(55,3,12,16),(65,4.2,14,18),(70,3.6,15,18)],curve=.63,level=GLASS)
    v.rib(0,18.8,84,10,3.6,16,3)
    v.slats(0,20.6,84,6,8,5)
    for s in SIDES:
        v.wing(s,[(4,4,42,15,2),(10,10,43,17,3.2),(14,18,38,16,.8)])
        v.rail([(s*3,22,24),(s*6,26,32),(s*9,22,42)],.62)
        for z in (29,80):
            v.bar((s*5,10,z),(s*5,1,z),.92)
            v.rib(s*5,.5,z,8.5,1,9)
            v.rail([(s*4,8,z-5),(s*5,1,z),(s*3,8,z+6)],.52)
        v.rail([(s*6,21,22),(s*10,24,35),(s*10,26,38)],.43)
        v.bar((s*10,23,35),(s*9,24,49),.48)
        v.rail([(s*5,13,51),(s*7,4,56),(s*7,4,65),(s*6,12,72)],.81)
        v.panel(s*7,4,61,3,1.25,9)
        for j in range(5):v.bar((s*12,14,26+2*j),(s*10,18,28+2*j),.6)
        for z in (15,83):
            front=z==15
            tip=2 if front else 68
            aft=34 if front else 100
            v.bar((s*8,14,z+5),(s*18,8,z+2),2.15)
            pivot(v,s*13,10,z+5,2.7,8)
            v.wing(s,[(11,tip+12,aft-12,9,2.8),(14,tip,aft-5,10,4),
                      (17,tip,aft,9.5,4.4),(24,tip+10,aft-8,8,4),(26,z,z+5,7.4,2.6)])
            v.wing(s,[(14,tip+1,aft-8,6,1.8),(18,tip+2,aft-3,5,2),
                      (23,tip+10,aft-8,5.3,1.4),(25,z,z+3,5.6,.65)])
            v.wing(s,[(13,tip+7,aft-7,13,1),(17,tip+10,aft-7,14.2,1.7),(24,z,z+5,11,.5)])
            for j in range(4):v.panel(s*25,8,z-1+1.3*j,1.7,1.2,.67,GLASS)
            v.panel(s*18,.45,z+1,7,.85,24)
            for t in SIDES:
                v.bar((s*18,.7,z+1+8*t),(s*18,4,z+1+5*t),.74)
            lamp(v,s*15.6,10,tip+.3,2,1.1)
        v.jet(s*6,13,91,2.7,13)
    v.vertices[:]=[(x,y-max(0,abs(x)-14)*.41*min(1,max(0,y-1)/4),z) for x,y,z in v.vertices]


def pulse_lx(v,key):
    # Two staggered gravlev housings and a low, split floating tail.
    body(v,[(0,1.6,10,18),(3,2.9,8,20),(16,3.3,7,20),(22,3.7,9,17),
            (32,4.6,14,21),(45,4,15,25),(62,3.7,10,16),(82,4,11,16),(89,3.7,10,13)],curve=.53,level=TRIM)
    body(v,[(18,1.5,24,28),(23,5,22,30),(32,7.2,20,31),(43,8.1,17,32),
            (51,7,17,31),(61,6,18,28),(70,4.5,22,26),(81,4.4,23,27),(90,2,26,27.5)],curve=.77)
    body(v,[(36,2.8,8,12),(41,5.8,5,14),(53,7.1,3,14),(65,7,2,14),
            (83,5.2,2,15),(94,3.2,5,12),(100,1,8,9)],curve=.58)
    body(v,[(42,3,4.3,6),(62,6,0,6),(83,4.4,0,5),(88,2,4,5)],level=DARK)
    cockpit(v,56,29,9.6,5,73)
    lamp(v,0,14,.45,2.5,4.7)
    v.jet(0,12,87,4.9,14)
    for s in SIDES:
        v.shell([(10,s*3,13,1.3,3),(23,s*5,18,2.7,4),(34,s*7,23,2.4,5),
                 (43,s*7.8,26,1.6,3.6),(50,s*7,28,.5,.5)],.67)
        v.rail([(s*3,11,12),(s*6,14,23),(s*9,21,36),(s*8,24,45)],.45)
        v.rail([(s*7,26,29),(s*13,24,31),(s*14,23,33)],.62)
        v.rail([(s*5,13,65),(s*13,11,67),(s*13,11,72)],.59)
        blade(v,s*6,2.4,[(42,10),(46,14),(68,10),(76,14),(85,13),(83,6),(62,4)])
        v.rail([(s*5,10,61),(s*6,22,72),(s*5,25,85)],1.2)
        v.shell([(69,s*5,15,1,1),(79,s*6,21,1.7,2.3),(91,s*5,28,1.1,1.6),(95,s*4,30,.6,.4)],.47)
        v.bar((s*4,15,80),(s*5,25,88),.8)
        for j in range(5):v.panel(s*6,4.8-j*.56,46+j*3,1.5,1,.87,TRIM)


def origin(v,key):
    # X1 family. The racer trades its nose gun for a continuous, pointed fairing.
    velocity=key=='x1-velocity'
    force=key=='x1-force'
    d=-2 if velocity else 0
    nose=0 if velocity else 10
    body(v,[(nose,.44,15,16),(nose+4,3.2,13,18),(25,5.2,12,19),(35,6.4,12,20),
            (44,7,11,18),(53,7.5,9,21),(66,5,10,23),(74,1,15,19)],curve=.92,level=DARK)
    body(v,[(nose,.37,15,16),(nose+7,2.7,16,18.5),(28+d,5.4,16,23),
            (33+d,6,16,25),(34+d,5.3,17,25.3)],curve=.95,level=GLASS)
    if not velocity:
        v.barrel(0,13.4,31,31,.56)
        v.rib(0,13.3,21,3,1.6,13)
    cockpit(v,32+d,20,7.8,3,43)
    # Dorsal bridge and canted lower keel.
    body(v,[(36+d,9,16,20),(41+d,10.4,13,28),(47,11.4,9,28),
            (54,11.6,8,27),(60,8.6,9,25),(70,5,13,24),(73,1,17,22)],curve=.79)
    body(v,[(31,5,12,14),(38,6,9,14),(41,6.6,2,12),(45,6.9,.2,12),
            (49,6.8,1.6,12),(55,6.2,9,15)],curve=.5,level=TRIM)
    for s in SIDES:
        v.shell([(nose+1,s*6.8,18,.25,.18),(25,s*8.2,19,1.5,1),(34,s*9,20,2.1,2.7),
                 (41,s*9,18,2.25,5),(54,s*9,15,2.3,6.4),(63,s*8,14,2.2,4)],.79)
        v.rail([(s*6,13,33),(s*6.8,9,39),(s*7.1,3,42),(s*6.7,1,45),(s*7,10,54)],.55)
        v.wing(s,[(3,41+d,74,25.6,1.4),(8,40+d,63,25.1,2),(11,46,56,23,.84)])
        # Upper and lower spars meet only at the tip. Keep the negative space readable.
        v.shell([(50,s*8,16,3,4),(58,s*9,18,2.7,4),(70,s*9.5,21,1.75,2.1),
                 (86,s*9.5,21,1.13,1.22),(100,s*8,20,.65,.4)],.69)
        v.shell([(53,s*9,12,2.4,4),(64,s*9.5,11,1.84,1.85),(87,s*8.7,14.7,1,1.2),
                 (94,s*8.4,16,.95,1),(100,s*8,20,.65,.4)],.8)
        v.rail([(s*10.7,15,64),(s*10.6,18,71),(s*10.3,20,82)],.34)
        v.rail([(s*8.1,10,47),(s*10.8,12,53),(s*11,16,58)],.36)
        if velocity:v.bar((s*7,16,9),(s*8.6,18,26),.43)
    if force:
        # The reference list shares the X1 file. Extend the housing for the second shield.
        body(v,[(62,6,12,24),(69,5.2,12,24),(77,4.6,13,22),(87,2.7,16,21)],curve=.5)
        v.jet(0,18,86,1.85,6)
        v.slats(0,23.9,70,6,8,5)
        for s in SIDES:
            v.rail([(s*5,22,66),(s*4,23,73),(s*2.3,21,86)],.53)
            v.rib(s*6.4,14,69,2.6,3.1,10,1)
    else:
        v.jet(0,18,71,1.92,7)


DESIGNS={
    'x1':origin,
    'x1-force':origin,
    'x1-velocity':origin,
    'pulse-lx':pulse_lx,
    'hoverquad':hoverquad,
    'dragonfly':dragonfly,
    'nox':nox,
    'atls':suit,
    'atls-geo':suit,
    'cyclone':cyclone,
    'cyclone-aa':cyclone,
    'cyclone-mt':cyclone,
    'cyclone-rc':cyclone,
    'cyclone-rn':cyclone,
    'cyclone-tr':cyclone,
    'stv':sport,
    'lynx':rsi_rover,
    'ursa':rsi_rover,
    'medivac':rsi_rover,
    'mdc':greycat,
    'mtc':greycat,
    'mule':utility,
    'csv':utility,
    'roc':miner,
    'roc-ds':miner,
    'ballista':anvil,'spartan':anvil,'centurion':anvil,
    'nova':tank,'storm':tank,'storm-aa':tank,
}
