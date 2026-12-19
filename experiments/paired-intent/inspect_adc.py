"""Read a local paired ADC capture. No device, service or microphone access."""
import argparse,hashlib,json,wave
from pathlib import Path
import numpy as np
from score import cfg,outputs,score

def decode(data,channels):
    if channels not in (2,4):raise ValueError('expected an ADC pair or four-slot TDM')
    if not data or len(data)%(channels*2*480):
        raise ValueError('capture must contain whole 20 ms frames')
    a=np.frombuffer(data,'<i2').reshape(-1,channels)
    if channels==4:
        # Match C++ signed arithmetic mean, including negative odd sums.
        mic=np.trunc((a[:,1].astype('i')+a[:,3])/2).astype('<i2')
        ref=a[:,0]
    else:mic,ref=a.T
    return mic.copy(),ref.copy()
def read(path,channels):
    if path.suffix.lower()=='.wav':
        with wave.open(str(path),'rb') as f:
            if (f.getframerate(),f.getsampwidth(),f.getnchannels())!=(24000,2,channels):
                raise ValueError('incorrect ADC format')
            data=f.readframes(f.getnframes())
            if len(data)!=f.getnframes()*2*channels:raise ValueError('short input')
    else:data=path.read_bytes()
    m,r=decode(data,channels)
    return dict(sha256=hashlib.sha256(data).hexdigest(),frames=len(m)//480,
                micPeak=int(abs(m.astype('i')).max()),refPeak=int(abs(r.astype('i')).max())),m,r

def validate(record,m,r,onsets):
    if not record['refPeak'] or not record['micPeak']:raise ValueError('silent ADC channel')
    if max(record['refPeak'],record['micPeak'])>=32767:raise ValueError('saturated capture')
    if len(onsets)!=2 or onsets[0]+2000>onsets[1]:raise ValueError('expected two disjoint onsets')
    for start in onsets:
        if start<60 or (start+2000)*24>len(m):raise ValueError('incomplete timing window')
        for signal in [r,m]:
            # Same 60 ms energy conditions, independent 10 ms room statistics.
            levels=np.sqrt(np.mean(signal.astype(float).reshape(-1,240)**2,axis=1))
            window=levels[start//10-6:start//10+30]
            if np.min(np.sqrt(np.mean(window.reshape(-1,6)**2,axis=1)))<=.1*np.percentile(levels[levels>0],90):
                raise ValueError('insufficient overlap')
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture',type=Path)
    parser.add_argument('--tdm',action='store_true',help='four-slot reference, left, unused, right')
    parser.add_argument('--control',type=Path,help='paired capture with no near speech')
    parser.add_argument('--onsets',type=int,nargs=2,help='two independently labeled near onsets, ms')
    args=parser.parse_args()
    if bool(args.control)!=bool(args.onsets):parser.error('supply control and onsets together')
    n=4 if args.tdm else 2
    record,m,r=read(args.capture,n)
    api=cfg()
    if args.control:
        c,a,b=read(args.control,n)
        if c['frames']!=record['frames'] or not np.array_equal(b,r):
            raise ValueError('paired comparison requires identical reference samples')
        validate(c,a,b,args.onsets)
        validate(record,m,r,args.onsets)
        record['control']=c
        c['decisionsMs']=outputs(api,a,b)
    record['decisionsMs']=outputs(api,m,r)
    if args.control:
        record['decisionOnly']=score(record['decisionsMs'],c['decisionsMs'],args.onsets)
    record['physicalStopMeasured']=False
    print(json.dumps(record,indent=2))
if __name__=='__main__':main()
