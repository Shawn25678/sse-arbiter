# Packs the Arbiter's exported files into one script for the raid stage: python -I -B pack.py
# Private use only: the result must never be committed or put in a release.
import json,struct,io,base64,numpy as np
from pathlib import Path
from PIL import Image
here=Path(__file__).resolve().parent;G=here.parent.parent/'boss-lab/game-files';B=G/'json/art/models/monsters/breachbossdemonclaw'
pieces=[('body','.','breachbossdemonclaw.sm'),('robe','attachments/robe','breachbossdemonclawrobe.sm'),('hips','attachments/hipplates','breachbossdemonclawhipplates.sm'),('tail','attachments/tail','breachbossdemonclawtail.sm'),('sword','attachments/weapon','breachdemonclawsword.sm')]
# name: the game's move, first and last second
clips=dict(idle=('sword_idle_01',0,99),land=('fly_slam_01',.6,2.5),slash=('sword_attack_01',0,99),cleave=('sword_attack_02',0,99),dash=('sword_double_dash_01',0,99),triple=('sword_triple_slash_01',0,99),spread=('deploy_pulsing_fireball_01',0,1.5),beam=('phase_two_beam_01',0,3.2),flinchB=('sword_flinch_bwd_01',0,99),flinchL=('sword_flinch_left_01',0,99),flinchR=('sword_flinch_right_01',0,99),knock=('sword_knockdown_bwd_01',0,1.7),death=('death_bwd_01',0,3))
SCALE=340
def dds(p):
    b=bytearray(p.read_bytes());f=struct.unpack_from('<I',b,128)[0];struct.pack_into('<I',b,128,{72:71,75:74,78:77}.get(f,f));im=Image.open(io.BytesIO(b));im.load();return im.convert('RGBA')
def url(im,q):f=io.BytesIO();im.save(f,'WEBP',quality=q,method=5,exact=True);return 'data:image/webp;base64,'+base64.b64encode(f.getvalue()).decode()
order=['monsterbody','monsterarmour','monsterwing','weapon'];sheets=[];small=[]
for m in order:
    t=lambda k:(lambda p:dds(p) if p.exists() else None)(G/'dds'/f'breachthemeboss{m}_{k}.dds');fit=lambda i,n:i.resize((n,n),Image.LANCZOS)
    N=1024 if m=='weapon' else 2048;c=t('colour');n=fit(t('normal'),N);g=t('emissive') or t('glow');k=t('metal');a=fit(c,N)
    hole=np.asarray(a)[...,3].min()<100;colour=a if hole else a.convert('RGB');nr,ng,ao,rough=n.split()
    metal=fit(k,1024).getchannel(0) if k else Image.new('L',(1024,1024),0)
    sheets.append(dict(name=m,holes=bool(hole),colour=url(colour,88),surface=url(Image.merge('RGB',(nr,ng,rough)),92),extra=url(Image.merge('RGB',(ao.resize((1024,1024),Image.LANCZOS),metal,fit(g.convert('RGB').convert('L').convert('RGBA'),1024).getchannel(0))),88)))
    small.append(np.asarray(a.convert('RGB').resize((512,512),Image.LANCZOS)));print(m,'holes' if hole else '',[len(sheets[-1][x])//1024 for x in('colour','surface','extra')],'KB')
def tree(b):
    par=[-1]*len(b);st=[(0,-1)]
    while st:
        i,p=st.pop();par[i]=p
        if b[i]['child'] is not None:st.append((b[i]['child'],i))
        if b[i]['sibling'] is not None:st.append((b[i]['sibling'],p))
    return par
out=bytearray();meta=dict(scale=SCALE,pieces=[],shapes=[],clips={})
def put(a):
    while len(out)%4:out.append(0)
    at=len(out);out.extend(np.ascontiguousarray(a).tobytes());return at
V={k:[] for k in('pos','normal','tangent','uv','bones','weights')};groups=[[] for _ in order];names=[];parents=[];binds=[];tracks={c:([],[]) for c in clips};first=0;base=0
for name,folder,smf in pieces:
    d=B/folder;ast=json.load(open(d/'rig.ast.json'));sm=json.load(open(d/(smf+'.json')));smd=json.load(open(next(d.glob('rig_*.smd.json'))))
    b=ast['bones'];par=tree(b);assert all(p<i for i,p in enumerate(par)),name
    names+=[f"{name}:{x['name']}" for x in b];parents+=[p+first if p>=0 else -1 for p in par]
    g=[]
    for i,x in enumerate(b):M=np.array(x['transform']);g.append(M@g[par[i]] if par[i]>=0 else M)
    binds+=[np.linalg.inv(m)[:,:3] for m in g]
    dolm=smd['section']['V3']['dolm']['lods'][0];v=dolm['vertices'];A=lambda k,t:np.array([x[k] for x in v],t);n=len(v)
    p=A('pos',float)/SCALE;assert abs(p).max()<=1
    V['pos'].append(np.c_[np.round(p*32767),np.zeros(n)].astype('<i2'))
    for k in('normal','tangent'):V[k].append(np.maximum(A(k,int),-127).astype('i1'))
    V['uv'].append(np.clip(np.round(A('tex_coord0',float)*32767),-32767,32767).astype('<i2'));w=A('skin_weights',int);V['weights'].append(w.astype('u1'));V['bones'].append((np.where(w>0,A('skin_bones',int),0)+first).astype('<u2'))
    idx=np.array(next(iter(dolm['indices'].values())),np.uint32);which=[m['mat_file'] for m in sm['materials'] for _ in range(m['shape_count'])]
    for s,e,m in zip(smd['section']['V3']['shape_names'],dolm['shape_extents'],which):
        if s.startswith('fx_'):continue
        k=next(i for i,o in enumerate(order) if 'boss'+o+'c.mat' in m.lower());groups[k].append(idx[e['start_index']:e['start_index']+e['count_index']]+base)
    meta['pieces'].append(dict(name=name,vertex=[base,base+n],bone=[first,first+len(b)]))
    byname={x['name']:x for x in ast['animations']}
    for c,(src,t0,t1) in clips.items():
        x=byname[src];fps=x['framerate'];end=max(k[0] for t in x['tracks'] for k in t['rotations'])/fps;t1=min(t1,end);N=max(2,int(round((t1-t0)*30))+1);at=np.linspace(t0,t1,N)*fps
        R=np.zeros((N,len(b),4));R[...,3]=1;P=np.zeros((N,len(b),3))
        for t in x['tracks']:
            i=t['header']['bone_index'];r=np.array(t['rotations'],float);q=np.array(t['positions'],float);s=np.array(t['scales'],float)
            if len(s) and abs(s[:,1:]-1).max()>.02:print('scale',name,c,b[i]['name'],s[:,1:].min(),s[:,1:].max())
            for j in range(1,len(r)):
                if r[j,1:]@r[j-1,1:]<0:r[j,1:]*=-1
            z=np.stack([np.interp(at,r[:,0],r[:,1+k]) for k in range(4)],1);R[:,i]=z/np.linalg.norm(z,axis=1,keepdims=True);P[:,i]=np.stack([np.interp(at,q[:,0],q[:,1+k]) for k in range(3)],1)
        tracks[c][0].append(R);tracks[c][1].append(P)
    first+=len(b);base+=n
nb=first;V={k:np.concatenate(v) for k,v in V.items()}
meta['count']=base;meta['names']=names;meta['parents']=put(np.array(parents,'<i2'));meta['binds']=put(np.array(binds,'<f4'));meta['at']={k:put(v) for k,v in V.items()}
idx=[np.concatenate(g) for g in groups];meta['index']=put(np.concatenate(idx).astype('<u4'));at=0
for i in idx:meta['shapes'].append([at,len(i)]);at+=len(i)
meta['indices']=at
for c,(R,P) in tracks.items():
    R=np.concatenate(R,1);P=np.concatenate(P,1);N=len(R);moveR=abs(R-R[:1]).max((0,2))>2e-4;lo=P.min(0);span=P.max(0)-lo;moveP=span.max(1)>.02
    r=np.round(R*32767).astype('<i2');q=np.round((P-lo)/np.maximum(span,1e-6)*65535).astype('<u2')
    meta['clips'][c]=dict(frames=N,rest=put(r[0]),turn=[put(np.flatnonzero(moveR).astype('<u2')),int(moveR.sum())],turns=put(r[:,moveR]),low=put(lo.astype('<f4')),span=put(span.astype('<f4')),slide=[put(np.flatnonzero(moveP).astype('<u2')),int(moveP.sum())],slides=put(q[:,moveP]))
    print(c,N,'frames',moveR.sum(),'turning',moveP.sum(),'sliding')
# Grains of ash: vertices picked by the size of the surface around them.
I=np.concatenate(idx).reshape(-1,3);p=V['pos'][:,:3]/32767*SCALE;area=np.linalg.norm(np.cross(p[I[:,1]]-p[I[:,0]],p[I[:,2]]-p[I[:,0]]),axis=1);rng=np.random.default_rng(5);t=rng.choice(len(I),24000,p=area/area.sum());v=I[t,rng.integers(0,3,24000)]
mat=np.repeat(np.arange(4),[len(i)//3 for i in idx])[t];uv=(V['uv'][v]/32767)%1;c=np.array([small[m][min(511,int(y*512)),min(511,int(x*512))] for m,(x,y) in zip(mat,uv)],'u1');meta['grains']=dict(count=24000,vertex=put(v.astype('<u4')),colour=put(np.c_[c,c[:,0]]))
s='// The Arbiter of Ash from the installed game. Private use only: never commit or release this file.\nwindow.SSEArbiterModel='+json.dumps(dict(meta=meta,sheets=sheets,data=base64.b64encode(out).decode()),separators=(',',':'))+';\n'
(here.parent/'game-model/raid-arbiter-model.js').write_text(s);print(nb,'bones',base,'points',at//3,'triangles','data',round(len(out)/1e6,1),'MB, script',round(len(s)/1e6,1),'MB')
