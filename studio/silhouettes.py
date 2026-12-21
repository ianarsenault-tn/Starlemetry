"""Starlemetry's original assemblies. Dimensions are compositional, not game coordinates.
Y is the axis of a wheel, angles are in radians. All transforms bake into one GLB.
"""
from contextlib import contextmanager
from math import pi, tau, sin, cos
import numpy as np
from stations import at,rot,roll

steel='556472'
alloy='9daeb6'
pale='ccd3d6'
dark='28313c'
void='101823'
gold='d69239'
rust='9c4825'
white='d9f4ff'
cyan='62d8ff'
amber='ff9a43'
red='ff4730'

class Layout:
    @contextmanager
    def frame(self,origin=(0,0,0),size=1,matrix=None):
        """Place a complete module, including its curved solids, in another local frame."""
        p0,b0=len(self.parts),len(self.mats)
        yield
        R=np.eye(3) if matrix is None else matrix
        linear=size*R
        for j in range(p0,len(self.parts)):
            p,n,c,e,ix=self.parts[j]
            self.parts[j]=(p@linear.T+origin,n@R.T,c,e,ix)
        for j in range(b0,len(self.mats)):
            self.centres[j]=linear@self.centres[j]+origin
            self.mats[j]=linear@self.mats[j]

    def beam(self,a,b,gauge,col=steel,lit=0):
        a,b=np.asarray(a),np.asarray(b)
        v=b-a
        axis=v/np.linalg.norm(v)
        ref=(0,0,1) if abs(axis[2])<.85 else (1,0,0)
        side=np.cross(axis,ref)
        side/=np.linalg.norm(side)
        self.centres.append((a+b)*.5)
        self.mats.append(np.column_stack([v,side*gauge,np.cross(axis,side)*gauge]))
        self.paint.append(list(bytes.fromhex(col)))
        self.em.append(lit)

    def tank(self,pos,r=.034,col=pale):
        # Lathed hemispheres joined by a dark equatorial seam.
        with self.frame(pos,r):
            profile=[(.0001,-1)]+[(cos(i*pi/10),sin(i*pi/10)) for i in range(-4,5)]+[(.0001,1)]
            self.arc(profile,0,tau,col,16)
            self.hoop(1,0,.04,.096,steel,res=16)
            self.drum(.27,.98,.12,dark,12)

    def rack(self,base,count,step=.082,axis=0):
        self.drum(.024,base+(count-1)*step/2,count*step,alloy,22)
        for i in range(count):
            for a in (axis,axis+pi):
                self.box(a,.04,base+step*i,.08,.016,.013,self.stripe)
                self.tank(at(a,.057,base+i*step),step*.46)

    def spar(self,bottom,top,r=.024):
        """Exposed longitudinal pipe bundle and alternating compression collars."""
        span=top-bottom
        self.drum(r,(top+bottom)/2,span,dark,24)
        n=max(3,int(span/.1))
        for j in range(6):
            a=j*tau/6
            self.box(a,r,(top+bottom)/2,r*.34,span,r*.43,alloy if j%3 else self.stripe)
        for j in range(n):
            y=bottom+(j+.5)*span/n
            self.drum(r*self.r.uniform(1.2,1.65),y,span/n*self.r.uniform(.15,.63),self.r.choice(self.metals),16)
            self.hoop(r*1.62,y,r*.15,.005,dark if j%3 else self.stripe,res=16)
            self.box(-1.48,r*1.68,y,.004,.003,.015,white,lit=1.1)

    def wheel(self,r,y,w=.037,spokes=3,offset=0,color=None):
        """Thin double track with separated fairings, service recesses and radial ties."""
        color=color or self.stripe
        self.hoop(r,y,w,w*.88,dark,res=112)
        for s in (-1,1):
            self.hoop(r-w*.32,y+s*w*.46,w*.32,w*.19,alloy,res=112)
            self.hoop(r+w*.49,y+s*w*.39,.004,w*.12,pale,res=112)
        n=max(12,int(62*r))
        for j in range(n):
            a=offset+j*tau/n
            end=a+tau/n
            self.hoop(r+.34*w,y,w*.49,w*.67,color if j%5 in (0,1) else self.r.choice(self.metals),
                      a+.006,end-.006,res=112)
            self.box(a,r,y,w*1.32,w*1.24,.011,alloy)
            for sign in (-1,1):
                self.box(a+.037,r-.5*w,y+sign*w*.08,.004,.004,.022,self.window,lit=self.r.choice([.5,1,1.4]))
            if j%4==0:
                self.box(a,r-.61*w,y,w*.38,w,.039,steel)
                self.box(a,r-.61*w,y+w*.54,w*.37,.005,.023,color)
        for k in range(spokes):
            a=offset+tau*k/spokes
            if w>=.046:self.girder(a,0,r,y,w*.68,8)
            else:
                self.box(a,r*.5,y,r,.013,.013,steel)
                self.box(a,r*.5,y+.008,r,.003,.007,alloy)
            self.box(a,r*.85,y,r*.29,w*.77,.026,self.skin)
            self.box(a,r*.95,y,r*.11,w*1.26,.033,color)

    def bank(self,a,start,end,y,width=.085,t=0,paint=None):
        """Slotted radiator bank including twin side channels and inset cells."""
        paint=paint or self.stripe
        mid=(start+end)*.5
        d=end-start
        self.box(a,mid,y,d,.028,width,dark,t)
        for s in (-1,1):
            self.box(a,mid,y,d,.035,.007,alloy,t+s*width*.49)
            self.box(a,mid,y+.02,d,.006,.009,paint,t+s*width*.43)
        count=max(4,int(d/.024))
        for i in range(count):
            x=start+d*(i+.5)/count
            self.box(a,x,y+.017,d*.85/count,.007,width*.71,paint if i%7==1 else self.skin,t)
            self.box(a,x,y-.017,d*.86/count,.005,width*.77,steel,t)
            if i%4==0:self.box(a,x,y+.024,.008,.003,.005,white,t+width*.41,1.28)
        self.box(a,end,y,.012,.041,width,steel,t)

    def array(self,a,r,y,length=.22,blades=6):
        self.box(a,r,y,.032,.04,.047,steel)
        for i in range(blades):
            x=r+length*(i+.16)/blades
            self.box(a,x,y,.014,.008,.174,dark)
            self.box(a,x,y+.005,.009,.003,.164,alloy)
            self.box(a,x,y,.019,.019,.023,self.stripe)
        self.box(a,r+length*.52,y,length*1.17,.012,.013,alloy)
        self.box(a,r+length*1.11,y,.009,.008,.009,red,lit=2)

    def yard(self,a,lo,hi,y,density=1,height=.12):
        """Long truss with utilities at structurally supported intervals."""
        span=hi-lo
        self.girder(a,lo,hi,y,.037,max(5,int(span*19)))
        for j in range(max(2,int(span*15*density))):
            x=self.r.uniform(lo,hi)
            k=self.r.choice([-1,1])
            h=self.r.uniform(.027,height)
            w=self.r.uniform(.012,.046)
            self.box(a,x,y,w,.051,w*1.14,self.r.choice(self.metals))
            self.box(a,x,y+k*h*.34,w*.52,h*.74,w,self.skin)
            self.box(a,x,y+k*h*.59,w*.56,.009,w*1.04,self.stripe)
            self.box(a,x,y+k*h*.78,.006,h*.57,.007,alloy)
            if j%3==0:
                self.beacon(a,x,y+k*h,k,.045)
                self.box(a,x,y+k*h*.72,w*.31,.005,w*1.08,self.window,lit=1.2)
            if j%4==1:
                self.box(a,x,y,.023,.028,.158,steel)
                for t in (-.072,.072):
                    self.box(a,x,y,.036,.04,.025,alloy,t)
                    self.box(a,x,y+.022,.015,.004,.014,amber,t,1.6)
        self.box(a,hi+.072,y,.15,.005,.005,alloy)
        self.box(a,hi+.147,y,.007,.006,.006,red,lit=2.1)

    def pad(self,a,r,y,l,w,paint=None):
        paint=paint or self.stripe
        self.box(a,r,y-.023,l,.044,w*.88,dark)
        self.box(a,r,y,l,.018,w,self.skin)
        self.box(a,r,y+.01,l*.93,.007,w*.85,steel)
        for j in range(7):
            x=r+(j-3)*l*.125
            self.box(a,x,y+.015,l*.117,.004,w*.7,self.r.choice([dark,steel,'414d58']))
            self.box(a,x,y+.018,l*.057,.002,.004,alloy)
            for s in (-1,1):
                self.box(a,x,y+.017,.009,.004,.004,cyan,s*w*.39,1.5)
        for s in (-1,1):
            self.box(a,r,y+.012,l,.008,w*.047,paint,s*w*.45)
            self.box(a,r+s*l*.44,y+.016,l*.025,.004,w*.66,pale)
            self.box(a,r+s*l*.33,y-.034,.021,.032,w,alloy)
            # Extend the deck truss to the ends of the landing surface.
            for j in range(6):
                start=r+l*(j/6-.5)
                self.beam(at(a,start,y-.01 if j%2 else y-.05,s*w*.46),
                          at(a,start+l/6,y-.05 if j%2 else y-.01,s*w*.46),.004,alloy)
            self.box(a,r+s*l*.48,y+.026,.007,.029,.007,steel,w*.46)
            self.box(a,r+s*l*.48,y+.042,.006,.004,.006,red,w*.46,2)

    def halfplates(self,r,y,gap=.29,phase=0,width=.138):
        for a in (phase,phase+pi):
            self.skirt(r,y,width,a+gap,a+pi-gap,14,hangars=2)
            self.girder(a+pi/2,.016,r-width*.54,y,.027,8)

    def blade(self,a,y,height,w=.066):
        self.fairing(a,0,y,[(.01,0),(w,.014),(w,height-.049),(w*.56,height),(.01,height-.016)],.047,self.stripe)
        for s in (-1,1):
            self.box(a,w*.48,y+height*.48,w*.59,height*.8,.003,rust,.025*s)
            self.box(a,w*.27,y+height*.51,.006,height*.82,.004,alloy,.027*s)
            for j in range(10):
                self.box(a,.53*w,y+height*(.12+.078*j),w*.51,.004,.002,dark,.028*s)
        self.beacon(a,.035,y+height-.023,1,.067)
        self.box(a,.017,y,.044,.056,.069,steel)

    def comb(self,a,y,length):
        self.yard(a,.02,length,y,.68)
        self.array(a,length-.085,y)
        self.bank(a,.19,length*.61,y,.054)

    def compose(self,key):
        if key in ('baijini','everus','olisar','seraphim'): self.port(key)
        elif key in ('modern_express','shallow_fields','thundering_express','endless_odyssey'): self.express(key)
        elif key in ('kareah','gundo','hathor','jericho'): self.special(key)
        elif key in ('pyro_st','terra','nyx_st','stanton_nx','pyro_nx','stanton_py','nyx_py'): self.gateway(key)
        elif key in ('kinga','selo','dasi','levski','grim','supervisor_a','supervisor_b','executive','people','extraction'): self.settlement(key)
        elif key=='breaker': self.breaker()
        elif key=='marker': self.locator()
        elif key=='logistics': self.logistics()
        elif self.kind=='rest': self.lagrange(key)
        else: self.frontier(key)

    def port(self,key):
        self.skin='84929f'
        if key=='baijini':
            self.skin='afbec9'
            self.stripe='ca833f'
            # Annular shell with a single bus connection. No central spindle.
            self.hoop(.603,-.028,.273,.069,steel)
            self.hoop(.46,-.011,.026,.082,dark)
            self.metals=['8996a4','a6b4be','c4cdd1','a1b0bd','99a8b1']
            self.hoop(.479,.042,.028,.018,alloy)
            self.hoop(.501,.052,.004,.009,pale)
            for i in range(4):
                a=i*pi/2
                self.skirt(.773,0,.295,a+.006,a+pi/2-.006,17,hangars=2)
                self.hoop(.647,-.09,.19,.03,self.skin,a+.014,a+1.54)
                for j in range(6):
                    b=a+j*pi/12
                    self.box(b,.637,-.088,.225,.026,.032,alloy)
                    self.box(b,.515,.053,.044,.009,.019,white,lit=1)
                    self.box(b,.694,-.12,.086,.04,.041,steel)
            self.yard(pi,.61,2.08,-.012,.58,.064)
            for s in [-1,1]:
                self.bank(pi,1.18,1.857,-.015,.071,.051*s,'b68a51')
                self.box(pi,2.04,0,.035,.032,.42,alloy)
                self.box(pi,2.02,0,.19,.044,.038,steel,s*.18)
                self.box(pi,2.116,0,.01,.011,.008,red,s*.18,2)
                a=pi+s*.59
                self.girder(a,.66,1.005,0,.021,7)
                self.beacon(a,1,0)
            self.berth(pi,.858,0,.88)
            return
        if key=='everus':
            self.core(.08,.31)
            self.prow(.05,.11,.63,.082)
            self.keel(-.11,.57)
            self.stripe='cf7934'
            for i in range(3):
                start=.77+i*1.58
                self.skirt(.686,.006,.226,start,start+1.55,17,hangars=4)
                self.girder(start+.84,.06,.56,0,.041,11)
                self.girder(start+.58,.052,.48,.016,.022,8)
            self.hoop(.464,-.074,.042,.03,alloy,.765,5.49)
            for a in (pi,1.1,-1.05):self.yard(a,.56,1.023,0,.7,.06)
            self.girder(0,0,1.54,0,.051,26)
            for s in (-1,1):
                self.box(0,1.11,0,1.57,.022,.021,steel,.084*s)
                self.box(0,.751,0,.039,.055,.26,alloy)
                self.bank(0,.44,.898,.009,.116,s*.085,gold)
                self.bank(0,.95,1.52,.009,.127,s*.085)
                self.box(0,1.72,0,.51,.009,.013,pale,.084*s)
                self.box(0,1.975,0,.009,.007,.01,red,.084*s,1.6)
            return
        seraphim=key=='seraphim'
        self.stripe='dcb061' if seraphim else 'e2a636'
        self.skin='a0a8a6'
        self.spar(-1.28,1.13,.023 if seraphim else .034)
        self.core(.092,.56)
        for k,y in enumerate((-.454,-.055,.436) if seraphim else (-.473,-.023,.418)):
            r=(.293,.341,.296)[k] if seraphim else .4
            self.wheel(r,y,.032 if seraphim else .055,3 if seraphim else 4,k*.56+.44)
            self.drum(.082,y,.064,alloy)
            if not seraphim:self.hoop(r-.034,y,.011,.037,dark)
        if seraphim:
            self.wheel(.155,-.782,.016,3,.24)
            self.drum(.058,.68,.078,self.skin)
        for j in range(4):
            a=j*pi/2
            length=.68 if seraphim else 1.2
            with self.frame(at(a,.134,.004),1,rot(a)@roll(pi/2)):
                self.bank(0,-length*.5,length*.5,0,.085,0,gold)
                for s in (-1,1):
                    self.box(0,0,-.038,length*.92,.041,.025,alloy,s*.045)
                    self.box(0,0,.039,length*.95,.023,.018,steel,s*.049)
            for y in (-.16,.17):
                self.box(a,.097,y,.121,.085,.091,steel)
                self.berth(a,.172,y,.65 if seraphim else .86)
                if not seraphim:self.pad(a,.235,y-.052,.232,.133)
        if seraphim:
            # Infrastructure between the rails breaks up the broad axial panels.
            for j in range(4):
                a=j*pi/2
                for s in (-1,1):
                    self.box(a,.163,.004,.009,.613,.009,dark,s*.04)
                    for k in range(15):
                        h=-.289+k*.041
                        self.box(a,.166,h,.009,.033,.028,self.r.choice(self.metals),s*.026)
                        self.box(a,.172,h,.004,.015,.006,white if k%5 else amber,s*.028,1.26 if k%3 else .62)
                self.beam(at(a,.137,.335),at(a,.038,.547),.012,steel)
                self.beam(at(a,.137,-.324),at(a,.038,-.581),.012,alloy)
            for a in (0,pi):
                self.yard(a,.013,.119,-1.105,.45,.057)
                self.box(a,.022,.918,.054,.192,.066,steel)
                for k in range(4):
                    self.box(a,.055,.847+k*.047,.018,.031,.061,self.r.choice(self.metals))
                    self.box(a,.067,.846+k*.047,.003,.006,.031,self.window,lit=1.18)
            self.beacon(0,0,-1.21,-1,.22)
        else:
            self.drum(.064,-.912,.35,steel)
            self.drum(.085,-1.044,.083,dark)
            for i in range(5):
                a=i*tau/5
                with self.frame(at(a,.071,-.905),1,rot(a)):
                    self.drum(.032,0,.33,alloy,16)
                    self.drum(.028,-.169,.019,void,16)
                    self.drum(.036,.086,.024,gold,16)
            self.array(.08,.019,1.083,.21,5)
            self.array(pi+.08,.019,1.083,.21,5)
            self.beacon(0,0,1.09,1,.171)

    def express(self,key):
        self.skin='93a1a7'
        # Four distinct axial arrangements. The position of the wheel group is intentional.
        size,levels,span,thickness={
            'modern_express':(.264,[.653],(-1.26,.97),.031),
            'shallow_fields':(.252,[.256,.554,.843],(-1.42,1.06),.026),
            'thundering_express':(.293,[.146,.486],(-1.23,.984),.036),
            'endless_odyssey':(.284,[.328],(-1.02,.937),.03)}[key]
        self.spar(*span,.015 if key!='thundering_express' else .02)
        for j,y in enumerate(levels):
            self.wheel(size,y,thickness,3 if key!='endless_odyssey' else 2,.19+j*.95)
            self.drum(.052,y,.067,self.skin)
        self.beacon(0,0,span[0],-1,.131)
        self.beacon(0,0,span[1],1,.092)
        if key=='shallow_fields':
            for j in range(3):
                a=j*tau/3
                self.box(a,.082,.546,.026,.67,.024,alloy)
                self.box(a,.08,.546,.019,.662,.029,self.stripe)
                self.berth(a,.062,.675,.48)
            self.drum(.058,.42,.325,self.skin)
            with self.frame((0,-.552,0),1,roll(pi/2)):
                self.girder(0,-.58,.63,0,.055,24)
            return
        with self.frame((0,-.41,0),1,roll(pi/2)):
            self.yard(0,-.39,.36,0,.86,.078)
            if key=='endless_odyssey':
                self.pad(pi,.24,0,.66,.194,'bd7940')
                self.berth(pi,.058,.038,.92)
                self.beacon(0,-.22,0,-1,.28)
            else:
                w=.071 if key=='thundering_express' else .044
                for s in (-1,1):
                    self.bank(0,-.364,.358,0,w,s*w*.64)
                    self.box(0,-.23,-.042,.407,.053,.053,steel,.032*s)
        for a in (0,pi):
            self.berth(a,.054,-.078,.72)
            if key=='thundering_express':self.array(a,0,.894,.182,5)
            elif key=='endless_odyssey':
                for i in (-1,0,1):self.bank(a,.025,.226,.821+i*.036,.029,paint='34465d')
            else:
                self.girder(a,.034,.278,.776,.034,6)
                self.box(a,.224,.748,.045,.17,.047,steel)
                self.beacon(a,.222,.81,1,.113)
        if key=='modern_express':
            self.hoop(.214,.694,.022,.038,steel,-1,2.2)
            for i in (-1,1):self.box(0,.03*i,-.811,.012,.869,.012,alloy)
            self.drum(.078,.059,.221,steel)
        if key=='thundering_express':self.rack(-1.088,4,.064)

    def lagrange(self,key):
        if key=='green_glade':
            self.stripe='aa7846'
            for i in range(4):self.skirt(.612,0,.184,i*pi/2+.009,(i+1)*pi/2-.009,12,hangars=2)
            self.hoop(.459,-.069,.066,.041,steel)
            for a,end in ((pi,1.59),(0,1.33)):
                self.yard(a,.549,end,0,.36,.068)
                self.box(a,end,0,.043,.055,.271,dark)
                self.array(a,end-.095,0,.146,5)
                self.bank(a,.639,1.01,0,.038)
            return
        self.spar(-.48,.428,.024)
        self.core(.062,.299)
        if key=='wide_forest':
            self.halfplates(.454,.308,.28,.08)
            for a in (0,pi):
                self.yard(a,.018,1.2,-.081,1.21,.167)
                self.array(a,.74,-.078,.183,5)
            for j in range(3):self.drum(.087-j*.011,-.313-.069*j,.033,alloy)
            self.beacon(0,0,-.46,-1,.26)
        elif key=='lively_pathway':
            self.halfplates(.464,.27,.39,.21,.15)
            self.rack(.025,3,.058,.34)
            for j in range(4):
                a=j*pi/2+.08
                self.yard(a,.021,1.098-j*.086,-.156,.91,.124)
                self.beam(at(a,.068,.02),at(a,.48,-.156),.008,alloy)
                self.berth(a,.51,-.168,.58)
        elif key=='faint_glen':
            self.wheel(.361,-.112,.035,4,.5)
            self.yard(pi,.022,1.969,.109,.82,.133)
            self.yard(0,.022,.599,.109,.97,.129)
            self.bank(pi,.082,.62,.119,.083)
            self.beacon(0,0,-.471,-1,.264)
            for a in (0,pi):self.array(a,.006,-.453,.154,4)
            self.girder(pi,1.025,1.847,.109,.119,12)
        elif key=='yellow_core':
            self.halfplates(.319,.244,.115,.33,.118)
            self.wheel(.221,-.184,.032,3)
            self.drum(.161,-.253,.083,dark)
            self.comb(0,.039,1.137)
            self.yard(pi,.035,.739,.039,1.36)
            self.yard(-1.51,.034,.683,.015,.9)
            self.beacon(0,0,-.479,-1,.404)
        elif key in ('ambitious_dream','beautiful_glen'):
            if key=='ambitious_dream':
                self.skirt(.486,.138,.154,.067,3.11,18,hangars=3)
                self.girder(1.57,.019,.427,.136)
                self.hoop(.386,.12,.049,.032,steel,-.33,3.58)
            else:
                self.halfplates(.347,.281,.52,.13,.123)
                self.drum(.142,.008,.053,alloy)
                self.prow(0,.326,.202,.073)
                with self.frame((0,-.054,0),.8,roll(pi)):self.prow(.43,.02,.593,.069)
            for j in range(4):
                a=j*pi/2-.048
                h=-.055 if key=='ambitious_dream' else .052
                self.yard(a,.034,1.158-.056*j,h,.61,.067)
                self.girder(a,.157,.752,h,.057,13)
                self.berth(a,.76 if key=='ambitious_dream' else .934,h,.61)
            self.beacon(0,0,-.469,-1,.278)
        elif key=='faithful_dream':
            self.skirt(.676,.041,.194,-3.57,.484,31,hangars=4)
            for i in (-2.76,-1.58,-.38):
                self.yard(i,.029,.923,.032,.87,.081)
                self.berth(i,.71,.034,.64)
            self.girder(1.57,.028,.419,.048)
            with self.frame((0,.062,-.407)):
                for a in (0,pi):self.yard(a,.006,1.176,.013,1.84,.187)
            self.beacon(0,0,.423,1,.137)
        elif key=='melodic_fields':
            self.halfplates(.54,-.008,.36,.396,.165)
            self.wheel(.374,.091,.023,3)
            self.prow(.33,.092,.492)
            with self.frame(matrix=roll(pi)):self.prow(.33,.083,.522)
            self.comb(0,0,.752)
            self.girder(pi,0,.851,0)
            with self.frame((-.86,0,0),1,roll(pi/2)):
                self.spar(-.17,.236,.017)
                for h in (-.061,.12):self.wheel(.173,h,.021,3)
        elif key=='high_course':
            self.halfplates(.439,0,.366,-.25,.161)
            self.wheel(.396,.227,.028,3)
            self.yard(0,.028,.95,-.028)
            self.pad(0,.694,.014,.614,.236,'367fc8')
            self.berth(0,.449,.047,.863)
            self.beacon(0,0,.418,1,.211)
            with self.frame(matrix=roll(pi)):self.prow(.31,.045,.659,.104)
        elif key in ('shallow_frontier','red_crossroads'):
            dual=key=='red_crossroads'
            self.stripe='e58234'
            self.blade(pi,.196,.359,.088)
            self.blade(0,.136,.664,.088)
            self.wheel(.328,.046,.042,4)
            if dual:
                self.halfplates(.365,-.123,.23,.18,.128)
                self.rack(-.515,4,.087)
                self.beacon(0,0,-.514,-1,.289)
            else:
                self.drum(.112,-.114,.109,dark)
                self.berth(-1.64,.071,-.139)
                self.yard(-1.014,.011,.613,-.146,.83,.146)
            for a in (0,pi):
                self.yard(a,0,1.026 if a==0 else .688,-.083,1.11,.099)
                self.berth(a,.431,-.083,.733)
        elif key=='long_forest':
            self.halfplates(.576,-.101,.208,-.17,.17)
            self.halfplates(.458,.158,.47,-.17,.119)
            self.rack(.279,5,.09)
            for a in (0,pi):self.yard(a,0,.936,0,1.46,.131)
            self.beacon(0,0,-.459,-1,.236)
        elif key=='modern_icarus':
            self.halfplates(.326,.249,.13,.23,.124)
            self.wheel(.255,.343,.023)
            for a in (0,pi):
                self.yard(a,.021,.705,.236,.75,.101)
                self.yard(a,.021,1.054,-.31,1.56,.187)
                for i in range(4):
                    with self.frame(at(a,.321+i*.16,-.305),.72):self.rack(-.162,2,.073)
            self.rack(-.62,3,.078)
            self.beacon(0,0,-.591,-1,.196)
        else:raise ValueError(key)

    def special(self,key):
        if key=='jericho':
            self.skin='667375'
            self.stripe='9e4233'
            self.box(0,-.11,0,1.024,.109,.543,dark)
            for side in (-1,1):
                with self.frame((0,0,.246*side)):
                    self.fairing(0,0,0,[(-.668,-.036),(-.529,-.113),(.29,-.113),(.412,-.05),
                                      (.412,.047),(.31,.114),(-.493,.081)],.169,self.skin)
                    self.pad(0,-.092,.093,.685,.174)
                    self.girder(0,.258,1.357,0,.064,21)
                    self.bank(0,.281,1.31,.012,.134,paint=steel)
                    self.bank(pi,.564,.983,.012,.096,paint=dark)
                    for i in range(10):
                        x=.356+i*.102
                        self.box(0,x,.028,.078,.054,.164,self.r.choice(self.metals))
                        self.box(0,x,.032,.052,.007,.171,white,lit=.71)
                        self.box(0,x,.058,.037,.019,.06,self.stripe if i in (1,8) else steel)
                    self.beacon(0,1.326,.022,1,.054)
                    self.berth(-side*pi/2,.097,-.012,.722)
                    for i in (0,2):
                        self.box(0,.206-i*.264,-.094,.173,.116,.188,steel)
            for j in range(7):self.box(0,-.53+j*.122,.047,.113,.068,.325,self.r.choice(self.metals))
            with self.frame((-.36,.115,-.103),.74):
                self.core(.097,.29)
                self.box(0,0,.166,.114,.071,.168,alloy)
                for i in range(-2,3):self.beacon(0,i*.024,.178,1,self.r.uniform(.089,.197))
            return
        if key=='gundo':
            self.skin='908877'
            self.stripe='d79b50'
            self.spar(-.781,.652,.046)
            self.core(.114,.558)
            self.drum(.102,.384,.211,alloy)
            for i in range(7):
                a=tau*i/7
                self.box(a,.094,.311,.067,.35,.042,self.r.choice(self.metals))
                self.box(a,.138,.407,.064,.068,.059,alloy)
            for a,b in [(-3.18,-.24),(.08,1.47),(2.09,2.81)]:
                self.hoop(.718,.07,.088,.103,steel,a,b)
                self.hoop(.747,.124,.022,.022,alloy,a,b)
                self.hoop(.672,.042,.025,.017,dark,a,b)
                n=round((b-a)*8)
                for i in range(n):
                    m=a+(b-a)*(i+.5)/n
                    self.box(m,.707,.111,.087,.046,.079,self.r.choice(self.metals))
                    self.box(m,.762,.073,.012,.052,.071,self.skin)
                    self.box(m,.768,.073,.003,.012,.055,dark)
                self.girder(a+.261,.069,.699,.068,.042,15)
            for a in (0,pi):
                self.girder(a,.01,.572,-.47,.041,11)
                for j in range(2):
                    with self.frame(at(a,0,-.493+j*.158),1,rot(a)@rot(.23)@roll(.025)@np.array([[1,0,0],[0,0,1],[0,-1,0]])):
                        self.bank(0,.049,.539,0,.139,paint='d2a156')
                        for z in (-.021,.021):
                            self.box(0,.291,z,.469,.005,.12,'bd9345')
                            for k in range(9):self.box(0,.073+k*.053,z*1.13,.003,.003,.12,dark)
            # Detached cargo containers, dark hull lights and ring debris.
            for j in range(6):
                a=j*1.21
                with self.frame(at(a,.534,self.r.uniform(-.33,.509)),1,rot(a)@roll(.23+j*.21)):
                    self.drum(.041,0,.201,self.skin,12)
                    for y in (-.068,.068):self.drum(.045,y,.024,alloy,12)
            self.debris(13,.67,.917,.025)
            return
        if key=='hathor':
            self.skin='746a5d'
            self.stripe='ba6b33'
            self.spar(-.675,.86,.035)
            self.wheel(.572,.24,.062,3,.52,'605848')
            self.hoop(.519,.243,.013,.023,alloy)
            self.drum(.101,.261,.154,steel)
            self.drum(.062,.501,.136,self.skin)
            self.beacon(0,0,.843,1,.261)
            with self.frame((0,-.231,0)):
                self.core(.171,.408)
                for i in range(6):
                    a=i*tau/6
                    self.yard(a,.101,.286,-.014,1.31,.142)
                    self.box(a,.165,.022,.051,.267,.092,self.skin)
                    self.berth(a,.271,.046,.54)
                    self.beam(at(a,.109,.17),at(a,.258,-.068),.018,alloy)
            self.drum(.099,-.516,.136,self.skin)
            self.drum(.074,-.672,.221,dark)
            for j in range(4):
                self.drum(.104-j*.012,-.598-.063*j,.029,alloy)
            self.drum(.049,-.81,.021,void)
            self.hoop(.035,-.82,.009,.006,amber,res=36,lit=.48)
            return
        self.stripe='718d98'
        self.skin='b1bbc1'
        self.spar(-.856,.653,.019)
        self.drum(.054,-.583,.388,alloy)
        self.drum(.051,.427,.233,pale)
        self.drum(.08,.312,.095,steel)
        with self.frame((0,.115,0),.72):self.core(.138,.421)
        for i in range(5):
            a=tau*i/5
            self.girder(a,.038,.347,.101,.039,8)
            self.berth(a,.279,.106,.55)
            self.box(a,.214,.131,.177,.013,.064,pale)
            self.beacon(a,.279,.113,1,.061)
        self.wheel(.244,.089,.026,0)
        self.beacon(0,0,-.851,-1,.144)
        self.beacon(0,0,.629,1,.298)
        for j,y in enumerate((-.51,-.316,-.228,.245,.372,.498)):
            a=j*2.83
            self.drum(.069,y,.038,pale)
            with self.frame(at(a,.088,y),1,rot(a)@roll(-1.21)):
                self.drum(.049,0,.029,steel,24)
                self.arc([(.002,.017),(.058,.031),(.058,.04),(.002,.024)],0,tau,pale,24)
                self.beacon(0,0,.021,1,.053)
        for a in (0,pi):self.array(a,.014,-.301,.184,5)

    def gateway(self,key):
        self.stripe='bd873b' if key!='pyro_st' else '7097b0'
        if key in ('stanton_py','nyx_py'):
            self.skin='73604c'
            self.stripe='b56739'
            self.frontier(key)
            return
        self.spar(-.862,.826,.02)
        if key in ('stanton_nx','pyro_nx','nyx_st'):
            old=key=='nyx_st'
            y=.279 if old else -.408
            sign=-1 if old else 1
            if old:
                self.halfplates(.395,.241,.39,.08,.128)
                self.rack(.491,4,.061)
            else:
                self.wheel(.424,-.152,.028,3)
                for a in (0,pi):self.skirt(.447,-.156,.113,a+.14,a+3.02,14,hangars=1)
            with self.frame((0,.358*sign,0)):
                for h in (-.151,.151):self.wheel(.29 if old else .157,h,.03,4)
                self.drum(.069,0,.554,self.skin)
                for j in range(4):
                    with self.frame(at(j*pi/2,.086,0),1,rot(j*pi/2)@roll(pi/2)):
                        self.bank(0,-.265,.266,0,.096,paint=gold)
                        self.box(0,0,-.023,.475,.014,.081,'be913c')
                        for i in range(-3,4):self.box(0,.071*i,-.032,.012,.006,.083,steel)
            for a in (0,pi):
                arm=.896 if old else .83
                self.yard(a,.016,arm,y,1.13,.128)
                self.array(a,arm-.181 if key!='pyro_nx' else .22,y,.182,6)
                self.box(a,.093,-.707*sign,.177,.023,.032,steel)
                self.box(a,.132,-.722*sign,.109,.029,.026,alloy,incline=.34)
            if not old:self.drum(.056,-.612,.091,dark)
            self.beacon(0,0,.807,1,.145)
        elif key=='pyro_st':
            self.wheel(.317,.124,.029,3)
            self.halfplates(.316,.097,.39,0,.114)
            self.prow(.093,.166,.466)
            with self.frame(matrix=roll(pi)):self.prow(.236,.211,.66)
            for a,r in ((pi-.36,.852),(.219,1.017),(-1.088,.694)):
                self.yard(a,.032,r,.041,.94,.108)
                with self.frame(at(a,r,.041),.66,rot(a)):
                    self.spar(-.47,.428,.022)
                    self.wheel(.134,.077,.022,3)
                    self.berth(-1.37,.117,.046,.628)
                    self.beacon(0,0,.419,1,.153)
                for s in (-1,1):
                    self.beam(at(a,.146,.16*s),at(a,r,.041,s*.031),.007,steel)
                    self.beam(at(a,.07,.28*s),at(a,r,.041),.003,alloy)
        elif key=='terra':
            self.halfplates(.534,.063,.109,0,.135)
            self.wheel(.427,.033,.021,0)
            self.drum(.041,.301,.189,self.skin)
            self.yard(pi,.046,1.26,0,.42,.078)
            self.bank(pi,.426,.983,0,.095)
            self.yard(0,.03,1.473,.008,1.44,.19)
            for j in range(5):
                x=.584+.16*j
                self.box(0,x,-.123,.052,.242,.063,steel)
                self.beacon(0,x,-.217,-1,.148)
                self.berth(0,x,-.192,.59)
            self.beam([.041,.045,0],[1.622,-.333,.092],.012,steel)
            for a in (0,pi):self.array(a,.021,-.317,.19,5)
        else:raise ValueError(key)

    def debris(self,count,r0,r1,size):
        for i in range(count):
            a=i*2.399
            s=self.r.uniform(.25,1.41)*size
            self.asteroid([s*1.17,s*self.r.uniform(.61,1.418),s*.896],
                          at(a,self.r.uniform(r0,r1),self.r.uniform(-.46,.41)),14)

    def dockline(self,a,end,y,width=.142,drops=6,exposed=False):
        """Pyro loading lane with staggered cantilevers and suspended service trusses."""
        self.yard(a,.068,end,y,.87,.111)
        for s in (-1,1):
            span=end*self.r.uniform(.72,.99)
            t=s*width*.41
            self.box(a,span*.54,y-.021,span,.052,.021,self.skin,t)
            for j in range(6):
                d=span/6
                x=(j+.781)*d
                self.box(a,x,y+.019,d*.95,.016,width*.198,self.r.choice(self.metals),t)
                self.box(a,x,y+.028,d*.819,.006,.009,dark if j%3 else self.stripe,t)
                self.box(a,x,y-.039,.017,.012,width*.49,dark,t*.6)
                self.box(a,x,y+.032,.012,.004,.004,amber,t,1.32)
            self.box(a,span,y,.041,.066,.055,rust,t)
            self.box(a,span+.137,y,.276,.009,.008,alloy,t)
        if not exposed:
            self.bank(a,.252,.94*end,y+.024,width*.58,paint=self.stripe)
            self.berth(a,end-.208,y-.052,.76)
        for j in range(drops):
            x=(.316+.671*j/drops)*end
            h=self.r.uniform(.081,.31)
            with self.frame(at(a,x,y-.012,(-1)**j*width*.405),1,rot(a)@roll(-pi/2)):
                self.girder(0,0,h,0,.024,5)
                self.box(0,h*.38,0,h*.37,.038,.031,self.r.choice(self.metals))
                self.box(0,h*.49,0,.029,.042,.034,rust)
                self.box(0,h+.042,0,.107,.008,.007,steel)
                self.box(0,h+.09,0,.006,.006,.006,red,lit=1.7)

    def refinery(self,r=.38,opening=.54,y=0,angle=.2):
        with self.frame((0,y,0),1,rot(angle)):
            lo,hi=opening*.5,tau-opening*.5
            self.drum(r*.68,-.026,.084,dark)
            self.drum(r*.49,.025,.058,self.skin)
            self.drum(r*.39,.049,.023,rust)
            self.drum(r*.33,.064,.018,'4d3d34')
            # Flat oxided metal deck over a recessed, illuminated service trench.
            self.hoop(r*.78,-.021,r*.36,.089,dark,lo,hi,res=112)
            self.hoop(r*.951,-.018,.013,.013,'ff6a20',lo,hi,res=112,lit=.78)
            self.hoop(r*.72,.012,r*.33,.028,self.stripe,lo,hi,res=112)
            self.hoop(r*.864,.021,.012,.023,rust,lo,hi,res=112)
            n=30
            for j in range(n):
                a=lo+j*(hi-lo)/n
                u=(hi-lo)/n
                self.hoop(r*.821,.031,r*.351,.019,self.r.choice(self.metals),a+.004,a+u-.004,res=106)
                self.box(a,r*.83,.027,.385*r,.029,.009,dark)
                self.box(a,r*.64,.041,.025,.006,r*u*.56,self.stripe)
                self.box(a,r*.98,-.043,.067,.03,r*u*.779,self.r.choice(self.metals))
                self.box(a,r*.965,-.017,.013,.008,.011,amber,lit=1.44)
                if j%4==1:
                    self.box(a,r*.86,-.064,.054,.099,.043,steel)
                    self.beacon(a,r*.92,.025,1,self.r.uniform(.071,.147))
            for j in range(9):
                a=j*tau/9
                self.box(a,r*.412,-.026,r*.571,.089,.057,self.skin)
                self.box(a,r*.481,.062,.074,.022,.017,self.r.choice(self.metals))
                for i in range(5):
                    self.box(a,r*.47+.012*i,.077,.006,.006,.016,amber,lit=.83 if i%2 else 0)

    def frontier(self,key):
        self.metals=['795548','734736','71574b','50443f','635951','805d4e','9c7357']
        self.skin='705641'
        self.stripe='cc6329'
        self.window='ff9642'
        # Hub radius, open sector, major axis, adjacent arm lengths, dorsal towers.
        profiles={
            'checkmate':(.433,.52,.21,[1.042,.739,.656,.857],6),
            'orbituary':(.303,.98,.04,[1.312,1.192,1.328,.92,.696],4),
            'starlight':(.439,.29,pi,[.881,.524,.568],1),
            'patch':(.34,.42,pi,[1.273,.894,1.13,.837],3),
            'rods':(.415,.91,2.79,[.803,.692,.714],2),
            'rats':(.405,1.18,pi,[1.22,.612,.711],2),
            'endgame':(.244,1.62,.03,[1.289,.619,1.032,.479],1),
            'dudley':(.384,1.07,.18,[1.072,.778,.65],2),
            'megumi':(.393,1.5,pi-.18,[.748,1.123],1),
            'ruin':(.287,.912,.15,[1.576,1.05,1.16],4),
            'gaslight':(.215,1.65,0,[1.19,1.125],0),
            'farstat':(.426,1.26,.31,[1.173,.872,.997,.697],1),
            'stanton_py':(.505,1.59,0,[.974,.772,.915],3),
            'nyx_py':(.267,1.277,.25,[1.166,.893,1.307,.986],2)}
        r,opening,start,arms,towers=profiles[key]
        self.refinery(r,opening,.006,start)
        with self.frame((0,-.09,0),.62):self.core(.164,.36)
        for j,end in enumerate(arms):
            a=start+j*tau/len(arms)+(.18*sin(j*4.5) if len(arms)>2 else 0)
            y=(-.055 if j%2 else .006)
            if key in ('orbituary','nyx_py') or (key in ('patch','ruin','stanton_py') and j):
                self.yard(a,.042,end,y,1.65,.21)
                self.beam(at(a,.09,-.13),at(a,end*.7,y),.009,alloy)
                self.beam(at(a,.159,.119),at(a,end*.61,y),.006,rust)
                self.berth(a,end*.59,y,.614)
                with self.frame(at(a,end*.85,y),.64,rot(a)):
                    self.yard(1.25,.001,.286,0,.82,.088)
                    self.beacon(0,0,0,-1,.174)
            elif j==0 or key in ('endgame','gaslight','farstat'):
                self.dockline(a,end,y,.211 if key in ('ruin','patch','rats') else .153,8 if key in ('farstat','gaslight') else 5,key=='farstat')
                if key=='farstat':
                    self.beam(at(a,.247,.023),at(a,end,.183),.029,self.skin)
                    self.beam(at(a,.25,.016),at(a,end,.182,.072),.015,rust)
                    self.beam(at(a,end,.176),at(a,end-.073,y),.02,alloy)
            else:
                self.yard(a,.08,end,y,1.19,.143)
                self.pad(a,end*.726,y+.021,.285,.142)
                self.berth(a,end*.52,y+.032,.728)
        for j in range(towers):
            a=j*2.4+1.71
            h=self.r.uniform(.123,.386)
            with self.frame(at(a,r*.617,.032),1,rot(a)):
                self.spar(0,h,.017)
                self.beacon(0,0,h,1,.116)
                for side in (0,pi):self.box(side,.033,.091,.055,.168,.048,self.r.choice(self.metals))
        if key in ('rats','megumi','dudley','rods','stanton_py'):
            # Auxiliary apron mounted below and to one side of the central deck.
            with self.frame(at(-1.302,r*.73,-.097),.739,rot(-1.55)):
                self.refinery(.35,1.031,0,.61)
                self.berth(-.07,.318,.01,.78)
            self.dockline(start+.367,arms[0]*.853,-.089,.089,4,True)
        if key in ('patch','ruin','gaslight','farstat','endgame'):
            for a in (start,start+pi):
                with self.frame(at(a,.545,-.093),1,rot(a)):
                    self.girder(-pi/2,.01,.284,0,.037,6)
                    self.box(0,0,0,.213,.027,.1,self.skin,.171)
                    self.berth(-pi/2,.243,0,.64)
                    self.beam([.096,.072,0],[.042,.031,.206],.016,alloy)
                    self.beacon(0,.014,0,-1,.307)
        if key in ('ruin','orbituary','nyx_py','patch','stanton_py'):
            self.debris(22,.64,1.17,.049 if key=='ruin' else .029)
            if key=='ruin':
                self.dockline(start+.21,1.043,-.083,.169,7,True)
                # An incomplete salvage loop on the fringe of the debris field.
                with self.frame((-.69,-.196,.461),.53,roll(-.592)):
                    self.hoop(.34,0,.088,.051,self.skin,-2.35,2.11)
                    self.hoop(.291,0,.022,.041,rust,-2.49,2.22)
                    self.yard(pi,.021,.289,0)
                    self.beam([.01,0,0],[.416,.102,.03],.028,steel)
        if key=='checkmate':
            self.dockline(-2.47,.844,.011,.206,6)
            self.hoop(.397,.044,.008,.008,amber,1.15,5.17,lit=.79)
            self.refinery(.365,.8,-.164,pi)
            for x in (-.128,.106,.16):self.towers(x,.043,-.073,.235)
        elif key=='orbituary':
            self.dockline(3.56,1.348,.027,.163,5)
            self.bank(3.56,.331,.836,.071,.126,paint=rust)
        elif key=='megumi':
            self.pad(2.21,.439,.022,.417,.184)
            self.girder(2.21,0,.412,.02)
            self.beam(at(.136,.271,-.038),at(.136,1.433,-.038),.012,dark)
        elif key=='dudley':
            self.dockline(-.823,.769,-.125,.189,3,True)
            self.hoop(.427,.056,.052,.015,self.skin,.236,2.74)

    def crag(self,pos,scale,res=76,facets=6):
        """Broken cliff with slanted strata and irregular buttresses."""
        with self.frame(pos):
            start=len(self.parts)
            self.asteroid(scale,[0,0,0],res)
            for j in range(facets):
                a=j*2.399
                h=self.r.uniform(-.46,.53)
                s=self.r.uniform(.211,.372)
                self.asteroid(np.array(scale)*[s*.91,s*1.54,s],
                              np.array(scale)*[cos(a)*.743,h,sin(a)*.798],32)
            for i in range(start,len(self.parts)):
                p,n,c,e,ix=self.parts[i]
                # Fracture planes across the whole rock mass. Recompute vertex normals
                # after shearing so highlights follow the new cliffs and ledges.
                u=p/scale
                for v,d in [((.48,.64,.63),.81),((-.18,.92,.29),.79),
                            ((-.94,-.25,.19),.87),((.68,-.71,.19),.91),
                            ((.41,-.32,-.85),.84),((-.16,-.83,-.52),.91)]:
                    u-=np.maximum(0,u@v-d)[:,None]*np.array(v)*.919
                strata=u[:,1]+.34*u[:,0]-.11*u[:,2]
                u[:,1]+=.032*np.sin(strata*16)+.013*np.sin(strata*35)
                u[:,0]-=.158*u[:,1]
                p=u*np.array(scale)
                tri=ix.reshape(-1,3)
                a,b,d=p[tri].transpose(1,0,2)
                face=np.cross(b-a,d-a)
                sm=np.zeros_like(p)
                for col in tri.T:np.add.at(sm,col,face)
                n=sm/np.maximum(np.linalg.norm(sm,axis=1,keepdims=True),1e-9)
                n[np.linalg.norm(n,axis=1)<.8]=[0,1,0]
                # Bias ochre source stone toward the cold grey-blue of the Keeger Belt.
                base=np.array([.68,.755,.87]) if self.site['system']=='Nyx' else np.array([.679,.73,.814])
                if self.site['name']=='Levski':base=np.array([.931,1.021,1.117])
                if self.site['system']=='Pyro':base=np.array([.763,.696,.562])
                lines=np.cos((p[:,1]+p[:,0]*.388+p[:,2]*.241)*74)
                self.parts[i]=(p,n,c*(.934+.126*lines[:,None])*base,e-1,ix)

    def towers(self,x,y,z,height=.31):
        with self.frame((x,y,z),height/.31):
            self.drum(.059,.085,.176,dark,10)
            self.drum(.045,.188,.083,self.skin,10)
            for j in range(5):
                a=j*tau/5
                self.box(a,.051,.073,.044,.147,.041,steel)
                self.box(a,.058,.154,.023,.078,.019,alloy)
                self.box(a,.063,.128,.015,.003,.019,'66f5ce',lit=1.6)
                self.box(a,.026,.225,.024,.087,.029,dark)
                self.beacon(a,.036,.218,1,self.r.uniform(.041,.141))
            for j in range(4):
                self.hoop(.056,.119+j*.029,.008,.006,'5ccea8' if j==2 else alloy,res=12,lit=.81 if j==2 else 0)
            self.drum(.013,.263,.182,dark,12)
            self.beacon(0,0,.347,1,.129)

    def cuttings(self):
        # A continuous ring of terrain leaves a real central void for the shaft at Levski.
        rng=np.random.default_rng(711)
        ang=np.arange(256)*tau/256
        x,z=np.cos(ang),-np.sin(ang)
        edge=1+.069*np.cos(ang*7)+.052*np.sin(ang*4)+.03*np.cos(ang*15)
        rows=[]
        for u in np.linspace(0,1,53):
            r=.227+u*.82*edge
            h=.038*np.sin(ang*7+r*9)+.031*np.cos(ang*11-3*r)
            h=h+.022*np.cos(ang*31+9*r)+rng.normal(0,.012,len(x))
            heights=(.148*np.sin(r*2.82)+.137*(-z)+.041*np.cos(ang*3))*u-.053+h*min(1,u*6)
            heights=np.where((abs(x*r)<.29)&(z>0),-.061+.24*h,heights)
            rows.append(np.stack([x*r,heights,z*r],axis=-1))
        for i in range(1,10):
            rows.append(rows[52]*[1-i*.061,1-i*.098,1-i*.061]+[0,-i*.033,0])
        rows.append(np.stack([.002*x,-.307+0*z,.002*z],-1))
        p=np.array(rows)
        n=np.cross(np.gradient(p,axis=0),np.roll(p,-1,axis=1)-np.roll(p,1,axis=1))
        n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-7)
        ix=np.arange(len(rows)*len(x)).reshape(p.shape[:2])
        a,b=ix[:-1],ix[1:]
        c,d=np.roll(a,-1,axis=1),np.roll(b,-1,axis=1)
        idx=np.stack([a,b,c,c,b,d],-1).reshape(-1)
        colors=np.clip(np.array([83,91,103])*(1+rng.normal(0,.108,(p.size//3,1))),10,178)
        self.parts.append((p.reshape(-1,3),n.reshape(-1,3),colors,np.full(p.size//3,-2.),idx))
        self.hoop(.226,-.138,.025,.296,dark)
        self.drum(.219,-.263,.038,void)
        for j in range(6):
            self.hoop(.212,-.237+j*.045,.026,.009,steel,res=86)
        for i in range(38):
            a=i*tau/38
            self.box(a,.211,-.131,.011,.268,.006,steel)
            self.box(a,.203,-.019,.009,.006,.02,amber,lit=1.1)
            if i%3:self.box(a,.254,-.019,.07,.035,.043,self.r.choice(self.metals))
        self.hoop(.24,.013,.033,.015,alloy,res=88)
        self.hoop(.257,.015,.005,.007,self.stripe)
        for i in range(7):
            a=i*.531-.16
            r=self.r.uniform(.52,.845)
            self.crag(at(a,r,.031),[.18,self.r.uniform(.07,.147),.125],42,2)
        for a in (1.18,2.84,-2.54):
            self.girder(a,.231,.559,.034,.029,9)
            self.box(a,.514,.043,.147,.061,.106,dark)
            self.box(a,.514,.078,.14,.019,.098,self.skin)
            self.beacon(a,.471,.083,1,.146)
            for k in range(8):
                self.box(a,.463+k*.015,.091,.011,.014,.064,alloy)
                self.box(a,.466+k*.015,.1,.005,.003,.011,amber,lit=1.1)
        for j in (-1,1):
            with self.frame((j*.19,.012,.537)):
                self.pad(pi/2,0,0,.593,.269)
                self.berth(-pi/2,-.211,.043,.97)
                self.girder(-pi/2,-.225,.328,-.041,.055)
                self.towers(j*.118,.011,-.211,.11)
        self.dockline(.082,.756,0,.079,2,True)
        self.girder(-1.56,.189,.95,-.033,.042,12)
        for j in range(29):
            a=self.r.uniform(-2.96,-.102)
            r=self.r.uniform(.303,.511)
            h=self.r.uniform(.019,.059)
            self.box(a,r,-.018,.118,h+.034,.04,steel)
            self.box(a,r,h*.51,.107,.016,.034,self.r.choice(self.metals))
            self.box(a,r,h*.51+.011,.033,.006,.009,amber,lit=1.1)

    def settlement(self,key):
        self.stripe='cb8a39'
        if key=='levski':
            self.cuttings()
            return
        if key in ('kinga','dasi','selo'):
            self.skin='4a5c5b'
            self.stripe='669b8a'
            self.crag((0,-.207,-.122),[.841,.274,.607],112,9)
            for j in (-1,1):
                self.crag((.495*j,-.114,.238),[.258,.229,.342],54,4)
            self.pad(-pi/2,.064,.153,.866,.824,'7d9677')
            self.box(0,0,.066,.792,.155,.831,dark)
            self.box(0,0,.074,.526,.084,.962,steel)
            self.box(0,0,.092,.471,.044,.968,void)
            for j in range(18):
                x=(j-8.5)*.046
                self.box(0,x,.023,.038,.163,.042,self.r.choice(self.metals),.462)
                self.box(0,x,.078,.029,.009,.023,cyan if j%4 else amber,.483,.69)
            self.box(0,0,.174,.068,.007,.543,steel,.033)
            for z in (-.174,.12):
                with self.frame((0,.177,z)):
                    self.hoop(.117,0,.003,.002,'aabda2',res=36)
            for j in (-1,1):
                self.crag((.503*j,-.185,-.19),[.326,.297,.437],54,3)
                self.girder(-pi/2,-.401,.446,.101,.041,15)
                self.beam([.431*j,.15,.373],[.531*j,-.106,.131],.036,steel)
                self.box(0,.303*j,.061,.049,.164,.901,alloy)
                self.box(0,.246*j,.086,.009,.044,.972,cyan,lit=1.36)
                self.box(0,.269*j,.167,.007,.007,.673,'a1dbb9',lit=.44)
                self.girder(j*pi/2,.04,.531,.116,.038,9)
            # The wide court is kept clear of the tapering, illuminated trade towers.
            towers={
                'kinga':[(-.31,-.368,.38),(-.167,-.361,.294),(.35,-.31,.203),(.397,.287,.162)],
                'dasi':[(-.334,-.308,.319),(.184,-.352,.31),(.341,-.305,.209),(-.38,.3,.139)],
                'selo':[(.367,-.27,.421),(.337,-.123,.237),(-.36,-.167,.182),(-.389,.281,.281)]}
            for x,z,h in towers[key]:self.towers(x,.159,z,h)
            for j in range(7):
                self.box(0,(j-3)*.088,.174,.074,.049,.077,self.skin,-.343)
                self.box(0,(j-3)*.088,.18,.067,.005,.014,'69dec4',-.301,1.39)
            self.debris(11,.682,.896,.054)
        elif key=='grim':
            self.stripe='b2392a'
            self.skin='615d58'
            self.crag((0,.054,-.191),[.692,.612,.426],142,9)
            self.crag((-.485,.081,.132),[.223,.469,.278],66,4)
            self.crag((.563,.037,.072),[.238,.454,.309],66,4)
            self.crag((-.044,-.286,.17),[.55,.247,.216],62,4)
            self.box(0,0,.025,.997,.245,.303,dark,.185)
            for j in range(25):
                x=self.r.uniform(-.46,.458)
                yy=self.r.choice([-.21,.258])
                h=self.r.uniform(.049,.163)
                self.box(0,x,yy,.063,h,.237,self.r.choice(self.metals),.19)
                self.box(0,x,yy,.036,h*.691,.149,dark,.28)
                self.box(0,x,yy,.024,.004,.017,amber,.354,1.17)
                self.beam([x,yy,.329],[x*.94,.055,.39],.008,self.stripe)
            # Staggered tiers follow the cleft. The larger pads project below the older facade.
            for i,(x,h,z,scale) in enumerate([(-.424,.068,.268,.71),(-.27,.02,.311,.85),
                    (-.104,.009,.338,1.09),(.104,-.043,.32,1.27),(.325,-.078,.314,1.03),
                    (.451,.046,.26,.73),(-.166,-.166,.345,.77),(-.316,-.141,.305,.68)]):
                with self.frame((x,h,z),scale,rot(x*.424)):
                    self.berth(-pi/2,0,0,.91)
                    self.box(0,0,.082,.133,.086,.099,self.r.choice(self.metals))
                    self.box(0,0,.089,.095,.004,.102,amber,lit=1.1)
                    self.pad(-pi/2,.093,-.048,.251 if i in (2,3) else .167,.132)
                    self.beam([0,-.065,.146],[0,-.245,-.136],.016,dark)
                    for s in (-1,1):
                        self.box(0,s*.071,.012,.011,.118,.077,steel)
                        self.box(0,s*.071,.021,.013,.016,.081,self.stripe)
            for j in range(11):
                x=(j-5)*.076
                with self.frame((x,.135,.29-.42*x*x),1,rot(x*.68)):
                    self.fairing(pi/2,0,0,[(-.101,0),(.049,0),(.152,.141),(.13,.17),(-.026,.17)],.071,'686563',edged=False)
                    for k in range(5):
                        self.box(0,0,.024+k*.025,.069,.015,.066,steel if k!=3 else dark,.068-k*.018)
                    if j%4==0:self.beacon(0,0,.154,1,self.r.uniform(.071,.2))
            with self.frame((0,.126,.434),1.1):
                self.girder(0,-.486,.492,0,.044,24)
                for s in (-1,1):
                    self.box(0,0,s*.017,.993,.011,.012,'ce3422',.028)
                    self.box(0,s*.457,0,.026,.238,.058,self.stripe)
                for j in range(13):self.box(0,-.469+j*.078,0,.013,.01,.014,red,.032,1.75)
            self.debris(27,.827,1.061,.023)
            self.crag((-.734,-.255,.458),[.195,.151,.185],60,5)
            self.crag((-.803,.571,.046),[.146,.118,.179],48,3)
            for p in ((-.73,-.172,.463),(-.823,.48,.093)):
                with self.frame(p):
                    self.drum(.082,0,.073,steel,16)
                    self.drum(.059,.027,.029,rust,16)
                    self.hoop(.046,.041,.009,.006,amber,res=18,lit=.95)
                    for j in range(8):self.box(pi*j/4,.063,.041,.043,.068,.021,self.skin)
            for j in range(5):
                a=j*tau/5
                self.beam(at(a,.027,0)+[-.73,-.139,.463],at(a,.021,0)+[-.823,.491,.093],.009,steel if j else alloy)
            self.beam([-.727,-.178,.454],[-.429,-.157,.303],.024,steel)
            with self.frame((-.462,.092,.379),.54,rot(-.463)):
                self.towers(0,0,0,.476)
                self.girder(pi,0,.414,.192,.067,6)
                self.beacon(pi,.398,.192,1,.24)
                self.beam([0,.308,0],[-.331,.197,0],.014,self.stripe)
        elif key in ('supervisor_a','supervisor_b','executive'):
            self.stripe='a24e28'
            twin=key=='supervisor_b'
            self.crag((.213,.108,-.103),[.573,.607,.519],118,11)
            self.crag((-.429,.016,-.128),[.309 if twin else .207,.569 if twin else .248,.303],72,5)
            self.debris(21,.698,1.064,.039)
            self.box(0,.024,-.013,.616,.125,.443,dark,.188)
            self.yard(pi,.011,1.041,-.053,.612,.101)
            self.beam([.11,.016,.412],[-.972,-.041,.058],.013,rust)
            self.beam([-.992,-.03,.066],[-1.1,-.04,.071],.006,cyan,1.27)
            for i in range(-2,3):
                x=i*.114
                with self.frame((x,-.033,.409)):
                    self.berth(-pi/2,0,0,.682)
                    self.box(0,0,-.073,.091,.137,.122,self.r.choice(self.metals))
                    self.beacon(0,.026,.038,1,.093)
                    if i%2:
                        self.spar(-.426,0,.018)
                        self.drum(.031,-.32,.163,rust,14)
            if key=='executive':
                self.box(0,0,0,.314,.171,.08,steel,.478)
                self.box(0,0,0,.263,.124,.09,void,.481)
                for x in (-.135,.135):self.box(0,x,0,.006,.121,.013,amber,.526,1.61)
                self.pad(-pi/2,.564,-.071,.139,.302)
        elif key=='people':
            self.skin='6e7779'
            self.stripe='d29e43'
            self.crag((.024,.034,-.174),[.874,.392,.508],104,11)
            self.crag((.572,.013,.167),[.316,.365,.279],66)
            self.crag((-.521,.019,.137),[.352,.302,.234],76)
            self.skirt(.587,.027,.169,-2.689,-.671,18,hangars=1)
            self.hoop(.585,-.058,.024,.089,dark,-2.73,-.623)
            for h in (-.089,.024):self.hoop(.601,h,.021,.013,'c99d41',-2.73,-.623)
            self.box(0,0,-.077,.504,.236,.316,steel,.319)
            self.berth(-pi/2,.501,-.078,1.68)
            self.pad(-pi/2,.646,-.162,.328,.413)
            self.box(0,0,-.219,.163,.091,.382,dark,.538)
            for s in (-1,1):
                self.yard(s*pi/2-.53,.123,.761,-.029,.77)
                self.box(0,s*.236,.083,.067,.119,.373,self.skin,.229)
                self.towers(s*.191,.09,.379,.113)
            self.debris(9,.772,.968,.045)
        elif key=='extraction':
            self.skin='625851'
            for s in (-1,1):
                self.crag((s*.409,0,-.139),[.327,.346,.787],92,9)
                self.crag((s*.337,-.106,.237),[.27,.314,.355],54,5)
            self.dockline(-pi/2,.951,.039,.103,4)
            self.dockline(pi/2,.681,.084,.107,3)
            self.drum(.201,.075,.093,dark)
            self.wheel(.192,.143,.034,4,.28,gold)
            self.hoop(.127,.133,.026,.026,amber,lit=.82)
            self.drum(.11,.106,.061,self.stripe)
            for a in (0,pi):self.yard(a,.095,.396,.116,1,.184)
            self.debris(18,.661,1.063,.068)
        else:raise ValueError(key)

    def logistics(self):
        self.skin='52767b'
        self.stripe='be913f'
        self.metals=['395057','4f656b','51686c','667e86','879795']
        self.halfplates(.654,0,.194,.018,.183)
        self.hoop(.525,.043,.031,.017,self.stripe,.21,pi-.19)
        self.hoop(.525,.043,.031,.017,self.stripe,pi+.21,tau-.19)
        self.core(.097,.243)
        for a in (0,pi):
            self.dockline(a,1.103,.015,.13,3)
            self.pad(a,.371,.07,.407,.138)
            self.berth(a,.844,.032,.759)
        self.towers(-.442,.048,.281,.249)
        self.towers(.517,.039,-.219,.176)
        self.pad(-pi/2,.079,-.17,.426,.424)
        self.debris(11,.762,.977,.053)

    def laser_hit(self,origin,rock):
        """Find the first rock surface along the final beam for each distinct asteroid."""
        ray=np.array([-.083,.016,.08])-origin
        ray/=np.linalg.norm(ray)
        first=np.inf
        for p,_,_,_,ix in rock:
            a,b,c=p[ix.reshape(-1,3)].transpose(1,0,2)
            edge=b-a
            h=np.cross(ray,c-a)
            dot=lambda u,v:np.sum(u*v,axis=1)
            det=dot(edge,h)
            inv=np.divide(1.,det,out=np.zeros_like(det),where=np.abs(det)>1e-10)
            s=origin-a
            q=np.cross(s,edge)
            u=dot(s,h)*inv
            v=dot(ray,q)*inv
            t=dot(c-a,q)*inv
            valid=(u>=0)&(v>=0)&(u+v<=1)&(t>0)
            if np.any(valid):first=min(first,t[valid].min())
        if not np.isfinite(first):raise ValueError('Laser misses the work rock')
        return origin+ray*(first-.004)

    def breaker(self):
        self.skin='62615c'
        self.stripe='bc832d'
        self.window='ffe0a6'
        # A work rock runs through the plane of the circular gantry.
        self.crag((-.037,-.142,0),[.353,.62,.368],108,9)
        rock=list(self.parts)
        self.debris(27,.467,.927,.029)
        R=.747
        self.wheel(R,.131,.059,0,0,'54483c')
        self.hoop(R+.039,.134,.025,.048,steel,res=156)
        self.hoop(R+.044,.152,.01,.009,alloy,res=156)
        self.hoop(R,.163,.046,.009,dark,res=156)
        for i in range(48):
            a=tau*i/48
            self.box(a,R+.039,.13,.034,.071,.023,steel)
            self.box(a,R-.031,.136,.024,.031,.046,self.skin)
            self.box(a,R,.174,.064,.014,.024,steel)
            self.hoop(R,.178,.024,.012,self.r.choice([steel,dark,'514740']),a+.021,a+.109,res=112)
            self.box(a+.101,R+.024,.178,.006,.003,.009,amber,lit=1.27 if i%4 else .44)
            if i%4==0:
                self.box(a,R+.033,.175,.06,.04,.057,dark)
                self.beacon(a,R+.033,.193,1,.042)
        # Three prisms define a clear triangular light path above the mining face.
        corner=[]
        for j in range(3):
            a=tau*j/3-.294
            self.box(a,R-.018,.183,.104,.138,.129,steel)
            self.box(a,R-.041,.246,.121,.036,.137,self.stripe)
            with self.frame(at(a,R-.074,.293),.84,rot(a)):
                self.drum(.068,0,.102,dark,12)
                self.drum(.056,.049,.032,self.stripe,12)
                self.drum(.039,.083,.058,steel,12)
                self.drum(.037,.123,.021,'8f4128',12)
                for s in (-1,1):
                    self.beam([.083,-.098,s*.051],[0,.111,s*.033],.012,alloy)
                    self.box(0,.028,.014,.056,.079,.018,self.skin,s*.057)
                    for k in range(6):
                        self.box(0,.031,-.012+k*.01,.041,.006,.008,alloy,s*.068)
            self.box(a,R-.076,.401,.019,.017,.021,'ff160d',lit=1.75)
            corner.append(at(a,R-.076,.405))
        for i,p in enumerate(corner):
            self.beam(p,corner[i-1],.0062,'fb1710',1.19)
        hit=self.laser_hit(corner[2],rock)
        self.beam(corner[2],hit,.007,'ff261b',1.19)
        with self.frame(hit):
            self.box(0,0,0,.014,.013,.013,'ff9f37',0,3)
            for i in range(34):
                a=self.r.uniform(0,tau)
                r=self.r.uniform(.007,.064)
                self.box(a,r,self.r.uniform(-.021,.043),.003,.003,.003,'ff3413',lit=self.r.uniform(1.25,2.46))
        with self.frame(at(-.294,R,.128),1,rot(-.294)):
            self.spar(-.391,.436,.021)
            self.drum(.065,.072,.133,steel)
            self.drum(.074,.046,.022,gold)
            for s in (-1,1):
                self.bank(0,-.118,.398,.021,.098,.087*s,'de9b36')
                self.box(0,.162,-.018,.522,.052,.042,steel,.079*s)
                for k in range(12):
                    self.box(0,-.071+k*.039,.029,.035,.026,.068,gold if k%4 else rust,.081*s)
                self.beacon(0,.386,.019,1,.094)
                with self.frame((0,0,s*.044),1,roll(pi/2)):
                    self.bank(0,-.315,.329,-.014,.078,paint=gold)
                self.beam([.321,.035,.086*s],[0,.331,.038*s],.007,steel)
                self.beam([.343,.022,.083*s],[0,-.323,.038*s],.007,steel)
            self.girder(0,.127,.566,0,.061,9)
            self.berth(0,.363,0,.76)
            self.beacon(0,0,.412,1,.122)

    def locator(self):
        # Graphic waypoint symbol only. No hangar or claim of a physical structure.
        self.stripe='5ddae7'
        self.drum(.071,0,.131,cyan,12)
        for j in range(4):
            a=pi*j/2
            self.hoop(.459,0,.021,.022,'62c9d7',a+.084,a+pi/2-.084,lit=.73)
            self.box(a,.433,0,.172,.016,.017,white,lit=.9)
            self.beam(at(a,.246,0),[0,.387,0],.015,cyan,.74)
            self.beam(at(a,.246,0),[0,-.387,0],.015,cyan,.74)
        self.debris(21,.66,.87,.025)
