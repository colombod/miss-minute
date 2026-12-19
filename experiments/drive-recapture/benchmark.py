"""One physical ESP32-S3 replay of the four sealed captures, no live I/O."""
import json,re,struct,sys,hashlib,time
from pathlib import Path
import numpy as np
sys.path.insert(0,'scripts')
from dsp_ab import open_badge,ping,playback,receive
D=Path('.private/drive-recapture')
E=Path('contracts/evidence')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    report=json.loads((E/'drive-recapture.json').read_text())
    assert report['passed'] and len(report['rows'])==2
    fixture=D/'target/build-dsp-ab/miss-minute-agent.bin'
    results=[]
    with open_badge() as w,(D/'bench.lock').open('x') as out:
        boot=ping(w)
        time.sleep(4)
        for row in report['rows']:
            for lane in ['control','mixed']:
                r=row[lane]
                path=D/str(row['id'])/(lane+'.pcm')
                assert sha(path)==row['hashes'][lane] and ping(w)==boot
                payload=struct.pack('<h',r['refLag'])+path.read_bytes()
                w.timeout=4
                w.write(b'PGUARD\n')
                tag=re.fullmatch(rb'MMA1 TEST ([0-9a-f]{8})',w.readline().strip())
                assert tag and playback(w,tag[1],payload,96000)
                w.timeout=25
                header=w.readline().strip()
                match=re.fullmatch(rb'MMA1 GUARD 2400 ([0-9a-f]{8})',header)
                assert match,header[:80]
                data=receive(w,2400,match[1])
                actions,us=zip(*struct.iter_unpack('<HI',data))
                assert max(actions)<=4 and min(us)>0
                cuts=[20*(i+1) for i,a in enumerate(actions) if a==1]
                summary=dict(id=row['id'],lane=lane,decisions=cuts,matching=list(actions)==r['actions'],
                         median=float(np.median(us)),p99=int(np.percentile(us,99,method='higher')),
                         worst=max(us),late=sum(t>=20000 for t in us))
                print(summary,flush=True)
                entry=dict(**summary,actions=actions,us=us)
                print(json.dumps(entry),file=out,flush=True)
                results.append(entry)
                w.timeout=.6
        assert ping(w)==boot
    with (E/'drive-replay.json').open('x') as f:
        json.dump(dict(image=sha(fixture),inputs=sha(E/'drive-recapture.json'),rows=results,
                       passed=all(v['matching'] and v['late']==0 for v in results)),f,indent=2)
if __name__=='__main__':main()
