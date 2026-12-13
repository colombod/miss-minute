"""Offline regression tests. No USB handles or API keys used."""
import unittest
import zlib
from unittest.mock import patch
from types import SimpleNamespace
import backup
import relay

class Wire:
    def __init__(self):
        self.commands=[]
        self.received=bytearray()
        self.audio=b'ab'*10000
        self.timeout=.6
    def write(self,b):
        if b.startswith((b'GET ',b'PLAY ',b'FAIL ')):
            self.commands.append(b)
        else:
            self.received.extend(b)
    def read(self,n):
        return self.audio[:n]
    def read_until(self,sep,n):
        return b'MMA1 NEXT 1234abcd %d\n'%len(self.received)
    def line(self):
        return b'MMA1 REC 1234abcd %d %08x'%(len(self.audio),zlib.crc32(self.audio))

class Tests(unittest.TestCase):
    @patch.object(backup,'MAC','00:11:22:33:44:55')
    @patch.object(backup,'PORT','/dev/cu.usbmodemTEST')
    def test_match_usb(self):
        other=SimpleNamespace(device=backup.PORT,serial_number='not-the-badge',vid=0x303a,pid=0x1001)
        with patch.object(backup.list_ports,'comports',return_value=[other]):
            with self.assertRaises(RuntimeError):backup.check_port()
            other.serial_number=backup.MAC.upper()
            backup.check_port()
    def test_complete_turn(self):
        w=Wire()
        reply=b'voice!'*4001
        def call(data):
            self.assertEqual(data,w.audio)
            return reply
        self.assertTrue(relay.handle(w,w.line(),call))
        self.assertEqual(w.received,reply)
        self.assertEqual(w.commands,[b'GET 1234abcd\n',b'PLAY 1234abcd %d %08x\n'%(len(reply),zlib.crc32(reply))])
    def test_bad_audio(self):
        w=Wire()
        line=w.line()
        w.audio=b'no'*10000
        self.assertFalse(relay.handle(w,line,lambda _:self.fail('damaged audio sent to cloud')))
        self.assertEqual(w.commands[-1],b'FAIL 1234abcd\n')
    def test_ignore_unrelated_messages(self):
        w=Wire()
        for msg in [b'MMA1 READY 1234abcd 1',b'MMA1 REC 1234abcd 576002 00000000',b'panic',b'']:
            self.assertFalse(relay.handle(w,msg,None))
        self.assertFalse(w.commands)
    def test_insecure_origin(self):
        with self.assertRaises(ValueError):relay.request_voice('http://server',b'')
if __name__=='__main__':unittest.main()
