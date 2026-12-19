"""Cross-check pairing-Mac output against the two gateway verifiers, offline."""
from base64 import urlsafe_b64encode
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from issue import issue


def check():
    with TemporaryDirectory() as temp:
        path = Path(temp)
        issuer = Ed25519PrivateKey.generate()
        (path/'relay.pem').write_bytes(issuer.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        pem = issuer.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        source = path/'synthetic.token'
        msg = 'mma1.miss-minute.' + '1'*32
        source.write_text(msg + '.' + urlsafe_b64encode(issuer.sign(msg.encode())).decode().rstrip('='))
        for name in ('Flask', 'Envy', 'Wrath', 'Winry'):
            grants = [pem, name, issue(path, source, name, 1), issue(path, source, 'profile', 1)]
            subprocess.run(['node', '--input-type=module', '-e', """
              import {readFileSync} from 'node:fs'
              import assert from 'node:assert/strict'
              import {sender,names} from './lib/events.ts'
              import {profilePrincipal,workspace} from './lib/access.ts'
              const [pem,name,event,credential]=JSON.parse(readFileSync(0,'utf8'))
              const grant='Bearer '+credential
              assert.equal(profilePrincipal(grant,pem),'1'.repeat(32))
              assert.deepEqual(sender(event,pem,names),{workspace:'1'.repeat(32),agent:name})
              assert.equal(sender(grant,pem,names),undefined)
              assert.equal(profilePrincipal(event,pem),null)
              for(const value of [grant,event]) assert.equal(workspace(value,pem),null)
            """], input=json.dumps(grants), text=True, cwd=Path(__file__).resolve().parents[1]/'backend', check=True)
    print('Synthetic event and profile credentials matched their gateway scopes')


if __name__ == '__main__':
    check()
