"""Install one selected Mac Wi-Fi profile on the USB-bound, already paired badge."""
import argparse
import hmac
import os
import re
import stat
import subprocess
import time
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from relay import BASE, credential, open_badge

def env_password(path=BASE/'.env',name='WIFI_PASSWORD'):
    """Read one literal assignment. Never source the file or expand variables."""
    if not re.fullmatch(r'[A-Z][A-Z0-9_]*_PASSWORD',name):
        raise ValueError('Expected a Wi-Fi password variable ending in _PASSWORD')
    assignment=re.compile(rb'^[ \t]*(?:export[ \t]+)?'+name.encode()+rb'[ \t]*=(.*)')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        info=os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode & 0o077:
            raise RuntimeError('Expected an owner-only .env file')
        entries=[m[1].strip() for line in f if (m:=assignment.match(line))]
    if len(entries)!=1:
        raise ValueError('Expected exactly one matching password in .env')
    value=entries[0]
    if value[:1] in (b'"',b"'"):
        if len(value)<2 or value[-1:]!=value[:1]:
            raise ValueError('Check password quoting')
        value=value[1:-1]
    if not value:raise ValueError('Wi-Fi password is empty')
    return value

def keychain_password(ssid):
    print('Requesting this one password from Keychain.',flush=True)
    result=subprocess.run(['/usr/bin/security','find-generic-password','-D','AirPort network password',
                           '-a',ssid.decode(),'-w'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=100)
    if result.returncode:raise RuntimeError('Keychain access unavailable')
    return result.stdout.removesuffix(b'\n')

def encrypt(token,proof,ssid,password,save_only=False):
    iv=proof[:12]
    if len(proof)!=44 or not hmac.compare_digest(proof[12:],hmac.digest(token,iv,'sha256')):
        raise ValueError('Pairing verification failed')
    if not 8<=len(password)<=63 or b'\x00' in password:
        raise ValueError('Unsupported Wi-Fi password length')
    context=b'miss-minute/usb-save/v1' if save_only else b'miss-minute/usb-wifi/v1'
    key=hmac.digest(token,context,'sha256')
    return AESGCM(key).encrypt(iv,password.ljust(64,b'\0'),ssid)

def provision(ssid,from_env=False,env_key=None,save_only=False):
    if not 1<=len(ssid)<=32 or min(ssid)<32:
        raise ValueError('Unsupported network name')
    token=credential().encode('ascii')
    with open_badge() as port:
        def command(value):
            port.write(b'P'+value+b'\n')
            return port.read_until(b'\n',100).strip()
        from live import connect
        connect(port)
        port.timeout=10
        if command((b'KEEP ' if save_only else b'JOIN ')+ssid)!=b'MMA1 PROOF':
            if save_only:raise RuntimeError('Cannot add this network. Check available slots or use Phone setup to edit a saved network.')
            raise RuntimeError('Badge did not find the requested secured 2.4 GHz network or is busy')
        proof=port.read(44)
        if len(proof)!=44 or not hmac.compare_digest(proof[12:],hmac.digest(token,proof[:12],'sha256')):
            raise RuntimeError('Badge proof failed')
        print('Badge proof verified.' if save_only else 'Paired badge found the network.',flush=True)
        sealed=encrypt(token,proof,ssid,env_password(name=env_key or 'WIFI_PASSWORD')
                       if from_env or env_key else keychain_password(ssid),save_only)
        port.write(b'PWIFI\n'+sealed)
        if port.read_until(b'\n',100).strip()!=b'MMA1 WIFI 1':
            raise RuntimeError('Profile rejected')
        if save_only:
            result=re.fullmatch(rb'MMA1 KNOWN 1 ([1-6])',command(b'KNOWN '+ssid))
            if not result:raise RuntimeError('Network storage unconfirmed')
            print('Network saved for later. Total profiles:',int(result[1]))
            return
        for _ in range(32):
            time.sleep(1)
            saved=command(b'SAVED')
            if saved==b'MMA1 SAVED 2':raise RuntimeError('Profile not saved or Wi-Fi join failed')
            if saved==b'MMA1 SAVED 1' and command(b'NET')==b'MMA1 NET 1 1 1':
                print('Profile saved. Wi-Fi joined, clock ready and live mode selected.',flush=True)
                port.timeout=20
                if command(b'CHECK')!=b'MMA1 CHECK 100 1':raise RuntimeError('Silent gateway check failed')
                print('Vercel streaming check passed. Microphones remained off.')
                return
        raise RuntimeError('No confirmation of saved Wi-Fi and clock sync')

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('ssid')
    source=args.add_mutually_exclusive_group()
    source.add_argument('--env-key',help='Use this named *_PASSWORD field from the project .env')
    args.add_argument('--save-only',action='store_true',help='Add a new network without needing it in range')
    source.add_argument('--from-env',action='store_true',help='Use WIFI_PASSWORD from the private project .env')
    options=args.parse_args()
    try:provision(options.ssid.encode(),options.from_env,options.env_key,options.save_only)
    except (ValueError,RuntimeError) as exc:raise SystemExit(str(exc)) from None
    except Exception as exc:raise SystemExit(type(exc).__name__) from None
