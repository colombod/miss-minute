"""Wi-Fi performance test on the paired badge. DAC only, no microphone."""
from array import array
import argparse
import subprocess
import re
import time
import zlib
import live
import relay

ROOT=relay.BASE/'.private'/'eve-audio'

def fixture(mode):
    data=bytearray((22 if mode=='dialog' else 14)*48000)
    for offset,name in [(700,'count')]+([(7800,'stop'),(14500,'follow')] if mode=='dialog' else [(5400,'stop')] if mode=='interrupt' else []):
        clip=array('h',(ROOT/(name+'.pcm')).read_bytes())
        payload=array('h',(int(x/10) for x in clip)).tobytes()
        data[offset*48:offset*48+len(payload)]=payload
    return bytes(data)

def run(wire,kind,mode):
    print(kind,mode,flush=True)
    compact=kind in ('long','quiet','extended')
    codec=['node',str(relay.BASE/'backend/test/fixture.mjs')]
    data=subprocess.check_output(codec+['make']) if compact else fixture(mode)
    wire.timeout=4
    wire.write(('P'+kind.upper()+'\n').encode())
    m=re.fullmatch(rb'MMA1 TEST ([0-9a-f]{8})',wire.read_until(b'\n',100).strip())
    if not m or not relay.playback(wire,m[1],data,12200 if compact else 48000):raise RuntimeError('Fixture rejected')
    wire.timeout=150 if compact else 40
    expected=6000*244 if kind=="extended" else len(data)
    for _ in range(8):
        result=wire.read_until(b'\n',100).strip()
        if re.fullmatch(rb'MMA1 (CLOCK|AUDIO|RX|LINK|BUFFER|GAPS) [0-9 ]+',result):
            print(result.decode(),flush=True)
            continue
        m=re.fullmatch(rb'MMA1 BENCH (\d+) ([0-9a-f]{8})',result)
        if not m or int(m[1])!=expected:raise RuntimeError('No complete benchmark output')
        audio=wire.read(expected)
        if len(audio)!=expected or zlib.crc32(audio)!=int(m[2],16):raise RuntimeError('Bad speaker trace')
        if compact:
            audio=subprocess.check_output(codec+['extended' if kind=='extended' else 'decode'],input=audio)
            if kind=='long':kind='bench'
        (ROOT/f'badge-{kind}-{mode}.pcm').write_bytes(audio)
        return
    raise RuntimeError('Missing trace')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('cases',nargs='+',choices=['fixed-count','bench-count','fixed-interrupt','bench-interrupt','bench-dialog','long-dialog','quiet-dialog','extended-dialog'])
    args=parser.parse_args()
    with relay.open_badge() as wire:
        live.connect(wire)
        time.sleep(8)
        wire.write(b'PNET\n')
        if wire.readline().strip()!=b'MMA1 NET 1 1 1':raise RuntimeError('Badge offline')
        for case in args.cases:
            run(wire,*case.split('-'))
            time.sleep(1)
        wire.write(b'PING\n')
        line=wire.readline().strip()
        if re.fullmatch(rb'MMA1 READY [0-9a-f]{8} 1',line):print(line.decode())
