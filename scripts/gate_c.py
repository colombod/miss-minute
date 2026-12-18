"""One continuous physical session with a local, closed-vocabulary test provider."""
from stop_evidence import reference_stop, strict_stop
import hashlib
import json
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path
import numpy as np
from acoustic import BASE, open_badge, ping, run, correlate, stimuli
from gate_a import inspect, require, volume
from gate_c_sources import PROMPTS

STARTS=[2400,12360,18000,23880,33840,40500,96000]
KNOCK=59400
DELAY=3540
TICKS=6060
IMAGE=BASE/'firmware/build-acoustic/miss-minute-agent.bin'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def wav(path,x):
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,24000,0,'NONE',''))
        w.writeframes(x.tobytes())
    return x,path

def verify_health(row,elf,n):
    m=row['telemetry']
    require(m['ROOMELF']==elf and m['ROOMVOL']==[80,80],'Image or volume changed')
    require(m['ROOMEND'][:2]==[n,1] and m['ROOMTIME'][1:]==[0,0],'Incomplete or broken stream')
    require(m['FDLOSS']==[0,0,0] and m['FDCPU']==[0,0,1] and m['ROOMCLIP']==[0,0,0],
            'Clip, scheduling or queue failure')
    require(m['FDRUN'][0]>=2*n and m['FDAFE'][1]==0 and m['FDAFE'][0]>=n*320//512-4,
            'Missing microphone or AFE frames')
    require(m['FDDUCK'][0]==len(row['ducks']) and m['ROOMEND'][2]==len(row['cuts']),'Counter mismatch')

def verify(r,elf):
    verify_health(r,elf,TICKS)
    require(min(r['time'],r['telemetry']['ROOMTIME'][0])>=120000,'Short session')
    require([v for _,k,v in r['events'] if k=='cut']==[1,2],'Unexpected host cut')
    for key,field in [('epoch','epochs'),('checkpoint','checkpoints'),('input','inputs')]:
        require([v for _,k,v in r['events'] if k==key]==r[field],'Event mismatch')
    require([(t,k) for t,e,k in r['events'] if e=='word']==
            sorted((w['start'],w['key']) for w in r['words']+r['discarded']),'Unaccounted word')
    require(len(r['cuts'])==len(r['ducks'])==2 and r['epochs']==[0,1,2],'Unexpected cut or restart')
    require(r['late']>1000,'Retired stream not exercised')
    require(r['inputs']==list(range(1,8)) and len(r['recognized'])==7,'Missing turn')
    for i,w in enumerate(r['recognized']):
        require(w['at']==STARTS[i] and w['match']==i+1 and w['confidence']>=10 and w['epoch']==[0,1,1,1,2,2,2][i],
                'No unique forwarded prompt')
    require(len(r['external'])==8 and all(x['confidence']>=10 for x in r['external']),'Unverified external input')
    for at,x in zip(STARTS+[KNOCK],r['external']):
        require(at==x['at'] and 0<=x['onset']-at<=1000,'Bad external timing')
    for k,i in enumerate([1,4]):
        x=r['external'][i]
        require(x['active'] and x['onset']<=r['ducks'][k]<=r['cuts'][k]<x['onset']+1200,
                'Missed acoustic interruption')
    require(r['external'][-1]['active'],'Noise did not overlap playback')
    require(r['post50'] and r['words'][-1]['key']=='reply7','Follow-up after fifty missing')
    require([w['key'] for w in r['words'] if not w['key'].isdigit()]==['reply2','reply3','reply5','reply7'],
            'Wrong answer order')
    counts=[int(w['key']) for w in r['words'] if w['key'].isdigit()]
    require(counts==list(range(1,51)),'Number skipped or repeated')
    require(len(r['checkpoints'])==2 and len(r['boundaries'])==2,'Missing checkpoints')
    for i,(before,after) in enumerate(r['boundaries']):
        heard=[w for w in r['words'] if w['key'].isdigit()]
        left=[w for w in heard if w['start']*20<r['cuts'][i]]
        require(0<len(left)<len(heard) and int(left[-1]['key'])==before,'Incorrect boundary')
        require(before+1==after==r['checkpoints'][i],'Incorrect resume')
    for w in r['words']:
        require(w['credited']>=7 and w['ratio']>=.9 and w['reference']>=.65,
                'Missing or incomplete speaker evidence for '+w['key'])
    require(r['duplicates']==r['stale']==0,'Duplicate microphone or stale output')
    for w in r['discarded']:
        require(w['credited']==0 and w['key'].isdigit() and
                any(d-400<=w['start']*20<=c for d,c in zip(r['ducks'],r['cuts'])),
                'Unaccounted unplayed word')

class Session:
    def __init__(self,folder,tmp,*,physical=True):
        self.folder=folder
        self.manifest=json.loads((folder/'manifest.json').read_text())
        self.clips={}
        for key,meta in self.manifest.items():
            raw=(folder/(key+'.pcm')).read_bytes()
            require(sha(raw)==meta['sha'],'Fixture hash mismatch')
            self.clips[key]=np.frombuffer(raw,'<i2').astype(float)
        self.plan={}
        # Check that Mac playback is available, without changing its volume.
        if physical:
            self.plan[KNOCK]=stimuli('noise',1,tmp,.25,hiss=1350)[3000]
        self.templates=[]
        for i,at in enumerate(STARTS,1):
            require(self.manifest['ask'+str(i)]['text']==PROMPTS[i-1],'Prompt mismatch')
            x=self.clips['ask'+str(i)].astype('<i2')
            self.plan[at]=wav(tmp/f'ask{i}.wav',x)
            self.templates.append(x[:len(x)//3*3].astype(float).reshape(-1,3).mean(axis=1))
        self.audio=np.zeros((TICKS+500,160))
        self.n=0
        self.events=[]
        self.recognized=[]
        self.epoch=0
        self.epoch_start=0
        self.flags=[]
        self.seen=set()
        self.duplicates=0
        self.late=0

    def command(self,seq):
        at=seq*20-DELAY
        if at not in STARTS:return 0
        # The clock opens a scoring window. Only acoustic matches on actual
        # session.input_audio.append samples can select a transcript.
        signal=self.audio[max(self.epoch_start,self.n-180):self.n].ravel()
        scores=[correlate(signal,x)[1] if len(signal)>len(x) else 0 for x in self.templates]
        match=int(np.argmax(scores))+1
        score=max(scores)
        print('match',at,match,np.round(scores,1).tolist(),self.epoch,flush=True)
        # A match for the common 'Stop' prefix alone cannot pass handoff.
        prefix=self.templates[match-1][:6400]
        head=correlate(signal,prefix)[1] if len(signal)>len(prefix) else 0
        suffix=self.templates[match-1][-6400:]
        tail=correlate(signal,suffix)[1] if len(signal)>len(suffix) else 0
        self.recognized.append(dict(at=at,match=match,confidence=score,epoch=self.epoch,prefix=head,suffix=tail))
        return match if score>=10 else 0

    def receive(self,pipe,seq,reply):
        meta=json.loads(pipe.read(int.from_bytes(pipe.read(4),'little')))
        self.events.extend(meta['events'])
        if self.epoch!=meta['epoch']:
            self.epoch_start=self.n+meta['frames'] # exclude mixed batch
        self.epoch=meta['epoch']
        self.late=meta['stale']
        self.flags.extend(reply[::244])
        for _ in range(meta['frames']):
            b=pipe.read(960)
            a=np.frombuffer(b,'<i2').astype(float)
            if a.std()>100:
                key=sha(b)
                self.duplicates+=int(key in self.seen)
                self.seen.add(key)
            self.audio[self.n]=a.reshape(-1,3).mean(axis=1)
            self.n+=1

    def finish(self,rows,m):
        r=inspect(rows,m)
        ref=rows['ref'].astype(float).ravel()
        mic=rows['mic'].astype(float).ravel()
        external=[]
        for at,planned in zip(STARTS+[KNOCK],getattr(self,'onsets',STARTS+[KNOCK])):
            x=self.plan[at][0]
            at=planned
            offset,confidence=correlate(mic[at*8:at*8+len(x)//3+8000],x[::3].astype(float))
            onset=at+offset
            j=int(onset//10)
            duck=next((v for v in r['ducks'] if onset<=v<onset+1200),None)
            before=float(np.median(ref[j-20:j]))
            cut=next((v for v in r['cuts'] if onset<=v<onset+1200),None)
            evidence=reference_stop(ref,onset,duck,cut)
            quiet=None if evidence['transition'] is None else evidence['transition']-onset
            external.append(dict(at=at,onset=onset,confidence=confidence,stopEvidence=evidence,low=quiet,before=before,
                                 active=bool(max(ref[j-4:j+5])>12)))
        # Every receipt indexes the original host sequence. Corroborate each
        # utterance with its independent analog reference envelope.
        receipts={}
        for t,age in enumerate(rows['wire'][:,0]):
            if age and age!=255:
                receipts[t-int(age)]=t
        def values(name):
            return [v for _,k,v in self.events if k==name]
        words=[]
        accounted=set()
        for start,kind,key in self.events:
            if kind!='word':continue
            clip=self.clips[key]
            x=np.pad(clip,(0,(-len(clip))%480))
            voiced=np.flatnonzero(np.max(abs(x.reshape(-1,480)),axis=1)>65)+start+3
            # One zero frame follows each word, so the first buffered frame
            # is released on the fourth tick of its chunk.
            credited=[int(t) for t in voiced if t in receipts]
            accounted.update(range(start,start+len(x)//480+5))
            env=abs(x.reshape(-1,240)).mean(axis=1)
            alignment=0.
            if credited:
                j=2*(receipts[credited[0]]-(credited[0]-start-3))
                for i in range(max(j-10,0),j+18):
                    actual=ref[i:i+len(env)]
                    if len(actual)==len(env):
                        alignment=max(alignment,float(np.dot(env,actual)/max(1,np.linalg.norm(env)*np.linalg.norm(actual))))
            words.append(dict(key=key,start=start,credited=len(credited),
                              ratio=len(credited)/len(voiced),reference=round(alignment,4)))
        # A provider may generate beyond a cut. Exclude only wholly
        # uncredited, superseded items and audit their position separately.
        discarded=[w for w in words if not w['credited']]
        words=[w for w in words if w['credited']]
        boundaries=[]
        for cut in r['cuts']:
            left=[int(w['key']) for w in words if w['start']*20<cut and w['key'].isdigit() and w['credited']>=7]
            right=[int(w['key']) for w in words if w['start']*20>cut and w['key'].isdigit() and w['credited']>=7]
            if left and right:boundaries.append([left[-1],right[0]])
        r.update(events=self.events,discarded=discarded,words=words,external=external,recognized=self.recognized,
                 epochs=values('epoch'),inputs=values('input'),checkpoints=values('checkpoint'),
                 boundaries=boundaries,late=self.late,duplicates=self.duplicates,
                 stale=sum(1 for i,f in enumerate(self.flags) if f&1 and i not in accounted),
                 post50=any(w['key']=='50' and w['start']*20<STARTS[-1] for w in words))
        return r

def verify_handoff(r):
    events=r['events']
    cuts=[t for t,k,_ in events if k=='cut']
    ready=[t for t,k,v in events if k=='ready' and v]
    drained=[t for t,k,v in events if k=='handoff' and v=='handoff drained']
    questions=[t for t,k,v in events if k=='input' and v in (2,5)]
    require(len(cuts)==len(ready)==len(drained)==len(questions)==2,'Missing handoff')
    for i,delay in enumerate((42,60)):
        require(ready[i]-cuts[i]==delay and ready[i]<=drained[i]<questions[i],'Late handoff')
        require(r['recognized'][(1,4)[i]]['prefix']>=10,'Missing question start')
        require(r['recognized'][(1,4)[i]]['suffix']>=10,'Missing question ending')

def verify_endpoint(r):
    attempts=[t for t,k,v in r['events'] if k=='overshoot' and v==51]
    require(len(attempts)==1,'Missing overshoot challenge')
    end=next(t for t,k,v in r['events'] if k=='word' and v=='50')
    follow=next(t for t,k,v in r['events'] if k=='input' and v==7)
    require(end<attempts[0]<follow and r['stale']==0,'Unexpected output after fifty')
    for i,external in enumerate([r['external'][1],r['external'][4]]):
        require(strict_stop(external) and 0<=r['ducks'][i]-external['onset']<=external['low']<300,
                'Missing verified transition strictly below 300 ms')

def main(folder,output):
    image=IMAGE.read_bytes()
    with tempfile.TemporaryDirectory() as tmp,open_badge() as badge:
        s=Session(folder,Path(tmp))
        try:
            boot=ping(badge)
            time.sleep(4)
            require(volume(badge)==80,'Saved gain changed')
            r=run(badge,boot,TICKS,'session',s.plan,volume=80,inspect=s.finish,session=s)
            require(volume(badge)==80 and ping(badge)==boot,'State changed')
            require(image==IMAGE.read_bytes(),'Build changed during acquisition')
            r.update(boot=boot.split()[2].decode(),image=sha(image),manifest=sha((folder/'manifest.json').read_bytes()))
            with output.open('x') as out:json.dump(r,out,indent=2)
            print('Playback boundaries',r['boundaries'],'cuts',r['cuts'],'ducks',r['ducks'])
            verify(r,image[176:180].hex())
            verify_handoff(r)
            verify_endpoint(r)
            print('Continuous local test passed')
        finally:
            s.audio.fill(0)
            s.seen.clear()

if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
