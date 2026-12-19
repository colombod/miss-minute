"""Read-only ledger verification. No inference, device access or capture."""
from pathlib import Path
import hashlib,json,statistics,collections
def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):
    return json.loads(Path(p).read_text())
doc=load('contracts/evidence/temporal-echo.json')
assert doc['audit'] and doc['passed']
assert doc['seal']==load('.private/temporal-echo/once.lock')
for name,h in doc['seal'].items():
    assert digest(name)==h,name
original=load('contracts/evidence/echo-consistency.json')['rows']
assert len(original)==len(doc['rows'])==39
counts=collections.Counter()
times=[]
tracks=set()
for a,r in zip(original,doc['rows']):
    for field in ('id','source','group','onsets'):
        assert a[field]==r[field]
    for lane in ['control','mixed']:
        assert (lane in r)==(lane in a)
        if lane not in r:continue
        m=r[lane]
        for field in ('sha','lags','baseline'):
            assert m[field]==a[lane][field]
        assert m['verified'] and m['sha']==digest(Path('.private')/r['source']/str(r['id'])/(lane+'.pcm'))
        tracks.add(m['sha'])
        assert m['cuts']==[v[0] for v in m['evidence'] if v[-1]]
        if lane=='control':
            assert not m['cuts']
        elif r['group'] in ('offline','duplex','fit'):
            counts[r['group']]+=1
            assert m['responses']==[1,2] and len(m['cuts'])==len(r['onsets'])==2
            assert m['mutes']==a[lane]['mutes']
            for i,(on,cut) in enumerate(zip(r['onsets'],m['cuts'])):
                assert 0<=cut-on<300
                assert all(cut<=mute for mute in m['mutes'] if 200+3600*i<=mute<3800+3600*i)
                if r['group']!='fit':times.append(cut-on)
assert counts==dict(fit=12,offline=12,duplex=11) and len(tracks)==77
print(len(tracks),counts,len(times),statistics.median(times),max(times))
