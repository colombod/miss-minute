"""Read-only check of the combined qualification ledger."""
from pathlib import Path
import hashlib,json,statistics,sys

E=Path('contracts/evidence')
D=Path('.private/drive-recapture')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def main(private):
    prior=load(E/'turn-guard.json')
    report=load(E/'drive-recapture.json')
    for p,digest in report['seal'].items():
        if private or not p.startswith('.private/'):assert sha(p)==digest,p
    lib='.private/turn-guard/stream.dylib'
    assert report['seal'][lib]==prior['seal'][lib]
    assert [r['id'] for r in prior['rows'] if not r['valid']]==[19,21]
    assert [r['id'] for r in report['rows']]==[19,21]
    old=load(E/'residual-validation.json')['rows']
    updated={r['id']:r for r in prior['rows'] if r['valid']}
    for row in report['rows']:
        i=row['id']
        assert old[i-13]['id']==i
        assert row['hashes']!=old[i-13]['hashes']
        if private:
            for lane,digest in row['hashes'].items():
                assert sha(D/str(i)/(lane+'.pcm'))==digest
        for lane in ['control','mixed']:
            m=row[lane]['metrics']
            assert m['FDLOSS']==[0,0,0] and m['FDAFE'][1]==0 and max(m['FDLEVEL'][:2])<32760
            assert m['FDRUN'][0]>=800 and m['FDRUN'][1]>=398
            if 'actions' in row[lane]:
                assert len(row[lane]['actions'])==400
                assert row[lane]['decisions']==[20*(t+1) for t,x in enumerate(row[lane]['actions']) if x==1]
        valid=row['skew']<=20 and min(row[k]['peak'] for k in ['control','mixed'])>=10 and all(
            e['drive']>.1 and e['peak']>=10 and e['peak']>e['background'] for e in row['events'])
        assert row['valid']==valid
        updated[i]=row
    assert sorted(updated)==list(range(13,25))
    all_delays=[]
    passed=0
    for i,r in sorted(updated.items()):
        s=[e['onset'] for e in (r if 'events' in r else old[i-13])['events']]
        a=r['mixed'].get('decisions',[])
        ds=[t-start for t,start in zip(a,s)]
        strict=r['valid'] and len(a)==2 and not r['control']['decisions'] and all(0<=d<300 for d in ds)
        assert strict==r.get('strict',False)
        if strict:all_delays.extend(ds)
        passed+=strict
    assert report['passed']==(passed==12)
    if private:
        reg=load(D/'return80/upgrade-8ba10a773baa-verified.json')
        lab=load(next((D/'lab80').glob('upgrade-'+sha(D/'recorder/build-dsp-ab/miss-minute-agent.bin')[:12]+'-verified.json')))
        assert reg['app_sha256']==sha('.private/live-three/regular.bin')
        assert reg['target']==lab['prior'] and reg['prior']==lab['target']
        assert 'prior app restored and ready, volume unchanged' in (D/'physical80.log').read_text()
    print(passed,'strict pairs;',len(all_delays),'events in passing pairs; median',statistics.median(all_delays),'max',max(all_delays))
if __name__=='__main__':main('--private' in sys.argv)
