"""DSP replay. Optional -link runs only against the authenticated check route."""
import re
import sys
import time
import zlib
import numpy as np
from relay import BASE, open_badge, playback

lab = BASE / '.private' / 'eve-audio'
out = BASE / '.private' / 'duplex-research'

def read(name):
    return np.fromfile(lab / (name+'.pcm'), dtype='<i2').astype(float)

def stimulus(case):
    # Reuse known, synthetic assistant output. One reference and one near
    # channel, interleaved at 24 kHz. No environmental recording.
    far = read('sweep')[29*24000:39*24000].copy()
    rng = np.random.default_rng(42)
    x = np.arange(len(far))
    f = lambda n: np.pad(far,(n,0))[:len(far)]
    delay = 607 if 'late' in case else 55
    mic = 1.6*(f(delay)-.52*f(delay+9)+.33*f(delay+96)+.12*f(delay+391))
    mic += 8*rng.standard_normal(len(far))
    if 'room' in case:
        mic = 1.15*(f(122)+.39*f(249)-.33*f(700)+.2*f(1190))
        mic += 25*rng.standard_normal(len(far))
    if 'fan' in case:
        mic += 460*np.sin(x*np.pi/200)+160*rng.uniform(-1,1,len(x))
    if 'noise' in case:
        mic += np.where(x%11000<90,2500*rng.standard_normal(len(far)),0)
        mic += 5000*np.exp(-(x%35000)/700)*np.sin(x*.09)
    if 'near' in case:
        mic *= 0
        far *= 0
    if 'talk' in case or 'near' in case:
        for at,word in [(2000,'stop'),(6400,'follow')]:
            speech = read(word)/(24 if 'soft' in case else 12)
            mic[at*24:at*24+len(speech)] += speech
    return np.column_stack((mic,far)).round().clip(-32768,32767).astype('<i2')

def ping(wire):
    wire.timeout=.6
    for _ in range(10):
        wire.write(b'PING\n')
        # Boot logs can precede the response after an app-only update.
        chunk=wire.read(16384)
        reply=re.search(rb'MMA1 READY [0-9a-f]{8} 1',chunk)
        if reply:return reply[0]
        time.sleep(.25)
    raise RuntimeError('No matching badge response')

def wire_check(wire):
    wire.timeout=26
    wire.write(b'PFDWIRE\n')
    for _ in range(50):
        line=wire.readline().strip()
        match=re.fullmatch(rb'MMA1 FDWIRE (\d+) (\d+) (\d+)',line)
        if match:
            print(line.decode(),flush=True)
            sent,received,p95=map(int,match.groups())
            if sent!=500 or received<400:raise RuntimeError('Transport-only check failed')
            return
        if not line:break
    raise RuntimeError('Missing wire check')

def check_link(case,events,metrics):
    cuts=[20*(i+1) for i,x in enumerate(events) if x&8]
    ducks=[20*(i+1) for i,x in enumerate(events) if x&2 and not(i and events[i-1]&2)]
    expected=[2000,6400] if case.startswith(('talk','near')) else []
    delays=[stop-onset for stop,onset in zip(cuts,expected)]
    local=[decision-onset for decision,onset in zip(ducks,expected)]
    print('Local decisions and received cuts after injection (ms)',local,delays,flush=True)
    returned,total,p95=metrics['FDLINK']
    if returned<400:raise RuntimeError('Insufficient returns')
    if total!=len(expected) or len(cuts)!=total or any(d<0 or d>=800 for d in delays):
        raise RuntimeError('Missed, spurious or late cut')
    if len(ducks)!=len(expected) or any(t<0 or t>d for t,d in zip(local,delays)):
        raise RuntimeError('Unexpected or missing local attenuation')

def run(wire,case):
    if case=='wire':return wire_check(wire)
    data = stimulus(case)
    wire.timeout=3
    wire.write(b'PFDLINK\n' if case.endswith('-link') else b'PFDLAB\n')
    for _ in range(50):
        line=wire.readline().strip()
        m=re.fullmatch(rb'MMA1 TEST ([0-9a-f]{8})',line)
        if m or not line:break
        if line.startswith(b'MMA1'):print(line[:50])
    if not m or not playback(wire,m[1],data.tobytes(),96000):raise RuntimeError('Input rejected')
    wire.timeout=18
    metrics={}
    events=None
    for _ in range(90):
        raw=wire.readline()
        if not raw:raise RuntimeError('No DSP response')
        line=raw.strip()
        if not line.startswith(b"MMA1 FD"):
            if re.search(rb'MMA1 READY|ESP-ROM|Guru|abort|rst:|assert|panic|Backtrace|ERR|invalid|overflow|WDT|watchdog|failed|AFE|vadnet|VAD|model|heap',line):
                print(line[:200])
            if b'ESP-ROM:' in line:raise RuntimeError('Unexpected reset')
            continue
        if line.startswith(b'MMA1 FDEVENTS '):
            size=int(line.split()[-1])
            if size!=len(data)//480:raise RuntimeError('Event count')
            events=wire.read(size)
            continue
        if re.fullmatch(rb'MMA1 FD(LEVEL|CPU|LOSS|RUN|DUCK|AFE|MEM|POLL|RADIO|LINK)( [0-9]+)+',line):
            fields=line.decode().split()
            metrics[fields[1]]=list(map(int,fields[2:]))
            print(line.decode(),flush=True)
            continue
        result=re.fullmatch(rb'MMA1 FDRESULT (\d+) ([0-9a-f]{8})',line)
        if events is None or len(events)!=len(data)//480 or not result or int(result[1])!=2*len(data):raise RuntimeError(('No valid replay result',line[:80]))
        payload=wire.read(int(result[1]))
        if len(payload)!=2*len(data) or zlib.crc32(payload)!=int(result[2],16):raise RuntimeError('CRC mismatch')
        (out/('fd-'+case+'.pcm')).write_bytes(payload)
        (out/('fd-'+case+'.events')).write_bytes(events)
        clean=np.frombuffer(payload,dtype='<i2').astype(float)
        rms=lambda x:np.sqrt(np.mean(np.square(x.astype(float))))
        print('RMS before/after',round(rms(data[:,0]),1),round(rms(clean),1),flush=True)
        if case.endswith('-link'):check_link(case,events,metrics)
        if not metrics['FDAFE'][0] or metrics['FDAFE'][1]:raise RuntimeError('AFE underrun')
        if metrics['FDLOSS']!=[0,0,0] or metrics['FDCPU']!=[0,0,1] or metrics['FDRUN'][0]!=len(data)//240:
            raise RuntimeError('Scheduling failure')
        return
    raise RuntimeError('Incomplete trace')

if __name__=='__main__':
    out.mkdir(exist_ok=True,parents=True)
    with open_badge() as badge:
        initial=ping(badge)
        time.sleep(12)
        print(initial.decode())
        for case in sys.argv[1:]:
            if case!='wire' and not re.fullmatch('(echo|talk|near|noise)(-late|-soft|-room|-fan|-link)*',case):raise ValueError(case)
            print(case,flush=True)
            run(badge,case)
            if ping(badge)!=initial:raise RuntimeError('Unexpected reboot')
