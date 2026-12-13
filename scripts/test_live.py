"""Framing tests, without a badge, API key, audio libraries or network."""
import struct
import unittest
from unittest.mock import patch
import zlib
import live

class Echo:
    def frame(self,raw,reference):return raw
    def close(self):pass

class Wire:
    def __init__(self,data=live.SILENCE):
        self.data=data
        self.n=0
        self.timeout=.6
    def read_until(self,*args):
        if self.n==250:return b'MMA1 CLOSED 250 5000 1\n'
        return ('MMA1 FRAME %08x 0 %08x\n'%(self.n,zlib.crc32(live.SILENCE))).encode()
    def read(self,n):return self.data
    def write(self,frame):
        if frame==b'BEGIN\n':return
        seq,checksum,flags=struct.unpack('<IIB',frame[:9])
        assert len(frame)==969 and frame[9:]==live.SILENCE
        assert seq==self.n and checksum==zlib.crc32(frame[8:])
        assert flags==(4 if self.n==249 else 2)
        self.n+=1

@patch.object(live,'Echo',Echo)
class LiveTests(unittest.TestCase):
    def test_paced_diagnostic(self):
        wire=Wire()
        live.stream(wire,True)
        self.assertEqual(wire.n,250)
        self.assertEqual(wire.timeout,.6)
    def test_reject_bad_frames(self):
        for data in (b'',b'123',bytes([1])*960):
            with self.assertRaisesRegex(RuntimeError,'Frame CRC'):
                live.stream(Wire(data),True)
    def test_real_echo(self):
        # Run through the actual library without using the device microphone.
        echo=NativeEcho()
        try:
            self.assertEqual(len(echo.frame(live.SILENCE,live.SILENCE)),960)
        finally:echo.close()

NativeEcho=live.Echo
if __name__=='__main__':unittest.main()
