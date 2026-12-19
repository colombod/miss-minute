"""In-memory 20 ms meter consumer. No serial, network or audio interface."""
from pathlib import Path
import numpy as np
from score import need,eligible,score_pair,correlation
from prepare import b,verify
import time

def mic_onset(signal,template):
    # GCC-PHAT on the shared 8 kHz input clock.
    # Reject a second comparable peak beyond the 10 ms uncertainty interval.
    n=1<<(len(signal)+len(template)).bit_length()
    product=np.fft.rfft(signal,n)*np.fft.rfft(template,n).conj()
    peaks=np.abs(np.fft.irfft(product/(abs(product)+1e-8),n)[:len(signal)-len(template)+1])
    i=int(peaks.argmax())
    offset=i/8
    confidence=float(peaks[i]/max(1e-8,np.median(peaks)))
    need(peaks[i]>0 and max(peaks[np.abs(np.arange(len(peaks))-i)>80])<.75*peaks[i],'ambiguous onset')
    return offset,confidence

class Launcher:
    def __init__(self):
        verify()
        self.start=time.monotonic()
        self.ref=[];self.mic=[];self.selected=[];self.owner=[];self.ms=[]
        self.sources=[np.abs(np.fromfile(b/f'{k}.pcm','<i2').astype(float).reshape(-1,240)).mean(1) for k in (65,414)]
        self.first={};self.controls=[];self.triggers=[];self.cuts=[];self.blocked=[]
        self.closed=False
    def push(self,selected,owner,ref,mic,cuts,blocked,ms,low):
        try:return self._push(selected,owner,ref,mic,cuts,blocked,ms,low)
        except BaseException:self.closed=True;raise
    def _push(self,s,owner,ref,mic,cuts,blocked,ms,low):
        n=len(self.ms)
        need(not self.closed and n<3000 and 0<=ms<60000 and time.monotonic()-self.start<60,'deadline')
        need((not n or 0<ms-self.ms[-1]<=60) and len(mic)==160 and np.any(mic) and np.isfinite(mic).all(),'capture')
        need(len(ref)==2 and np.isfinite(ref).all() and min(ref)>=0,'reference')
        if blocked and (not self.blocked or blocked!=self.blocked[-1]):
            need(blocked==3+len(self.blocked) and len(self.blocked)<len(self.triggers),'false vote')
            self.blocked.append(blocked)
        if low:
            expected=2+len(self.triggers)
            need(len(self.triggers)>0 and self.blocked and self.blocked[-1]==expected and
                 (owner==expected or (owner==0 and len(self.cuts)<len(self.triggers) and cuts==len(self.triggers))),'unexpected mute')
        if cuts!=len(self.cuts):
            need(cuts==len(self.cuts)+1 and cuts<=len(self.triggers) and len(self.blocked)==cuts,'false cut')
            self.cuts.append(n*20)
        self.ref.extend(ref);self.selected.append(s);self.mic.append(mic);self.ms.append(ms);self.owner.append(owner)
        if not s:return
        i,j=divmod(s-154,600)
        need(0<=i<4 and j<450 and owner==i+1,'wrong owner')
        if j==0:
            need(i==sum(isinstance(key,int) for key in self.first) and (i<2 or len(self.controls)==2),'missing control')
            if i==3:need(len(self.cuts)==1,'first probe incomplete')
            self.first[i]=n
        need(i in self.first and n-self.first[i]==j,'noncontiguous')
        src=self.sources[i%2];launch=[800,6800][i%2]
        # Align the first 500 ms of each clip using only pre-trigger bins.
        first=self.first[i]*2
        if j==32:
            matches=sorted((correlation(self.ref[first+d:first+d+50],src[:50]),d) for d in range(13))
            need(matches[-1][0]>=.7 and matches[-1][0]-matches[-2][0]>.05,'ambiguous lead')
            self.first['lead',i]=matches[-1][1]
        if j<32:return
        base=first+self.first['lead',i]
        if i<2:
            # Final 9 s control is checked once its analog tail arrives.
            return
        target=base+launch//10
        if 0<=2*(n+1)-target<2:
            need(len(self.triggers)==i-2 and len(self.cuts)==i-2 and len(self.blocked)==i-2,'order')
            lag=2*(n+1)-target
            observed=np.array(self.ref[base+lag:base+lag+launch//10])
            need(min(observed[-10:])>20 and correlation(observed[-50:],src[launch//10-50+lag:launch//10+lag])>=.7,'quiet or misaligned')
            self.triggers.append((n+1,base))
            return [2,5][i-2]
    def feed(self,*args):
        try:
            event=self.push(*args)
            i=len(self.controls)
            if i<2 and ('lead',i) in self.first:
                base=2*self.first[i]+self.first['lead',i]
                if len(self.ref)>=base+900:
                    need(self.selected[self.first[i]+449]==154+600*i+449,'short control')
                    x=np.array(self.ref[base:base+900])
                    need(np.all(x>0),'guard')
                    eligible(self.sources[i],x,[800,6800][i])
                    need(correlation(x,self.sources[i])>=.7,'control envelope')
                    self.controls.append(x)
            return event
        except BaseException:self.closed=True;raise
    def finish(self,mutes,loss,gaps,endOK):
        need(not self.closed and len(self.controls)==len(self.triggers)==len(self.cuts)==len(mutes)==2 and self.blocked==[3,4],'incomplete pair')
        self.closed=True
        mic=np.concatenate(self.mic).astype(float);rows=[]
        for i,(tick,base) in enumerate(self.triggers):
            key=[65,414][i];p=[2,5][i];launch=[800,6800][i]
            q=np.fromfile(b/f'ask{p}.pcm','<i2')[::3].astype(float)
            x=mic[tick*160:tick*160+len(q)+8000]
            need(len(x)==len(q)+8000,'short mic')
            offset,conf=mic_onset(x,q)
            onset=tick*20+offset-base*10
            a=self.first[i+2];z=int(mutes[i]//20)
            seq=np.array(self.selected[a:z])
            need(z>tick and len(seq)==z-a,'mute sequence')
            rows.append(dict(key=key,source=self.sources[i],control=self.controls[i],actual=np.array(self.ref[base:base+900]),
                onset=onset,confidence=conf,mutes=[mutes[i]-base*10],cuts=[self.cuts[i]-base*10],
                sameOwner=all(o==i+3 for o in self.owner[a:z]),sequenceMatched=bool(np.all(np.diff(seq)==1))))
        return score_pair(rows,dict(elapsedMs=max(self.ms[-1],(time.monotonic()-self.start)*1000),launches=[2,5],
            mutes=len(mutes),cuts=len(self.cuts),controlMutes=0,loss=loss,gaps=gaps,micContinuous=True,endOK=endOK))

# Exact 824-byte MINUTE_RESPONSE_SCOPE meter record from the paired image.
record=np.dtype([('mic','<i2',160),('speaker','<i2',240),('ref','<u2',2),('low','<u2'),
                 ('cuts','<u2'),('ms','<u4'),('flags','<u4'),('selected','<u4'),('receipt','<u4')])
need(record.itemsize==824,'schema')
class Meter:
    """Transport-independent one-shot launcher. Only a prompt ID leaves the consumer."""
    def __init__(self):
        self.runner=Launcher()
        self.stopped=False
        self.transitions=[]
        self.low=False
    @property
    def stop_due(self):
        # The host sends the meter stop byte at sample 2550. The relay
        # stays silent through the capture tail, with a separate hard limit.
        return self.stopped or len(self.runner.ms)>=2550 or time.monotonic()-self.runner.start>=60
    def accept(self,index,raw):
        try:
            need(not self.stop_due and index==len(self.runner.ms)+1 and len(raw)==824,'framing')
            x=np.frombuffer(raw,record)[0]
            low=int(x['low'])
            need(low in (0,1),'low flag')
            if low and not self.low:
                need(len(self.transitions)<len(self.runner.triggers),'extra mute')
                self.transitions.append((index-1)*20)
            self.low=bool(low)
            return self.runner.feed(int(x['selected']),int(x['receipt']),x['ref'],x['mic'],int(x['cuts']),
                                    int(x['flags']),int(x['ms']),self.low)
        except BaseException:self.stopped=True;raise
    def tail(self,index,raw):
        # Firmware polls for ! after sending a full sample. Count in-flight
        # idle frames in every counter, never permit another trigger.
        try:
            need(not self.stopped and 2550<=len(self.runner.ms)<2553 and
                 index==len(self.runner.ms)+1 and len(raw)==824,'stop drain')
            x=np.frombuffer(raw,record)[0]
            need(not any(int(x[k]) for k in ('low','selected','receipt')) and int(x['cuts'])==2,'active tail')
            need(self.runner.feed(0,0,x['ref'],x['mic'],2,int(x['flags']),int(x['ms']),False) is None,'tail prompt')
        except BaseException:self.stopped=True;raise
    def end(self,meta):
        need(not self.stopped and 2550<=len(self.runner.ms)<=2553,'aborted')
        self.stopped=True
        n=len(self.runner.ms)
        need(meta['METEREND']==[1] and meta['FDSCOPE']==[n,0,2] and meta['FDAFE'][1]==0,'scope')
        need(meta['CLOCK'][0]==n and meta['CLOCK'][1]<=60000 and meta['CLOCK'][2]==0,'clock')
        need(meta['FDLOSS']==[0,0,0] and meta['GAPS']==[0,0,2] and meta['LINK'][:2]==[0,n],'transport')
        m=meta['LIVELOW']
        need(len(m)==3 and m[0]==len(self.transitions)==2 and
             all(t%10==0 and abs(t-r)<=20 for t,r in zip(m[1:],self.transitions)),'mute mismatch')
        return self.runner.finish(m[1:],0,0,True)
