# Adds the Arbiter's own sounds to raid-arbiter-model.js, so the same guards keep
# them out of git and releases. Private use only. Run again after pack.py.
# Record first, from game-sounds: bank.py render <event> <seconds> clean/<name>.wav <times>
import base64,json,pathlib,subprocess,tempfile,wave
import numpy as np
here=pathlib.Path(__file__).resolve().parent;snd=here.parent/'game-sounds';tmp=pathlib.Path(tempfile.mkdtemp())
def ogg(samples,rate,name):
    w=wave.open(str(tmp/(name+'.wav')),'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes((np.clip(samples,-1,1)*32767).astype('<i2').tobytes());w.close()
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(tmp/(name+'.wav')),'-c:a','libvorbis','-q:a','5',str(tmp/(name+'.ogg'))],check=True);return base64.b64encode((tmp/(name+'.ogg')).read_bytes()).decode()
def takes(name,every,longest,level):
    w=wave.open(str(snd/'clean'/(name+'.wav')));r=w.getframerate();a=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels()).mean(1)/32768;step=int(every*48000/512)*512;out=[]
    for t in range(len(a)//step):
        c=a[t*step:(t+1)*step];loud=np.nonzero(np.abs(c)>.006)[0]
        if not len(loud):continue
        c=c[max(0,loud[0]-int(.004*r)):][:int(longest*r)].copy()
        if any(len(c)==len(o) and np.abs(np.corrcoef(c,o)[0,1])>.98 for o in out):continue
        n=int(.25*r);c[-n:]*=np.linspace(1,0,n)**2;c*=level/max(.02,np.sqrt(np.mean(c[:int(.6*r)]**2)));c*=min(1,.95/np.abs(c).max());out.append(c)
    print(name,len(out),'takes',[f'{np.abs(c).max():.2f}/{len(c)/r:.1f}s' for c in out]);return [ogg(c,r,f'{name}{i}') for i,c in enumerate(out)]
voice=dict(light=takes('light',2.6,1.5,.11),hard=takes('hard',2.6,1.9,.15),fall=takes('fall',1.6,1.4,.2)[:2],
  death=[base64.b64encode(next(snd.rglob('precursorflameseedboss_death_01.ogg')).read_bytes()).decode()])
f=here.parent/'game-model/raid-arbiter-model.js';s=f.read_text().split('\nwindow.SSEArbiterVoice=')[0].rstrip('\n')
f.write_text(s+'\nwindow.SSEArbiterVoice='+json.dumps(voice,separators=(',',':'))+';\n');print('voice',round(sum(len(x) for v in voice.values() for x in v)/1e6,2),'MB')
