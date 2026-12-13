"""Simulate install and reversal in RAM. No physical device or real backup required."""
from pathlib import Path
from unittest import TestCase, main
from unittest.mock import patch
from types import SimpleNamespace
import hashlib, json, struct, tempfile, zlib
import install as tool

class Flash:
    FLASH_WRITE_SIZE=16384
    def __init__(self):
        self.data=bytearray(b'\xff'*tool.SIZE)
        entries=[(1,2,0x9000,0x4000,b'nvs'),(1,0,0xd000,0x2000,b'otadata'),
                 (1,1,0xf000,0x1000,b'phy_init'),(0,0,0x20000,0x692000,b'factory'),
                 (0,16,0x6c0000,0x400000,b'ota_0'),(1,130,0xac0000,0x400000,b'assets')]
        i=0x8000
        for row in entries:
            struct.pack_into('<HBBII16sI',self.data,i,0x50aa,*row,0)
            i+=32
        self.data[i:i+2]=b'\xeb\xeb'
        self.data[i+16:i+32]=hashlib.md5(self.data[0x8000:i]).digest()
        self.data[tool.APP:tool.APP+0xa0000]=b'A'*0xa0000
        self.data[tool.APP+80:tool.APP+91]=b'01_factory\0'
        self.writes=0
    def read_flash(self,o,n):return bytes(self.data[o:o+n])
    def flash_md5sum(self,o,n):return tool.md5(self.data[o:o+n])
    def flash_defl_begin(self,length,packed,offset):
        self.writes+=1
        self.offset=offset
        self.buf=bytearray()
        return (packed+16383)//16384
    def flash_defl_block(self,data,seq,timeout): self.buf.extend(data)
    def flash_defl_finish(self,reboot,timeout):
        image=zlib.decompress(self.buf)
        self.data[self.offset:self.offset+len(image)]=image

class InstallTests(TestCase):
    def setUp(self):
        self.flash=Flash()
        self.orig=bytes(self.flash.data)
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d=Path(self.tmp.name)
        for file in ('first.bin','second.bin'):(d/file).write_bytes(self.orig)
        (d/'verified.json').write_text(json.dumps(dict(mac=tool.MAC,verified_reads=2,bytes=tool.SIZE,
            sha256=tool.sha(self.orig),device_md5=tool.md5(self.orig))))
        img=Path('firmware/build/miss-minute-agent.bin')
        self.args=SimpleNamespace(backup=d,image=img,sha256=tool.sha(img.read_bytes()),apply=True,restore=False)
    def run_install(self):
        with patch.object(tool,'connect',return_value=self.flash),patch.object(tool,'HardReset'),patch.object(tool.serial,'Serial'):
            tool.install(self.args)
    def test_roundtrip(self):
        self.run_install()
        data=self.args.image.read_bytes()
        self.assertEqual(self.flash.data,self.orig[:tool.APP]+data+self.orig[tool.APP+len(data):])
        with self.assertRaises(RuntimeError): self.run_install()
        self.args.restore=True
        self.run_install()
        self.assertEqual(self.flash.data,self.orig)
    def test_changed_slot_or_partition(self):
        for addr in [0x8000,0xd000,tool.APP,0x6c0000]:
            self.flash.data[addr]^=1
            with self.assertRaises(RuntimeError):self.run_install()
            self.flash.data[addr]^=1
        self.assertEqual(self.flash.writes,0)
    def test_mismatched_copies(self):
        (self.args.backup/'second.bin').write_bytes(b'bad')
        with self.assertRaises(RuntimeError):self.run_install()
        self.assertEqual(self.flash.writes,0)
if __name__=='__main__':main()
