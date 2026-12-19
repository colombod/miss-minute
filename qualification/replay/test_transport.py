"""Use the adapter's synthetic binary stream, never a serial port."""
from pathlib import Path
import tempfile
import threading
import time
import unittest
from dry import simulate
from launch import np,record
from transport import capture,stage

BOOT = b'MMA1 READY 1234abcd 1'


class Wire:
    def __init__(self, mode):
        self.mode = mode
        self.writes = []
        self.cancelled = threading.Event()
        self.index = 0

    def write(self, data):
        self.writes.append(data)
        return len(data)

    def cancel_read(self):
        self.cancelled.set()

    def readline(self):
        if self.mode == 'stage':
            return b'MMA1 STAGE 1\n'
        if self.mode == 'stall':
            self.cancelled.wait(3)
            return b''
        if self.mode == 'eof':
            return b''
        if self.mode == 'error':
            raise OSError('serial error')
        if self.mode == 'preamble' and not self.index:
            self.mode = 'ok'
            return b'I (100) wifi: diagnostic before sample one\r\n'
        if self.mode == 'midstream' and self.index == 1:
            return b'I (120) wifi: unexpected within sample stream\n'
        if self.mode == 'overflow':
            return b'\r\n'
        if self.mode == 'unknown':
            return b'unrecognized diagnostic\n'
        if self.mode == 'reset':
            return b'ESP-ROM:esp32s3\n'
        if self.mode == 'broken':
            return b'MMA1 SAMPLE\n'
        if self.index < len(rows):
            self.index += 1
            return f'MMA1 SAMPLE {self.index}\n'.encode()
        if not hasattr(self,'footer'):
            n = len(rows)
            boot = '00000000' if self.mode == 'wrong' else '1234abcd'
            self.footer = iter([f'FDSCOPE {n} 0 2','FDAFE 1 0 0','FDLOSS 0 0 0',
                f'LIVELOW 2 {mutes[0]} {mutes[1]}',f'LINK 0 {n} {n-4}',
                f'CLOCK {n} {n*20} 0','GAPS 0 0 2',f'METEREND 1 {boot}'])
        return ('MMA1 '+next(self.footer)+'\n').encode()

    def read(self, size):
        if self.mode == 'short':
            return b'?'
        return rows[self.index-1]


@unittest.skipUnless(__name__=='__main__','run inside the isolated package')
class Transport(unittest.TestCase):
    def play(self,k):
        self.prompts.append(k)
        if self.mode == 'player':
            raise RuntimeError('player')

    def test_stage_reboot(self):
        with self.assertRaisesRegex(ValueError,'stage boot'):
            stage(Wire('stage'),BOOT,b'miss-minute-agent-abcdefghi-wintermute-team.vercel.app',
                  b'Cookie: _vercel_jwt=dummy',lambda _:b'MMA1 READY 00000000 1')

    def test_stream(self):
        for mode,reason in [('eof','EOF'),('stall','deadline'),('short','framing'),
                            ('error','OSError'),('player','RuntimeError'),('wrong','wrong terminal'),
                            ('midstream','unexpected serial data'),('reset','unexpected serial data'),
                            ('overflow','samples=0 preamble=8'),('unknown','kind=text'),
                            ('broken','kind=protocol'),('preamble',None),('ok',None)]:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as d:
                self.mode,self.prompts = mode,[]
                w = Wire(mode)
                flag = Path(d)/'once'
                start = time.monotonic()
                if reason:
                    with self.assertRaisesRegex((OSError,ValueError,RuntimeError),reason):
                        capture(w,self,BOOT,flag,limit=.1 if mode=='stall' else 60)
                else:
                    self.assertEqual(capture(w,self,BOOT,flag),[240,240])
                    self.assertEqual(self.prompts,[2,5])
                if mode=='stall':
                    self.assertTrue(w.cancelled.is_set())
                    self.assertLess(time.monotonic()-start,1)
                with self.assertRaises(FileExistsError):
                    capture(w,self,BOOT,flag)
                self.assertEqual(w.writes,[b'PONCE 1234abcd\n',b'!'])


if __name__=='__main__':
    rows=[]
    mutes=simulate(trace=rows)
    extra=np.frombuffer(rows[-1],record).copy()
    extra['ms']+=20
    rows.append(extra.tobytes())
    unittest.main()
