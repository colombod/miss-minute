"""One USB badge. Only a physical long press can start the microphone."""
import argparse
from duplex import Echo
import os
import re
import select
import struct
import subprocess
import sys
import time
import zlib
from relay import open_badge,BASE

SAMPLES=480
BLOCK=SAMPLES*2
SILENCE=bytes(BLOCK)
def pack(seq,reply):
    return struct.pack('<II',seq,zlib.crc32(reply))+reply

def connect(uart):
    time.sleep(2.6)
    uart.reset_input_buffer()
    deadline=time.monotonic()+12
    next_ping=0
    while time.monotonic()<deadline:
        if time.monotonic()>=next_ping:
            uart.write(b'PING\n')
            next_ping=time.monotonic()+1.5
        line=uart.read_until(b'\n',256).strip()
        if re.fullmatch(rb'MMA1 READY [0-9a-f]{8} 1',line):
            print(line.decode(),flush=True)
            return
    raise RuntimeError('Badge did not respond')

def stream(uart,diagnostic,fixture=None):
    echo=Echo()
    proc=None
    reference=SILENCE
    count=0
    start=time.monotonic()
    try:
        if not diagnostic or fixture:
            proc=subprocess.Popen(['node',str(BASE/'live/session.mjs')]+(['--test'] if diagnostic else []),
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0,
                env={'PATH':os.environ['PATH'],'HOME':os.environ['HOME']})
            if not select.select([proc.stdout],[],[],2)[0] or proc.stdout.read(1)!=b'R':
                raise RuntimeError('Live agent startup')
        uart.write(b'BEGIN\n')
        uart.timeout=1
        while True:
            line=uart.read_until(b'\n',128).strip()
            if line.startswith(b'MMA1 CLOSED '):
                print(line.decode(),round(time.monotonic()-start,2),'seconds',flush=True)
                if not line.endswith(b' 1'):raise RuntimeError('Audio transport')
                return
            m=re.fullmatch(rb'MMA1 FRAME ([0-9a-f]{8}) ([01]) ([0-9a-f]{8})',line)
            if not m or int(m[1],16)!=count:raise RuntimeError('Frame sequence at '+str(count))
            data=uart.read(BLOCK)
            if len(data)!=BLOCK or zlib.crc32(data)!=int(m[3],16):raise RuntimeError('Frame CRC')
            # The metered gateway owns echo cancellation and its fixed lead.
            mic=echo.frame(data,reference) if diagnostic else data
            if diagnostic and data!=reference:raise RuntimeError('DAC loopback mismatch')
            if proc:
                if fixture:mic=fixture(count,reference)
                proc.stdin.write(bytes([int(m[2])])+mic)
                if not select.select([proc.stdout],[],[],.7)[0]:raise RuntimeError('Audio agent stalled')
                reply=proc.stdout.read(1+BLOCK)
                if len(reply)!=1+BLOCK:raise RuntimeError('Agent disconnected')
                if fixture and fixture.done:reply=bytes([4])+SILENCE
            else:
                reply=bytes([4 if count>=249 else 2])+SILENCE
            uart.write(pack(count,reply))
            reference=reply[1:]
            count+=1
    finally:
        uart.timeout=.6
        echo.close()
        if proc:
            proc.stdin.close()
            try:proc.wait(timeout=3)
            except subprocess.TimeoutExpired:proc.terminate()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='Silent link test with ADC off')
    args=parser.parse_args()
    echo=Echo()
    echo.close()
    with open_badge() as uart:
        connect(uart)
        if args.check:
            uart.write(b'PLOOP\n')
        else:
            uart.write(b'PLIVE\n')
            if uart.read_until(b'\n',96).strip()!=b'MMA1 LIVE 1':raise RuntimeError('Missing live support')
            print('Hold to begin. Tap while speaking to interrupt, tap while listening to end.',flush=True)
        while True:
            line=uart.read_until(b'\n',120).strip()
            if re.fullmatch(rb'MMA1 STREAM [0-9a-f]{8} [01]',line):
                test=line.endswith(b' 1')
                if args.check!=test:raise RuntimeError('Unexpected mode')
                try:stream(uart,test)
                except (RuntimeError,BrokenPipeError) as exc:
                    if args.check:raise
                    print('Link reset:',str(exc),flush=True)
                    time.sleep(1.1)
                    uart.reset_input_buffer()
                if test:return
            elif args.check:raise RuntimeError('Missing loopback acknowledgment')

if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:pass
