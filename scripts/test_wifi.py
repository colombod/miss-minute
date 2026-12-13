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
