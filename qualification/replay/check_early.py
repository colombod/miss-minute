"""Reproduce the host's premature footer rejection. All payloads and counters are synthetic."""
from pathlib import Path
from types import SimpleNamespace
import os
import sys
import pty
import tempfile
import threading
from unittest.mock import patch

import serial

import pilot_call as call
from launch import np,record,need


def trial(mode):
    master,slave=pty.openpty()
    port=serial.Serial(os.ttyname(slave),115200,timeout=.6,write_timeout=1)
    os.close(slave)
    closed=threading.Event()
    ready=b'MMA1 READY 1234abcd 1\n'
    events=[]
    def peer():
        with os.fdopen(master,'r+b',buffering=0) as f:
            for cmd,reply in [(b'PING',ready),(b'PNET',b'MMA1 NET 1 1 1\n'),
                (b'PVOL',b'MMA1 VOLUME 80\n'),(b'PSTAGE abcdefghi',b''),
                (b'Cookie: _vercel_jwt=dummy',b'MMA1 STAGE 1\n'),(b'PING',ready),
                (b'PONCE 1234abcd',b'')]:
                need(f.readline()==cmd+b'\n','command')
                f.write(reply)
            events.append('start')
            frame=np.zeros(1,record)
            frame['mic']=1
            for i in range(1,2001 if mode=='normal' else 554):
                if mode=='normal':
                    frame['low']=int(i==501)
                    frame['cuts']=int(i>=501)
                frame['ms']=20*i
                packet=f'MMA1 SAMPLE {i}\n'.encode()+frame.tobytes()
                while packet:packet=packet[f.write(packet):]
            if mode=='normal':
                need(f.read(1)==b'!', 'normal stop')
                events.append('stop')
                f.write(b'MMA1 FDSCOPE 2000 0 1\nMMA1 FDAFE 1 0 1\nMMA1 FDLOSS 0 0 0\n'
                        b'MMA1 LIVELOW 1 10000 0\nMMA1 LINK 0 2000 1995\nMMA1 CLOCK 2000 40000 0\n'
                        b'MMA1 GAPS 0 0 1\nMMA1 METEREND 1 1234abcd\n')
                need(f.readline()==b'PING\n','normal boot')
                f.write(ready)
                closed.wait(2)
                return
            footer=b'MMA1 FDSCOPE 553 0 0\n'
            need(len(footer)==21,'length')
            footer+=b'MMA1 FDLEVEL 1 1 1\nMMA1 FDMEM 1 1 1\nMMA1 FDAFE 1 0 1\nMMA1 FDCPU 1 0 0\n'
            footer+=b'MMA1 FDLOSS 0 0 0\nMMA1 FDRUN 553 553 0\nMMA1 FDDUCK 0 0\nMMA1 LIVELOW 0 0 0\n'
            footer+=b'MMA1 LINK 3 553 390\nMMA1 CLOCK 553 11060 0\nMMA1 GAPS 0 0 0\nMMA1 METEREND 0 1234abcd\n'
            if mode=='wrong':footer=footer.replace(b'1234abcd',b'deadbeef')
            if mode=='malformed':footer=footer.replace(b'3 553 390',b'3 private 390')
            if mode=='partial':footer=footer.split(b'MMA1 CLOCK')[0]
            if mode=='success-bit':footer=footer.replace(b'METEREND 0',b'METEREND 1')
            f.write(footer)
            if f.read(1)==b'!':events.append('stop')
            closed.wait(2)
    t=threading.Thread(target=peer,daemon=True)
    t.start()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'reserved').touch()
            (root/'host.private').write_text('miss-minute-agent-abcdefghi-wintermute-team.vercel.app')
            (root/'auth.private').write_text('Cookie: _vercel_jwt=dummy')
            fake=SimpleNamespace(open_badge=lambda:port,ping=call.checked_ping,
                volume=lambda w:(w.write(b'PVOL\n'),int(w.readline().split()[-1]))[1])
            with patch.dict(sys.modules,dict(duplex_lab=fake,gate_a=fake)),patch.object(call,'b',root), \
                 patch.object(call,'verify',lambda:None),patch.object(call,'analyze',return_value={}) as analyze, \
                 patch.object(sys,'argv',['call.py','--once']):
                try:call.main()
                except ValueError as exc:note=str(exc)
                else:
                    need(mode=='normal' and events==['start','stop'],'early success')
                    analyze.assert_called_once()
                    return
                analyze.assert_not_called()
            need(not (root/'pilot.json').exists(),'false result')
    finally:
        closed.set()
        t.join(3)
    print(mode,note)
    need(events==['start','stop'] and 'samples=553' in note,'capture order')
    need(all(s not in note for s in ('private','1234abcd','deadbeef','dummy')),'privacy')
    if mode in ('failure','success-bit'):
        need('ReadFailed' in note and 'offered=553 returned=390' in note,'lost diagnosis')
    else:
        need('ReadFailed' not in note and 'unverified' in note,'accepted invalid counters')


if __name__=='__main__':
    for mode in ('failure','success-bit','wrong','malformed','partial','normal'):
        trial(mode)
    print("six offline transport cases passed")
