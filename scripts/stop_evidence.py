"""Measure reference transitions on 10 ms bins. A quiet bin alone proves no cut."""
from math import ceil, isfinite
from statistics import median

def reference_stop(ref, onset, duck, cut):
    """Absolute sample-clock milliseconds. Report an upper bound or no credit.

    The reference is an electrical envelope, not sound pressure. Search from
    before the action to distinguish an already quiet speaker from a new fall.
    A full 100 ms of low drive and no rebound through cut are required.
    """
    def reject(reason):
        return dict(version=1,status=reason,transition=None,upper=None)
    if not isfinite(onset) or onset<200:return reject('incomplete onset')
    if duck is None or cut is None:return reject('missing event')
    if not (onset<=duck<=cut<onset+1200) or duck%10:return reject('invalid sequence')
    j=int(onset//10)
    k=int(duck//10)
    end=ceil(cut/10)
    if k>=len(ref) or end>len(ref):return reject('short capture')
    if not all(isfinite(x) and x>=0 for x in ref[j-20:min(len(ref),max(end,k+130))]):
        return reject('invalid reference')
    before=float(median(ref[j-20:j]))
    limit=max(2.,before*.16)
    if before<=5 or ref[j]<=limit:return reject('no drive at onset')
    if ref[k-1]<=limit:return reject('already quiet before mute')
    # A previous natural gap cannot count as a mute. A subsequent recovery
    # before cancellation invalidates credit too.
    for i in range(k,min(len(ref)-9,j+120)):
        if max(ref[i:i+10])>=limit:continue
        if ref[i-1]<=limit:return reject('ambiguous transition')
        if any(x>=limit for x in ref[i:end]):return reject('rebound')
        return dict(version=1,status='observed',transition=i*10,upper=(i+1)*10-onset)
    return reject('no sustained fall')

def strict_stop(window):
    """Legacy summaries alone cannot establish physical latency."""
    e=window.get('stopEvidence') or {}
    if e.get('version')!=1 or e.get('status')!='observed':return False
    t=e.get('transition')
    upper=e.get('upper')
    low=window.get('low')
    return (t is not None and low is not None and upper is not None and
            t==window['onset']+low and 0<=low and upper==low+10 and upper<300)

def strict_session(row):
    """Apply the current stop rule to new wireless measurements only."""
    mode=row['mode']
    if mode in ('speech','control'):
        n=20 if mode=='speech' else 2
        windows=row.get('windows',[])
    elif mode in ('session','resume'):
        n=2
        if len(row.get('external',[]))<5:return False
        windows=[row['external'][1],row['external'][4]]
    else:
        return True
    if len(windows)!=n or len(row.get('ducks',[]))!=n:return False
    return all(strict_stop(w) and w['onset']<=d<=w['stopEvidence']['transition']
               for w,d in zip(windows,row['ducks']))
