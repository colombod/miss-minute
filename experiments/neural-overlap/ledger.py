"""Recompute the acceptance arithmetic from frozen ledgers. No inference."""
from pathlib import Path
from statistics import median,quantiles
import json,hashlib
E=Path('contracts/evidence')
def read(name):return json.loads((E/(name+'.json')).read_text())
def sha(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verify(private=False):
    for name in ['neural-overlap','neural-dialogue','neural-stop','paired-score','paired-fit','paired-dialogue']:
        item=read(name)
        for path,h in item['hashes'].items():
            if not private and (path.startswith('.private/') or 'node_modules/' in path):continue
            if Path(path).is_absolute():
                parts=Path(path).parts
                path=Path(*parts[parts.index('experiments'):])
            # The deployed gateway and badge evolved after this experiment.
            # Compare the source bytes captured at the time with the original digest.
            frozen=Path(__file__).parent/'frozen'/path
            candidate=frozen if frozen.is_file() else Path(path)
            assert sha(candidate)==h,path
    assert sha('experiments/paired-intent/adc-gru.npz')==read('paired-fit')['sha']
    assert read('neural-overlap')['complete'] and not read('neural-overlap')['passed']
    assert read('neural-handoff')['frames']==19180
    assert len(read('neural-handoff-words'))==16
    if private:
        for folder,rows,key in [('neural-overlap/holdout',read('neural-handoff')['report'],'hashes'),
                ('neural-overlap/commands',read('neural-stop')['rows'],'files'),
                ('paired-intent/test',[read('paired-score')],'files')]:
            for row in rows:
                for nm,h in row[key].items():assert sha(Path('.private')/folder/nm)==h,nm
def collect():
    primary=read('neural-overlap')
    short=read('neural-stop')['rows']
    device=read('paired-score')['rows']
    result={}
    def add(label,i,starts,events,control,window,expected,extra=None):
        latency=[next((t-s for t in events if s<=t<s+window),None) for s in starts]
        unexpected=[t for t in events if not any(s<=t<s+window for s in starts)]
        passed=len(starts)==2 and len(events)==2 and not control and not unexpected and all(t is not None and t<300 for t in latency)
        if expected is not None:assert expected==passed,(label,i)
        if extra is not None:assert extra==unexpected
        result.setdefault(label,[]).append(dict(id=i,starts=starts,events=events,control=control,
                                               latency=latency,extra=unexpected,passed=passed))
    for label in ('raw','neural'):
        for row in primary['records']:
            v=row['paths'][label]
            if '0' not in v:continue
            q=v['0']
            add(label,row['id'],[x['onset'] for x in q['events']],q['allTriggers'],v['far']['events'],2000,q['sessionOK'],q['extra'])
    for row in read('neural-handoff')['report']:
        add('handoff',row['id'],[v['sample']//16 for v in row['sites']],row['overlap']['cuts'],row['control']['cuts'],2000,None)
    for lane in ['isolated','mixed']:
        for row in short:
            v=row.get(lane,{})
            starts=[p['sample']//16 for p in row.get('plan',{}).get('sites',[])]
            add(lane,row['id'],starts,v.get('events',[]),[] if lane=='isolated' else row['control']['events'],1000,v.get('strict',False),v.get('extra'))
    for lane in ['simulated','physical']:
        for row in device:
            if lane not in row:continue
            v=row[lane]
            add(lane,row['id'],v.get('starts',[]),v.get('events',[]),v['control'],2000,v['strict'],v.get('extra'))
    return result
def summarize(rows):
    latency=[t for row in rows for t in row['latency']]
    times=sorted(t for t in latency if t is not None)
    clean=[t for row in rows if not row['extra'] and not row['control'] for t in row['latency'] if t is not None and t<300]
    return dict(pairs=len(rows),passed=sum(r['passed'] for r in rows),invalid=sum(not r['starts'] for r in rows),
                scored=len(latency),fast=sum(t<300 for t in times),cleanFast=len(clean),late=sum(t>=300 for t in times),
                missing=latency.count(None),median=median(times),p95=quantiles(times,n=100,method="inclusive")[94],
                falseSessions=sum(bool(r['control']) for r in rows),falseStarts=sum(len(r['control']) for r in rows),
                extra=sum(len(r['extra']) for r in rows))
def native_summary():
    path=E/'neural-native-audit.json'
    if not path.exists():return {}
    audit=read('neural-native-audit')
    assert sha('experiments/neural-overlap/native_audit.py')==audit['source']
    rows=audit['rows']
    stats={}
    for arm in ['host32','host143','adc92']:
        for control in [False,True]:
            r=[v for v in rows if v['arm']==arm and v['control']==control]
            stats[arm+('Control' if control else 'Native')]=dict(n=len(r),two=sum(v['words']>=2 for v in r),
                        event=sum(v['events']>0 for v in r),words=sum(v['words'] for v in r),
                        coincidence=sum(v['coincident']>0 for v in r),hits=sum(v['coincident'] for v in r))
    assert len(rows)==545
    return stats
def words_summary():
    if not (E/'neural-stop-words.json').exists():return {}
    rows=read('neural-stop-words')
    clips={v['id']:v for v in read('neural-stop')['rows']}
    info=dict(usable=len(rows),original=sum(r['original'] for r in rows))
    for lane in ['isolated','mixed']:
        matched=[(v,clips[r['id']][lane]['delay'][k]) for r in rows for k,v in enumerate(r[lane])]
        info[lane]=dict(strictAndRecognized=sum(all(r[lane]) and clips[r['id']][lane]['strict'] for r in rows),
                        recognized=sum(a for a,d in matched),fast=sum(a and d is not None and d<300 for a,d in matched),
                        noEvent=sum(a and d is None for a,d in matched))
    return info
if __name__=='__main__':
    import sys
    verify('--private' in sys.argv)
    for label,rows in collect().items():print(label,summarize(rows))
    print(words_summary())
    print(native_summary())
