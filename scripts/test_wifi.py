"""Synthetic USB provisioning vectors. Never open Keychain or the badge."""
import hmac
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
from mac_wifi import encrypt, env_password

class Wifi(unittest.TestCase):
    def test_literal_private_password(self):
        with TemporaryDirectory() as folder:
            path=Path(folder)/'.env'
            path.touch(mode=0o600)
            path.write_bytes(b'OTHER=unused\r\nWIFI_PASSWORD="  $HOME#=x  "\r\n')
            self.assertEqual(env_password(path),b'  $HOME#=x  ')
            path.chmod(0o644)
            with self.assertRaises(RuntimeError):env_password(path)
            path.chmod(0o600)
            for content in [b'OTHER=value', b'WIFI_PASSWORD=""', b'WIFI_PASSWORD="broken',
                            b'WIFI_PASSWORD=a\nWIFI_PASSWORD=b']:
                path.write_bytes(content)
                with self.assertRaises(ValueError):env_password(path)

    def test_offline_enrollment_is_separate(self):
        with TemporaryDirectory() as folder:
            path=Path(folder)/'.env'
            path.touch(mode=0o600)
            path.write_bytes(b'WIFI_PASSWORD=one-network\nHOTSPOT_PASSWORD="another#one"\n')
            self.assertEqual(env_password(path),b'one-network')
            self.assertEqual(env_password(path,'HOTSPOT_PASSWORD'),b'another#one')
            with self.assertRaises(ValueError):env_password(path,'TS_AUTHKEY')
            with self.assertRaises(ValueError):env_password(path,'NO_SUCH_PASSWORD')
        token=b'fixture'
        nonce=bytes(range(12))
        proof=nonce+hmac.digest(token,nonce,'sha256')
        data=encrypt(token,proof,b'guest',b'password',save_only=True)
        for purpose in (b'miss-minute/usb-wifi/v1',b'miss-minute/usb-save/v1'):
            cipher=AESGCM(hmac.digest(token,purpose,'sha256'))
            if b'save' in purpose:
                self.assertEqual(cipher.decrypt(nonce,data,b'guest'),b'password'.ljust(64,b'\0'))
            else:
                with self.assertRaises(InvalidTag):cipher.decrypt(nonce,data,b'guest')

    def test_badge_proof_and_network_binding(self):
        token=b'fixture'
        nonce=bytes(range(12))
        proof=nonce+hmac.digest(token,nonce,'sha256')
        with self.assertRaises(ValueError):
            encrypt(b'other',proof,b'guest',b'password')
        with self.assertRaises(ValueError):
            encrypt(token,proof,b'guest',b'short')
        frame=encrypt(token,proof,b'guest',b'password')
        self.assertEqual(len(frame),80)
        cipher=AESGCM(hmac.digest(token,b'miss-minute/usb-wifi/v1','sha256'))
        with self.assertRaises(InvalidTag):
            cipher.decrypt(nonce,frame,b'other')
        self.assertEqual(cipher.decrypt(nonce,frame,b'guest'),b'password'.ljust(64,b'\0'))
