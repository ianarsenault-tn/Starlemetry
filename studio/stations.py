"""Original modular orbital architecture for Starlemetry, baked as ordinary glTF 2.0 meshes."""
import struct, math, json
import numpy as np
from catalog import ROOT

def rot(a):
    c,s=math.cos(a),math.sin(a)
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def roll(a):
    c,s=math.cos(a),math.sin(a)
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def at(a,r,y,t=0):return rot(a)@[r,y,t]
# Six outward-facing quads. Tangent space varies per face.
faces=np.array([[np.roll([d,x,z],i) for x,z in ((-1,-d),(1,-d),(1,d),(-1,d))]
                for i in range(3) for d in (1,-1)],float).reshape(-1,3)*.5
normals=np.repeat(np.array([np.roll([d,0,0],i) for i in range(3) for d in (1,-1)]),4,axis=0)
triangles=np.tile([0,1,2,0,2,3],6)+np.repeat(np.arange(0,24,4),6)

def export(site,p,n,color,power,indices):
    buf=bytearray()
    doc={'asset':{'version':'2.0','generator':'Starlemetry / original architecture'},'scene':0,
         'scenes':[{'nodes':[0]}],'nodes':[{'name':site['name'],'mesh':0}],
         'bufferViews':[],'accessors':[], 'materials':[{'alphaMode':'OPAQUE','pbrMetallicRoughness':
         {'metallicFactor':.46,'roughnessFactor':.58}}]}
    def bufview(values,kind,dtype='<f4',index=False):
        raw=np.array(values,dtype=dtype)
        buf.extend(bytes(-len(buf)%4))
        i=len(doc['accessors'])
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=raw.nbytes,target=34963 if index else 34962))
        acc=dict(bufferView=i,componentType={'<f4':5126,'<u4':5125,'<u2':5123,'u1':5121}[dtype],type=kind,count=len(values))
        if i==0:acc.update(min=raw.min(axis=0).tolist(),max=raw.max(axis=0).tolist())
        if dtype=='u1':acc['normalized']=True
        doc['accessors'].append(acc);buf.extend(raw.tobytes())
        return i
    attr={'POSITION':bufview(p,'VEC3'),'NORMAL':bufview(n,'VEC3'),
          'COLOR_0':bufview(np.round(color*255),'VEC4','u1'),'_LIGHT':bufview(power,'SCALAR')}
    doc['meshes']=[{'primitives':[{'attributes':attr,'indices':bufview(indices,'SCALAR','<u4' if len(p)>65535 else '<u2',True),'material':0}]}]
    buf.extend(bytes(-len(buf)%4))
    doc['buffers']=[{'byteLength':len(buf)}]
    head=json.dumps(doc,separators=(',',':')).encode('utf8')
    head+=b' '*(-len(head)%4)
    file=ROOT/site['file']
    file.parent.mkdir(exist_ok=True)
    file.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(head)+len(buf),len(head),0x4e4f534a)+head+
                     struct.pack('<II',len(buf),0x004e4942)+buf)
