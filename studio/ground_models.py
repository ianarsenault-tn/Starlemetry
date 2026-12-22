"""Original vehicle holograms. X right, Y up, Z aft. No extracted game art.
Run after changes to the ground roster, then rebuild the digest inventory.
"""
import base64, json, math, os, sys
from pathlib import Path
import numpy as np
from hull_sections import Draft
from scan import align, save
from vehicle_profiles import DESIGNS

HERE=Path(__file__).resolve().parent
SIDES=(-1,1)

class Vehicle(Draft):
    def __init__(self):
        super().__init__()
        self.material=[]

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

    def finish(self,level,fn,*args):
        """Apply one reflectance to all faces emitted by a detail."""
        start=len(self.faces)
        fn(*args)
        self.material.append((start,len(self.faces),level))

    def panel(self,x,y,z,w,h,d,level=.72):
        self.finish(level,self.rib,x,y,z,w,h,d,.32,.25,12)

    def rail(self,pts,r):
        for a,b in zip(pts,pts[1:]):self.bar(a,b,r)

    def disk(self,x,y,z,r,d):
        self.bar((x,y-d*.5,z),(x,y+d*.5,z),r,24)

    def plate(self,x,width,outline):
        """Extrude a convex side elevation defined by (z,y) pairs."""
        start=len(self.vertices)
        n=len(outline)
        for s in SIDES:self.vertices.extend((x+s*width/2,y,z) for z,y in outline)
        for i in range(n):
            a=start+i
            b=start+(i+1)%n
            self.faces.extend([(a,a+n,b),(b,a+n,b+n)])
        for t in (start,start+n):
            for i in range(1,n-1):self.faces.append((t,t+i,t+i+1))

    def wheel(self,x,y,z,r,w,style='lug'):
        s=np.sign(x) or 1
        def turn(sections):
            start=len(self.vertices)
            self.shell([(k*w,0,0,j*r,j*r) for k,j in sections],1,40)
            self.vertices[start:]=[(x+s*d,y+v,z+u) for u,v,d in self.vertices[start:]]
        self.finish(.47,turn,[(-.49,.61),(-.5,.83),(-.38,.955),(-.22,.984),(.22,.984),
                  (.39,.958),(.5,.82),(.51,.64),(.46,.59),(.35,.56)])
        turn([(.34,.57),(.51,.63),(.535,.58),(.47,.53),(.34,.49),(.34,.34),(.52,.27),(.55,.23)])
        if style=='cover':
            turn([(.49,.68),(.55,.69),(.59,.6),(.59,.32),(.61,.32),(.61,.21)])
            for i in SIDES:self.panel(x+s*.62*w,y,z+i*r*.49,w*.08,r*.15,r*.33)
        else:
            for j in range(8):
                a=math.tau*j/8
                c,t=math.cos(a),math.sin(a)
                self.bar((x+s*.5*w,y+.22*r*c,z+.22*r*t),(x+s*.44*w,y+.57*r*c,z+.57*r*t),r*.061,6)
            self.panel(x+s*.56*w,y,z,w*.1,r*.27,r*.27)
        # Individual stepped off-road tread blocks, with smoother flotation tires on miners.
        for j in range(24):
            a=math.tau*j/24
            c,t=math.cos(a),math.sin(a)
            if style=='float' and j%3:continue
            for hand in SIDES:
                p=len(self.vertices)
                self.finish(.63,self.rib,0,0,0,w*.43,.085*r,r*(.18 if style!='float' else .105),.18,.3,8)
                self.vertices[p:]=[(x+hand*w*.21+u,y+c*(v+.976*r)-t*(d+hand*.31*u),
                                     z+t*(v+.976*r)+c*(d+hand*.31*u)) for u,v,d in self.vertices[p:]]
        if x:
            self.bar((0,y,z),(x,y,z),.16*r)
            for e in SIDES:
                self.bar((x*.4,y+r*.36,z+e*r*.63),(x,y,z),.09*r)
            self.bar((x*.51,y+r*.97,z+.28*r),(x*.88,y,z),.13*r)

    def running(self,axles,track,r,w,style='lug'):
        for z in axles:
            for s in SIDES:self.wheel(s*track,r,z,r,w,style)

    def seats(self,z,y,spread=7):
        for x in ([-spread,spread] if spread else [0]):
            w=spread*1.45 if spread else 12
            self.panel(x,y,z,w,3,12,.4)
            self.finish(.52,self.plate,x,w,[(z+4,y),(z+7,y),(z+10,y+12),(z+6,y+12)])
            self.rib(x,y+13,z+8,w*.66,3,3)
            self.bar((x,y+4,z-6),(x,y+7,z-3),.85)
            self.bar((x-3,y+7,z-3),(x+3,y+7,z-3),.85)

    def nose(self,z,y,w,h,d):
        # Faceted forward glass and tapered roof over a sealed driver's compartment.
        self.finish(.32,self.shell,[(z,0,y,w*.45,1),(z+d*.29,0,y+h/2,w*.435,h/2),
                           (z+d*.78,0,y+h/2,w*.42,h/2),(z+d,0,y+h*.29,w*.47,h*.29)],.27,16)
        self.rib(0,y+h,z+d*.54,w*.89,1.8,d*.59,1)
        self.panel(0,y+h+.9,z+d*.52,w*.56,.75,d*.35)
        for s in SIDES:
            self.rail([(s*w*.44,y,z),(s*w*.4,y+h,z+d*.27),(s*w*.4,y+h,z+d*.82),
                       (s*w*.47,y,z+d)],1.04)
            self.bar((s*w*.44,y,z),(s*w*.47,y,z+d),1.25)
            self.panel(s*w*.35,y+h,z+d*.23,4,1.3,1.5,1.7)

    def slats(self,x,y,z,w,d,n):
        self.panel(x,y,z,w,1,d,.34)
        for i in range(n):
            self.rib(x,y+.65,z+d*((i+.5)/n-.5),w*.94,.72,d*.47/n,.1,.22,8)

    def barrel(self,x,y,z,length,r,lift=0):
        def p(t):return (x,y+t*lift,z-t*length)
        self.bar(p(0),p(1),r,12)
        for a,b,k in [(0,.31,1.67),(.34,.37,1.4),(.83,.96,1.43),(.965,1,1.26)]:
            self.bar(p(a),p(b),r*k,12)
        self.finish(.26,self.bar,p(.998),p(1.015),r*.79,10)

    def turret(self,z,y,w,long=20):
        self.disk(0,y,z,w*.48,2.6)
        self.rib(0,y+2,z,w*.77,4.2,w*.62,1)
        for s in SIDES:
            self.rib(s*w*.4,y+2,z-2,w*.29,3.8,8)
            self.barrel(s*w*.4,y+2,z-4,long,.83,1.5)
        self.panel(0,y+4,z-2,4,2.3,3,.48)

    def auxilia(self):
        self.running([-30,-14,18,34],16,7.7,6.4,'cover')
        self.shell([(-49,0,15,6,2),(-38,0,13,13,7),(-18,0,12,14,8),
                    (33,0,12,14,8),(45,0,14,11,5)],.36,16)
        self.shell([(-51,0,21,8,2),(-46,0,21,14,4),(-29,0,22,18,6),
                    (-13,0,22,17,6),(-8,0,21,15,4)],.28,12)
        self.panel(0,21,-51,14,4,1,.28)
        self.finish(.32,self.shell,[(-50,0,23,8,1.7),(-37,0,26,11,2.6),(-25,0,26,10,2.6)],.26,12)
        self.rib(0,28,-27,24,2,19)
        self.turret(-24,29,10,11)
        for s in SIDES:
            self.rail([(s*8,23,-51),(s*11,29,-36),(s*12,29,-17)],.82)
            self.bar((s*5,9,-42),(s*9,19,-50),1)
            self.panel(s*13,20,-46,4,1.9,1,1.7)
            self.plate(s*15,4,[(-41,17),(-27,26),(-12,26),(-10,18)])
            for z in (-22,26):
                self.plate(s*16,8,[(z-17,14),(z-14,17.7),(z+14,17.7),(z+17,14),(z+14,16),(z-14,16)])
                self.bar((s*19,17,z-14),(s*19,17,z+14),.75)
            self.rib(s*15,13,2,7,18,12,2)
            self.panel(s*18.6,13,2,1,13,9)
            for h in (6,10,16):self.rib(s*19,h,2,1,1,8)
            self.slats(s*13,18,25,6,29,9)
            self.bar((s*13,21,-11),(s*13,34,-9),.32)
        self.rib(0,20,21,24,4,48,2)
        self.shell([(-7,0,22,13,4),(-3,0,23,15,7),(36,0,23,15,7),(45,0,22,12,5)],.29,12)
        self.panel(0,22,45,18,13,2)
        for s in SIDES:
            for z in (1,12,23,34):
                self.panel(s*15,23,z,1.5,10,9)
                self.rib(s*15.8,26,z,1,1,6)
            self.rail([(s*12,29,-1),(s*12,31,4),(s*12,31,37),(s*12,26,42)],.75)
        self.rib(0,30,18,21,5,32,3)
        for w,d in [(12,4),(4,12)]:self.panel(0,33,18,w,1.2,d,1.9)
        for s in SIDES:self.rib(s*11,28,42,3,4,5)

    def buggy(self,key):
        golf=key=='ptv'
        r=10 if golf else 13
        self.running([-32,32],25,r,r)
        self.shell([(-45,0,r+2,15,3),(-32,0,r+4,18,5),(-12,0,r,17,5),(10,0,r,17,5),(38,0,r+5,16,4)],.32,12)
        h=r+5
        self.seats(-2,h,8)
        if golf:
            self.shell([(-46,0,15,14,6),(-38,0,17,20,9),(-26,0,19,19,9),(-20,0,18,18,4)],.67)
            self.panel(0,22,-44,34,4,2,.35)
            self.finish(.4,self.plate,0,34,[(-37,25),(-36,23),(-9,46),(-11,47)])
            self.rib(0,19,31,37,9,21)
            for s in SIDES:
                self.rail([(s*17,26,-37),(s*17,44,-15),(s*17,46,-10)],1.15)
                self.rail([(s*17,26,-28),(s*17,11,-12),(s*17,11,8),(s*17,27,22),(s*17,26,36)],1.9)
                self.bar((s*17,46,-10),(s*17,35,-23),1)
                self.panel(s*14,22,-45,5,3,2,1.6)
                self.bar((s*12,21,28),(s*12,29,28),1.2)
            self.bar((-17,46,-10),(17,46,-10),1.2)
            self.bar((-12,29,28),(12,29,28),1.5)
            return
        roof=h+23
        self.shell([(-47,0,h,13,2),(-42,0,h+3,17,5),(-21,0,h+6,19,6),(-16,0,h+4,17,3)],.3,12)
        self.panel(0,h+1,-46,20,6,2,.38)
        self.slats(0,h+11,-26,15,7,4)
        for s in SIDES:self.bar((s*12,h+6,-44),(s*13,h+12,-22),.83)
        self.rib(0,h+2,29,34,6,32)
        self.rib(0,roof,0,36,2,24,3)
        for s in SIDES:
            self.plate(s*17,4,[(-24,h+9),(-20,h+8),(-9,roof-2),(-13,roof+1)])
            self.rail([(s*16,h+9,-22),(s*18,roof,-12),(s*18,roof,10),
                       (s*18,h+4,27),(s*18,h-2,39)],1.63)
            self.rail([(s*18,h+6,-23),(s*17,h-4,-8),(s*17,h-4,6),(s*18,roof,10)],1.7)
            self.plate(s*19,3,[(5,h-5),(11,roof),(26,h+4),(23,h)])
            self.rail([(s*16,h-5,-13),(s*21,h-5,-9),(s*21,h-5,9),(s*17,h-4,14)],1.15)
            self.bar((s*10,h-4,-39),(s*10,h+1,-47),1)
            self.panel(s*13,h+3,-44,6,2,2,1.65)
            self.rib(s*17,h+6,32,3,6,24)
            self.plate(s*23,14,[(-44,h+7),(-39,h+12),(-22,h+12),(-15,h+6),(-39,h+9)])
            self.rib(s*24,h+11,32,13,2,22)
            self.panel(s*25,h+9,-43,7,3,2,1.6)
        self.rib(0,h+10,32,38,10,28)
        self.panel(0,h+15,31,31,1,23,.48)
        self.rib(0,roof+2,-9,19,2,5)
        for s in SIDES:self.rib(s*20,roof,-13,5,4,5)

    def mfc(self):
        r=14
        self.running([-31,30],25,r,12)
        self.shell([(-48,0,20,13,6),(-36,0,19,18,10),(-13,0,18,20,11),
                    (24,0,18,19,11),(46,0,19,16,8)],.34,16)
        self.nose(-46,26,37,13,38)
        self.rib(0,18,-47,28,9,5)
        self.panel(0,19,-50,20,7,2,.38)
        for s in SIDES:
            self.rail([(s*13,11,-42),(s*14,15,-51),(s*14,24,-49)],1.35)
            self.plate(s*23,13,[(-44,22),(-38,28),(-19,28),(-13,24),(-15,23),(-40,25)])
            self.panel(s*22,25,-43,7,3,3,1.8)
            self.bar((s*18,23,-39),(s*19,29,-15),1.3)
            self.plate(s*19,3,[(-16,25),(-9,35),(7,34),(16,22),(10,13),(-11,13)])
            self.panel(s*20,26,0,1.8,9,13,.45)
            self.rail([(s*20,17,-15),(s*22,11,-11),(s*22,11,8),(s*20,17,13)],1.2)
            self.rib(s*23,2*r+2,30,13,2,24)
            self.panel(s*15,22,46,4,5,2,1.5)
            self.bar((s*16,27,35),(s*16,42,39),.46)
        self.rib(0,22,-48,23,13,4,1.7)
        self.panel(0,22,-50,19,9,1.3,.44)
        for s in SIDES:
            self.rail([(s*11,12,-49),(s*12,27,-49),(s*15,38,-33)],.89)
            self.bar((s*15,38,-33),(s*15,39,-8),1.15)
            self.panel(s*19,33,-17,2.3,5,11,.27)
        self.rib(0,30,-3,33,13,23,4)
        self.panel(0,39,-34,23,2,2,1.5)
        self.plate(0,33,[(3,24),(6,36),(26,40),(40,36),(44,24)])
        for s in SIDES:
            self.plate(s*17,2,[(8,25),(10,35),(26,38),(38,34),(38,27)])
            self.rail([(s*14,37,4),(s*14,41,26),(s*14,36,40)],1)
        self.rib(0,31,32,35,17,26,3)
        self.slats(0,40,30,28,17,5)
        self.panel(0,29,46,26,19,2,.42)
        self.rib(0,31,48,22,3,4)

    def utility(self,key):
        self.running([-24,28],22,10,9)
        self.rib(0,14,1,45,10,86,3)
        self.nose(-43,18,43,32,39)
        self.rib(0,16,-42,43,9,6)
        self.panel(0,49,-34,23,3,4,1.7)
        for s in SIDES:
            self.rib(s*18,24,-43,3,15,4)
            self.panel(s*18,26,-45,2,11,1,1.8)
            self.bar((s*18,43,-31),(s*25,45,-34),.95)
            self.rib(s*25,42,-34,4,8,3)
            self.rib(s*22,22,27,10,2,19)
        if key=='raptor':
            self.shell([(-4,0,34,20,17),(25,0,33,21,16),(43,0,31,19,13)],.38,18)
            for s in SIDES:
                self.bar((s*12,13,-35),(s*17,6,-49),2)
                self.disk(s*17,6,-48,10,4)
                self.finish(.48,self.disk,s*17,3,-48,12,4)
                self.rail([(s*20,22,33),(s*22,39,31),(s*19,46,14)],1)
            self.slats(0,49,24,19,13,6)
        else:
            self.rib(0,21,22,43,5,47)
            self.panel(0,24,22,36,1,43,.51)
            for z in range(3,44,6):self.rib(0,25,z,34,1,2)
            for s in SIDES:self.rib(s*21,28,22,3,12,46)
            self.rib(0,28,44,43,13,3)

    def suit(self,key):
        geo='geo' in key
        # Open operator harness inside a high, narrow exoskeleton.
        self.rib(0,65,10,26,42,12,3)
        self.panel(0,68,3,16,29,6,.33)
        self.panel(0,52,-2,18,5,16,.42)
        self.rib(0,49,2,31,8,17,2)
        self.rib(0,89,5,25,6,17,2)
        self.panel(0,88,-5,17,3,3,1.7)
        if geo:
            self.rib(0,69,21,21,25,13,3)
            self.slats(0,82,21,17,8,4)
        for s in SIDES:
            self.rail([(s*9,51,-5),(s*10,67,-10),(s*10,83,-8),(s*9,89,1)],1.4)
            self.bar((s*9,80,4),(s*21,80,4),4.4,16)
            self.bar((s*21,81,4),(s*26,57,-2),3.3)
            self.plate(s*23,9,[(-3,83),(9,80),(4,60),(-6,56)])
            self.panel(s*27,70,1,1.2,12,6)
            self.bar((s*19,56,-2),(s*31,56,-2),5,16)
            self.bar((s*20,81,2),(s*17,61,-1),1.1)
            self.bar((s*26,57,-3),(s*23,61,-21),3.4)
            self.rib(s*23,61,-16,9,8,15,2)
            self.rib(s*23,63,-23,9,8,18,2)
            self.barrel(s*23,63,-29,21,1.9)
            self.panel(s*23,68,-24,5,2,10)
            # Independent hip, knee, ankle and exposed piston assemblies.
            self.bar((s*9,49,1),(s*13,29,-8),4.7)
            self.plate(s*12,11,[(-12,31),(-4,47),(5,47),(0,30)])
            self.bar((s*6,29,-7),(s*18,29,-7),5.3,16)
            self.rib(s*12,30,-11,11,13,7,2)
            self.bar((s*13,27,-7),(s*14,8,2),4.1)
            self.plate(s*14,9,[(-11,24),(-4,24),(6,8),(-3,6)])
            self.bar((s*18,27,-4),(s*18,8,4),1.48)
            self.rib(s*14,4,-3,14,7,22,3)
            self.panel(s*14,1,-4,15,2,23,.45)
            self.rib(s*14,5,-13,13,4,9,1.2)
            if geo:
                self.rib(s*15,65,17,7,21,9,2)
                self.jet(s*16,58,18,4,10)

    def pulse(self):
        self.rib(0,1,6,9,5,35,3,.66)
        self.panel(0,4,9,8,3,19,.41)
        self.bar((0,1,-8),(0,10,-3),1.27)
        for s in SIDES:
            self.rail([(0,10,-3),(s*6,10,-5),(s*10,9,-2)],.86)
            self.rail([(s*4,1,9),(s*7,-5,4),(s*9,-5,4)],.91)
        self.shell([(-46,0,-2,5,4),(-38,0,1,9,7),(-19,0,5,10,7),(-7,0,6,7,4)],.57)
        self.rib(0,-5,-27,13,5,31,3)
        self.barrel(0,-6,-33,25,1.83)
        self.jet(0,3,31,7,28)
        for s in SIDES:
            self.plate(s*9,4,[(-43,-5),(-37,6),(-16,12),(-9,7),(-18,-1)])
            self.jet(s*8,-4,9,3.8,19)
            self.plate(s*6,3,[(15,4),(26,15),(44,18),(39,6)])
            self.bar((s*7,3,-28),(s*7,6,-16),.82)

def draft(key):
    v=Vehicle()
    if key in DESIGNS:DESIGNS[key](v,key)
    elif key=='auxilia':v.auxilia()
    elif key in ('utv','ptv'):v.buggy(key)
    elif key=='mfc':v.mfc()
    elif key in ('raptor','pelican'):v.utility(key)
    elif key=='pulse':v.pulse()
    elif key in ('atls-ikti','atls-geo-ikti'):v.suit(key)
    else:raise ValueError(key)
    points,faces=v.model()
    reflectance=np.ones(len(faces),dtype='f')
    for a,b,level in v.material:reflectance[a:b]=level
    assert np.isfinite(points).all(),key
    return align(points,'xyz'),faces,reflectance

def generate():
    rows=json.loads((HERE/'ground-vehicles.json').read_text('utf8'))
    scans={row['scan'] for row in rows}
    todo=set(sys.argv[1:]) or scans
    if todo-scans:raise ValueError(sorted(todo-scans))
    for scan in sorted(todo):
        points,faces,levels=draft(scan[3:])
        density=352 if scan[3:] in DESIGNS else 272
        print(scan,save(scan,points,faces,density,levels),flush=True)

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
