"""Synthetic USB provisioning vectors. Never open Keychain or the badge."""
import hmac
import unittest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
from mac_wifi import encrypt

class Wifi(unittest.TestCase):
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
