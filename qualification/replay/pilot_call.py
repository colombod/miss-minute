"""One spoken interruption, one answer, one continuation. No Mac playback."""
import json
from pathlib import Path
import subprocess
import sys
import time
import numpy as np
from launch import record, need
from prepare import b, verify
from transport import capture, checked_ping, stage

PYTHON=Path.home()/'.local/share/uv/python/cpython-3.13-macos-aarch64-none/bin/python'
N=2000


class Pilot:
    def __init__(self):
        self.runner=self
        self.start=time.monotonic()
        self.rows=[]
        self.edges=[]
        self.low=False

    @property
    def stop_due(self):
        return len(self.rows)>=N

    def accept(self,index,data):
        need(index==len(self.rows)+1 and index<=N+3 and len(data)==824,'framing')
        row=np.frombuffer(data,record)[0]
        need(np.any(row['mic']),'mic gap')
        if self.rows:
            need(0<int(row['ms'])-int(self.rows[-1]['ms'])<=60,'clock discontinuity')
        if row['low'] and not self.low:
            self.edges.append((index-1)*20)

        self.low=bool(row['low'])
        self.rows.append(row)
        if index==1:
            print('Microphone open',flush=True)

    tail=accept

    def playback_summary(self):
        # The meter calls the response owner "receipt". It records selection
        # before TX, not a completed write. Reference is a separate RX clock.
        result=dict(frames=len(self.rows),muteEdgesMs=self.edges,firstCutMs=None,
                    firstSelectedMs=None,firstSelectedSeq=None,selectedFrames=0,
                    firstBlockedOwnerMs=None,firstReferenceMs=None)
        for i,row in enumerate(self.rows):
            if not row['cuts']:continue
            if result['firstCutMs'] is None:result['firstCutMs']=i*20
            if row['receipt'] and row['flags']==row['receipt'] and result['firstBlockedOwnerMs'] is None:
                result['firstBlockedOwnerMs']=i*20
            if row['selected']:
                result['selectedFrames']+=1
                if result['firstSelectedMs'] is None:
                    result.update(firstSelectedMs=i*20,firstSelectedSeq=int(row['selected']))
            if result['firstSelectedMs'] is not None and result['firstReferenceMs'] is None:
                # The input samples in the selection tick precede submission.
                if i*20>result['firstSelectedMs']:
                    for half,value in enumerate(row['ref']):
                        if value>20:
                            result['firstReferenceMs']=i*20+half*10
                            break
        return result

    def end(self,meta):
        n=len(self.rows)
        cuts=int(self.rows[-1]['cuts'])
        need(N<=n<=N+3 and meta['FDSCOPE'][:2]==[n,0] and meta['FDLOSS']==[0,0,0]
             and meta['GAPS'][:2]==[0,0] and meta['LINK'][:2]==[0,n] and meta['FDAFE'][1]==0
             and meta['CLOCK'][0]==n and meta['CLOCK'][1]<=45000 and meta['CLOCK'][2]==0,
             'incomplete dialogue')
        # A low edge may occur with no response in flight. Diagnose after
        # capture, without using it as a stop command or assuming an answer.
        m=meta['LIVELOW']
        clean=(meta['GAPS'][2]==cuts==meta['FDSCOPE'][2]==m[0]==len(self.edges)==1
               and abs(m[1]-self.edges[0])<=20)
        self.diagnostics=dict(muteEdgesMs=self.edges,cuts=cuts,link=meta['LINK'],
                              requests=meta['FDSCOPE'][2],tx=meta['LIVELOW'],reviewRequired=not clean)
        return m[1] if m[0] else None


def analyze(meter,mute):
    # Only feed the narrow question window and speaker reference to local ASR.
    rows=np.array(meter.rows,dtype=record)
    out=subprocess.run([PYTHON,'-B',b/'words.py',str(mute)],input=rows.tobytes(),
                       capture_output=True,timeout=60,check=True)
    return json.loads(out.stdout)


def main():
    verify()
    need(__debug__ and sys.argv[1:] in ([],['--once']),'arguments')
    if not sys.argv[1:]:
        return
    need((b/'reserved').exists() and not (b/'started').exists(),'once')
    sys.path.insert(0,'scripts')
    from duplex_lab import ping,open_badge
    from gate_a import volume
    with open_badge() as wire:
        boot=ping(wire)
        for _ in range(15):
            wire.write(b'PNET\n')
            if b'MMA1 NET 1 1 1' in wire.read(4096):break
            time.sleep(1)
        else:raise RuntimeError('Wi-Fi unavailable')
        need(volume(wire)==80,'meter volume')
        stage(wire,boot,(b/'host.private').read_bytes(),(b/'auth.private').read_bytes(),checked_ping)
        meter=Pilot()
        try:
            mute=capture(wire,None,boot,b/'started',limit=45,meter_factory=lambda:meter)
        finally:
            # Partial evidence survives a transport or ASR error. This file
            # never satisfies the supervisor's pilot.json completion check.
            with (b/'playback.json').open('x') as out:
                json.dump(meter.playback_summary(),out)
        need(checked_ping(wire)==boot,'boot changed')
    report=dict(meter.diagnostics)
    if mute is not None:
        report.update(analyze(meter,mute))
    if meter.diagnostics['reviewRequired']:
        report['estimatedSpeechEndToDriveMs']=None
    with (b/'pilot.json').open('x') as out:
        json.dump(report,out)


if __name__=='__main__':main()
