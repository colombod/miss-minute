"""Isolated AFE comparison on the bound badge. Raw audio lives only in RAM."""
import argparse, hashlib, json, os, re, zlib
from pathlib import Path
import numpy as np
from duplex_lab import ping,open_badge,playback,read

stages='wait feed residual bridge fft decision service elapsed rx tx'.split()

def require(ok,why):
    if not ok: raise RuntimeError(why)

def receive(w,n,crc):
    b=w.read(n)
    require(len(b)==n and zlib.crc32(b)==int(crc,16),'Invalid USB payload')
    return b

def summary(rows):
    require(np.all(rows[:,1:6].sum(axis=1)==rows[:,6]),'Stage accounting')
    require(np.all(rows[:,0]+rows[:,6]==rows[:,7]),'RX wait accounting')
    return {name:[int(np.percentile(v,q,method='higher')) for q in (50,95,99,100)]
            for name,v in zip(stages,rows.T)}

def run(w,cmd,data):
    capture=cmd=='FDCAPTURE'
    ticks=len(data)//480
    require(100<=ticks<=600 and data.shape==((ticks*480,) if capture else (ticks*480,2)),'Unexpected fixture')
    payload=data.astype('<i2').tobytes()
    w.timeout=3
    w.write(b'P'+cmd.encode()+b'\n')
    m=re.fullmatch(rb'MMA1 TEST ([0-9a-f]{8})',w.readline().strip())
    require(m and playback(w,m[1],payload,48000 if capture else 96000),'Transfer rejected')
    w.timeout=25
    metrics={}
    events=None
    rows=None
    for _ in range(60):
        line=w.readline().strip()
        require(line and b'FDFAILED' not in line and b'ESP-ROM:' not in line,'DSP failed or timed out')
        if not line.startswith(b'MMA1 FD'):continue
        name,*values=line.decode().split()[1:]
        if name=='FDSTAGES':
            require(int(values[0])==40*ticks,'Stage count')
            rows=np.frombuffer(receive(w,40*ticks,values[1]),'<u4').reshape(ticks,10)
        elif name=='FDEVENTS':
            require(int(values[0])==ticks,'Event size')
            events=np.frombuffer(w.read(ticks),'u1')
            require(len(events)==ticks,'Event count')
        elif name=='FDRESULT':
            size=int(values[0])
            require(size==ticks*(1920 if capture else 960),'Audio size')
            out=np.frombuffer(receive(w,size,values[1]),'<i2')
            break
        else:metrics[name]=list(map(int,values))
    else: raise RuntimeError('No DSP result')
    require(rows is not None and (capture or events is not None),'Incomplete metrics')
    require(metrics['FDPROFILE'][2]==96 and (capture or metrics['FDPROFILE'][0]==int(cmd=='FDAGGR')),'Wrong profile')
    require(metrics['FDCPU']==[0,0,1] and metrics['FDLOSS']==[0,0,0] and metrics['FDAFE'][1]==0,
            f'Scheduling failure {metrics}')
    require(metrics['FDRUN'][0]>=2*ticks and metrics['FDRUN'][2]==rows[:,6].max(),'Incomplete frames')
    record=dict(command=cmd,mean_us={name:round(float(v.mean()),1) for name,v in zip(stages[:8],rows.T)},
                input_sha256=hashlib.sha256(payload).hexdigest(),
                metrics=metrics,frames=ticks,timing=summary(rows),over20=int(sum(rows[:,6]>20000)))
    if capture:
        out=out.reshape(-1,2)
        require(np.max(np.abs(out[:,1].astype(float)))>30,'No speaker reference')
        print('Capture peaks',metrics['FDLEVEL'][:2],flush=True)
        require(max(metrics['FDLEVEL'][:2])<32760,'Clipped capture')
    else:
        mask=events&2!=0
        record['ducks_ms']=(np.flatnonzero(mask&~np.r_[False,mask[:-1]])*20+20).tolist()
        record['vad_frames']=int(sum((events&1).astype(int)))
    return record,out,events

def rms(x):
    return float(np.mean(x.astype(float)**2)**.5)

def score(clean,events,at,source):
    # Estimate matched speech delay and projection, independent of the VAD.
    # This is waveform preservation, not a speech recognition score.
    x=clean[at:at+len(source)+240*24].astype(float)
    n=1<<(len(x)+len(source)).bit_length()
    corr=np.fft.irfft(np.fft.rfft(x,n)*np.fft.rfft(source,n).conj(),n)[:len(x)-len(source)+1]
    i=int(abs(corr).argmax())
    vad=np.flatnonzero(events[at//480:at//480+60]&1)
    return dict(lag_ms=round(i/24,2),projection=round(float(abs(corr[i])/(source@source)),4),
                similarity=round(float(abs(corr[i])/len(source)/rms(source)/max(1,rms(x[i:i+len(source)]))),4),
                vad_ms=int(vad[0])*20 if len(vad) else None)

def plan(trimmed,stop,follow):
    # The longest prior voice hold must expire before the next injection.
    questions=[]
    for start,end,clip in [(1800,3250,stop),(5400,7300,follow)]:
        lower=start*24
        if questions:
            at,prev=questions[-1]
            lower=max(lower,at+len(prev)+1500*24)
        choices=range((lower+479)//480*480,min(end*24,len(trimmed)-len(clip)-240*24),480)
        require(len(choices)>0,'Insufficient separated playback')
        at=max(choices,key=lambda a:rms(trimmed[a:a+4800,1]))
        require(rms(trimmed[at:at+4800,1])>=80,'No strong playback overlap')
        questions.append((at,clip))
    return questions

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report',type=Path)
    parser.add_argument('--sound',action='store_true',help='Use one real badge speaker and microphone capture')
    args=parser.parse_args()
    os.umask(0o077)
    results=[]
    def save(case,r):
        r['case']=case
        results.append(r)
        args.report.write_text(json.dumps(dict(boot=boot.decode(),runs=results),indent=2)+'\n')
        print(case,r['command'],r['timing']['service'],r['over20'],r.get('ducks_ms'),r.get('scores'),flush=True)
    require(not args.report.exists(),'Choose a new report path')
    with open_badge() as w:
        boot=ping(w)
        print(boot,flush=True)
        if args.sound:
            far=read('badge-bench-count')[3600*24:13600*24].copy()
            far=np.rint(far*.35)
            far[-9600:]=0
            print('Capturing ten seconds at saved badge volume',flush=True)
            record,base,_=run(w,'FDCAPTURE',far)
            save('hardware',record)
        else:
            from duplex_lab import stimulus
            base=stimulus('echo')
        # Fixture TX marks every frame selected. Test the original
        # lead-in and a second alignment without consuming cold-start
        # protection on the silent preamble. Never trim voiced frames.
        levels=np.sqrt(np.mean(base[:,1].astype(float).reshape(-1,480)**2,axis=1))
        active=np.flatnonzero(levels>max(20,float(levels.max())*.04))
        require(len(active)>0,'Silent reference')
        offset=max(0,int(active[0])-2)*480
        trimmed=base[offset:]
        questions=plan(trimmed,read('stop'),read('follow'))
        for case,scale,order in [('lead-in',0,'AN'),('speaker',0,'NA'),('quiet',.035,'NA'),('ordinary',.10,'AN'),('quiet-repeat',.035,'AN')]:
            data=(base if case=="lead-in" else trimmed).astype(float)
            for at,x in questions:data[at:at+len(x),0]+=x*scale
            require(abs(data).max()<32767,'Clipped mixture')
            data=data.round().astype('<i2')
            for mode in order:
                require(ping(w)==boot,'Reboot')
                record,clean,events=run(w,'FDAGGR' if mode=='A' else 'FDNORMAL',data)
                record['trim_ms']=0 if case=='lead-in' else offset//24
                record['reference_peak_rms']=round(float(levels.max()),1)
                record['output_rms']=round(rms(clean),2)
                if scale:
                    record['scores']=[]
                    for at,x in questions:
                        s=score(clean,events,at,x*scale)
                        s['start_ms']=at//24
                        s['ref_rms']=round(rms(data[at:at+4800,1]),1)
                        s['duck_ms']=next((d-at//24 for d in record['ducks_ms'] if 0<=d-at//24<1500),None)
                        record['scores'].append(s)
                save(case,record)
            require(results[-1]['input_sha256']==results[-2]['input_sha256'],'Unpaired input')
        require(ping(w)==boot,'Reboot')
if __name__=='__main__':main()
