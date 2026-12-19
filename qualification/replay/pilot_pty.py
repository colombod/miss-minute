"""Run generated pilot on a PTY with archived badge output and known synthetic mic."""
import json
import os
import pty
from pathlib import Path
import sys
import tempfile
import threading
from unittest.mock import patch
import serial
import numpy as np

work=Path(sys.argv[1])
sys.path[:0]=[str(work),str(Path.cwd()/'scripts')]
import call,duplex_lab
from launch import record, need
from transport import VAD_BANNER

vault=Path('.private/mm-duy/run')
old=np.load(vault/'telemetry.npz')
rows=np.zeros(call.N,record)
question=np.fromfile('.private/gate-c-voice/ask2.pcm','<i2')[::3]
at=round(13902.375*8)
mic=np.ones(call.N*160,dtype='<i2')
mic[at:at+len(question)]=question
rows['mic']=mic.reshape(-1,160)
# The archived answer and continuation precede the second question.
n=1550
rows['speaker'][:n]=np.fromfile(vault/'reply.s16','<i2',n*240).reshape(-1,240)
for k in old.files:rows[k][:n]=old[k][:n]
rows['ms'][n:]=int(rows['ms'][n-1])+20*np.arange(1,call.N-n+1)
rows['cuts'][n:]=1
ready=b'MMA1 READY 1234abcd 1\n'
master,slave=pty.openpty()
port=serial.Serial(os.ttyname(slave),115200,timeout=.6,write_timeout=1)
os.close(slave)
def peer():
    with os.fdopen(master,'r+b',buffering=0) as f:
        for query,reply in [(b'PING',ready),(b'PNET',b'MMA1 NET 1 1 1\n'),(b'PVOL',b'MMA1 VOLUME 80\n'),
                (b'PSTAGE abcdefghi',b''),(b'Cookie: _vercel_jwt=dummy',b'MMA1 STAGE 1\n'),
                (b'PING',ready),(b'PONCE 1234abcd',VAD_BANNER+b'\r\n')]:
            need(f.readline()==query+b'\n','protocol')
            f.write(reply)
        for i,row in enumerate(rows,1):
            data=f'MMA1 SAMPLE {i}\n'.encode()+row.tobytes()
            while data:data=data[f.write(data):]
        need(f.read(1)==b'!','stop')
        f.write(b'MMA1 FDSCOPE 2000 0 1\nMMA1 FDAFE 1 0 0\nMMA1 FDLOSS 0 0 0\nMMA1 LIVELOW 1 14200 0\nMMA1 LINK 0 2000 1996\nMMA1 CLOCK 2000 40000 0\nMMA1 GAPS 0 0 1\nMMA1 METEREND 1 1234abcd\n')
        need(f.readline()==b'PING\n','post-boot')
        f.write(ready)
        closed.wait(3)

closed=threading.Event()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    (root/'reserved').touch()
    (root/'host.private').write_text('miss-minute-agent-abcdefghi-wintermute-team.vercel.app')
    (root/'auth.private').write_text('Cookie: _vercel_jwt=dummy')
    (root/'words.py').symlink_to(work/'words.py')
    thread=threading.Thread(target=peer,daemon=True)
    thread.start()
    try:
        with patch.object(call,'b',root),patch.object(duplex_lab,'open_badge',lambda:port),patch.object(sys,'argv',['call.py','--once']):
            call.main()
    finally:closed.set()
    data=json.loads((root/'pilot.json').read_text())
    print('PTY archive with synthetic mic',data)
    need(data['frames']==2000 and data['estimatedSpeechEndToDriveMs'] is not None,'missing measurement')
    need(data['firstDriveMs']==18880 and data['segments'][1] in (['4'],['four'])
         and data['segments'][2][0] in ('7','seven'),'archived answer or continuation')
    need(abs(data['questionEndMs']-(13902.375+len(question)/8))<200,'synthetic question alignment')
# Inject one extra mute edge without changing the scripted successful trace.
bad=call.Pilot()
bad.low=False
bad.edges=[1]
frame=rows[0].copy()
frame['low']=1
try:bad.accept(1,frame.tobytes())
except ValueError as exc:need(str(exc)=='extra mute','wrong rejection')
else:raise AssertionError('spurious mute accepted')
print('Pilot PTY and extra mute guard passed')
