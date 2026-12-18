"""Physical non-speech challenge with simultaneous speaker playback."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import numpy as np
from acoustic import open_badge,ping,run
from gate_a import inspect,require,volume
from gate_c import IMAGE,sha,verify_health,wav

TICKS=15150
NAMES=['impact','keys','fan','clicks','modulated tone','rattle']

def plan_for(tmp,seed):
    rng=np.random.default_rng(seed)
    t=np.arange(48000)/24000
    freq=np.fft.rfftfreq(len(t),1/24000)
    band=(freq>=1700)&(freq<=3600)
    plan={}
    for i in range(60):
        # A known noise bed within the observed microphone bandwidth provides
        # independent timing evidence under the speaker echo.
        bed=np.fft.irfft(np.fft.rfft(rng.standard_normal(len(t)))*band)
        x=bed*(1350/bed.std())
        offset=rng.uniform(.15,.55)
        k=i%6
        if k in [0,1,3,5]:
            spacing=[.76,.14,0,.32,0,.065][k]
            decay=[.016,.005,0,.002,0,.008][k]
            strength=[11800,6200,0,10500,0,5200][k]
            for at in np.arange(offset,1.9,spacing):
                u=t-at
                hit=(u>=0)&(u<.07)
                f=rng.uniform(300,1000)
                x[hit]+=strength*np.exp(-u[hit]/decay)*(.85*np.cos(2*np.pi*f*u[hit])+
                                                         .32*rng.standard_normal(hit.sum()))
        elif k==2:
            x+=1200*np.sin(2*np.pi*rng.uniform(85,165)*t)+rng.standard_normal(len(t))*350
        else:
            x+=1200*np.sin(2*np.pi*(260+40*np.sin(3*t))*t)
        x=np.rint(.25*x.clip(-16000,16000)).astype('<i2')
        plan[3000+4920*i]=wav(tmp/f'noise{i}.wav',x)
    return plan

def locate(mic,x):
    source=x[::3].astype(float)
    n=1<<(len(mic)+len(source)).bit_length()
    f=np.fft.rfftfreq(n,1/8000)
    a=np.fft.rfft(mic,n)*np.fft.rfft(source,n).conj()
    corr=np.abs(np.fft.irfft((f>=1700)*(f<=3600)*a/(abs(a)+1e-8),n)[:len(mic)-len(source)+1])
    return int(corr.argmax())/8,float(corr.max()/max(1e-9,np.median(corr)))

def measure(rows,m,plan):
    r=inspect(rows,m)
    mic=rows['mic'].ravel().astype(float)
    ref=rows['ref'].ravel()
    cases=[]
    for i,(at,(x,_)) in enumerate(plan.items()):
        offset,confidence=locate(mic[at*8:at*8+24000],x)
        start=int((at+offset)//10)
        cases.append(dict(name=NAMES[i%6],sha=sha(x.tobytes()),at=at,offset=offset,
                          confidence=confidence,reference=float(np.median(ref[start:start+200]))))
    r.update(cases=cases)
    # Keep compact aggregate high-band statistics for distinguishing
    # external fricatives from far-end sibilance and tonal noise.
    mic_high,ref_high=np.linalg.norm(rows['bands'][:,:,36:58].astype(float),axis=2).T
    for energy,key in ((mic_high,'mic'),(ref_high,'reference')):
        r[key+'_high_percentiles']=np.percentile(energy,[50,90,99,99.9,100]).tolist()
    r['high_excess']={}
    for gain in (2,4,8,16,32):
        diff=mic_high-gain*ref_high
        r['high_excess'][gain]=[float(np.lib.stride_tricks.sliding_window_view(diff,n).min(axis=1).max())
                               for n in (1,2,3,4)]
    return r

def verify(r,elf):
    verify_health(r,elf,TICKS)
    require(min(r['time'],r['telemetry']['ROOMTIME'][0])>=300000,'Too short')
    require(r['played']==r['span'] and r['telemetry']['FDRUN'][1]>=15000,'Interrupted playback')
    require(len(r['cases'])==60 and len({c['sha'] for c in r['cases']})==60,'Incomplete noise set')
    for i,c in enumerate(r['cases']):
        require(c['name']==NAMES[i%6] and c['at']==3000+4920*i and c['confidence']>=10
                and c['reference']>5 and 0<=c['offset']<1000,'Noise or overlap not verified')
    require(not r['ducks'] and not r['cuts'],'Unintended attenuation or cut')

def main(output,seed):
    image=IMAGE.read_bytes()
    require('output muted:false' in subprocess.check_output(['osascript','-e','get volume settings'],text=True),
            'Mac muted')
    with tempfile.TemporaryDirectory() as tmp,open_badge() as badge:
        plan=plan_for(Path(tmp),seed)
        boot=ping(badge)
        time.sleep(4)
        require(volume(badge)==80,'Saved gain changed')
        r=run(badge,boot,TICKS,'noise',plan,volume=80,inspect=lambda rows,m:measure(rows,m,plan))
        require(ping(badge)==boot and volume(badge)==80,'State changed')
        require(image==IMAGE.read_bytes(),"Build changed during acquisition")
        r.update(seed=seed,image=sha(image),boot=boot.split()[2].decode())
        with output.open('x') as out:json.dump(r,out,indent=2)
        print('Minimum confidence',min(c['confidence'] for c in r['cases']))
        verify(r,image[176:180].hex())
        print('Noise challenge passed')

if __name__=='__main__':main(Path(sys.argv[1]),int(sys.argv[2]))
