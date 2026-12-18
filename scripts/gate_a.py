"""One local positive control, then three consecutive independent badge boots."""
import hashlib
import json
import sys
import time
from pathlib import Path
import numpy as np
from acoustic import run, stimuli, rising, open_badge, ping, BASE
from esptool.reset import HardReset

TICKS = 15150
VOLUMES = [65, 72, 80]

def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def inspect(rows, checks):
    flags = rows['flags']
    play = np.flatnonzero(flags & 4)
    mic = rows['mic'].astype(float)
    ref = rows['ref'].astype(float)
    diagnostics=[]
    if 'bands' in rows.dtype.names:
        # Keep only onset summaries for debugging, never raw samples.
        for tick in rising(flags & 2 != 0)//20:
            a=rows['bands'][max(0,tick-2):tick+1]
            diagnostics.append(dict(tick=int(tick),
                mic_low=a[:,0,:3].max(axis=0).tolist(),
                ref_low=a[:,1,:3].max(axis=0).tolist(),
                mic_peak=int(a[:,0,3:17].max()),ref_peak=int(a[:,1,3:17].max())))
    return dict(diagnostics=diagnostics,telemetry={k.decode():v for k,v in checks.items()},
                played=len(play), span=int(np.ptp(play))+1 if len(play) else 0,
                time=int(np.diff(rows['ms']).sum()),
                ducks=rising(flags & 2 != 0).tolist(), cuts=rising(flags & 8 != 0).tolist(),
                vad=int(np.count_nonzero(flags & 1)),
                mic_rms=round(float(mic.std()),2), ref_mean=round(float(ref.mean()),2),
                # Three-second bins allow for natural pauses.
                min_mic=min(round(float(mic[i:i+150].std()),1) for i in range(0,len(rows)-149,150)),
                min_ref=min(int(ref[i:i+150].max()) for i in range(0,len(rows)-149,150)))

def validate(row, elf, saved, control=False, *, acoustic_onsets=None):
    m = row['telemetry']
    n = 690 if control else TICKS
    require(m['ROOMELF']==elf and m['ROOMVOL']==[row['volume'],saved], 'Build or volume mismatch')
    require(m['ROOM']==[n] and m['ROOMEND']==[n,1,2 if control else 0], 'Session failed or unexpected cut')
    require(m['FDLOSS']==[0,0,0] and m['FDCPU']==[0,0,1], 'Queue loss or CPU mismatch')
    require(m['ROOMCLIP']==[0,0,0], 'Clipping')
    require(m['FDAFE'][1]==0 and m['FDAFE'][0]>=n*320//512-4, 'AFE stalled or underrun')
    require(m['FDRUN'][0]>=2*n and min(m['FDLEVEL'][:2])>5, 'Missing capture')
    require(row['mic_rms']>5 and row['ref_mean']>5, 'Inactive transducers')
    if control:
        # Only off-device acoustic tests have independently measured starts.
        starts=[3000,8400] if acoustic_onsets is None else acoustic_onsets
        require(len(starts)==2 and all(a<=t<a+1000 for a,t in zip([3000,8400],starts)),
                'Bad positive control timing')
        for events in [row['ducks'], row['cuts']]:
            require(len(events)==2 and all(t<=v<t+1200 for t,v in zip(starts,events)),
                    'Expected two deliberate interruptions')
        return
    require(m['ROOMTIME'][0]>=300000 and row['time']>=300000, 'Short session')
    require(m['ROOMTIME'][1:]==[0,0] and row['span']==row['played'], 'Broken playout')
    require(m['FDRUN'][1]>=15000 and 0<=row['played']-m['FDRUN'][1]<=4, 'Insufficient full-gain playback')
    require(row['min_mic']>5 and row['min_ref']>5, 'Missing acoustic response')
    require(not row['cuts'] and not row['ducks'] and m['FDDUCK']==[0,0] and m['ROOMCAUSE']==[0,0,0],
            'Unexpected attenuation or cut')

def volume(w):
    w.write(b'PVOL\n')
    for _ in range(24):
        line=w.readline().split()
        if line[:2]==[b'MMA1',b'VOLUME']:
            return int(line[2])
        if not line:
            break
    raise RuntimeError('Volume read failed')

def main(folder):
    image=(BASE/'firmware/build-acoustic/miss-minute-agent.bin').read_bytes()
    sha=hashlib.sha256(image).hexdigest()
    elf=image[176:180].hex()
    require(b'MMA1 ROOMELF' in image, 'Requires acoustic build')
    manifest=json.loads((folder/'manifest.json').read_text())
    require([m['volume'] for m in manifest]==VOLUMES and len({m['sha256'] for m in manifest})==3,
            'Invalid qualification manifest')
    for item in manifest:
        pcm=(folder/(item['voice']+'.pcm')).read_bytes()
        require(len(pcm)==960*TICKS and hashlib.sha256(pcm).hexdigest()==item['sha256'], 'Source mismatch')
    boots=set()
    with (folder/'results.jsonl').open('x') as out, open_badge() as w:
        boot=ping(w)
        time.sleep(4)
        saved=volume(w)
        for item in [None]+manifest:
            ctrl=item is None
            if not ctrl:
                HardReset(w,uses_usb=True).reset()
                time.sleep(3)
                w.reset_input_buffer()
                boot=ping(w)
                time.sleep(4)
            key=boot.split()[2].decode()
            require(key not in boots and volume(w)==saved,'Boot reused or volume changed')
            boots.add(key)
            vol=80 if ctrl else item['volume']
            print('CONTROL' if ctrl else 'TRIAL', key, vol, sha, flush=True)
            plan=stimuli('mix-speech',2,None) if ctrl else {}
            # Positive control at +6 dB over the soft-speech sensitivity fixture.
            if ctrl:
                # Repeat the same follow-up to check re-arming with a fixed stimulus.
                follow=(plan[8400][0].astype(np.int32)*2).astype('<i2')
                plan={t:(follow,None) for t in plan}
            source=None if ctrl else (folder/(item['voice']+'.pcm'),item['sha256'])
            r=run(w,boot,690 if ctrl else TICKS,'mix-speech' if ctrl else 'echo',
                  plan,volume=vol,source=source,inspect=inspect)
            r.update(boot=key,volume=vol,image=sha,source=item)
            print(json.dumps(r),file=out,flush=True)
            require(volume(w)==saved,'Volume changed')
            validate(r,elf,saved,ctrl)
            print('PASS',key,r['played'],r['mic_rms'],r['ref_mean'],r['cuts'],flush=True)
    print('Gate A PASS',sha,flush=True)

if __name__=='__main__':
    main(Path(sys.argv[1]))
