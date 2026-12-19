"""Read-only comparison with the frozen host implementation. Never changes credit."""
from score import D,E,sha,load,np,json
import ctypes as ct
from scipy.signal import correlate
libpath='.private/turn-guard/stream.dylib'
assert sha(libpath)==load(E/'turn-guard.json')['seal'][libpath]
fn=ct.CDLL(libpath).replay
fn.argtypes=[ct.c_void_p]*4
fn.restype=None
observations=[]
for row in load(E/'duplex-frozen.json')['rows'][1:]:
    i=row['id']
    d=D/str(i)
    for lane in ['control','mixed']:
        raw=d/(lane+'.pcm')
        r=row['lanes'][lane]
        assert sha(raw)==r['sha']
        samples=np.fromfile(raw,'<i2').reshape(-1,2)
        # Expected playback schedule on the ADC clock from source alignment.
        ids=np.zeros(400,'u8')
        for n,e in enumerate(row['events']):
            t=np.arange(400)*480-e['ctrlLag' if lane=='control' else 'mixLag']-4800-86400*n
            ids[(t>=0)&(t<86400)]=n+1
        baseline=np.zeros(400,'u1')
        actions=np.zeros_like(baseline)
        fn(*(v.ctypes.data for v in [samples,ids,baseline,actions]))
        host=((np.flatnonzero(actions==1)+1)*20).tolist()
        device=[t*10 for t in r['metrics']['FDCUTS'][1:] if t]
        data=dict(id=i,lane=lane,host=host,device=device,matching=host==device)
        if lane=='mixed':
            control=np.fromfile(d/'control.pcm','<i2').reshape(-1,2).astype(float)
            data['localLag']=[]
            for e in row['events']:
                at=e['sample']
                shifts=[]
                for ch in [0,1]:
                    x=samples[at-2400:at,ch].astype(float)
                    y=control[at-3600:at+1200,ch]
                    z=correlate(y,x,mode='valid')
                    shifts.append(int(1200-z.argmax()))
                data['localLag'].append(dict(speaker=e['mixLag']-e['ctrlLag'],mic=shifts[0],reference=shifts[1]))
        observations.append(data)
        if not data['matching'] or (i in [17,18,20,21] and lane=='mixed'):print(data)
print('matched',sum(v['matching'] for v in observations),len(observations))
with (E/'duplex-frozen-audit.json').open('x') as out:json.dump(observations,out,indent=2)
