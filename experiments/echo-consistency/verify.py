"""Read the sealed ledger, reconstruct decisions and bind the Lean witnesses."""
import json,sys,hashlib
from pathlib import Path
from collections import Counter
private='--private' in sys.argv
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
report=json.loads(Path('contracts/evidence/echo-consistency.json').read_text())
for name,digest in report['seal'].items():
    if private or not name.startswith('.private/'):assert sha(name)==digest
rows=report['rows']
assert Counter(r['group'] for r in rows)==dict(sync=1,fit=12,offline=12,superseded=2,partial=1,duplex=11)
digests=set()
passed=True
for row in rows:
    for lane in ['control','mixed']:
        if lane not in row:
            assert row['group']=='partial' and lane=='mixed'
            continue
        meta=row[lane]
        digests.add(meta['sha'])
        if private:assert sha(Path('.private')/row['source']/str(row['id'])/(lane+'.pcm'))==meta['sha']
        if meta['prior'] is not None:assert meta['prior']==meta['baseline']
        assert meta['cuts']==[t for t,r,b,w,s in meta['evidence'] if r*(65536-w)>b*(65536+s)]
    passed &= not row['control']['cuts']
    if 'mixed' not in row:continue
    for mode in ('baseline','cuts'):
        cuts=row['mixed'][mode]
        delays=[];censored=[]
        for j,t in enumerate(row['onsets']):
            a=next((x for x in cuts if t<=x<t+2000),None)
            mute=next((x for x in row['mixed']['mutes'] if 200+3600*j<=x<3800+3600*j),None)
            delays.append(None if a is None else a-t)
            censored.append(mute is not None and (a is None or a>mute))
        ok=not row['control'][mode] and len(cuts)==2 and not any(censored) and all(d is not None and d<300 for d in delays)
        assert row[mode+'Result']==dict(ok=ok,delays=delays,censored=censored)
    if row['group'] in ('offline','duplex','fit'):passed &= row['cutsResult']['ok']
assert len(digests)==77 and passed==report['passed']
witness=Path('contracts/EchoWitness.lean').read_text()
primary={r['id']:r for r in rows if r['group']=='offline'}
fp=primary[17]['control']['evidence']
t=primary[22]['onsets'][1]
tp=[x for x in primary[22]['mixed']['evidence'] if t<=x[0]<t+300]
assert [x[0] for x in tp]==[5200,5220]
assert 4780 in primary[17]['control']['cuts']
for _,*values in [next(x for x in fp if x[0]==4780),*tp]:
    assert 'accept '+' '.join(map(str,values))+' n d' in witness
for group in ['fit','offline','duplex']:
    rr=[r for r in rows if r['group']==group]
    print(group,len(rr),[sum(r[m+'Result']['ok'] for r in rr) for m in ['baseline','cuts']])
print(len(digests),'recordings. Gate',passed)
