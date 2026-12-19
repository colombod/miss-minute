import re
def diagnose(wire,raw):
    wire.timeout=1.5
    buf=raw+wire.read(8192)
    kinds=['ESP-ROM','rst:','Guru Meditation','assert failed','Backtrace','Brownout','CORRUPT HEAP','stack overflow','Stack canary','LoadProhibited','StoreProhibited','LoadStoreAlignment','Interrupt wdt','task_wdt','abort()','MMA1 SAMPLE','MMA1 METEREND','MMA1 READY']
    print('failure',len(buf),[k for k in kinds if k.encode() in buf],flush=True)
    for line in buf.splitlines():
        if line.startswith((b'Backtrace:',b'PC ',b'EXCCAUSE',b'EXCVADDR',b'abort()')):
            print('diagnostic',re.findall(rb'0x[0-9a-f]{8}',line)[:30],flush=True)
