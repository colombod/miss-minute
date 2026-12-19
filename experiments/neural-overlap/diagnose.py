"""Read-only acoustic path and timing analysis. No detector inference."""
from pathlib import Path
import json
import numpy as np
from scipy.signal import correlate
from signal_io import D,S,pair,load
E=Path('contracts/evidence')
def read(name):return json.loads((E/(name+'.json')).read_text())

def path(m,r):
    # Compare one second of reference to matching microphone windows,
    # from -0.5 to +0.5 s, normalized independently at every lag.
    windows=[]
    for i in range(S//2,min(len(m),len(r))-3*S//2+1,S):
        a,b=r[i:i+S].astype(float),m[i-S//2:i+3*S//2].astype(float)
        a-=a.mean()
        if not np.any(a):continue
        def sums(x):
            z=np.r_[0,np.cumsum(x)]
            return z[S:]-z[:-S]
        denom=np.sqrt(np.maximum(0,sums(b*b)-sums(b)**2/S)*np.dot(a,a))
        x=np.abs(correlate(b,a,'valid'))/np.maximum(denom,1e-10)
        k=int(np.argmax(x))
        windows.append([round((k-S//2)/16,4),round(float(x[k]),4)])
    # Weighted median downweights windows with little resemblance. This
    # estimate cannot establish the true path when recordings decorrelate.
    windows.sort()
    a,b=np.array(windows).T
    return dict(lagMs=float(a[np.searchsorted(np.cumsum(b),b.sum()/2)]),
                medianPeak=round(float(np.median(b)),4),windows=len(windows))
def main():
    report=read('neural-overlap')
    records=[]
    for row in report['records']:
        v=row['paths']['neural']
        i=row['id']
        records.append(dict(id=i,**path(*pair(i,'far')),starts=v['far']['events']))
    handoff=read('neural-handoff')['report']
    words=read('neural-handoff-words')
    net=[read('gate-d-0.7.11/session'+str(k))['rtt'] for k in (6,7)]
    costs=[0,*sorted({t for rtt in net for t in rtt[:2]})]
    rows=[]
    for row in handoff:
        i=row['id']
        m,r=[load(D/'holdout'/f'{i}-{k}.wav') for k in ['far','ref']]
        hits=[v['cut'] for v in words if v['id']==i]
        assert len(hits)==2
        n=len(row['overlap']['cuts'])-sum(h is not None for h in hits)
        rows.append(dict(id=i,**path(m,r),starts=row['control']['cuts'],delays=hits,extra=n))
    summary={}
    for cost in costs:
        valid=lambda row: not row['starts'] and not row['extra']
        counts=[sum(h is not None and h+cost<300 for h in row['delays']) if valid(row) else 0 for row in rows]
        summary[cost]=dict(events=sum(counts),both=counts.count(2))
    print('cost what-if',summary)
    for group in [records,rows]:
        for fires in [False,True]:
            print('control fires',fires,[(v['id'],v['lagMs'],v['medianPeak']) for v in group if bool(v['starts'])==fires])
    dest=E/'neural-diagnostics.json'
    with dest.open('x') as out:
        json.dump(dict(primary=records,transfer=rows,previousRttMs=net,
                       hypotheticalAddedMs=summary),out,indent=2);out.write('\n')
if __name__=='__main__':main()
