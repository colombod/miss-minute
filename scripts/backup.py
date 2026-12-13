"""Private full-chip backup for the identified 1.85B, using esptool 4.11.0."""
import os, hashlib, json, datetime, pathlib, sys
from serial.tools import list_ports
from esptool.cmds import detect_chip, detect_flash_size
from esptool.reset import HardReset
import serial
profile = pathlib.Path(__file__).resolve().parents[1]/'.private'/'device.json'
device = json.loads(profile.read_text()) if profile.exists() else {}
PORT = device.get('port','')
MAC = device.get('mac','').lower()
SIZE = 16*1024*1024

def require(test, msg):
    if not test: raise RuntimeError(msg)

def check_port():
    require(PORT.startswith('/dev/cu.usbmodem') and len(MAC)==17,'Missing device binding in .private/device.json')
    ports = [p for p in list_ports.comports() if p.device == PORT]
    require(len(ports)==1 and (ports[0].serial_number or '').lower()==MAC
            and (ports[0].vid,ports[0].pid)==(0x303a,0x1001),'Unexpected USB device')

def connect(wire):
    check_port()
    wire.dtr = wire.rts = False
    wire.port = PORT
    wire.open()
    chip=detect_chip(wire,connect_attempts=3)
    require(chip.CHIP_NAME=='ESP32-S3' and bytes(chip.read_mac()).hex(':')==MAC,'Wrong chip')
    sec=chip.get_security_info()
    require(not sec['parsed_flags']['SECURE_BOOT_EN'] and not sec['parsed_flags']['SECURE_DOWNLOAD_ENABLE']
            and not sec['flash_crypt_cnt'].bit_count()%2,'Unexpected security state')
    esp=chip.run_stub()
    require(detect_flash_size(esp)=='16MB','Flash size')
    esp.flash_set_parameters(SIZE)
    esp.change_baud(460800)
    return esp

if __name__=='__main__':
    os.umask(0o077)
    out=pathlib.Path('.private')/datetime.datetime.now(datetime.timezone.utc).strftime('factory-%Y%m%dT%H%M%SZ')
    out.mkdir(parents=True)
    print(out,flush=True)
    with serial.Serial(port=None,timeout=10,write_timeout=10,exclusive=True) as wire:
        esp=connect(wire)
        try:
            for name in ['first.bin','second.bin']:
                raw=esp.read_flash(0,SIZE)
                require(len(raw)==SIZE,'Short read')
                (out/name).write_bytes(raw)
                require((out/name).read_bytes()==raw,'File verification failed')
                print(name,len(raw),flush=True)
            require((out/'first.bin').read_bytes()==raw,'Device reads differ')
            md5=esp.flash_md5sum(0,SIZE).lower()
            require(md5==hashlib.md5(raw).hexdigest(),'Device digest mismatch')
            data=dict(mac=MAC,port=PORT,bytes=SIZE,sha256=hashlib.sha256(raw).hexdigest(),device_md5=md5,verified_reads=2)
            (out/'verified.json').write_text(json.dumps(data,indent=2))
            print(data,flush=True)
        finally:
            HardReset(wire).reset()
