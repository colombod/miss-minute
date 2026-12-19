"""Reconcile recorded target frames with frozen host decisions, without rerunning."""
import sys
import statistics
from verify import D,E,sha,load

def audit(private):
    host=load(E/'drive-recapture.json')
    target=load(E/'drive-replay.json')
    assert host['passed'] and target['inputs']==sha(E/'drive-recapture.json')
    expected={(v['id'],lane):v[lane] for v in host['rows'] for lane in ['control','mixed']}
    frames=[]
    same=0
    for r in target['rows']:
        src=expected.pop((r['id'],r['lane']))
        assert len(r['us'])==len(r['actions'])==400
        assert min(r['us'])>0 and max(r['us'])==r['worst']
        assert r['late']==sum(x>=20000 for x in r['us'])
        assert r['matching']==(src['actions']==r['actions'])
        assert r['decisions']==[20*(i+1) for i,a in enumerate(r['actions']) if a==1]
        same+=sum(a==b for a,b in zip(r['actions'],src['actions']))
        frames.extend(r['us'])
    assert not expected
    assert target['passed']==(same==1600 and max(frames)<20000)
    print('matching',same,'median us',statistics.median(frames),'p99 us',sorted(frames)[1584],
          'worst us',max(frames),'late',sum(x>=20000 for x in frames))
    if private:
        assert target['image']==sha(D/'target/build-dsp-ab/miss-minute-agent.bin')
        lab=load(D/'benchmark'/('upgrade-'+target['image'][:12]+'-verified.json'))
        normal=load(D/'normal/upgrade-8ba10a773baa-verified.json')
        assert normal['app_sha256']==sha('.private/live-three/regular.bin')
        assert normal['target']==lab['prior'] and normal['prior']==lab['target']
        assert 'prior app restored and ready, volume unchanged' in (D/'silent.log').read_text()
        print('Application and post-restore checks verified.')
if __name__=='__main__':audit('--private' in sys.argv)
