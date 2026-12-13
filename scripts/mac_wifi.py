"""Install one selected Mac Wi-Fi profile on the USB-bound, already paired badge."""
import argparse
import hmac
import subprocess
import time
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from relay import credential, open_badge

def encrypt(token,proof,ssid,password):
    iv=proof[:12]
    if len(proof)!=44 or not hmac.compare_digest(proof[12:],hmac.digest(token,iv,'sha256')):
        raise ValueError('Pairing verification failed')
    if not 8<=len(password)<=63 or b'\x00' in password:
        raise ValueError('Unsupported Wi-Fi password length')
    key=hmac.digest(token,b'miss-minute/usb-wifi/v1','sha256')
    return AESGCM(key).encrypt(iv,password.ljust(64,b'\0'),ssid)

def provision(ssid):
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
        if command(b'JOIN '+ssid)!=b'MMA1 PROOF':
            raise RuntimeError('Badge did not find the requested secured 2.4 GHz network or is busy')
        proof=port.read(44)
        if len(proof)!=44 or not hmac.compare_digest(proof[12:],hmac.digest(token,proof[:12],'sha256')):
            raise RuntimeError('Badge proof failed')
        print('Paired badge found the network. Requesting this one password from Keychain.',flush=True)
        result=subprocess.run(['/usr/bin/security','find-generic-password','-D','AirPort network password',
                               '-a',ssid.decode(),'-w'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=100)
        if result.returncode:
            raise RuntimeError('Keychain access unavailable')
        sealed=encrypt(token,proof,ssid,result.stdout.removesuffix(b'\n'))
        del result
        port.write(b'PWIFI\n'+sealed)
        if port.read_until(b'\n',100).strip()!=b'MMA1 WIFI 1':
            raise RuntimeError('Profile rejected')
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
    try:provision(args.parse_args().ssid.encode())
    except (ValueError,RuntimeError) as exc:raise SystemExit(str(exc)) from None
    except Exception as exc:raise SystemExit(type(exc).__name__) from None
