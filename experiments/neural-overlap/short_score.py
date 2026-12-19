"""One fixed transfer of the closed candidate to independent short commands."""
import json, time, datetime
from pathlib import Path
import numpy as np
from scipy.signal import resample_poly
from capture import ENCODER,tdm,encode,process
from online import Front
from signal_io import D,sha,load,sites,mix,levels,p90,anchor
from short_fetch import F
E=Path('contracts/evidence')
SRC=Path(__file__).parent

def gain(*tracks):
    return .99/max(1.,*(float(abs(resample_poly(x,3,2)).max()) for x in tracks))

def run(worker,a,b):
    buf=encode(tdm(a,b))
    times,out=process(worker,buf)
    return dict(events=times,frames=len(out)//960),out

def get(i,lane):
    mic,ref=[load(F/f'{i}-{lane}-{k}.wav') for k in ('mic','lpb')]
    n=min(len(mic),len(ref))//320*320
    return mic[:n],ref[:n]

def native(worker,i):
    m,r=get(i,'native')
    g=gain(m,r)
    stats,_=run(worker,g*m,g*r)
    e=levels(r,512)
    active=e>.1*p90(e)
    # Use the gate's exact causal event sample index for reference activity.
    assert len(worker.gate.events)==len(stats['events'])
    hits=[t for t in worker.gate.events if t//32>=3 and all(active[t//32-3:t//32])]
    stats.update(active=hits,final=[t for t in hits if t//32-3>=len(e)*2//3],gain=g)
    return stats

def inspect(i):
    m,r=get(i,'far')
    x=load(F/f'{i}-stop.wav')
    k=anchor(x)
    voice=np.zeros(32000,'f')
    voice[:len(x)-k]=x[k:]
    points=sites(m,r)
    y=mix(m,voice,points,0.)
    v=y-m
    g=gain(m,r,y,v)
    return g*m,g*r,g*y,g*v,dict(gain=g,anchor=k//16,sites=points)

def scores(row,kind):
    t=row[kind]['events']
    starts=[a['sample']//16 for a in row['plan']['sites']]
    delta=[next((p-s for p in t if s<=p<s+1000),None) for s in starts]
    extra=[p for p in t if not any(s<=p<s+1000 for s in starts)]
    valid=not extra and len(t)==2 and all(d is not None and d<300 for d in delta)
    if kind=='mixed' and row['control']['events']:valid=False
    return dict(delay=delta,extra=extra,strict=valid)

def score(worker,source):
    i=source['id']
    row={'id':i,'files':{x.name:sha(x) for x in sorted(F.glob(f'{i}-*.wav'))}}
    if 'native' in source:row['native']=native(worker,i)
    try:m,r,y,v,row['plan']=inspect(i)
    except (ValueError,StopIteration) as error:
        row['invalid']=str(error) or 'no sustained onset'
        m,r=get(i,'far')
        g=gain(m,r)
        row['control'],_=run(worker,g*m,g*r)
        return row
    row['control'],_=run(worker,m,r)
    for name,a,b in [('isolated',v,np.zeros_like(v)),('mixed',y,r)]:
        row[name],out=run(worker,a,b)
        row[name].update(scores(row,name))
        # Keep only the two command windows for offline intelligibility checks.
        with (F/f'{i}-{name}.pcm').open('xb') as f:
            for site in row['plan']['sites']:
                pos=site['sample']//16*48
                f.write(out[pos-4800:pos+52800])
    return row

def main():
    reportpath=E/'neural-stop.json'
    sources=json.loads((F/'source.json').read_text())
    assert len(sources)==156 and not reportpath.exists()
    frozen=json.loads((E/'neural-overlap.json').read_text())
    for path,h in frozen['hashes'].items():assert sha(path)==h
    paths=[SRC/k for k in ('short-command.md','short_fetch.py','short_score.py','capture.py',
            'capture_test.cpp','paired_capture.hpp','online.py','Online.java','build_capture.sh')]
    paths.extend([F/'source.json',D/'Online.class',ENCODER,Path('firmware/main/duplex.hpp'),E/'neural-overlap.json'])
    report=dict(hashes={str(p):sha(p) for p in paths},rows=[],start=datetime.datetime.now(datetime.timezone.utc).isoformat())
    for x in sources:
        for lane in ['far','native']:
            if lane in x:get(x['id'],lane)
        load(F/f"{x['id']}-stop.wav")
    worker=Front()
    start=time.monotonic()
    try:
        with (F/'once.jsonl').open('x') as out:
            print(json.dumps(report),file=out,flush=True)
            for x in sources:
                row=score(worker,x)
                report['rows'].append(row)
                print(json.dumps(row),file=out,flush=True)
                print(row['id'],flush=True)
    finally:worker.close()
    report['elapsedSeconds']=time.monotonic()-start
    with reportpath.open('x') as f:json.dump(report,f,indent=2);f.write('\n')
if __name__=='__main__':main()
