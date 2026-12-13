"""One-shot app-only install or restoration on the identified Miss Minute badge (esptool 4.11)."""
import argparse
import hashlib
import json
import os
import struct
import zlib
from pathlib import Path
import serial
import esptool
from esptool import loader
from esptool.reset import HardReset
from backup import MAC, SIZE, require, connect

APP=0x20000
CAP=0x692000
SECTOR=4096
def sha(data): return hashlib.sha256(data).hexdigest()
def md5(data): return hashlib.md5(data).hexdigest()

def validate_factory(data,receipt):
    require(len(data)==SIZE and receipt['bytes']==SIZE and receipt['mac']==MAC
            and receipt['verified_reads']==2 and sha(data)==receipt['sha256']
            and md5(data)==receipt['device_md5'],'Backup receipt mismatch')
    table=data[0x8000:0x9000]
    entries=[]
    for i in range(0,len(table),32):
        magic,t,s,addr,size,name,flags=struct.unpack_from('<HBBII16sI',table,i)
        if magic==0xebeb:
            require(hashlib.md5(table[:i]).digest()==table[i+16:i+32],'Partition checksum')
            break
        require(magic==0x50aa and not flags,'Unexpected partition')
        entries.append((t,s,addr,size,name.rstrip(b'\0')))
    require(entries==[(1,2,0x9000,0x4000,b'nvs'),(1,0,0xd000,0x2000,b'otadata'),
        (1,1,0xf000,0x1000,b'phy_init'),(0,0,APP,CAP,b'factory'),
        (0,16,0x6c0000,0x400000,b'ota_0'),(1,130,0xac0000,0x400000,b'assets')],'Unexpected layout')
    require(data[0xd000:0xf000]==b'\xff'*8192,'Factory slot inactive')
    require(data[APP+80:APP+112].split(b'\0')[0]==b'01_factory','Wrong original app')

def check_image(image,digest):
    require(len(image)>4096 and len(image)<=CAP and sha(image)==digest,'Wrong candidate SHA or size')
    require(image[0]==0xe9 and image[12:14]==b'\x09\x00' and image[23]==1 and
            image[80:112].split(b'\0')[0]==b'miss-minute-agent','Not a Miss Minute Agent S3 image')
    require(hashlib.sha256(image[:-32]).digest()==image[-32:],'Invalid app digest')

def program(esp,image):
    packed=zlib.compress(image,9)
    block=esp.FLASH_WRITE_SIZE
    count=esp.flash_defl_begin(len(image),len(packed),APP)
    require(count==(len(packed)+block-1)//block,'Unexpected write count')
    dec=zlib.decompressobj()
    timeout=loader.DEFAULT_TIMEOUT
    for i in range(count):
        data=packed[i*block:(i+1)*block]
        written=len(dec.decompress(data))
        esp.flash_defl_block(data,i,timeout=timeout)
        timeout=loader.timeout_per_mb(loader.ERASE_WRITE_TIMEOUT_PER_MB,written)
    esp.flash_defl_finish(reboot=False,timeout=timeout)

def install(args):
    os.umask(0o077)
    require(esptool.__version__=='4.11.0','Requires esptool 4.11.0')
    folder=args.backup
    original=(folder/'first.bin').read_bytes()
    require(original==(folder/'second.bin').read_bytes(),'Backup copies differ')
    validate_factory(original,json.loads((folder/'verified.json').read_text()))
    app=args.image.read_bytes()
    check_image(app,args.sha256)
    previous=getattr(args,'previous',None)
    prior=b''
    if previous:
        require(not args.restore,'Restore requires only the installed image and original backup')
        prior=previous.read_bytes()
        last=json.loads((folder/args.receipt).read_text())
        require(last['mac']==MAC and last['app_sha256']==sha(prior) and last['offset']==APP,
                'Previous candidate does not match installation receipt')
        require(sha(prior+original[APP+len(prior):APP+last['bytes']])==last['target'],'Prior sectors differ')
    n=(max(len(prior),len(app))+SECTOR-1)//SECTOR*SECTOR
    old=prior+original[APP+len(prior):APP+n]
    new=app+original[APP+len(app):APP+n]
    action='restore' if args.restore else ('upgrade-'+sha(app)[:12] if prior else 'install')
    if args.restore: old,new=new,old
    print(action,hex(APP),hex(APP+n),sha(new),flush=True)
    if not args.apply:return
    intent=folder/(action+'-intent.json')
    require(not intent.exists(),'Existing write receipt. Inspect before doing anything else.')
    with serial.Serial(port=None,timeout=10,write_timeout=10,exclusive=True) as wire:
        esp=connect(wire)
        try:
            require(esp.read_flash(0x8000,4096)==original[0x8000:0x9000],'Live partition table changed')
            require(esp.read_flash(0xd000,8192)==original[0xd000:0xf000],'Live OTA selection changed')
            require(esp.flash_md5sum(APP,n)==md5(old),'Current app differs')
            def protected():
                return [esp.flash_md5sum(0,APP),esp.flash_md5sum(APP+n,SIZE-APP-n)]
            before=protected()
            require(before[1]==md5(original[APP+n:]),'App tail or other partitions changed')
            live=esp.read_flash(0,APP)
            require(live[:0x9000]==original[:0x9000] and live[0xd000:]==original[0xd000:APP],
                    'Boot region changed')
            if live!=original[:APP]:
                (folder/(action+'-prefix.bin')).write_bytes(live)
            record=dict(mac=MAC,app_sha256=args.sha256,offset=APP,bytes=n,
                        before=before,prior=sha(old),target=sha(new))
            with intent.open('x') as out:
                json.dump(record,out,indent=2)
                out.flush()
                os.fsync(out.fileno())
            print('Writing app only',flush=True)
            program(esp,new)
            require(esp.read_flash(APP,n)==new,'Readback failed. Do not retry.')
            require(protected()==before,'Protected regions changed. Do not retry.')
            (folder/(action+'-verified.json')).write_text(json.dumps(record,indent=2))
            print('App matched, all other ranges unchanged',flush=True)
        finally:
            if not intent.exists() or (folder/(action+'-verified.json')).exists():
                HardReset(wire).reset()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('backup',type=Path)
    p.add_argument('image',type=Path)
    p.add_argument('sha256')
    p.add_argument('--previous',type=Path,help='Exact previously installed binary for an upgrade')
    p.add_argument('--receipt',default='install-verified.json')
    p.add_argument('--apply',action='store_true')
    p.add_argument('--restore',action='store_true')
    install(p.parse_args())
