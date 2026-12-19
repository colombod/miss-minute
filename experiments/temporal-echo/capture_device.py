"""One acquisition per lane with the original USB recorder."""
from pathlib import Path
import sys,time,json,subprocess,os
import numpy as np
sys.path.insert(0,'experiments/badge-fit')
from acquire import Player,open_badge,ping,run,sha
D=Path('.private/temporal-echo')
os.umask(0o077)
def audio():
    route=subprocess.check_output(['system_profiler','SPAudioDataType'],text=True,timeout=12)
    at=route.index('Default Output Device: Yes')
    assert 'MacBook Pro Speakers:' in route[max(0,at-140):at]
    volume=subprocess.check_output(['osascript','-e','get volume settings'],text=True)
    assert 'output volume:88,' in volume and 'output muted:false' in volume
def series():
    plan=json.loads((D/'plan.json').read_text())
    assert [r['id'] for r in plan]==list(range(20,22))
    sys.path.insert(0,'experiments/duplex-frozen')
    from transport import Diagnostic
    with open_badge() as w:
        boot=ping(w)
        time.sleep(4)
        w.write(b'PVOL\n')
        assert w.readline().strip()==b'MMA1 VOLUME 80'
        for item in plan:
            healthy=True
            folder=D/str(item['id'])
            for lane in ['control','mixed']:
                audio()
                assert ping(w)==boot
                src=folder/'ref.pcm'
                ext=folder/'near.wav'
                assert sha(src)==item['speaker'] and sha(ext)==item['external']
                player=Diagnostic(w,ext if lane=='mixed' else None)
                with (folder/(lane+'.started')).open('x') as out:out.write(str(time.time()))
                print(item['id'],lane,'start',flush=True)
                try:record,data,_=run(player,'FDCAPTURE',np.fromfile(src,'<i2'))
                finally:
                    if player.proc is not None and player.proc.poll() is None:player.proc.wait(timeout=12)
                player.finish()
                assert record['input_sha256']==item['speaker'] and data.shape==(192000,2)
                with (folder/(lane+'.pcm')).open('xb') as f:f.write(data.tobytes())
                with (folder/(lane+'.json')).open('x') as f:json.dump(record,f)
                m=record['metrics']
                print(item['id'],lane,'complete',m['FDCUTS'],m['FDGUARD'],flush=True)
                healthy &= m['FDGUARD'][:2]==[400,0] and m['FDTX'][0]>=398
            if not healthy:
                print('Incomplete detector coverage. Stop.',flush=True)
                break
        assert ping(w)==boot
        (D/'recovery-ended').write_text(str(time.time()))
if __name__=='__main__':series()
