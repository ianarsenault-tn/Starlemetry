"""High detail orbital shipyards. Parametric solids of revolution, swept metalwork,
plated rings and gantries. A single indexed draw per site, dimensions relative to the hub.
"""
import sys,random,math
import numpy as np
from catalog import entries,review
from silhouettes import Layout
from stations import rot,roll,at,faces,normals,triangles,export
TAU=math.tau
steel='576573';light='bac6cc';rim='d1d9db';titanium='83919d';shadow='1b242e';black='0f1720'
white='d1ebff';cyan='78d8ff';amber='ffab55';red='ff4034';green='50ffc4'
def rgb(c):return list(bytes.fromhex(c))

class Hull(Layout):
    def __init__(self,site):
        self.site=site
        self.r=random.Random(site['file'])
        self.parts=[];self.centres=[];self.mats=[];self.paint=[];self.em=[]
        self.kind=site['style']
        self.old=self.kind in {'rock','outpost','yard','derelict','rust','ruin'}
        self.skin='697582' if not self.old else '796659'
        self.stripe={'hub':'ca7038','service':'29897f','rest':'cf7135','collector':'c7994b','defense':'6e867f',
                     'gate':'41819b','laser':'d68939','relay':'5485a1','quarry':'d6a643'}.get(self.kind,'a1492b')
        self.metals=[steel,self.skin,'77828d','89929b',titanium] if not self.old else ['6b5d54','564845','725849','786960','99826a']
        self.window=amber if self.old else white
    def box(self,a,r,y,w,h,d,col=steel,t=0,lit=0,incline=0):
        m=rot(a)
        self.centres.append(m@[r,y,t])
        self.mats.append((m if not incline else m@roll(incline))*[w,h,d])
        self.paint.append(rgb(col));self.em.append(lit)
    def solid(self,p,n,idx,c,lit=0):
        self.parts.append((p,n,np.broadcast_to(rgb(c),(len(p),3)),np.full(len(p),lit),np.array(idx).reshape(-1)))
    def arc(self,profile,start,end,colors,res=164,lit=0,closed=True):
        # CCW in the radius / height plane. Duplicate corners for crisp machined edges.
        steps=max(2,math.ceil((end-start)*res/TAU))
        angles=np.linspace(start,end,steps+1)
        co,si=np.cos(angles),np.sin(angles)
        axes=np.stack([co,np.zeros_like(co),-si],axis=-1)
        idx=(np.array([0,2,3,0,3,1])+np.arange(steps)[:,None]*2).reshape(-1)
        for j,(x,y) in enumerate(profile):
            u,v=profile[(j+1)%len(profile)]
            if (x,y)==(u,v):continue
            col=colors if isinstance(colors,str) else colors[j%len(colors)]
            pos=axes[:,None,:]*np.array([x,u])[None,:,None]
            pos[:,:,1]=[y,v]
            norm=(axes*(v-y)+np.array([0,x-u,0]))/math.hypot(v-y,u-x)
            self.solid(pos.reshape(-1,3),np.repeat(norm,2,axis=0),idx,col,lit)
        if closed and end-start<TAU-.0001:
            for sign,a in ((-1,start),(1,end)):
                pts=np.array([at(a,x,y) for x,y in profile])
                # r cross y points backwards with respect to increasing angle.
                ix=np.array([[0,i,i+1] for i in range(1,len(profile)-1)])
                norm=rot(a)@[0,0,-sign]
                self.solid(pts,np.tile(norm,(len(pts),1)),ix if sign<0 else ix[:,::-1],steel)
    def hoop(self,r,y,w,h,c,lo=0,hi=TAU,res=144,lit=0):
        self.arc([(r-w/2,y-h/2),(r+w/2,y-h/2),(r+w/2,y+h/2),(r-w/2,y+h/2)],lo,hi,c,res,lit)
    def drum(self,r,y,h,c=steel,res=48):
        cut=min(r*.12,h*.155)
        self.arc([(.00001,y-h/2),(r-cut,y-h/2),(r,y-h/2+cut),(r,y+h/2-cut),
                  (r-cut,y+h/2),(.00001,y+h/2) ],0,TAU,[shadow,c,c,light,c,shadow],res)
    def fairing(self,a,r,y,outline,depth,c=steel,t=0,edged=True):
        # Tapered extruded blade. The edge paint is a separate strip.
        m=rot(a);verts=np.array([[r+x,y+z,t+v] for v in (-depth/2,depth/2) for x,z in outline])@m.T
        n=len(outline)
        for i in range(n):
            j=(i+1)%n
            q=verts[[i,j,j+n,i+n]]
            normal=np.cross(q[1]-q[0],q[2]-q[0])
            normal/=np.linalg.norm(normal)
            self.solid(q,np.tile(normal,(4,1)),[0,1,2,0,2,3],(self.stripe if i%3==1 else titanium) if edged else c)
        idx=np.array([[0,i,i+1] for i in range(1,n-1)])
        for j,sign in enumerate([-1,1]):
            self.solid(verts[j*n:j*n+n],np.tile(m@[0,0,sign],(n,1)),idx[:,::sign],c)
    def finalize(self):
        mat=np.stack(self.mats)
        p=(faces@mat.transpose(0,2,1)+np.stack(self.centres)[:,None,:]).reshape(-1,3)
        norm=(normals@(mat/np.linalg.norm(mat,axis=1,keepdims=True)).transpose(0,2,1)).reshape(-1,3)
        self.parts.append((p,norm,np.repeat(self.paint,24,axis=0),np.repeat(self.em,24),
                           (triangles+np.arange(len(mat))[:,None]*24).reshape(-1)))
        P,N,C,L,indices=zip(*self.parts)
        p=np.vstack(P);ns=np.vstack(N);rgb=np.vstack(C);em=np.hstack(L)
        offset=np.cumsum([0]+[len(a) for a in P[:-1]])
        indices=np.concatenate([idx+i for i,idx in zip(offset,indices)])
        # Keep long asymmetrical arms centered as the user orbits the model.
        if self.site['file'] in review:
            p-=(p.min(axis=0)+p.max(axis=0))*.5
        else:
            p[:,1]-=(p[:,1].min()+p[:,1].max())*.5
        p/=np.linalg.norm(p,axis=1).max()
        rgba=np.column_stack([(rgb/255.)**2,np.ones(len(rgb))])
        export(self.site,p,ns,rgba,em,indices)
    def beacon(self,a,r,y,sign=1,size=.07):
        self.box(a,r,y+sign*size*.5,.0035,size,.0035,light)
        self.box(a,r,y+sign*size*.26,.008,size*.47,.009,steel)
        self.box(a,r,y+sign*size,.006,.006,.006,red,lit=2)
    def core(self,r=.11,span=.44):
        self.drum(r*.62,0,span,self.skin)
        for i in range(8):
            self.box(i*TAU/8,r*.62,0,.01,span*.95,.018,self.r.choice(self.metals))
        for i in range(5):
            y=(i-2)*span*.184
            radius=r*self.r.uniform(.77,1.1)
            self.drum(radius,y,span*.117,self.skin,32)
            self.hoop(radius,y,.006,.009,shadow,res=40)
            for j in range(20):
                self.box(j*TAU/20,radius+.003,y,.002,.003,radius*.2,self.window,lit=self.r.choice([0,1,1,.55]))
        for side in (-1,1):
            self.drum(r*.75,side*span*.5,.029,self.stripe)
            self.drum(r*.65,side*span*.54,.015,shadow)
    def girder(self,a,r0,r1,y,bore=.039,n=11):
        step=(r1-r0)/n
        for side in [-1,1]:
            for height in [-1,1]:
                self.box(a,(r0+r1)*.5,y+height*bore*.39,r1-r0,.004,.006,titanium,bore*.47*side)
            for i in range(n):
                self.box(a,r0+step*(i+.5),y,math.hypot(step,bore*.8),.0028,.0035,steel,bore*.47*side,
                         incline=(-1)**i*math.atan2(bore*.8,step))
        self.box(a,(r0+r1)*.5,y+bore*.12,r1-r0,.012,bore*.68,shadow)
        self.box(a,(r0+r1)*.5,y+bore*.23,r1-r0,.006,bore*.4,self.stripe)
        for j in range(0,n,3):
            r=r0+step*(j+.5)
            self.box(a,r,y,.014,bore,bore*1.12,self.r.choice(self.metals))
            self.box(a,r,y+bore*.54,.007,.003,.009,white,lit=1.3)
    def berth(self,a,r,h,scale=1):
        # Recessed hangar threshold, folding landing apron, mast, side airlocks.
        def b(x,y,t,w,z,d,c,p=0):
            self.box(a,r+x*scale,h+y*scale,w*scale,z*scale,d*scale,c,t*scale,p)
        b(0,0,0,.132,.056,.106,self.skin)
        b(.023,-.023,0,.157,.024,.125,shadow)
        # Recessed pressure doors and a projecting porch. Keep the interior
        # dark, with the jambs lighting the apron from either side.
        b(.067,0,0,.004,.041,.084,black)
        for j in range(6):
            b(.069,.013-j*.005,0,.001,.0038,.071,'212f40')
        b(.078,.021,0,.029,.004,.102,shadow)
        b(.09,.024,0,.005,.006,.106,light)
        for j in range(7):
            b(.082,.026,(j-3)*.012,.021,.003,.008,titanium)
            b(.083,.019,(j-3)*.012,.006,.002,.007,self.window,1.15)
        for i in (-1,1):
            b(.077,.001,.043*i,.026,.038,.008,shadow)
            b(.089,0,.04*i,.003,.03,.003,cyan,1.35)
            b(.12,-.024,.044*i,.056,.01,.006,shadow)
            for j in range(4):
                b(.095+j*.014,-.017,.041*i,.009,.004,.004,self.stripe)
            b(.145,-.01,.043*i,.003,.011,.003,light)
            b(.145,-.004,.043*i,.0035,.0035,.0035,red,2)
            b(0,0,.054*i,.156,.062,.015,steel)
            b(-.012,.035,.051*i,.112,.009,.022,light)
            b(.038,.039,.051*i,.024,.003,.022,self.stripe)
            b(.083,0,.047*i,.023,.045,.009,self.stripe)
            b(.067,0,.041*i,.005,.031,.002,cyan,1.6)
            for j in range(5):
                b(.072+j*.013,-.014,i*.030,.006,.003,.0027,amber if j%2 else white,1.5)
        b(.101,-.017,0,.093,.004,.087,steel)
        for j in range(5):
            b(.093+j*.011,-.014,0,.006,.001,.0026,white,.65)
        b(.136,-.014,0,.002,.001,.051,self.stripe)
        b(.068,.018,0,.008,.003,.080,white,1.5)
        for j in range(8):
            b(-.057+j*.013,.032,0,.009,self.r.uniform(.007,.023),.064,self.r.choice(self.metals))
        b(.139,-.014,0,.002,.002,.044,rim)
    def skirt(self,r,y,width,lo,hi,panels=16,thick=.058,hangars=3):
        # Sloped outer hull over inset black service decks. Each bay has its own plating.
        inner=r-width
        self.arc([(inner+.012,y-thick*.71),(r-.027,y-thick*.71),(r-.006,y-thick*.3),
                  (r-.006,y),(inner+.032,y+.039),(inner,y+.022),(inner,y-.009)],
                 lo,hi,[steel,shadow,black,shadow,light,steel,titanium],192)
        for rr,dy,w,d,c in [(inner+.011,.033,.023,.011,steel),(inner+.007,.042,.009,.005,light),
          (inner+.028,.045,.004,.006,titanium),(r-.008,-.026,.009,.004,light),
          (r-.016,-.034,.009,.004,shadow),(r-.021,-.042,.009,.005,self.stripe)]:
            self.hoop(rr,y+dy,w,d,c,lo,hi,192)
        da=(hi-lo)/panels
        for i in range(panels):
            a=lo+i*da
            seam=.0014
            begin,end=a+seam,a+da-seam
            cap=inner+.041
            paint=self.r.choice([self.skin,self.skin,self.skin,'a1b1bc' if self.site['name']=='Baijini Point' else '606d7c',self.metals[1]])
            # Compound curve and hard return on each edge, with a thin recessed belt.
            self.arc([(cap,y+.036),(r-.004,y-.009),(r,y),
                      (r-.026,y+.008),(cap+.023,y+.044),(cap,y+.043)],begin,end,
                     [shadow,titanium,paint,paint,light,steel],244)
            self.hoop(inner+.035,y+.045,.011,.004,self.stripe if i%7==0 else self.skin,begin,end,194)
            self.hoop(r-.004,y-.014,.006,.006,self.skin,begin,end,194)
            mid=a+da*.5
            # Flush orange markings, service insets, cap lights.
            if width>.155:
                # Offset roof vents, recessed utility racks and observation galleries.
                rr=inner+.081
                self.box(mid,rr,y+.042,.038,.013,r*da*.57,shadow)
                self.box(mid,rr,y+.049,.033,.005,r*da*.55,self.skin)
                for j in range(5):
                    t=(j-2)*r*da*.091
                    self.box(mid,rr+.018,y+.047,.003,.004,r*da*.059,
                             amber if (j+i)%5==1 else white,t,lit=.92 if (i+j)%3 else .16)
                    self.box(mid,rr,y+.053,.026,.003,.002,steel,t)
                if i%4==0:
                    self.beacon(mid,rr,y+.052,1,.039)
                    self.box(mid,rr-.017,y+.061,.008,.023,.014,light)
                if i%4==2:
                    self.box(mid,rr+.038,y+.038,.022,.014,.044,black)
                    for j in range(5):
                        self.box(mid,rr+.038,y+.047,.019,.004,.004,titanium,(j-2)*.008)
            if i%5==1 or i==panels-2:
                self.arc([(r-.067,y+.011),(r-.025,y+.004),(r-.025,y+.011),(r-.067,y+.011+.036*.042/(width-.09))],
                        a+.07*da,a+.83*da,self.stripe,180)
            if i%2==0:
                self.box(mid,inner+.013,y+.054,.021,.019,.031,steel)
                self.box(mid,inner+.014,y+.064,.013,.003,.017,titanium)
            for j in range(4):
                angle=a+(j+.5)*da/4
                self.box(angle,r-.004,y-.019,.004,.004,r*da*.17,self.window,lit=self.r.choice([.75,.3,1.4,0]))
                self.box(angle,inner+.005,y+.047,.005,.003,.01,white,lit=.8)
            if i%3==0:
                self.box(mid,inner+.048,y-.062,.094,.062,.035,shadow)
                self.box(mid,inner+.052,y-.068,.102,.042,.023,self.skin)
        for a in [lo,hi]:
            self.box(a,r-width/2,y+.003,width+.021,.061,.012,steel,incline=-.19)
            self.box(a,r-width/2,y+.032,width+.023,.008,.015,light,incline=-.19)
            self.box(a,r-.014,y+.018,.097,.014,.02,self.stripe)
            self.beacon(a,r+.024,y+.022,1,.04)
        for i in range(hangars):
            a=lo+(hi-lo)*(i+.5)/hangars
            self.box(a,r-.104,y-.063,.16,.066,.088,steel)
            self.berth(a,r-.025,y-.083,.69)
    def prow(self,a,y,length,w=.078):
        # Two long heat radiators with chamfered leading ends and exposed utility channels.
        for side in [a,a+math.pi]:
            outline=[(.012,0),(w*.74,.009),(w,.058),(w,length-.056),(w*.62,length),(.012,length-.009)]
            self.fairing(side,0,y,outline,.044,self.skin)
            for z in (-1,1):
                self.fairing(side,0,y,[(.013,.028),(w*.72,.065),(w*.78,length-.072),
                     (w*.48,length-.03),(.013,length-.028)],.004,'485969',z*.023,False)
                for j in range(11):
                    yy=y+(.104+.077*j)*length
                    self.box(side,w*.45,yy,w*.51,.003,.0017,shadow,.025*z)
                    self.box(side,w*.31,yy+.007,.004,.002,.002,white,.025*z,1.1 if j%3==0 else .09)
                self.box(side,w*.92,y+length*.5,w*.094,length-.115,.004,self.stripe,.023*z)
                self.box(side,.014,y+length*.51,.006,length-.09,.004,light,.025*z)
            self.box(side,w-.002,y+length*.52,.006,length-.146,.04,self.stripe)
            self.box(side,.029,y+.028,.048,.044,.063,self.stripe)
            self.beacon(side,w*.39,y+length-.009,1,.061)
            self.box(side,.012,y+length*.48,.002,length*.87,.008,shadow)
    def keel(self,y,length,arms=4):
        self.drum(.037,y-length*.22,length*.45,steel)
        self.drum(.013,y-length*.5,length,light,24)
        self.drum(.024,y-length*.53,.043,shadow,24)
        for i in range(4):
            a=i*TAU/4
            self.box(a,.056,y-length*.22,.079,length*.39,.112,steel)
            self.box(a,.095,y-length*.22,.007,length*.35,.103,'455568')
            for j in range(7):
                self.box(a,.102,y-(.063+j*.053)*length,.008,.004,.104,light)
            for s in (-1,1):
                self.box(a,.098,y-length*.22,.017,length*.4,.008,self.stripe,.052*s)
                self.box(a,.106,y-length*.22,.002,length*.37,.003,light,.052*s)
        base=y-length
        self.drum(.063,base,.081,titanium)
        self.drum(.071,base,.018,self.stripe)
        for i in range(arms):
            a=i*TAU/arms
            self.girder(a,.047,.19,base,.029,4)
            for s in (-1,1):
                self.box(a,.207,base,.113,.027,.018,steel,.014*s)
                self.box(a,.23,base,.045,.015,.019,light,.014*s)
            self.beacon(a,.22,base,-1,.057)
        self.drum(.024,base-.043,.082,steel)
        self.beacon(0,0,base-.066,-1,.14)
    def orbital(self):
        name=self.site['name']
        # Different span, heights and interruptions for the four Stanton orbital hubs.
        count,length,tail,r,gap={
            'Port Tressler':(2,.94,.55,.705,.39),'Everus Harbor':(3,.53,.51,.78,.22),
            'Seraphim Station':(4,.46,.62,.8,.13),'Baijini Point':(2,.64,.61,.805,.22),
            'Port Olisar':(4,.24,.35,.86,.23)}[name]
        self.skin='74818e'
        self.core(.085,.37)
        self.prow(.23,.17,length,.079 if count==2 else .103)
        self.keel(-.155,tail,4 if count==2 else 6)
        for y,rr,band,c in [(0,.31,.023,shadow),(.018,.301,.009,titanium),(-.014,.309,.006,self.stripe)]:
            self.hoop(rr,y,band,.013,c,res=144)
        for j in range(count):
            center=j*TAU/count-.21
            start,end=center-math.pi/count+gap,center+math.pi/count-gap
            self.skirt(r,.007 if j%2==0 else -.009,.23 if count==2 else .201,start,end,
                       20 if count==2 else 13,hangars=4 if count==2 else 3)
            self.skirt(.256,.071,.11,start-.14,end+.09,8,hangars=0)
            for endAngle in (start+.145,end-.145):
                self.box(endAngle,r-.089,.036,.165,.008,.016,black,incline=-.23)
                self.box(endAngle,r-.089,.041,.169,.003,.007,titanium,incline=-.23)
                for idx in range(5):
                    self.box(endAngle,r-.054-.019*idx,.036+.004*idx,.007,.004,.009,white,lit=1.25)
                for direction in (-1,1):
                    self.box(endAngle,r-.08,.035,.125,.003,.004,self.stripe,t=direction*.011,incline=-.215)
            for offset in ([-.54,.54] if count==2 else [0]):
                self.girder(center+offset,.062,r-.18,0,.033,14)
                self.girder(center+offset,.05,.18,.083,.025,6)
            if name=='Baijini Point':
                self.hoop(.47,-.094,.095,.017,steel,start,end,148)
            if name=='Seraphim Station':
                self.hoop(.72,-.145,.084,.025,self.skin,start+.07,end-.15,148)
        if name=='Everus Harbor':
            self.hoop(.54,-.146,.056,.041,steel)
        if name=='Port Olisar':
            self.hoop(.874,.068,.019,.038,titanium)
    def trade(self):
        service=self.kind=='service'
        count=self.r.choice([3,4,5])
        radius=self.r.uniform(.64,.78)
        self.core(.126,.57)
        self.keel(-.278,self.r.uniform(.21,.36),count)
        gap=.051 if service else self.r.uniform(.097,.218)
        self.hoop(radius-.132,0,.037,.018,titanium)
        self.hoop(radius-.129,-.027,.016,.017,shadow)
        for i in range(count):
            a=i*TAU/count
            self.skirt(radius,.035,.168,a+gap,a+TAU/count-gap,10,hangars=2)
            mid=a+math.pi/count
            self.girder(mid,.095,radius-.083,.003,.053,11)
            self.girder(a,.09,.43,-.13,.042,7)
            self.berth(a,.446,-.13,.96)
            if self.kind=='collector':
                self.prow(a,.27,.24,.061)
        for y,r,w,c in [(-.14,.397,.063,self.skin),(-.117,.38,.027,self.stripe),(-.105,.38,.008,titanium)]:
            self.hoop(r,y,w,.017,c)
        if service:
            self.hoop(radius+.064,.012,.05,.018,self.stripe)
            self.hoop(radius+.061,.028,.029,.014,steel)
            for i in range(2*count):self.girder(i*TAU/(2*count),radius-.12,radius+.08,0,.023,4)
        self.drum(.133,.311,.075,steel)
        self.drum(.104,.375,.073,titanium)
        for i in range(12):self.beacon(i*TAU/12,.079,.389,1,self.r.uniform(.07,.3))
    def industrial(self):
        n=self.r.choice([3,4,5,6])
        y=self.r.uniform(.067,.142)
        self.core(.108,.62)
        self.drum(.104,.36,.106,titanium)
        self.drum(.111,.357,.012,self.stripe)
        self.keel(-.3,.31,4)
        for j in range(n):
            a=j*TAU/n
            self.girder(a,.07,.544,y,.038,10)
            self.skirt(.57,y+.019,.201,a-.73*math.pi/n,a+.73*math.pi/n,8,hangars=1)
            if self.kind in ('gate','quarry','laser'):
                self.girder(a,.08,.45,-.194,.055,9)
                sign=1 if self.kind=='gate' else -1
                height=self.r.uniform(.52,.64)
                self.box(a,.429,sign*.103,.052,height,.074,self.skin)
                for side in [-1,1]:
                    self.box(a,.451,sign*.106,.015,height+.04,.025,titanium,side*.041)
                self.box(a,.434,sign*.395,.081,.032,.094,self.stripe)
                self.box(a,.434,sign*.423,.053,.027,.071,steel)
                self.box(a,.434,sign*.441,.049,.011,.043,cyan,lit=2.1)
                self.beacon(a,.432,sign*.444,sign,.088)
            else:
                self.girder(a,-.01,self.r.uniform(.52,.6),-.156,.041,11)
                self.berth(a,.56,-.156)
        if self.kind=='quarry':
            for i in range(7):
                self.hoop(.416,-.04-i*.022,.041 if i%2 else .059,.015,self.skin if i%2 else steel)
        if self.kind=='laser':self.drum(.147,-.413,.367,self.skin)
        if self.kind in ('relay','defense'):self.prow(.32,.401,.363)
        if self.kind=='gate':self.hoop(.432,.283,.045,.019,steel)
    def wreck(self):
        broken=self.kind in ['ruin','derelict']
        self.core(.144,.65)
        self.hoop(.35,0,.047,.056,steel)
        n=self.r.choice([5,6,7,8])
        self.keel(-.314,.24,5)
        for j in range(n):
            a=j*TAU/n
            l=self.r.uniform(.54,.82)
            h=self.r.choice([0,0,-.145,.138])
            self.girder(a,.084,l,h,.05,16)
            self.box(a,.333,h,.207,.044,.061,self.r.choice(self.metals))
            if not broken or self.r.random()<.7:self.berth(a,l,h)
            if self.r.random()>(.54 if broken else .19):
                self.skirt(l-.103,h+.027,.169,a-2.86/n,a+2.59/n,8,hangars=0)
            for _ in range(14):
                r=self.r.uniform(.14,l-.116)
                hh=self.r.uniform(.026,.153)
                t=self.r.uniform(-.064,.064)
                c=self.r.choice(self.metals+[self.stripe])
                self.box(a,r,h,.043,hh,.049,steel,t)
                self.box(a,r,h+hh*.53,.037,.027,.044,c,t)
                if self.r.random()>.34:self.box(a,r,h+hh*.52,.038,.004,.046,amber,t,1.04)
            self.beacon(a,l-.13,h+.041,1,self.r.uniform(.06,.29))
            if self.kind=='ruin':
                self.box(a,.48,-.062,.062,.32,.097,steel)
                self.fairing(a,.406,0,[(0,-.125),(.133,-.105),(.051,.321),(.017,.335)],.052,self.stripe)
        if self.kind=='yard':
            self.hoop(.632,-.147,.103,.026,self.skin,0,math.pi*1.48)
            self.girder(-1.57,.103,.75,-.141,.068,15)
            self.berth(-1.57,.741,-.141,1.32)
    def asteroid(self,scale,location,res):
        from scipy.ndimage import map_coordinates
        seed=np.random.default_rng(self.r.getrandbits(32))
        u,v=np.meshgrid(np.arange(res)*TAU/res,np.linspace(-math.pi/2,math.pi/2,res//2+1))
        p=np.stack([np.sin(u)*np.cos(v),np.sin(v),np.cos(u)*np.cos(v)],-1)
        field=seed.standard_normal((36,36,36))
        h=0
        for j in range(6):
            noise=map_coordinates(field,p.transpose(2,0,1)*1.44*2.08**j+17,order=1,mode='grid-wrap')
            h=h+(noise if j<2 else .37-abs(noise))*(.184*.54**j)
        p=p*scale*(1+h[...,None])+location
        tang=np.roll(p,-1,axis=1)-np.roll(p,1,axis=1)
        smooth=np.cross(tang,np.gradient(p,axis=0))
        smooth/=np.maximum(np.linalg.norm(smooth,axis=-1,keepdims=True),1e-10)
        smooth[0]=[0,-1,0];smooth[-1]=[0,1,0]
        ix=np.arange(p.size//3).reshape(p.shape[:2])
        x,z=ix[:-1],ix[1:];y,w=np.roll(x,-1,axis=1),np.roll(z,-1,axis=1)
        indices=np.concatenate([np.stack([x,y,z],-1)[1:].reshape(-1),np.stack([z,y,w],-1)[:-1].reshape(-1)])
        tint=np.array([114,106,100]) if self.site['system']!='NX' else np.array([133,134,139])
        colors=np.clip(tint*(.75+.49*h.reshape(-1,1)+.14*noise.reshape(-1,1)),12,210)
        self.parts.append((p.reshape(-1,3),smooth.reshape(-1,3),colors,np.full(ix.size,-1.),indices))
    def colony(self):
        large=self.kind=='rock'
        major=self.site['name']=='Levski'
        self.asteroid([.59,.71 if major else .53,.57],[-.101,0,-.074],154 if large else 66)
        for i in range(5 if large else 3):
            a=i*2.33
            self.asteroid([.25,.22,.29],at(a,.37,self.r.uniform(-.28,.23)),40 if large else 20)
        for i in range(19 if large else 7):
            a=i*2.19
            size=self.r.uniform(.021,.079)
            self.asteroid([size,size*1.27,size*.78],at(a,self.r.uniform(.67,.92),self.r.uniform(-.36,.36)),14)
        for j in range(64 if large else 22):
            a=self.r.uniform(-2.21,-.03)
            y=self.r.uniform(-.34,.37)
            r=self.r.uniform(.42,.573)-y*y*.45
            self.box(a,r-.103,y,.33,.081,.071,shadow)
            self.box(a,r+.025,y,.115,.061,.059,self.r.choice(self.metals))
            self.box(a,r+.084,y,.002,.005,.049,self.window,lit=self.r.choice([.22,.8,1.4]))
            if j%4==0:self.beacon(a,r+.051,y,1,self.r.uniform(.07,.21))
        for j in range(5 if large else 3):
            a=-2.18+j*.48
            y=self.r.uniform(-.17,.18)
            r=self.r.uniform(.63,.784)
            self.girder(a,.37,r,y,.032,8)
            self.berth(a,r,y,.95)
            self.box(a,r-.066,y-.039,.095,.039,.06,steel)
            for t in range(5):self.box(a,r-.154,y+.019,.147,.007,.009,self.r.choice(self.metals),.013*(t-2))
        if large:
            self.skirt(.638,-.062,.155,-2.53,-.16,16,hangars=4)
            self.hoop(.57,-.216,.033,.023,self.stripe,-2.201,-.067)
            for i in range(6):
                a=-2.19+i*.366
                self.box(a,.571,-.123,.039,.306,.064,steel)
                for c in range(9):
                    self.box(a,.591,-.215+.024*c,.003,.004,.046,self.window,lit=.86)
            if major:self.prow(-.35,.31,.48,.052)
    def build(self):
        if self.site['file'] in review:self.compose(review[self.site['file']]['layout'])
        elif self.kind=='hub':self.orbital()
        elif self.kind in ('rock','outpost'):self.colony()
        elif self.kind in ('rest','service','collector'):self.trade()
        elif self.kind in ('ruin','derelict','yard','rust'):self.wreck()
        else:self.industrial()
        self.finalize()

if __name__=='__main__':
    for site in entries:
        if 'style' not in site:continue
        if sys.argv[1:]==['--reviewed']:
            if site['file'] in review:Hull(site).build()
            continue
        if len(sys.argv)>1 and site['name'] not in sys.argv[1:]:continue
        Hull(site).build()
