# Joins the Arbiter's exported pieces into one .glb: python -I -B glb.py <out.glb> <texture size> <clip>...
# Private use only. Reads ../game-files, writes only the named file.
import json,struct,sys,io,numpy as np
from pathlib import Path
from PIL import Image
G=Path(__file__).resolve().parent.parent/'game-files';B=G/'json/art/models/monsters/breachbossdemonclaw';out=sys.argv[1];size=int(sys.argv[2]);want=sys.argv[3:]
pieces=[('body','.','breachbossdemonclaw.sm'),('robe','attachments/robe','breachbossdemonclawrobe.sm'),('hips','attachments/hipplates','breachbossdemonclawhipplates.sm'),('tail','attachments/tail','breachbossdemonclawtail.sm'),('sword','attachments/weapon','breachdemonclawsword.sm')]
g=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(name='arbiter',children=[],rotation=[0,2**-.5,-2**-.5,0],scale=[-.01,.01,.01])],meshes=[],skins=[],accessors=[],bufferViews=[],materials=[],textures=[],images=[],samplers=[dict(wrapS=10497,wrapT=10497)],animations=[])
buf=bytearray()
def view(b,**k):
    while len(buf)%4:buf.append(0)
    g['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=len(b),**k));buf.extend(b);return len(g['bufferViews'])-1
def acc(a,kind,comp,**k):
    a=np.ascontiguousarray(a);d=dict(bufferView=view(a.tobytes()),componentType=comp,count=len(a),type=kind,**k)
    if k.pop('box',0) or kind=='VEC3' or kind=='SCALAR' and comp==5126:
        x=a.reshape(len(a),-1);d['min']=x.min(0).tolist();d['max']=x.max(0).tolist()
    g['accessors'].append(d);return len(g['accessors'])-1
def picture(im,q=90):
    f=io.BytesIO();im.save(f,'JPEG',quality=q) if im.mode=='RGB' else im.save(f,'PNG');g['images'].append(dict(bufferView=view(f.getvalue()),mimeType='image/jpeg' if im.mode=='RGB' else 'image/png'));g['textures'].append(dict(sampler=0,source=len(g['images'])-1));return dict(index=len(g['textures'])-1)
mats={}
def dds(p):
    b=bytearray(p.read_bytes());f=struct.unpack_from('<I',b,128)[0];struct.pack_into('<I',b,128,{72:71,75:74,78:77}.get(f,f));im=Image.open(io.BytesIO(b));im.load();return im
def material(path):
    key=path.split('/')[-1].lower().removesuffix('c.mat')
    if key in mats:return mats[key]
    load=lambda k:(lambda p:dds(p) if p.exists() else None)(G/'dds'/f'{key}_{k}.dds')
    m=dict(name=key,doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=.62));c=load('colour')
    if c:
        c=c.convert('RGBA').resize((size,size),Image.LANCZOS);a=np.asarray(c)[...,3];hole=(a<100).mean();print(key,'see-through',round(float(hole),3))
        if .002<hole<.95:m.update(alphaMode='MASK',alphaCutoff=.4)
        else:c=c.convert('RGB')
        m['pbrMetallicRoughness']['baseColorTexture']=picture(c)
    n=load('normal')
    if n:
        a=np.asarray(n.convert('RGBA').resize((size,size),Image.LANCZOS));r=a.copy();r[...,1]=255-r[...,1];m['normalTexture']=picture(Image.fromarray(r[...,:3]));q=np.zeros_like(r[...,:3]);q[...,1]=np.clip(265-a[...,3].astype(int),60,255);m['pbrMetallicRoughness'].update(roughnessFactor=1,metallicRoughnessTexture=picture(Image.fromarray(q)))
    e=load('emissive') or load('glow')
    if e:
        a=np.asarray(e.convert('RGBA'));print('  glow',e.size,a.reshape(-1,4).mean(0).round(1));m['emissiveTexture']=picture(e.convert('RGB').resize((size//2,)*2));m['emissiveFactor']=[1,1,1]
    g['materials'].append(m);mats[key]=len(g['materials'])-1;return mats[key]
def tree(b):
    par=[-1]*len(b);st=[(0,-1)]
    while st:
        i,p=st.pop();par[i]=p
        if b[i]['child'] is not None:st.append((b[i]['child'],i))
        if b[i]['sibling'] is not None:st.append((b[i]['sibling'],p))
    return par
clips={}
for name,folder,sm in pieces:
    d=B/folder;ast=json.load(open(d/'rig.ast.json'));sm=json.load(open(d/(sm+'.json')));smd=json.load(open(next(d.glob('rig_*.smd.json'))))
    b=ast['bones'];par=tree(b);first=len(g['nodes']);bind=[None]*len(b)
    for i,x in enumerate(b):g['nodes'].append(dict(name=f"{name}:{x['name']}"))
    def pose(i):
        if bind[i] is None:M=np.array(b[i]['transform']);bind[i]=M@pose(par[i]) if par[i]>=0 else M
        return bind[i]
    inv=[]
    for i,x in enumerate(b):
        if par[i]>=0:g['nodes'][first+par[i]].setdefault('children',[]).append(first+i)
        else:g['nodes'][0]['children'].append(first+i)
        M=np.linalg.inv(pose(i));M[:,3]=[0,0,0,1];inv.append(M)
    g['skins'].append(dict(joints=list(range(first,first+len(b))),skeleton=first,inverseBindMatrices=acc(np.array(inv,np.float32),'MAT4',5126)))
    dolm=smd['section']['V3']['dolm']['lods'][0];v=dolm['vertices'];A=lambda k,t:np.array([x[k] for x in v],t)
    n=A('normal',np.float32)[:,:3];n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-6);w=A('skin_weights',np.float32);w/=np.maximum(w.sum(1,keepdims=True),1)
    at=dict(POSITION=acc(A('pos',np.float32),'VEC3',5126),NORMAL=acc(n,'VEC3',5126),TEXCOORD_0=acc(A('tex_coord0',np.float32),'VEC2',5126),JOINTS_0=acc(A('skin_bones',np.uint8),'VEC4',5121),WEIGHTS_0=acc(w,'VEC4',5126))
    idx=np.array(next(iter(dolm['indices'].values())),np.uint32);which=[m['mat_file'] for m in sm['materials'] for _ in range(m['shape_count'])];prims=[]
    for s,e,m in zip(smd['section']['V3']['shape_names'],dolm['shape_extents'],which):
        if s.startswith('fx_'):continue
        prims.append(dict(attributes=at,indices=acc(idx[e['start_index']:e['start_index']+e['count_index']],'SCALAR',5125),material=material(m),extras=dict(shape=s)))
    g['meshes'].append(dict(name=name,primitives=prims));g['nodes'].append(dict(name=name,mesh=len(g['meshes'])-1,skin=len(g['skins'])-1));g['nodes'][0]['children'].append(len(g['nodes'])-1)
    byname={x['name']:x for x in ast['animations']};print(name,len(v),'points',len(idx)//3,'triangles',len(b),'bones')
    for c in want:
        an=clips.setdefault(c,dict(name=c,samplers=[],channels=[]));x=byname[c];times={}
        for t in x['tracks']:
            for k,path,kind in('rotations','rotation','VEC4'),('positions','translation','VEC3'),('scales','scale','VEC3'):
                a=np.array(t[k],np.float32)
                if not len(a):continue
                if k!='rotations' and np.ptp(a[:,1:],0).max()<1e-4:a=a[:1]
                tk=(a[:,0]/x['framerate']).astype(np.float32);key=tk.tobytes()
                if key not in times:times[key]=acc(tk,'SCALAR',5126)
                an['samplers'].append(dict(input=times[key],output=acc(a[:,1:],kind,5126),interpolation='LINEAR'));an['channels'].append(dict(sampler=len(an['samplers'])-1,target=dict(node=first+t['header']['bone_index'],path=path)))
g['animations']=list(clips.values());g['buffers']=[dict(byteLength=len(buf))]
if not g['animations']:del g['animations']
j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4);buf+=b'\0'*(-len(buf)%4)
open(out,'wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(buf))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(buf),0x004E4942)+buf);print(out,round((len(j)+len(buf))/1e6,1),'MB')
