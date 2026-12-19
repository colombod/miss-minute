"""Measure physical drive and matched speaker component on the ADC clock."""
import json,sys,wave,hashlib
from pathlib import Path
import numpy as np
from scipy.signal import fftconvolve
sys.path[:0]=['scripts','experiments/badge-fit']
from stop_evidence import reference_stop
from alignment import match,sha

D=Path('.private/duplex-frozen')
E=Path('contracts/evidence')
S=Path('experiments/duplex-frozen')
def load(p):return json.loads(p.read_text())
def rms(x):return float(np.sqrt(np.mean(x*x)))
def bins(x):return np.sqrt(np.mean(x.reshape(-1,240)**2,axis=1))
def gain(mic,control,at):
    a=control[at:at+2400]
    b=mic[at:at+2400]
    return float(abs(a@b)/max(1.,a@a))
def lag(ref,source,base):
    # The first 700 ms of each 3.6 s passage precede all scheduled speech.
    t=match(ref[base:base+24000],source[base:base+16800])
    return int(np.argmax(t)),float(t.max())
def onset(x,background,clip,start):
    lo=start-24000
    region=slice(lo,start+60000)
    t=match(x[region],clip)
    b=match(background[region],clip)
    k=int(t.argmax())
    energy=bins(clip)
    active=energy>.1*np.percentile(energy,90)
    j=next(j for j in range(len(active)-5) if active[j] and active[j:j+5].sum()>=3)
    return dict(sample=lo+k+240*j,offset=k-24000,peak=float(t[k]),background=float(b[max(k-24,0):k+25].max()))
def measure(ref,control,at,mute,end,mic,other):
    e=bins(ref)
    j=at//240
    limit=max(2.,float(np.median(e[j-20:j]))*.16)
    drive=control[at-1440:at+7200].reshape(6,1440)
    ratio=float(np.min(np.sqrt(np.mean(drive**2,axis=1)))/max(1.,np.percentile(bins(control),90)))
    # Existing validator accepts an endpoint up to 1200 ms after onset.
    # Check the whole remainder of this response separately as well.
    result=reference_stop(e,at/24,mute,None if mute is None else mute+100)
    result.update(drive=ratio,lowLimit=limit,preGain=gain(mic,other,at-2400))
    if result['status']=='observed':
        i=int(result['transition']//10)
        during=rms(control[240*i:240*(i+10)])
        after=gain(mic,other,i*240)
        fraction=after/max(.000001,result['preGain'])
        result.update(controlRms=during,postGain=after,remaining=fraction)
        if max(e[i:end])>=limit:result['status']='rebound'
        elif during<=limit:result['status']='control also quiet'
        elif fraction>=.16 or result['preGain']<=.5:result['status']='microphone inconclusive'
    result['passed']=bool(ratio>.1 and result['status']=='observed' and result['upper']<300)
    return result

def analyze(item,h):
    i=item['id']
    d=D/str(i)
    assert sha(d/'ref.pcm')==item['speaker'] and sha(d/'near.wav')==item['external']
    source=np.fromfile(d/'ref.pcm','<i2').astype(float)
    with wave.open(str(d/'near.wav'),'rb') as f:
        y=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype(float)
    lanes={}
    signals=[]
    for name in ['control','mixed']:
        raw=d/(name+'.pcm')
        r=load(d/(name+'.json'))
        m=r['metrics']
        assert r['command']=='FDCAPTURE' and r['input_sha256']==item['speaker'] and r['frames']==400
        assert m['FDLOSS']==[0,0,0] and m['FDAFE'][1]==0 and max(m['FDLEVEL'][:2])<32760
        assert m['FDGUARD'][:2]==[400,0] and m['FDTX'][0]>=398 and m['FDCPU']==[0,0,1]
        a=np.fromfile(raw,'<i2').astype(float).reshape(192000,2)
        mic,ref=a.T
        residual=mic-fftconvolve(ref,h)[8:192008]
        signals.append((mic,ref,residual))
        lanes[name]=dict(metrics=m,sha=sha(raw))
    (other,control,bg),(mic,ref,res)=signals
    ctl=lanes['control']['metrics']
    mm=lanes['mixed']['metrics']
    clean=ctl['FDCUTS'][0]==ctl['FDMUTES'][0]==0
    count=mm['FDCUTS'][0]==mm['FDMUTES'][0]==2
    events=[]
    for n,start in enumerate(item['starts']):
        base=4800+86400*n
        c,cp=lag(control,source,base)
        b,bp=lag(ref,source,base)
        shift=b-c
        e=onset(res,np.roll(bg,shift),y[start:start+36000],start)
        e.update(ctrlLag=c,mixLag=b,ctrlPeak=cp,mixPeak=bp,onset=e['sample']/24)
        e['aligned']=min(cp,bp,e['peak'])>=10 and e['peak']>e['background']
        decisions=[10*t for t in mm['FDCUTS'][1:] if t and base<=240*t<base+86400]
        mutes=[10*t for t in mm['FDMUTES'][1:] if t and base<=240*t<base+86400]
        e['mute']=mutes[0] if len(mutes)==1 else None
        e['decision']=decisions[0] if len(decisions)==1 else None
        e['stop']=measure(ref,np.roll(control,shift),e['sample'],e['mute'],(base+86400)//240,mic,np.roll(other,shift))
        events.append(e)
    skew=abs(events[0]['offset']-events[1]['offset'])/24
    for e in events:
        e['passed']=bool(clean and skew<=20 and e['aligned'] and e['stop']['passed'] and
                     e['decision'] is not None and e['onset']<=e['decision']<=e['mute'])
    return dict(id=i,lanes=lanes,clean=clean,count=count,skew=skew,events=events,
                passed=count and all(e['passed'] for e in events))
def main():
    seal=load(D/'seal.json')
    for p,digest in seal.items():assert sha(p)==digest,p
    assert (D/'complete').is_file()
    h=np.load('experiments/residual/residual.npz')['coeff'][::-1].astype(float)
    rows=[]
    for item in load(D/'plan.json'):
        r=analyze(item,h)
        rows.append(r)
        print(r['id'],r['clean'],r['count'],[(e['passed'],e['stop']['status'],e['stop']['upper']) for e in r['events']])
    assert [r['id'] for r in rows]==list(range(13,25))
    result=dict(seal=seal,rows=rows,passed=all(r['passed'] for r in rows))
    with (E/'duplex-frozen.json').open('x') as out:json.dump(result,out,indent=2,allow_nan=False)
if __name__=='__main__':main()
