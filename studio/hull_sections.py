"""Hand-built sections for missing references and corrections from flight profiles.
Coordinates are percentages of overall length, positive Z aft, Y above the keel.
"""
import numpy as np

class Draft:
    def __init__(self):
        self.vertices=[]
        self.faces=[]
    def shell(self,sections,shape=1,res=28,roll=0):
        theta=np.arange(res)*2*np.pi/res+roll
        def powr(x):return np.sign(x)*np.abs(x)**shape
        xx,yy=powr(np.cos(theta)),powr(np.sin(theta))
        for j,(z,cx,cy,w,h) in enumerate(sections):
            first=len(self.vertices)
            self.vertices.extend(zip(cx+w*xx,cy+h*yy,[z]*res))
            if j:
                for i in range(res):
                    a=first+i
                    b=first+(i+1)%res
                    self.faces.extend([(a,b,a-res),(a-res,b,b-res)])
            if j in (0,len(sections)-1):
                for i in range(1,res-1):
                    self.faces.append((first,first+i,first+i+1))
    def rib(self,x,y,z,w,h,d,cut=.5,shape=.38,res=16):
        margin=min(d*.26,cut)
        self.shell([(z+off,x,y,w*.5*s,h*.5*s) for off,s in
                    ((-d*.5,.81),(-d*.5+margin,1),(d*.5-margin,1),(d*.5,.81))],shape,res)
    def jet(self,x,y,z,r,d):
        self.shell([(z+o*d,x,y,r*k,r*k) for o,k in
                    [(-.65,.34),(-.54,.84),(-.49,1),(-.32,.93),(.0,.92),(.27,1),(.32,.94),(.33,.71),(.15,.55)]],.79,24)
        for i in range(7):self.rib(x,y,z+d*(.18-i*.093),2*r,2*r,d*.038,.07,.75,24)
    def wing(self,side,stations):
        # Fuselage-to-tip cross sections (span, leading edge, trailing edge, lift, thickness).
        start=len(self.vertices)
        self.shell([(side*x,(front+back)/2,lift,(back-front)/2,h) for x,front,back,lift,h in stations],.49,20)
        self.vertices[start:]=[(x,y,z) for z,y,x in self.vertices[start:]]
    def model(self):
        return np.array(self.vertices,dtype='f'),np.array(self.faces,dtype='i4')

def origin():
    a=Draft()
    a.shell([(-50,0,-5,2.5,1.3),(-48,0,-5,4.9,2.4),(-41,0,-4.1,9.2,4.3),(-33,0,-3.3,13.8,5.9),
             (-26,0,-2.2,15,7.1),(-14,0,-1,14.8,7.4),(-3,0,.25,12.4,6.2),(8,0,1.5,10.25,6.5),
             (32,0,1.7,9.9,5.8),(43,0,1.3,10.2,4.1),(48,0,1.3,7.8,3),(50,0,1.4,4.5,2.3)],.71,44)
    # Side-by-side bubble, nose chin, window coaming and rear insert.
    a.shell([(-37,0,1,5,.4),(-33,0,1.4,9.1,2.4),(-27,0,2.3,11.7,3.3),(-18,0,3.6,11.9,3.7),
             (-11,0,4.4,10.6,3.8),(-5,0,5,7.5,3.7),(-2,0,6,4,2.9)],.83,40)
    a.shell([(-6,0,6,5.7,2.5),(-3,0,6.1,4.4,3.6),(9,0,6,4,3.8),(36,0,5.4,5.6,2.4),(44,0,4.1,6.9,1.3)],.65)
    a.rib(0,8.9,20,3.5,.94,23)
    a.rib(0,-3.4,-45,4.2,4.1,10)
    a.rib(0,-8.2,-25,3.3,1.85,21)
    a.jet(0,1,44,5,16)
    for s in (-1,1):
        a.shell([(-32,12*s,-3,.75,.55),(-24,13.5*s,-1.8,2,2.95),(-12,13*s,.5,2.35,3.1),
                 (4,9.6*s,3,3,4.2),(15,8.2*s,3.5,4,4.85),(43,6.5*s,3.6,2.6,2.3)],.62)
        a.wing(s,[(6,5,46,3,4.2),(11,2,46,3.4,4.3),(14,11,41,4.3,3),
                  (21,11,34,5.4,2.3),(28,10,27,6.6,1.5),(34,8,17,8,1.15),(38,7.4,12,8.65,.48)])
        a.wing(s,[(10,1,14,2.1,2.3),(12,1.4,13,2.4,1.9),(26,8.7,12,4.3,.84)])
        a.wing(s,[(7,23,45,-2,1.3),(23,32,36,-3,.62)])
        a.rib(s*25.2,4,6,.82,.86,11)
        a.rib(s*25.2,4,3.4,.34,.34,5.8)
        a.jet(s*7,1,40,3.3,21)
        for j in range(4):a.rib(s*13.5,3.1,-12+j*.82,2.1,.67,.41)
        for j in range(3):a.rib(s*15.6,6.9,23+j,2.5,.54,.43)
        a.rib(s*10,2,-31,2.5,1.5,6)
        a.rib(s*15.7,6.92,18,2.32,.9,2.32,.3,.93)
        a.shell([(18,9*s,5,2,2),(32,8*s,6,2,4),(40,7*s,6.5,2.2,4.4),(45,7*s,6,2.3,3.1)],.66)
    a.rib(0,9.15,43,16,2.7,4)
    return a.model()

def module():
    a=Draft()
    a.shell([(-46,0,-2,12,12),(-42,0,-3,17,15),(-24,0,-3,20,17),
             (11,0,-2,21,18),(32,0,-2,19,17),(45,0,-3,17,15)],.36,24)
    a.shell([(-42,0,9,7,2.2),(-35,0,12,9,4),(-17,0,15,13,7),(26,0,15,14,7),(38,0,15,13,6),(43,0,12,10,5)],.4)
    a.rib(0,-7,-45,12,22,5)
    a.rib(0,4,-46,21,6,5)
    a.rib(0,23,9,12,3.5,10)
    a.rib(0,25,8,8,3.8,6)
    for i in (-1,1):
        a.rib(i*2,26,-1,1,1,16)
        a.rib(i*13,0,-39,7,23,14)
        a.rib(i*12,6,-45,4,5,6)
        for z in (-25,-13,13,24,33):
            a.rib(i*16,-1,z,11,33,1.9)
            a.rib(i*13,16,z,2.7,14,2)
        a.shell([(-42,i*8,11,1,1),(-17,i*12,20,1,1),(23,i*12,21,1,1)],.42)
        for j in range(4):a.rib(0,22.3,16+j*4,21,1.3,2.9)
        a.rib(i*22,0,10,13,10,56)
        for y in (-10,8):
            a.rib(i*23,y,4,13,3.8,70)
            a.rib(i*26,y,-11,19,4.4,4)
            for z in (-18,-15,9,13,29):a.rib(i*23,y,z,14,5,1.5)
        a.jet(i*26,0,23,9.8,66)
        a.jet(i*14,-11,38,6.7,29)
        a.rib(i*19,11,24,5,13,31)
        a.rib(i*18,13,30,6,10,15)
        for z in (17,21,25,29,33):a.rib(i*19,18,z,3,3,2.6)
        a.rib(i*9,-18,-3,4,4,72)
    a.rib(0,-21,-17,6,5,10)
    a.rib(0,-23,-31,2,2,30)
    return a.model()

def mauler():
    a=Draft()
    a.shell([(-47,0,-.6,.75,.63),(-43,0,-.5,4,3.4),(-35,0,-.6,8.5,5.1),
        (-22,0,-.1,10.6,7.5),(-7,0,.3,9.6,8.1),(10,0,0,8.9,6),(21,0,.2,6.1,3.5),
        (35,0,.8,2,1),(43,0,1,.18,.19)],.79)
    a.shell([(-44,0,1,1,.61),(-24,0,5.3,4,3),(-5,0,6.5,2.8,3.3),(8,0,7,1.6,2.1),(19,0,8.4,.17,.12)])
    for s in (-1,1):
        for j in (-1,1):
            a.shell([(z,x*s,y*j,w,h) for z,x,y,w,h in
                     [(-50,6,3,.1,.09),(-39,6,4,1.4,1.3),(-24,7.2,4.7,3.1,2.6),(-8,8,5,3,3.4),
                      (10,10,6,2.4,2.4),(22,11.2,6.6,1.6,1.9),(38,12.4,8.7,1.1,1.5),(52,14.8,13,.08,.09)]],.74)
            a.shell([(-44,s*6,j*1.5,2,1),(-37,s*9,j*2,2,2),(-30,s*12,j*4.3,1.32,1.55),
                     (-22,s*14,j*7,.8,1.1),(-14,s*15,j*10,.06,.11)],.8)
            for k in range(12):
                z=-30+k*4.4
                x=7.5+.068*(z+30)
                y=4+.033*(z+30)
                a.shell([(z-2,x*s,y*j,1.2,2.4),(z,x*s,y*j,2.1,2.7),
                         (z+4.2,x*s,(y-.9)*j,1.6,1.6),(z+8,(x+1.7)*s,(y-1.54)*j,.12,.13)],.56,12)
            for k in range(5):
                z=15+k*4.8
                a.shell([(z-1,(9+k)*s,(6+k*.65)*j,.9,1.1),(z+1,(10+k)*s,(6+k*.65)*j,.89,1.34),
                         (z+7,(12+k)*s,(3+k*.82)*j,.08,.08)],.6,10)
        for k in range(3):
            a.shell([(-39,6*s,k-1,.8,.6),(-33,9*s,k-1,1.6,.49),(-10,11*s,k-1,1.2,.6),
                     (10,10*s,k-1,.8,.5),(28,10*s,k-1,.1,.05)])
        a.jet(4*s,0,22,2.6,13)
    return a.model()

def industrial(key,v,f):
    a=Draft()
    for s in (-1,1):
        if key=='150':
            # Pairs of outboard saddlebags with banded collars on each pod.
            for z in (-9.5,1.3):
                a.rib(s*16.6,-1.5,z,12,14,10,.8,.63)
                for h in (-8,-5,2,5):
                    a.rib(s*16.6,h,z,12.6,1.1,10.7,.9,.6)
                a.rib(s*16.6,5.9,z,9.7,.8,8.7,.6,.78)
                a.rib(s*16.6,6.6,z,7,1.2,6.8,.6,.68)
                a.rib(s*16.6,7.3,z,4.7,.6,5,.3,.68)
        if key=='139':
            # Exposed salvage racks immediately aft of the cabin.
            for j in range(5):
                a.rib(s*11.6,-1.1,-8+3.45*j,10,11,3.25,.18,.27)
                a.rib(s*12,4.6,-8+3.45*j,10.5,.62,1.3,.25)
            for x in (8,16):
                a.rib(s*x,4.7,-1,1.1,1,18)
    vv,ff=a.model()
    return np.vstack((v,vv*.01)),np.vstack((f,ff+len(v)))

def field_fit(key,v,f):
    """Fit deployment and flight details to the corresponding overhead profile."""
    a=Draft()
    x,y,z=v.T
    if key in ('109','212'):
        # Deploy the tall outer vanes about the rails that run alongside the
        # guns. Scythe carries only the starboard assembly.
        offset=.064 if key=='212' else 0.
        u=np.abs(x)+offset
        t=np.clip((u-.239)/.024,0,1)
        if key=='212':t[x<0]=0
        x[:],y[:]=((1-t)*x+t*np.sign(x)*(.36+y-offset+.08*(u-.27)),
                   (1-t)*y+t*(-.04-(u-.274)+.09*y))
    if key in ('24','25','26','27'):
        # Rotate the Vanguard outer panels aft around the wing gloves.
        s=(np.abs(x)>.219)&(z<.05)
        reach=np.abs(x[s])-.219
        x[s]=np.sign(x[s])*(.219+reach*.942)
        z[s]+=reach*.332
    if key in ('65','66','67'):
        # Roll the MPUV lift motors into cruise, with the landing feet stowed.
        threshold=.282 if key!='65' else .244
        engine=np.abs(x)>threshold
        f=f[~((engine&(y<-.16)) | ((z<-.235)&(y<-.153)) | (z<-.49))[f].any(1)]
        y[engine],z[engine]=(z[engine]-.216).copy(),.278-y[engine]
        for s in (-1,1):
            a.rib(s*26,3.5,23,13,5,5,.5,.65)
            a.rib(s*25,3.5,23,4,7,7,1,.66)
    elif key=='643':
        # Scorpius Antares replaces the dorsal gun carriage with a round emitter.
        turret=(np.abs(x)<.107)&(y>.064)&(z<.065)&(z>-.203)
        f=f[~turret[f].any(1)]
        a.shell([(-15,0,4.2,3,1.4),(-9,0,4.65,5.6,1.7),(-3,0,4.68,6.4,1.74),(5,0,4.72,5,1.7),(8,0,4,2.8,1.5)],.42)
        for s in (-1,1):
            a.rib(s*4.45,6.01,-3,1.06,1.04,10)
            a.rib(s*1.52,6.18,4.72,1,.61,6.8)
        for h,r in [(6.42,4.33),(6.93,3.6),(7.4,2.98),(7.63,1.57)]:
            start=len(a.vertices)
            a.shell([(h-.5,0,-4.5,r,r),(h,0,-4.5,r,r),(h+.2,0,-4.5,.91*r,.91*r)],1,40)
            a.vertices[start:]=[(i,j,k) for i,k,j in a.vertices[start:]]
    elif key=='628':
        # Cutlass Steel door gun positions and the remote aft weapon housing.
        for side in (-1,1):
            for pos in (-3.5,3.5):
                a.rib(side*12.2,-2.8,pos,4.4,2.7,1.9)
                a.rib(side*14.7,-2.8,pos,3,.64,.64)
            a.rib(side*2.2,8.5,43,1.2,1,10)
        a.rib(0,8.4,39,6.9,5.6,6.6,1,.74)
    elif key=='140':
        # The standard Freelancer has the current twin nacelles, without the
        # raised pair of missile racks found on its MIS sister.
        a.rib(0,5.25,1.8,16.2,6,17,2,.68)
        for s in (-1,1):a.rib(s*6.25,7.10,1.5,1.3,1.8,17,.65,.52)
    if a.vertices:
        vv,ff=a.model()
        f=np.vstack((f,ff+len(v)))
        v=np.vstack((v,vv*.01))
    return v,f
