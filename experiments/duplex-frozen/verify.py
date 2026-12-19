"""Audit the recorded hardware result without inference or serial access."""
import hashlib,json,statistics,sys
from pathlib import Path
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
D=Path('.private/duplex-frozen')
report=load('contracts/evidence/duplex-frozen.json')
audit=load('contracts/evidence/duplex-frozen-audit.json')
private='--private' in sys.argv
for name,digest in report['seal'].items():
    if private or not name.startswith('.private/'):assert sha(name)==digest,name
first,*rows=report['rows']
assert first['id']==13 and not first['passed'] and first['lanes']['control']['metrics']['FDGUARD'][:2]==[363,37]
assert [r['id'] for r in rows]==list(range(14,25))
assert len(audit)==22 and all(a['matching'] and a['host']==a['device'] for a in audit)
times=[]
for r in rows:
    for lane,v in r['lanes'].items():
        if private:assert sha(D/str(r['id'])/(lane+'.pcm'))==v['sha']
        m=v['metrics']
        assert m['FDGUARD'][:2]==[400,0] and m['FDLOSS']==[0,0,0] and m['FDAFE'][1]==0
        assert [x*10 for x in m['FDCUTS'][1:] if x]==next(a['device'] for a in audit if a['id']==r['id'] and a['lane']==lane)
    c=r['lanes']['control']['metrics']
    assert r['clean']==(c['FDCUTS'][0]==c['FDMUTES'][0]==0)
    for e in r['events']:
        s=e['stop']
        ok=r['clean'] and r['skew']<=20 and e['aligned'] and s['status']=='observed' and s['drive']>.1 and s['upper']<300 and e['decision'] is not None and e['onset']<=e['decision']<=e['mute']
        assert e['passed']==ok
        if ok:
            assert s['preGain']>.5 and s['remaining']<.16 and s['transition']>=e['mute']
            assert s['upper']==s['transition']+10-e['onset']
            times.append(s['upper'])
    assert r['passed']==(r['count'] and all(e['passed'] for e in r['events']))
assert not report['passed']
print('pairs',sum(r['passed'] for r in rows),'verified',len(times),'median',statistics.median(times),'max',max(times))
if private:
    reg=load(D/'returnBlock/upgrade-8ba10a773baa-verified.json')
    lab=load(D/'labBlock/upgrade-410f254871c3-verified.json')
    assert reg['app_sha256']==sha('.private/live-three/regular.bin')
    assert reg['prior']==lab['target'] and reg['target']==lab['prior']
    assert 'prior app restored and ready, volume unchanged' in (D/'remaining.log').read_text()
    print('Restoration verified')
