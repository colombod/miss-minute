"""Word timing audit of the closed event ledgers, with symmetric negative controls."""
from pathlib import Path
import numpy as np
from signal_io import D,R,S,load,levels,p90,sha
from recognize import local
from short_fetch import F
import json,re
T=Path('.private/paired-intent/test')
E=Path('contracts/evidence')
def stream(model,x):
    it,_=model.transcribe(np.asarray(x,dtype='f'),language='en',beam_size=1,temperature=0,
        condition_on_previous_text=False,word_timestamps=True)
    return [(re.sub('[^a-z0-9]','',w.word.lower()),round(w.start*1000),round(w.end*1000))
        for seg in it for w in seg.words]
def jobs():
    a,b,c=[json.loads((E/(name+'.json')).read_text()) for name in ['neural-overlap','neural-stop','paired-score']]
    for name,obj in [('host32',a['records']),('host143',b['rows']),('adc92',c['rows'])]:
        for row in obj:
            i=row['id']
            for control in [False,True]:
                if name=='host32':
                    kind='far' if control else 'double'
                    dest=R
                    events=row['paths']['neural'][kind]['events']
                    lag=0
                elif name=='host143':
                    if not control and 'native' not in row:continue
                    kind='far' if control else 'native'
                    dest=F
                    events=row['control' if control else 'native']['events']
                    lag=0
                else:
                    if control and 'physical' not in row:continue
                    kind='far' if control else 'native'
                    dest=T
                    scored=row['physical' if control else 'native']
                    events=[4000+x for x in scored['control' if control else 'events']]
                    lag=round(scored['calibration']['ms']*16)
                yield name,i,control,dest/f'{i}-{kind}',events,lag
def measure(model,base,events,lag):
    m,r=[load(str(base)+'-'+suffix+'.wav') for suffix in ['mic','lpb']]
    n=min(len(m),len(r))//320*320
    at=n-10*S
    mic=m[at:n]
    ref=r[at-lag:n-lag]
    times=[t-at//16 for t in events if 0<=t-at//16<=10000]
    spans=stream(model,mic)
    playback={w for w,_,_ in stream(model,ref)}
    e=levels(ref,160)
    high=e>.1*p90(e)
    occupied=np.convolve(high.astype(int),np.ones(6,int),'valid')==6
    support=[(a,b) for w,a,b in spans if len(w)>=3 and b-a>=60 and w not in playback
             and any(occupied[(a+9)//10:(b//10)-5])]
    coincident=[t for t in times if any(a<=t<=b for a,b in support)]
    return dict(words=len(support),events=len(times),coincident=len(coincident))
def main():
    report=E/'neural-native-audit.json'
    assert not report.exists()
    model=local()
    rows=[]
    with (D/'native-progress.jsonl').open('x') as out:
        for name,i,control,base,events,lag in jobs():
            row=dict(arm=name,id=i,control=control,**measure(model,base,events,lag))
            rows.append(row)
            print(json.dumps(row),file=out,flush=True)
            if len(rows)%20==0:print(len(rows),flush=True)
    with report.open('x') as f:json.dump(dict(source=sha(__file__),rows=rows),f,indent=2);f.write('\n')
if __name__=='__main__':main()
