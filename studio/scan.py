"""Measure orthographic exterior profiles of public RSI store HoloViewer references.
Inputs stay in the build cache. Only Starlemetry's discrete scanner readings are packed.
"""
from pathlib import Path
import json, struct, lzma, sys
import numpy as np
from numba import njit

ROOT=Path(__file__).resolve().parents[1]
REF=ROOT/'.build/ref'

@njit(cache=True)
def unpack(vertices,offset,steps,bins,spacing,cells,indices):
    points=np.empty(vertices.shape,np.float32)
    prev=-1
    for i in range(len(points)):
        cell=cells[i]
        if prev==cell:vertices[i,0]+=vertices[i-1,0]
        prev=cell
        for k in range(3):
            points[i,k]=offset[k]+cell%bins[k]*steps[k]+spacing*vertices[i,k]
            cell=cell//bins[k]
    for i in range(len(indices)):
        row=indices[i]
        if i>0:row[0]+=indices[i-1,0]
        if i>0 and row[0]==indices[i-1,0]:row[1]+=indices[i-1,1]
        else:row[1]+=row[0]
        row[2]+=row[0]
    return points

def read_ctm(key):
    # OpenCTM, MG2. Ignore the UV sets, materials, normals and all non-spatial data.
    with (REF/f'{key}.ctm').open('rb') as fp:
        def ints(n=1):return struct.unpack('<'+str(n)+'I',fp.read(4*n))
        def tag(code):
            if fp.read(4)!=code:raise ValueError(f'{key}: missing {code!r}')
        def packed(code,rows,cols):
            tag(code)
            n=ints()[0]
            b=fp.read(1)[0]
            filt=dict(id=lzma.FILTER_LZMA1,lc=b%9,lp=b//9%5,pb=b//45,dict_size=ints()[0])
            raw=lzma.LZMADecompressor(format=lzma.FORMAT_RAW,filters=[filt]).decompress(
                fp.read(n),max_length=rows*cols*4)
            return np.frombuffer(raw,'u1').reshape(4,cols,rows).transpose(2,1,0).copy().view('>u4').reshape(rows,cols).astype('i4')
        tag(b'OCTM')
        version,=ints()
        tag(b'MG2\0')
        nv,nt,_,_,_,length=ints(6)
        assert version==5 and 10<nv<5000000 and 0<nt<5000000
        fp.seek(length,1)
        tag(b'MG2H')
        bounds=np.frombuffer(fp.read(32),'<f4')
        bins=np.array(ints(3),dtype='i4')
        vertices=packed(b'VERT',nv,3)
        cells=np.cumsum(packed(b'GIDX',nv,1).ravel(),dtype='i4')
        faces=packed(b'INDX',nt,3)
        points=unpack(vertices,bounds[2:5],(bounds[5:8]-bounds[2:5])/bins,bins,bounds[0],cells,faces)
        assert faces.min()>=0 and faces.max()<len(points) and np.isfinite(points).all()
        return points,faces

@njit(cache=True)
def raster(v,faces,n):
    # One range reading from each end of every orthographic sightline.
    maps=np.full((2,n,n),-10000,np.float32)
    for i in range(len(faces)):
        a,b,c=faces[i]
        x,y,z=v[a]
        bx,by,bz=v[b,0]-x,v[b,1]-y,v[b,2]-z
        cx,cy,cz=v[c,0]-x,v[c,1]-y,v[c,2]-z
        det=bx*cy-by*cx
        if abs(det)<1.e-9:continue
        for iy in range(max(0,int(np.ceil(y+min(0.,by,cy)))),min(n,int(np.floor(y+max(0.,by,cy)))+1)):
            for ix in range(max(0,int(np.ceil(x+min(0.,bx,cx)))),min(n,int(np.floor(x+max(0.,bx,cx)))+1)):
                u=((ix-x)*cy-(iy-y)*cx)/det
                w=((iy-y)*bx-(ix-x)*by)/det
                if u<0 or w<0 or u+w>1:continue
                d=z+u*bz+w*cz
                if d>maps[0,iy,ix]:maps[0,iy,ix]=d
                if -d>maps[1,iy,ix]:maps[1,iy,ix]=-d
    return maps

def align(v,axis):
    v=v[:,['xyz'.index(a.lower()) for a in axis]] * np.array([1 if a.islower() else -1 for a in axis],dtype='f')
    return np.ascontiguousarray((v-(v.max(0)+v.min(0))*.5)/np.ptp(v,axis=0).max())

def profiles(v,faces,n):
    points=(v*(n-4)+(n-1)*.5).astype('f')
    return np.stack([raster(np.ascontiguousarray(points[:,axes]),faces,n)
                     for axes in ([0,2,1],[2,1,0],[0,1,2])])


@njit(cache=True)
def measure(v,faces,n):
    """Intersect on the principal lattice of each plane. No source topology survives."""
    samples=np.empty((n*n*8,6),np.float32)
    count=0
    for face in faces:
        a,b,c=face
        ab=v[b]-v[a]
        ac=v[c]-v[a]
        nx=ab[1]*ac[2]-ab[2]*ac[1]
        ny=ab[2]*ac[0]-ab[0]*ac[2]
        nz=ab[0]*ac[1]-ab[1]*ac[0]
        mag=np.sqrt(nx*nx+ny*ny+nz*nz)
        if mag<1.e-7:continue
        axis=0 if abs(nx)>abs(ny) else 1
        if abs(nz)>max(abs(nx),abs(ny)):axis=2
        i=(axis+1)%3
        j=(axis+2)%3
        x=v[a,i]
        y=v[a,j]
        bx,by=ab[i],ab[j]
        cx,cy=ac[i],ac[j]
        det=bx*cy-by*cx
        for iy in range(int(np.ceil(y+min(0.,by,cy))),int(np.floor(y+max(0.,by,cy)))+1):
            for ix in range(int(np.ceil(x+min(0.,bx,cx))),int(np.floor(x+max(0.,bx,cx)))+1):
                u=((ix-x)*cy-(iy-y)*cx)/det
                w=((iy-y)*bx-(ix-x)*by)/det
                if min(u,w)<-1.e-6 or u+w>1.000001:continue
                if count==len(samples):
                    temp=np.empty((count*2,6),np.float32)
                    temp[:count]=samples
                    samples=temp
                s=samples[count]
                s[i],s[j],s[axis]=ix,iy,v[a,axis]+u*ab[axis]+w*ac[axis]
                s[3],s[4],s[5]=nx/mag,ny/mag,nz/mag
                count+=1
    return samples[:count]

def cameras():
    # One antipodal pair per axis, edge and corner of the measurement cube.
    import itertools
    for d in itertools.product([-1,0,1],repeat=3):
        if next((x for x in d if x),0)!=1:continue
        w=np.asarray(d,dtype='f')
        w/=np.linalg.norm(w)
        u=np.cross([1,0,0] if not d[0] else [0,1,0],w)
        u/=np.linalg.norm(u)
        yield np.asarray([u,np.cross(w,u),w],dtype='f')

@njit(cache=True)
def illuminate(samples,depth,cam,center,visibility):
    bias=depth.shape[1]//2
    for i in range(len(samples)):
        x,y,z,a,b,c=samples[i]
        x-=center
        y-=center
        z-=center
        facing=cam[2,0]*a+cam[2,1]*b+cam[2,2]*c
        if abs(facing)<.07:continue
        u=round(cam[0,0]*x+cam[0,1]*y+cam[0,2]*z)+bias
        v=round(cam[1,0]*x+cam[1,1]*y+cam[1,2]*z)+bias
        r=cam[2,0]*x+cam[2,1]*y+cam[2,2]*z+bias
        for side in range(2):
            delta=depth[side,v,u]-r
            weight=.4+abs(facing)*.6
            if delta<.62/max(.3,abs(facing)):
                sign=int(facing<0)
                visibility[i,sign]+=weight
            elif delta<5.:
                visibility[i,int(facing<0)]+=.16*weight
            facing=-facing
            r=-r

@njit(cache=True)
def remove_overlaps(samples,sky,n):
    used=np.zeros(n**3//8+1,np.uint8)
    keep=np.zeros(len(samples),np.bool_)
    for i in range(len(samples)):
        if sky[i]<.42:continue
        x,y,z=samples[i,:3]
        p=(round(z)*n+round(y))*n+round(x)
        b=1<<(p%8)
        if used[p//8]&b:continue
        used[p//8]|=b
        keep[i]=True
    return keep

def survey(points,faces,n,reflectance=None):
    center=(n-1)*.5
    lattice=points*(n-4)+center
    if reflectance is None:
        samples=measure(lattice,faces,n)
    else:
        # Bake glass, tread and panel contrast into the existing intensity byte.
        # Visibility and normals still use the complete, unpartitioned model.
        levels=np.unique(reflectance)
        groups=[measure(lattice,faces[reflectance==k],n) for k in levels]
        gain=np.repeat(levels,[len(g) for g in groups])
        samples=np.concatenate(groups)
        del groups
    vis=np.zeros((len(samples),2),np.float32)
    d=int(np.ceil(n*np.linalg.norm(points,axis=1).max()))+2
    # Visibility over 26 directions keeps recessed engine bells and the undersides of wings.
    for cam in cameras():
        depth=raster(np.ascontiguousarray((points*(n-4))@cam.T+d),faces,2*d+1)
        illuminate(samples,depth,cam,center,vis)
    sky=vis.max(1)
    samples[vis[:,1]>vis[:,0],3:]*=-1
    keep=remove_overlaps(samples,sky,n)
    samples=samples[keep]
    samples[:,:3]=(samples[:,:3]-center)/(n-4)
    light=np.clip(sky[keep]/9.1,0,1)
    if reflectance is not None:light=np.clip(light*gain[keep],0,1)
    return samples,light

def glb(samples,light,n):
    # Quantized glTF 2.0 POINTS with one custom ambient visibility channel.
    count=len(samples)
    buf=np.zeros((count,12),np.uint8)
    xyz=np.rint(samples[:,:3]*65530).astype('<i2')
    buf[:,:6]=xyz.view('u1')
    buf[:,8:11]=np.rint(samples[:,3:]*127).astype('i1').view('u1')
    buf[:,11]=np.rint(light*255).astype('u1')
    payload=buf.tobytes()
    grid={'asset':{'version':'2.0','generator':'Starlemetry / exterior survey'},
        'extensionsRequired':['KHR_mesh_quantization'],'extensionsUsed':['KHR_mesh_quantization'],
        'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],
        'meshes':[{'primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'_READING':2},'mode':0}],
                   'extras':{'pitch':2/(n-4)}}],
        'buffers':[{'byteLength':len(payload)}],
        'bufferViews':[{'buffer':0,'byteLength':len(payload),'byteStride':12,'target':34962}],
        'accessors':[dict(bufferView=0,count=count,normalized=True,type='VEC3',componentType=5122,
                          min=xyz.min(0).tolist(),max=xyz.max(0).tolist()),
            dict(bufferView=0,byteOffset=8,count=count,normalized=True,type='VEC3',componentType=5120),
            dict(bufferView=0,byteOffset=8,count=count,normalized=True,type='VEC4',componentType=5121)]}
    header=json.dumps(grid,separators=(',',':')).encode()
    header+=b' '*(-len(header)%4)
    return struct.pack('<4sIII4s',b'glTF',2,28+len(header)+len(payload),len(header),b'JSON')+header+struct.pack('<I4s',len(payload),b'BIN\0')+payload

def save(key,v,f,n,reflectance=None):
    import base64,gzip
    samples,sky=survey(v,f,n,reflectance)
    # Group adjacent scanlines before compression.
    order=np.lexsort(np.rint(samples[:,:3].T*n))
    raw=glb(samples[order],sky[order],n)
    filename=f'Models/Fleet/{key}.glb'
    dst=ROOT/filename
    dst.parent.mkdir(parents=True,exist_ok=True)
    dst.write_bytes(raw)
    offline=ROOT/'Offline'/Path(filename).with_suffix('.js')
    offline.parent.mkdir(parents=True,exist_ok=True)
    pack=base64.b64encode(gzip.compress(raw,compresslevel=2,mtime=0)).decode('ascii')
    offline.write_text(f'window.downlinkModel("{filename}","{pack}");',encoding='ascii')
    return len(samples)

def make(key,n=412):
    from hull_sections import origin,module,mauler,industrial,field_fit
    handmade={'85x':origin,'command':module,'mauler':mauler}
    if key in handmade:
        v,f=handmade[key]()
    else:
        v,f=read_ctm('143' if key=='140' else key)
        # Syulen stands on its tail on the pad. Its dorsal view should face
        # forward in flight. Keep the Kore vertical as shown in flight.
        if key=='116':v=align(v,'xzY')
        # Hyun tools project between the upper and lower jaws.
        if key in ('730','108'):v=align(v,'XyZ')
        if key in ('139','150'):v,f=industrial(key,align(v,'xyz'),f)
        if key in ('24','25','26','27','65','66','67','643','628','140','109','212'):
            v,f=field_fit(key,align(v,'xyz'),f)
    return save(key,align(v,'xyz'),f,n)

if __name__=='__main__':
    import time
    keys=sys.argv[1:]
    refs=json.loads((ROOT/'studio/ship-references.json').read_bytes())
    if keys==['--all']:keys=refs['models']
    keys=dict.fromkeys(refs['sharedScans'].get(k,k) for k in keys)
    for key in keys:
        start=time.time()
        print(key,make(key),f'{time.time()-start:.2f}s',flush=True)
