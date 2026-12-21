"""Original vehicle holograms. X right, Y up, Z aft. No extracted game art.
Run after changes to the ground roster, then rebuild the digest inventory.
"""
import base64, json, math, os, sys
from pathlib import Path
import numpy as np
from hull_sections import Draft
from scan import align, save

HERE=Path(__file__).resolve().parent
SIDES=(-1,1)

class Vehicle(Draft):
    def bar(self,a,b,r,facets=8):
        a,b=np.array(a),np.array(b)
        axis=b-a
        n=axis/np.linalg.norm(axis)
        side=np.cross(n,[0,1,0] if abs(n[1])<.93 else [0,0,1])
        side/=np.linalg.norm(side)
        up=np.cross(n,side)
        start=len(self.vertices)
        self.shell([(0,0,0,r,r),(1,0,0,r,r)],1,facets)
        self.vertices[start:]=a+np.array(self.vertices[start:])@np.array([side,up,axis])

    def wheel(self,x,y,z,r,w):
        side=np.sign(x) or 1
        start=len(self.vertices)
        # Rounded shoulders, recessed wheel centre and raised bead lock.
        self.shell([(k*w,0,0,j*r,j*r) for k,j in
          [(-.5,.64),(-.49,.81),(-.38,.97),(-.18,1),(.18,1),(.38,.97),(.49,.82),
           (.51,.64),(.49,.59),(.36,.55),(.36,.33),(.52,.25),(.54,.18)]],1,36)
        self.vertices[start:]=[(x+side*d,y+v,z+u) for u,v,d in self.vertices[start:]]
        for j in range(24):
            t=math.tau*j/24
            c,s=math.cos(t),math.sin(t)
            for hand in SIDES:
                self.bar((x,y+r*c,z+r*s),(x+hand*.36*w,y+r*(.975*c-.051*s),z+r*(.975*s+.051*c)),r*.047,5)
            if j%3==0:
                self.bar((x+side*.47*w,y+.2*r*c,z+.2*r*s),(x+side*.46*w,y+.62*r*c,z+.62*r*s),r*.067)
        if x:
            self.bar((0,y,z),(x,y,z),.19*r)
            self.bar((x*.42,y+r,z+.25*r),(x,y,z),.13*r)

    def cab(self,z,w,y,d,h,open_cab=False):
        # Split windscreen, roof lip, roll bars, side mirrors and seat backs.
        for s in SIDES:
            self.rib(s*w*.21,y+.34*h,z+.2*d,w*.32,h*.6,d*.19,1.5)
            self.rib(s*w*.21,y+.66*h,z+.2*d,w*.23,h*.23,d*.17)
            for end in SIDES:
                self.bar((s*.48*w,y,z+end*.49*d),(s*.40*w,y+h,z+end*.29*d+.045*d),.041*w)
            self.bar((s*.46*w,y+.34*h,z-d*.4),(s*.66*w,y+.49*h,z-d*.43),.017*w)
            self.rib(s*.66*w,y+.49*h,z-d*.43,.12*w,.11*h,1)
        if not open_cab:
            self.shell([(z-d*.48,0,y+h*.05,w*.45,h*.09),(z-d*.22,0,y+.45*h,w*.41,h*.49),
                        (z+d*.27,0,y+h*.48,w*.405,h*.485),(z+d*.46,0,y+.22*h,w*.45,h*.24)],.29)
            self.bar((0,y,z-d*.51),(0,y+h,z-d*.28),.026*w)
        self.rib(0,y+h,z+d*.04,w*.89,1.35,d*.71)
        for s in SIDES:
            self.rib(s*.36*w,y+h+.77,z-d*.24,.13*w,.85,1.1)

    def guns(self,z,y,width,count=2,long=24):
        self.rib(0,y,z,width,5,14)
        for x in np.linspace(-.38*width,.38*width,count) if count>1 else [0]:
            self.rib(x,y+2,z-1,4,5,11)
            self.bar((x,y+2,z-3),(x,y+2,z-long),1.12 if count<3 else .7)
            self.bar((x,y+2,z-long),(x,y+2,z-long+4),1.6 if count<3 else 1.)
        self.bar((width*.32,y,z+3),(width*.32,y+8,z+3),.43)

    def tubes(self,z,y,width):
        for s in SIDES:
            self.rib(s*.28*width,y,z,.44*width,12,20)
            for i in range(3):
                for j in SIDES:
                    x=s*.28*width+(i-1)*width*.127
                    self.bar((x,y+j*2.65,z-12),(x,y+j*2.65,z-8),min(2.2,width*.054),10)

    def bike(self,key):
        base=key.split('-')[0]
        span={'hoverquad':21,'dragonfly':15,'nox':9,'pulse':8,'x1':11}[base]
        self.shell([(-48,0,1,1,1),(-35,0,3,7,5),(-18,0,3,8,7),(-5,0,0,4,3),
                    (19,0,-1,6,4),(36,0,3,9,5),(47,0,5,3,2)],.75)
        self.rib(0,4,7,8,4,24,2,.7)
        self.bar((-10,10,-7),(10,10,-7),.95)
        self.bar((0,0,-12),(0,10,-7),1.4)
        for s in SIDES:
            self.bar((0,-1,11),(s*7,-4,10),.94)
            if base in ('dragonfly','hoverquad'):
                for e in SIDES:
                    self.bar((0,0,e*14),(s*span,1,29*e),1.9)
                    self.bar((s*4,-2,e*11),(s*span,0,23*e),.71)
                    self.jet(s*span,0,29*e,5.1 if base=='dragonfly' else 7.4,24)
                    self.rib(s*span,4,e*29,8,4,21,3)
                if base=='dragonfly':self.rib(s*3,6,22,4,6,16)
            else:
                tip=-50 if base=='x1' else -42
                self.shell([(tip,s*span*.62,3,1,1),(-32,s*span,4,3.4,5),(-14,s*span*.9,0,3.5,6),
                            (-4,s*span*.67,-4,1,2)],.65)
                self.jet(s*span*.63,2,31,4.1,23)
                if base=='nox':self.wing(s,[(4,-34,40,-4,2),(11,-18,16,-2,1.7),(13,1,7,3,.65)])
                if base=='pulse':self.rib(s*9,7,33,2,7,21,2)
                if key in ('x1-velocity','pulse-lx'):self.wing(s,[(4,18,39,3,2),(span*1.5,34,43,6,.8)])
                if key=='x1-force':self.rib(s*11,-1,-22,5,8,27)
        if key in ('pulse','x1','x1-force'):self.bar((0,-5,-12),(0,-5,-45),1.55)
        if base=='hoverquad':self.rib(0,-3,0,16,4,57)

    def suit(self,key):
        self.cab(0,26,42,28,28,True)
        self.rib(0,50,14,35,30,9)
        self.rib(0,43,0,28,10,27)
        for s in SIDES:
            self.rib(s*19,61,1,11,13,19)
            self.bar((s*20,60,2),(s*26,44,-2),3.3)
            self.bar((s*26,44,-2),(s*22,45,-22),4.6)
            self.rib(s*24,46,-22,10,10,14)
            self.bar((s*9,42,0),(s*12,26,-8),5)
            self.bar((s*12,26,-8),(s*13,10,3),4)
            self.bar((s*16,30,0),(s*16,11,6),1.15)
            self.rib(s*13,6,-3,18,8,29)
            self.rib(s*13,30,-9,11,10,12)
            self.rib(s*14,55,20,9,22,8)
            if 'ikti' in key and s==1:self.guns(-31,46,17,2,21)
            elif 'geo' in key and s==-1:self.jet(23,45,-34,6,15)
            else:
                for i in SIDES:self.bar((s*24+i*3,46,-25),(s*24+i*5,46,-34),1.55)

    def tank(self,key):
        big=key=='nova'
        self.shell([(-39,0,12,16,2),(-29,0,11,20,7),(22,0,11,20,8),(37,0,11,16,5)],.33)
        for s in SIDES:
            for z in ([0] if big else [-19,19]):
                length=72 if big else 34
                self.rib(s*21,8,z,10,16,length,5,.43)
                for j in range(7 if big else 4):
                    shift=z+(j-(3 if big else 1.5))*9.35
                    self.wheel(s*24,6,shift,4.8,5)
                    self.rib(s*21,16,shift,12,4,9)
                for i in range(int(length/2)):
                    self.rib(s*22,1,z-length/2+1+2*i,10,1.7,1.3)
            for i in range(8):self.rib(s*9,18,15+i*2,11,2,1.15)
        self.rib(0,19,0,29,6,27,3,.86)
        self.rib(0,23,0,32,7,31,3)
        if key=='storm-aa':self.tubes(-3,28,34)
        else:self.guns(-7,25,19,1,58 if big else 38)
        if big:self.guns(6,30,9,2,12)

    def rover(self,key):
        hm=key in ('auxilia','spartan','centurion','ballista')
        cycle=key.startswith('cyclone')
        miner=key.startswith('roc')
        cart=key in ('raptor','pelican','ptv')
        six=key in ('ursa','lynx','medivac','mule','csv')
        track=16 if hm else 26 if cycle or miner else 23
        rad=7 if hm else 9 if six or cart else 12
        axles=[-39,-20,21,39] if hm else [-35,10,34] if six else [-31,31]
        self.rib(0,rad+1,0,track*1.55,9,89,3)
        self.rib(0,rad+6,-2,track*1.69,6,87,2)
        for side in SIDES:
            for z in axles:
                self.wheel(side*track,rad,z,rad,rad*.83)
                self.rib(side*track,rad*1.96,z,rad*.98,1.65,rad*1.5)
                for e in SIDES:self.bar((side*track,rad*1.94,z+e*rad*.69),
                                        (side*track,rad*1.42,z+e*1.12*rad),.79)
            self.rib(side*track*.76,rad+8,-41,6,5,8)
            self.bar((side*track*.95,rad-1,-45),(side*track*.95,rad+9,-43),1)
            self.rib(side*track*.8,rad+6,40,5,6,6)
            self.bar((side*track*.88,rad,-13),(side*track*.88,rad,13),1.25)
        for z in (-46,45):self.bar((-track,rad,z),(track,rad,z),1.67)
        for j in range(9):self.rib(2*j-8,rad+6,-45,1.2,5,1.4)
        bottom=rad+8
        if hm:
            self.cab(-29,26,bottom,31,13)
            self.guns(-33,30,9,2,14)
            if key=='ballista':
                self.tubes(9,25,35)
                for s in SIDES:
                    self.bar((s*7,26,-6),(s*7,26,42),5)
                    for j in range(4):self.rib(s*7,31,5+j*9,10,2,1.5)
            elif key=='centurion':
                self.rib(0,20,14,32,10,43)
                self.guns(11,30,31,4,28)
                for s in SIDES:self.rib(s*15,30,12,6,10,21)
            else:
                self.rib(0,21,15,31,16,58,3)
                self.rib(0,30,15,28,3,54)
                for s in SIDES:
                    for z in range(-9,40,7):self.rib(s*15,22,z,2,15,5)
                if key=='auxilia':
                    self.rib(0,35,19,22,8,32)
                    self.rib(0,40,19,12,1,4);self.rib(0,40,19,4,1,12)
                else:
                    for z in range(-5,40,5):self.rib(0,32,z,18,1,3)
        elif cycle or key in ('ptv','utv','stv'):
            self.cab(-8 if cycle else -13,33,bottom,40,18 if cycle else 22,True)
            self.rib(0,bottom+1,-36,29,5,19)
            self.rib(0,bottom,27,37,4,33)
            for s in SIDES:
                self.bar((s*14,bottom+17,2),(s*19,bottom,37),1.4)
                self.rib(s*17,bottom+4,28,2,7,31)
            if key=='cyclone-aa':self.tubes(29,bottom+13,33)
            if key=='cyclone-mt':self.tubes(31,bottom+12,29);self.guns(19,bottom+21,13)
            if key=='cyclone-tr':self.guns(21,bottom+17,17,1)
            if key=='cyclone-rn':
                self.bar((0,bottom,26),(0,bottom+31,26),2.6)
                self.rib(0,bottom+28,26,31,12,4)
                for j in range(-3,4):self.rib(j*4,bottom+28,23,1.4,12,1.7)
            if key=='cyclone-rc':
                for s in SIDES:self.jet(s*11,bottom+7,29,6,23)
                self.rib(0,bottom+14,41,41,2,9)
            if key=='utv':self.rib(0,bottom+6,26,31,10,29)
            if key=='stv':self.wheel(0,bottom+7,31,9,7)
        elif miner:
            self.cab(-14 if key=='roc' else 3,21,bottom,35,24,key=='roc')
            self.rib(-7,bottom+6,26,27,13,28)
            for z in range(15,39,4):self.rib(-7,bottom+13,z,18,2,2)
            x=19
            if key=='roc-ds':self.cab(-32,x,bottom,24,17,True);x=25
            self.bar((x,bottom,22),(x,52,-6),4)
            self.bar((x,52,-6),(x,38,-36),3.5)
            self.bar((x-3,29,20),(x-3,47,-6),1.4)
            self.rib(x,49,-6,11,10,13)
            self.jet(x,36,-42,6,17)
        elif key in ('raptor','pelican','mule','csv'):
            self.cab(-21,29,bottom,40,24)
            self.rib(0,bottom+1,22,36,5,44)
            for side in SIDES:
                self.rib(side*18,bottom+5,23,2,8,41)
                if key=='mule':
                    self.bar((side*12,2,-43),(side*12,41,-43),1.7)
                    self.rib(side*12,3,-54,4,2,29)
                if key=='raptor':
                    self.bar((side*13,10,-41),(side*20,5,-52),2)
                    self.bar((side*20,2,-52),(side*20,6,-52),13,24)
            if key=='raptor':self.rib(0,bottom+12,22,33,24,40,5)
            if key=='pelican':self.rib(0,bottom+6,42,37,13,4)
            if key=='csv':
                for z in range(4,43,5):self.rib(0,bottom+4,z,32,1,2)
        else:
            grey=key in ('mtc','mdc','mfc')
            self.cab(-26,35,bottom,40,16 if grey else 21)
            self.rib(0,bottom+8,17,40,21,56,4)
            for s in SIDES:
                for z in range(-5,43,10):self.rib(s*19,bottom+9,z,3,19,8)
                self.bar((s*17,bottom+19,-3),(s*17,bottom+19,38),1.12)
            if key=='mdc':self.tubes(20,bottom+25,34)
            elif key=='mfc':
                for z in range(2,39,6):self.rib(0,bottom+20,z,32,6,5)
            elif key=='medivac':
                self.rib(0,bottom+20,17,31,6,39)
                self.rib(0,bottom+24,17,21,1,6);self.rib(0,bottom+24,17,6,1,21)
            elif key=='lynx':self.shell([(-8,0,bottom+17,17,5),(22,0,bottom+20,17,7),(42,0,bottom+12,14,6)],.42)
            else:self.guns(-1,bottom+23,17,2,29 if grey else 22)

def draft(key):
    v=Vehicle()
    if key.startswith(('pulse','nox','dragonfly','hoverquad','x1')):v.bike(key)
    elif key.startswith('atls'):v.suit(key)
    elif key in ('nova','storm','storm-aa'):v.tank(key)
    else:v.rover(key)
    points,faces=v.model()
    assert np.isfinite(points).all(),key
    return align(points,'xyz'),faces

def generate():
    rows=json.loads((HERE/'ground-vehicles.json').read_text('utf8'))
    for scan in sorted(set(row['scan'] for row in rows)):
        if sys.argv[1:] and scan not in sys.argv[1:]:continue
        print(scan,save(scan,*draft(scan[3:]),236),flush=True)

def thumbnails():
    from playwright.sync_api import sync_playwright
    from build_live import bundle
    roster=json.loads((HERE/'ground-vehicles.json').read_text('utf8'))
    images={}
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('CHROME',r'C:\Program Files\Google\Chrome\Application\chrome.exe'),
                             headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking'])
        page=b.new_page()
        page.set_content('<canvas style="width:230px;height:230px"></canvas>')
        page.add_script_tag(content=bundle())
        page.evaluate('window.hangar=window.createHangar();void(0)')
        for row in roster:
            scan=row['scan']
            if scan in images:continue
            data=(HERE.parent/'Models/Fleet'/(scan+'.glb')).read_bytes()
            images[scan]=page.evaluate("""([bytes,angle])=>{
              const c=document.querySelector('canvas'),out=document.createElement('canvas');
              hangar.render(Uint8Array.from(atob(bytes),x=>x.charCodeAt(0)),c,...angle,1,false);
              out.width=out.height=112;
              const ctx=out.getContext('2d');ctx.imageSmoothingQuality='high';ctx.drawImage(c,0,0,112,112);
              return out.toDataURL('image/webp',.88);
            }""",[base64.b64encode(data).decode(),row['angle']])
            assert len(images[scan])>550,scan
        b.close()
    (HERE/'ground-previews.json').write_text(json.dumps(images,indent=2)+'\n',encoding='ascii')

if __name__=='__main__':
    generate()
    thumbnails()
