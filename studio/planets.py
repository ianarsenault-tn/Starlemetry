"""Build original, animated glTF worlds for Starlemetry. No downloaded art or game files."""
import io, json, math, os, struct, sys, time
from pathlib import Path
import numpy as np
from numba import njit, prange, set_num_threads
from PIL import Image
from scipy.ndimage import gaussian_filter
from atmospheres import has_clouds

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'Models'
OUT.mkdir(exist_ok=True)
NAMES = ['Hurston', 'Crusader', 'ArcCorp', 'microTech']
NAMES += ['Pyro-I','Monox','Bloom','Pyro-IV','Pyro-V','Terminus','Nyx-I','Nyx-II','Nyx-III']
NAMES += 'Arial Aberdeen Magda Ita Cellin Daymar Yela Lyria Wala Calliope Clio Euterpe Adir Fairo Fuego Ignis Vatra Vuur Delamar'.split()
WEATHER = np.array([has_clouds(name.replace('-', ' ')) for name in NAMES])
# Basins, highlands and weather opacity. Geography is seeded in spherical coordinates.
PALETTE = np.array([
    [56,28,26,255,174,77,.58], [77,21,18,244,132,82,.24],
    [35,66,40,193,186,111,.77], [46,54,75,204,217,217,.38],
    [0]*7, [52,55,73,181,174,166,.55], [14,48,26,140,181,92,.63],
    [90,51,32,213,184,66,.96], [0]*7,
    [70,51,36,230,174,94,.13],[88,53,24,226,167,62,.78],[85,66,56,205,186,165,.08],
    [58,47,40,169,144,104,.06],[50,49,56,182,169,142,.02],[103,66,42,244,213,151,.12],
    [61,72,83,222,232,229,.19],[62,89,112,205,230,243,.35],[44,60,69,132,159,163,.08],
    [44,45,59,181,186,203,.48],[34,81,92,192,227,215,.23],[73,81,92,241,245,241,.43],
    [65,43,34,206,161,115,.08],[51,43,57,174,163,155,.22],[84,41,31,245,137,62,.12],
    [56,49,41,194,158,107,.15],[88,55,44,207,149,109,.06],[44,51,57,162,174,172,.1],
    [43,41,44,171,154,139,0]
],dtype='f8')
set_num_threads(min(12, os.cpu_count() or 1))
pi = math.pi
grid = np.random.default_rng(2942).uniform(-1,1,(64,64,64)).astype('f4')

def basin_fields():
    # Centres on a sphere, so a basin crosses UV seams without a split rim.
    rng=np.random.default_rng(5104)
    axes=rng.normal(size=(len(NAMES),24,3))
    axes/=np.linalg.norm(axes,axis=-1,keepdims=True)
    radii=rng.uniform(.055,.23,size=axes.shape[:2])
    radii[:,::6]*=1.5
    return np.concatenate([axes,radii[...,None]],axis=-1)

BASINS=basin_fields()

@njit(fastmath=True)
def impact(k,x,y,z,warp):
    h,tone=0.,0.
    for i in range(BASINS.shape[1]):
        p=BASINS[k,i]
        dist2=2*(1.-(x*p[0]+y*p[1]+z*p[2]))/(p[3]*p[3])
        if dist2>2.56:continue
        r=math.sqrt(max(0.,dist2))*(1.+.065*warp)
        rim=math.exp(-((r-1.)*12)**2)
        bowl=1.-smooth(.63,1.,r)
        peak=math.exp(-r*r*42.)
        rays=math.exp(-((r-1.12)*5.4)**2)*(.45+.47*warp)
        h+=p[3]*(.55*rim-.78*bowl+.44*peak)
        tone+=.14*rim-.14*bowl+.11*peak+.15*rays
    return h,tone

@njit(inline='always')
def mix(a,b,t):
    return a + (b-a)*t

@njit(inline='always')
def smooth(a,b,v):
    u=max(0.,min(1.,(v-a)/(b-a)))
    return u*u*(3-2*u)

@njit(fastmath=True)
def n(x,y,z):
    a,b,c=math.floor(x),math.floor(y),math.floor(z)
    s,t,u=x-a,y-b,z-c
    s,t,u=s*s*(3-2*s),t*t*(3-2*t),u*u*(3-2*u)
    a,b,c=a&63,b&63,c&63
    d,e,f=(a+1)&63,(b+1)&63,(c+1)&63
    return mix(mix(mix(grid[c,b,a],grid[c,b,d],s),mix(grid[c,e,a],grid[c,e,d],s),t),
               mix(mix(grid[f,b,a],grid[f,b,d],s),mix(grid[f,e,a],grid[f,e,d],s),t),u)

@njit(fastmath=True)
def fb(x,y,z,octaves,gain=.52):
    v=0.
    amp=1.
    for j in range(octaves):
        v+=amp*n(x,y,z)
        x,y,z=1.217*x+1.623*y+19.,-1.298*x+.974*y+1.217*z+7.,.974*x-.731*y+1.623*z+41.
        amp*=gain
    return v

@njit(fastmath=True)
def ridged(x,y,z):
    v=0.
    amp=.55
    prev=1.
    for j in range(7):
        q=max(0.,1.-1.75*abs(n(x,y,z)))**2
        v+=amp*prev*q
        prev=min(1.,q*1.65+.12)
        x,y,z=1.217*x+1.623*y+19.,-1.298*x+.974*y+1.217*z+7.,.974*x-.731*y+1.623*z+41.
        amp*=.51
    return v

@njit(fastmath=True)
def swirl(lon,lat,cx,cy,sx,sy,amount):
    dx=lon-cx
    dx=dx-round(dx/(2*pi))*2*pi
    dy=(lat-cy)/sy
    dx/=sx
    dd=dx*dx+dy*dy
    if dd>=6.25:
        return lon,lat,0.
    q=amount*(math.exp(-dd*.88)-.00408677)
    sn,cs=math.sin(q),math.cos(q)
    return lon+sx*((cs-1)*dx-sn*dy),lat+sy*(sn*dx+(cs-1)*dy),math.exp(-dd*2)

@njit(fastmath=True)
def clouds(lon,lat,k):
    gx,gy,gz=math.sin(lon)*math.cos(lat),math.sin(lat),math.cos(lon)*math.cos(lat)
    eddy=fb(gx*12,gy*12,gz*12,6,.56)
    eddy2=fb(gx*25,gy*25+43,gz*25,6,.6)
    a=lon+1.83*k+.027*eddy
    b=lat+.014*eddy2*math.cos(lat)
    a,b,q1=swirl(a,b,-.68+1.83*k,.32,.214,.19,3.25)
    a,b,q2=swirl(a,b,.35+1.83*k,-.55,.37,.28,-1.96)
    a,b,q3=swirl(a,b,1.72+1.83*k,.57,.37,.23,2.5)
    a,b,q4=swirl(a,b,-2.2+1.83*k,-.25,.35,.3,-2.1)
    a+=.25*math.sin(b*5+.35)
    xx,yy,zz=math.sin(a)*math.cos(b),math.sin(b),math.cos(a)*math.cos(b)
    dx=fb(xx*5+48,yy*5,zz*5,6,.48)
    dy=fb(xx*5,yy*5+28,zz*5,6,.48)
    x=xx+.082*dx
    y=yy+.073*dy
    z=zz+.06*dx
    base=fb(x*4+21,y*6,z*4,5,.55)
    w=fb(x*11+7,y*28,z*9,7,.63)
    fine=fb(gx*128,gy*134,gz*135,4,.62)
    patch=base*.68+w*.53+fine*.31+.14*(q1+q2+q3+q4)+.16*eddy2
    mass=smooth(-.11,.63,patch)
    haze=smooth(.22,1.,w+.28*base)*.37
    density=min(1.,mass*(.77+.2*fine)+haze)
    if k==0: return .5*density
    if k==2: return .24*density
    return min(.96,density*.98)

@njit(fastmath=True)
def gas(lon,lat):
    eddy=fb(18*math.sin(lon)*math.cos(lat),18*math.sin(lat),18*math.cos(lon)*math.cos(lat),6,.54)
    a,b=lon+.017*eddy,lat+.009*eddy*math.cos(lat)
    a,b,q=swirl(a,b,-.42,-.17,.32,.15,-4.24)
    a,b,r=swirl(a,b,.49,.46,.22,.118,3.7)
    a,b,s=swirl(a,b,-.93,.315,.167,.087,4.)
    a,b,t=swirl(a,b,1.85,-.42,.64,.24,4.2)
    a,b,u=swirl(a,b,-2.4,.13,.34,.13,-4.96)
    x,y,z=math.sin(a)*math.cos(b),math.sin(b),math.cos(a)*math.cos(b)
    z+=4.25
    w=fb(x*4+8,y*7,z*4,6,.51)
    turbulence=fb(x*21,y*19,z*21,6,.58)
    j=b+.046*w+.018*turbulence+.013*math.sin(a*4+b*16)*math.cos(b)
    k=j+.013*fb(x*26,j*40,z*26,6,.55)
    roll=fb(x*2,k*32,z*2,6,.52)
    lace=fb(x*19+4,k*84,z*17,5,.58)
    fine=fb(x*76,k*178,z*76,4,.55)
    burgundy=.14*math.sin(k*14+1.32)+.08*math.sin(k*39)+.08*math.sin(k*7-.4)+.06*math.sin(k*81)
    p=.56+burgundy+.28*roll+.17*lace+.079*fine+.075*w-.46*q+.21*r+.21*t-.29*u
    upper=smooth(.27,.88,lace*.66+fine*.28+roll*.5+w*.3)
    warm=.5+.5*math.sin(k*10+roll+w*.72)
    rr=mix(68.+warm*45,238.,smooth(.03,.67,p))
    gg=mix(50.+warm*11,145.+warm*19,smooth(.0,.58,p))
    bb=mix(93.-warm*21,148.-warm*38,smooth(.08,.57,p))
    v=min(1.,smooth(.51,1.03,p)+upper*.43)
    return mix(rr,255.,v),mix(gg,235.,v),mix(bb,221.,v),.02*p+.018*lace,.31*upper

@njit(fastmath=True)
def urban(x,y,z,lon,lat):
    # Regional power grids, linking corridors, small lit districts and distinct roof levels.
    urbanity=fb(x*8+51,y*8,z*8,6,.57)
    districts=fb(x*23,y*25,z*23,5,.58)
    a,b=x*416+y*155+z*79,y*394-z*180-x*134
    co=math.floor(a/18)*12.+math.floor(b/14)*.193
    si=math.sin(co)
    cs=math.cos(co)
    ax,ay=a*cs+b*si,b*cs-a*si
    blk=n(math.floor(ax*.44),math.floor(ay*.44),math.floor(z*73))
    district=n(math.floor(a/8),math.floor(b/6),math.floor(z*34))
    street=min(abs(ax/3.85-round(ax/3.85)),abs(ay/3.14-round(ay/3.14)))
    road=1-smooth(.012,.091,street)
    artery=max(0.,1.-abs(fb(x*7.2,y*8+3.,z*8,3,.25)) * 65.)
    ring=1.-smooth(.006,.06,abs(math.sqrt((a-34*round(a/34))**2+(b-34*round(b/34))**2)-5.3))
    grid=road*.55+.6*artery+.45*ring
    power=smooth(-.36,.56,urbanity*.86+districts*.66+.23*district)
    fine=n(x*820,y*820,z*820)
    light=power*(.12+grid*.86+smooth(.15,.72,blk*.82+fine*.49))+.095*grid+.51*artery
    light*=.28+1.22*smooth(-.37,.54,fine+.4*blk)
    fac=.49+.28*district+.22*blk+.22*districts+.16*fine-.12*grid
    # Cluster the lit districts around the brighter transport corridors.
    centre=smooth(-.35,.41,district+.53*districts)
    return fac, min(1.,light*(.34+.99*centre)+.16*artery),float(blk+district*.6)

@njit(parallel=True,fastmath=True)
def build(k,H,W):
    data=np.empty((H,W,7),np.float32)
    for i in prange(H):
        lat=pi*(.5-(i+.5)/H)
        cl=math.cos(lat)
        y=math.sin(lat)
        for j in range(W):
            lon=2*pi*((j+.5)/W-.5)
            x,z=math.sin(lon)*cl,math.cos(lon)*cl
            if k==1 or k==8 or k==12:
                rr,gg,bb,alt,c=gas(lon if k==1 else lon+k*.86, -lat if k==8 else lat)
                if k==8:
                    rr,gg,bb=gg*1.06,rr*.83+12,bb*.49+gg*.17
                if k==12:
                    rr,gg,bb=gg*.56,rr*.65+37,gg*.53+128
                belt=math.sin(47*lat+1.8*n(x*6+k,y*13,z*6))
                c*=.88+.11*belt
                rr,gg,bb=rr+5*belt,gg+3*belt,bb+1.5*belt
                lights=sea=0.
            else:
                a=x*2.07+15*k+1
                b=y*2.07+7.6
                d=z*2.07+6*k
                x1=a+.27*fb(a*1.55+21,b*1.55,d*1.55,5)
                y1=b+.25*fb(a*1.7,b*1.7+9,d*1.7,5)
                z1=d+.24*fb(a*1.83,b*1.83,d*1.83+6,5)
                land=fb(x1,y1,z1,9,.55)
                small=fb(x*37,y*37,z*37+2,6,.63)
                fine=fb(x*155,y*154,z*155+14,4,.6)
                ridges=ridged(x1*4,y1*4,z1*4)
                detail=fb(x1*3.3+23,y1*3.3,z1*3.3,7)
                alt=.17*land+.73*ridges*smooth(-.24,.44,detail)+.047*small+.017*fine
                e=land+.09*small+.043*fine
                c=clouds(lon,lat,k) if WEATHER[k] else 0.
                polar=smooth(.76,.99,abs(y))
                if k>=4:
                    rock=PALETTE[k-4]
                    c*=rock[6]
                    lights=sea=0.
                    value=detail*.32+e*.49+.21*small+ridges*.4
                    province=fb(x*1.74+k*3.1,y*1.43,z*1.93+23,5)
                    basin=0.
                    if k>=13:
                        basin=smooth(-.32,.13,province+.14*detail)
                        value=.38*value+.43*province+.32*basin-.10
                        alt*=.28+.81*basin
                        h,tone=impact(k,x,y,z,detail+.45*small)
                        strength=1.17 if k in (17,21,25,31) else .45 if k in (18,20,23,24) else .72
                        value+=tone*strength
                        alt+=h*strength
                    else:
                        value+=.31*province
                    # Faceted impact basins with brighter ejecta around their rims.
                    if k>=13:
                        for freq in (8.,23.,62.):
                            xx,yy,zz=x*freq+k,y*freq,z*freq
                            u,v,w=math.floor(xx),math.floor(yy),math.floor(zz)
                            size=grid[w&63,v&63,u&63]
                            if size>.38:
                                radius=.11+size*.23
                                r=math.sqrt((xx-u-.48)**2+(yy-v-.51)**2+(zz-w-.5)**2)/radius
                                rim=math.exp(-((r-1)*7)**2)
                                floor=1.-smooth(.65,.97,r)
                                alt+=(.11*rim-.15*floor)*8./freq
                                value+=.24*rim-.19*floor
                    shade=smooth(-.55,.78,value)
                    grain=small*11+fine*14+4*math.sin(alt*133)
                    rr=mix(rock[0],rock[3],shade)+grain
                    gg=mix(rock[1],rock[4],shade)+grain
                    bb=mix(rock[2],rock[5],shade)+grain
                    if k==21:
                        # Wala's pale highlands, iron-coloured seams and cool flats.
                        seam=1.-smooth(.004,.04,abs(province+.22*detail+.055*small))
                        rr+=24*seam+8*basin
                        gg+=4*basin
                        bb+=10*(1.-basin)-14*seam
                    if k in (18,13,9):
                        dunes=math.sin(126*y+28*detail+7*land+2*small)*smooth(.05,.44,-e)
                        alt+=.012*dunes
                        rr+=10*dunes
                        gg+=7*dunes
                        bb+=3*dunes
                    if k in (6,7,9,10,23):
                        level=.095 if k==6 else -.21 if k==10 else -.46
                        sea=1.-smooth(level-.012,level+.012,e)
                        shelf=smooth(level-.32,level,e)
                        rr=mix(rr,9+25*shelf,sea)
                        gg=mix(gg,29+87*shelf,sea)
                        bb=mix(bb,58+75*shelf,sea)
                        alt*=1.-sea
                    if k in (6,7,9,10,19,20,22,23,24):
                        frost=.79 if k in (6,10) else .45
                        ice=smooth(frost-.12,frost+.12,abs(y)+.22*small+.18*detail+.36*ridges)
                        rr,gg,bb=mix(rr,204+grain,ice),mix(gg,222+grain,ice),mix(bb,233+grain,ice)
                        sea*=1-ice
                    if k==4:
                        lights=(1.-smooth(.002,.028,abs(detail+.065*small)))*smooth(.12,.61,-e)
                elif k==3:
                    e+=.065+.37*polar
                    ground=smooth(-.031,.026,e)
                    shelf=(1-smooth(-.35,-.038,-e)) if e>0 else smooth(-.36,-.023,e)
                    shelf=max(0.,shelf)
                    sea=1-ground
                    low=.34*small+.08*fine+.62*detail
                    snow=smooth(-.21,.27,.19+low+polar-.16*ridges)
                    val=small*21+fine*24+detail*12
                    rock=smooth(.29,.76,ridges-.26*small)*.65
                    cover=snow*(1.-rock)
                    rr=mix(10+44*shelf+val*.29,mix(50,228,cover)+val,ground)
                    gg=mix(39+89*shelf+val*.60,mix(83,238,cover)+val,ground)
                    bb=mix(65+93*shelf+val*.56,mix(101,243,cover)+val,ground)
                    edge=abs(y)+.16*detail+.07*small
                    ice=smooth(.64,.73,edge)
                    floe=smooth(.53,.72,edge)*smooth(-.11,.21,small+.27*fine)
                    ice=max(ice,floe)
                    rr,gg,bb=mix(rr,209+val,ice),mix(gg,226+val,ice),mix(bb,232+val,ice)
                    sea*=1-ice
                    alt=alt*ground+(.022*small+.047*floe)*ice
                    lights=smooth(.42,.85,small+fine*.52)*smooth(.35,.74,detail)*ground*(1-smooth(.08,.25,e))*.87
                elif k==0:
                    e+=.26
                    ground=smooth(-.025,.017,e)
                    sea=1-ground
                    hue=smooth(-.38,.61,detail+small*.38)
                    ash=smooth(.24,.72,small*.73+detail*.49+fine*.3)
                    desert=smooth(-.08,.43,e-.21*small)
                    sand=.47*desert+.53*hue
                    val=small*24+fine*19+math.sin(alt*155.)*6
                    rr=mix(35+val*.44,mix(89,213,sand)+val-ash*31,ground)
                    gg=mix(70+val*.67,mix(70,151,sand)+val-ash*12,ground)
                    bb=mix(72+val*.57,mix(52,91,sand)+val+ash*6,ground)
                    alt*=ground
                    lights=smooth(.34,.78,small+.62*fine)*smooth(.07,.58,detail)*ground*(1-smooth(.05,.35,e))
                else:
                    ground=smooth(-.48,-.43,e)
                    sea=1-ground
                    fac,lights,blocks=urban(x,y,z,lon,lat)
                    lights*=ground
                    rr=mix(28.,39+118*fac,ground)
                    gg=mix(45.,36+93*fac,ground)
                    bb=mix(59.,39+72*fac,ground)
                    alt=(.038*blocks+.014*fine+.077*detail)*ground
            data[i,j,0]=rr
            data[i,j,1]=gg
            data[i,j,2]=bb
            data[i,j,3]=alt
            data[i,j,4]=c
            data[i,j,5]=lights
            data[i,j,6]=sea
    return data

def u8(a):
    return np.clip(a,0,255).astype('uint8')

def sphere(segments,displacement=None):
    U,V=np.meshgrid(np.linspace(0,1,segments+1),np.linspace(0,1,segments//2+1))
    a,b=2*pi*(U-.5),pi*(.5-V)
    x,y,z=np.sin(a)*np.cos(b),np.sin(b),np.cos(a)*np.cos(b)
    norm=np.stack([x,y,z],axis=-1)
    pos=norm.copy()
    if displacement is not None:
        h,w=displacement.shape
        low=gaussian_filter(displacement, sigma=w/segments*.42,mode=('nearest','wrap'))
        radius=low[np.minimum((V*h).astype(int),h-1),(U*w).astype(int)%w]
        for r in (0,-1):
            radius[r]=radius[r].mean()
        pos*=1+radius[:,:,None]*.0031
    tangent=np.stack([np.cos(a),np.zeros_like(a),-np.sin(a),-np.ones_like(a)],axis=-1)
    g=np.arange(U.size).reshape(U.shape)
    i,j,k,l=g[:-1,:-1],g[1:,:-1],g[:-1,1:],g[1:,1:]
    tris=np.concatenate([np.stack([i,j,k],-1)[1:].reshape(-1),np.stack([k,j,l],-1)[:-1].reshape(-1)]).astype('<u2')
    return pos,norm,np.stack([U,V],-1),tangent,tris

def export(k,data):
    name=NAMES[k]
    H,W=data.shape[:2]
    doc={'asset':{'version':'2.0','generator':'Starlemetry / original procedural model'},
         'scene':0,'scenes':[{'name':name,'nodes':[0,1]}],
         'nodes':[{'name':name,'mesh':0},{'name':'High clouds','mesh':1,'scale':[1.006]*3}],
         'materials':[],'meshes':[],'bufferViews':[],'accessors':[],'images':[],'textures':[],
         'samplers':[{'wrapT':33071,'wrapS':10497,'magFilter':9729,'minFilter':9987}]}
    buf=bytearray()
    def block(raw,target=None):
        buf.extend(bytes((-len(buf))%4))
        entry={'byteOffset':len(buf),'byteLength':len(raw),'buffer':0}
        if target:entry['target']=target
        doc['bufferViews'].append(entry)
        buf.extend(raw)
        return len(doc['bufferViews'])-1
    def array(a,typ,target=None,bounds=False):
        isint=a.dtype==np.dtype('<u2')
        a=a.astype('<u2' if isint else '<f4',copy=False).reshape(-1,1 if typ=='SCALAR' else int(typ[-1]))
        acc={'bufferView':block(a.tobytes(),target),'componentType':5123 if isint else 5126,
             'count':len(a),'type':typ}
        if bounds:
            acc.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
        doc['accessors'].append(acc)
        return len(doc['accessors'])-1
    def texture(label,pixels,quality=93,alpha=False):
        raw=io.BytesIO()
        src=Image.fromarray(u8(pixels))
        if alpha:
            src.putpalette(bytes([255]*768))
            src.save(raw,'PNG',transparency=bytes(range(256)),compress_level=3)
        else:
            src.save(raw,'JPEG',quality=quality,subsampling=0)
        doc['images'].append({'name':label,'mimeType':'image/png' if alpha else 'image/jpeg','bufferView':block(raw.getvalue())})
        idx=len(doc['textures'])
        doc['textures'].append({'source':idx,'sampler':0})
        return {'index':idx}
    heights=data[:,:,3]
    dy,dx=np.gradient(heights)
    dx=(np.roll(heights,-1,axis=1)-np.roll(heights,1,axis=1))*.5
    dx/=np.maximum(np.sin((np.arange(H)+.5)*pi/H),.27)[:,None]
    s=({0:3.,1:.71,2:2.,3:3.7,8:.71,12:.71}.get(k,4.1))*W/4096
    normal=np.stack([-dx*s,dy*s,np.ones_like(dx)],axis=-1)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    pbr={'baseColorTexture':texture('Albedo',data[:,:,:3]),'metallicFactor':0,'roughnessFactor':.94}
    surface={'name':'Surface','pbrMetallicRoughness':pbr,'normalTexture':texture('Relief',normal*127+128,90)}
    del dx,dy,normal
    if k not in (1,8,12):
        pbr['metallicRoughnessTexture']=texture('Roughness',237-172*data[:,:,6],91)
        direct=data[:,:,5]
        hot=gaussian_filter(direct,2.3,mode=('nearest','wrap'))
        lights=direct+.62*hot
        tint=[(255,157,61),None,(255,154,71),(243,191,118)][k] if k<4 else (255,84,21)
        emit=lights[:,:,None]*np.array(tint,np.float32)
        surface['emissiveFactor']=[1.,1.,1.]
        surface['emissiveTexture']=texture('Cities',emit,96)
    doc['materials']=[surface]
    if WEATHER[k]:
        doc['materials'].append({'name':'Weather','alphaMode':'BLEND','pbrMetallicRoughness':{
            'baseColorTexture':texture('Clouds',data[:,:,4]*255,alpha=True),'metallicFactor':0,'roughnessFactor':1}})
    else:
        doc['nodes'].pop()
        doc['scenes'][0]['nodes'].pop()
    for j,res in enumerate([256,160] if WEATHER[k] else [256]):
        pos,norm,uv,tan,tri=sphere(res,heights if j==0 else None)
        prim={'attributes':{'POSITION':array(pos,'VEC3',34962,True),'NORMAL':array(norm,'VEC3',34962),
                            'TEXCOORD_0':array(uv,'VEC2',34962),'TANGENT':array(tan,'VEC4',34962)},
              'indices':array(tri,'SCALAR',34963),'material':j}
        doc['meshes'].append({'name':['Globe','Cloud shell'][j],'primitives':[prim]})
    anim={'name':'Axial rotation and atmospheric drift' if WEATHER[k] else 'Axial rotation','channels':[],'samplers':[]}
    ticks=np.linspace(0,240,65)
    ti=array(ticks,'SCALAR',bounds=True)
    for j,cycles in enumerate([2,3] if WEATHER[k] else [2]):
        a=pi*ticks*cycles/240
        rot=np.stack([np.zeros_like(a),np.sin(a),np.zeros_like(a),np.cos(a)],-1)
        anim['channels'].append({'sampler':j,'target':{'node':j,'path':'rotation'}})
        anim['samplers'].append({'input':ti,'output':array(rot,'VEC4'),'interpolation':'LINEAR'})
    doc['animations']=[anim]
    buf.extend(bytes((-len(buf))%4))
    doc['buffers']=[{'byteLength':len(buf)}]
    head=json.dumps(doc,separators=(',',':')).encode('utf8')
    head+=b' '*((-len(head))%4)
    out=OUT/(name+'.glb')
    with out.open('wb') as f:
        f.write(struct.pack('<4sIIII',b'glTF',2,28+len(head)+len(buf),len(head),0x4e4f534a))
        f.write(head)
        f.write(struct.pack('<II',len(buf),0x004e4942))
        f.write(buf)
    print(name,round(out.stat().st_size/1e6,1),'MB',flush=True)

if __name__=='__main__':
    labels=NAMES if sys.argv[1:]==['--all'] else sys.argv[1:] or ['microTech','Crusader','ArcCorp','Hurston']
    for label in labels:
        k=NAMES.index(label)
        start=time.perf_counter()
        w=4096 if k<13 else 3072 if k in (18,20,21) else 2048
        export(k,build(k,w//2,w))
        print('Built in',round(time.perf_counter()-start,1),'s',flush=True)
