"""Offline serial integration of the generated call.py. Only an OS-created PTY is opened."""
import ast
import json
import os
from pathlib import Path
import pty
import select
import sys
import tempfile
import threading
import time
from contextlib import nullcontext
from unittest.mock import patch
import serial

package = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(package), str(Path.cwd()/'scripts')]
import call, anchor, duplex_lab
from dry import simulate
from prepare import require
from launch import record, np

private = Path.cwd()/'.private'
banner = (b'MC Quantized vadnet1:vadnet1_mediumv1_Speech_1_0.5_0.1, min speech:96 ms, '
          b'min noise:96 ms, mode:0, threshold:0.500, channel:1, tigger:v1 (May 25 2026 15:51:02)\r\n')
for path in ('response-scope/physical.log','temporal-quiet/physical.log','duplex-frozen/trace.log'):
    require(any(line.startswith("RX b'MC Quantized vadnet1:") and ast.literal_eval(line[3:])==banner
                for line in (private/path).read_text(errors='replace').splitlines()),'archived banner')
order = [line.split()[1] for line in json.loads((private/'mm-duy/run/report.json').read_text())['meta']]
rows=[]
mutes=simulate(trace=rows)
ready=b'MMA1 READY 1234abcd 1\n'


def run(mode,expected):
    master,slave=pty.openpty()
    wire=serial.Serial(os.ttyname(slave),115200,timeout=.6,write_timeout=1)
    os.close(slave)
    events=[]
    errors=[]

    def send(data):
        while data:
            require(select.select([], [master], [], 3)[1],'writer deadline')
            data=data[os.write(master,data):]

    def expect(data):
        while data:
            require(select.select([master],[],[],4)[0],'command missing')
            part=os.read(master,len(data))
            require(part and data.startswith(part),'wrong command')
            data=data[len(part):]

    def badge():
        try:
            for cmd,reply in [(b'PING',ready),(b'PNET',b'MMA1 NET 1 1 1\n'),(b'PVOL',b'MMA1 VOLUME 80\n')]:
                expect(cmd+b'\n')
                send(reply)
            expect(b'PSTAGE abcdefghi\nCookie: _vercel_jwt=dummy\n')
            send(b'MMA1 STAGE 1\n')
            expect(b'PING\n')
            send(ready+(b'ESP-ROM:esp32s3\r\n' if mode=='before' else b''))
            if mode=='before':
                return
            expect(b'PONCE 1234abcd\n')
            events.append('start')
            if mode=='reset':
                send(b'ESP-ROM:esp32s3\r\n')
            elif mode=='framing':
                send(b'MMA1 SAMPLE 2\n'+rows[0])
            else:
                send(banner[:13])
                time.sleep(.005)
                send(banner[13:]+b'MMA1 SAM')
                start=time.monotonic()
                for n,data in enumerate(rows,1):
                    if select.select([master],[],[],0)[0]:
                        break
                    if mode=='control' and n==320:
                        x=np.frombuffer(data,record).copy()
                        x['low']=1
                        data=x.tobytes()
                    if mode=='ok' and n<=700:
                        time.sleep(max(0,start+n*.020-time.monotonic()))
                    send((b'PLE 1\n' if n==1 else f'MMA1 SAMPLE {n}\n'.encode())+data[:53])
                    send(data[53:])
                    if mode=="control" and n==320:
                        break
            expect(b'!')
            events.append('stop')
            if mode=='ok':
                values=dict(FDSCOPE='2550 0 2',FDAFE='1 0 0',FDLOSS='0 0 0',LIVELOW=f'2 {mutes[0]} {mutes[1]}',
                            LINK='0 2550 2546',CLOCK='2550 51000 0',GAPS='0 0 2',METEREND='1 1234abcd')
                for key in order:
                    send(f'MMA1 {key} {values.get(key,"0 0" if key=="FDDUCK" else "0 0 0")}\n'.encode())
                expect(b'PING\n')
                send(ready)
        except BaseException as e:
            errors.append(e)

    thread=threading.Thread(target=badge,daemon=True)
    thread.start()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for k in (2,5):
                (root/f'ask{k}.pcm').symlink_to(package/f'ask{k}.pcm')
            (root/'reserved').touch()
            (root/'host.private').write_bytes(b'miss-minute-agent-abcdefghi-wintermute-team.vercel.app')
            (root/'auth.private').write_bytes(b'Cookie: _vercel_jwt=dummy')
            with patch.object(call,'b',root),patch.object(sys,'argv',['call.py','--once']), \
                 patch.object(duplex_lab,'open_badge',lambda:nullcontext(wire)), \
                 patch.object(anchor,'Player',lambda *_:nullcontext(type('Silent',(),{'play':staticmethod(events.append)})())):
                try:
                    call.main()
                except ValueError as exc:
                    require(expected and expected in str(exc),f'{mode} rejected: {exc}')
                else:
                    require(mode=='ok' and json.loads((root/'bounds.json').read_text())['upperMs']==[240,240],'false pass')
            thread.join(5)
            require(not errors and not thread.is_alive(),f'PTY peer failed {mode} {errors}')
            require(events==({'ok':['start',2,5,'stop'],'before':[]}.get(mode,['start','stop'])),'unexpected actions')
            print('PTY',mode,events,flush=True)
    finally:
        wire.close()
        os.close(master)


run('ok',None)
run('before','stage boot')
run('reset','kind=reset')
run('framing','framing')
run('control','extra mute')
