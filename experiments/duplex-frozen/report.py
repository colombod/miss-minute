"""Preserve all physical outcomes, including partial acquisition and invalid rows."""
import json
from score import D,E,sha,load,analyze,np,measure,lag,onset,wave,fftconvolve

def incomplete(item,h):
    i=item['id']
    d=D/str(i)
    row=dict(id=i,lanes={},events=[],passed=False,reason='missing or dropped frames')
    for lane in ('control','mixed'):
        if (d/(lane+'.json')).exists():
            row['lanes'][lane]=dict(metrics=load(d/(lane+'.json'))['metrics'],sha=sha(d/(lane+'.pcm')))
    if len(row['lanes'])!=2:return row
    # Incomplete detector coverage cannot qualify. Where both physical
    # channels survived, retain diagnostic measurements without credit.
    a,b=[np.fromfile(d/(name+'.pcm'),'<i2').astype(float).reshape(-1,2) for name in ['control','mixed']]
    source=np.fromfile(d/'ref.pcm','<i2').astype(float)
    with wave.open(str(d/'near.wav'),'rb') as f:
        y=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype(float)
    m=row['lanes']['mixed']['metrics']
    bg,res=[z[:,0]-fftconvolve(z[:,1],h)[8:192008] for z in [a,b]]
    for n,start in enumerate(item['starts']):
        base=4800+86400*n
        shift=lag(b[:,1],source,base)[0]-lag(a[:,1],source,base)[0]
        e=onset(res,np.roll(bg,shift),y[start:start+36000],start)
        e['onset']=e['sample']/24
        e['mute']=next((10*t for t in m['FDMUTES'][1:] if base<=240*t<base+86400),None)
        e['stop']=measure(b[:,1],np.roll(a[:,1],shift),e['sample'],e['mute'],(base+86400)//240,b[:,0],np.roll(a[:,0],shift))
        e['passed']=False
        row['events'].append(e)
    return row

def main():
    seal=load(D/'remaining-seal.json')
    for name,digest in seal.items():assert sha(name)==digest,name
    rows=[]
    h=np.load('experiments/residual/residual.npz')['coeff'][::-1].astype(float)
    for item in load(D/'plan.json'):
        d=D/str(item['id'])
        if not (d/'mixed.json').exists():
            r=incomplete(item,h)
        else:
            metrics=[load(d/(lane+'.json'))['metrics'] for lane in ['control','mixed']]
            ok=all(m['FDGUARD'][:2]==[400,0] and m['FDTX'][0]>=398 for m in metrics)
            r=analyze(item,h) if ok else incomplete(item,h)
        print(r['id'],r['passed'],[(v['metrics']['FDGUARD'][:2],v['metrics']['FDMUTES']) for v in r['lanes'].values()],
              [(e['stop']['status'],e['stop']['upper'],e['passed']) for e in r['events']])
        rows.append(r)
    with (E/'duplex-frozen.json').open('x') as out:
        json.dump(dict(seal=seal,rows=rows,passed=all(r['passed'] for r in rows)),out,indent=2,allow_nan=False)
if __name__=='__main__':main()
