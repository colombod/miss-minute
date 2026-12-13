"""Issue a new per-workspace credential. Do not copy the signing key to a badge."""
import argparse, base64, json, os, re, secrets
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
root=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('name',help='local pairing name')
    parser.add_argument('--initialize',action='store_true',help='Create a new issuer on a fresh checkout and export its public key for a new deployment')
    args=parser.parse_args()
    if not re.fullmatch('[a-z0-9-]{1,36}',args.name):parser.error('Invalid pairing name')
    os.umask(0o077)
    private=root/'.private'
    private.mkdir(exist_ok=True)
    file=private/'relay.pem'
    if args.initialize:
        new=Ed25519PrivateKey.generate()
        with file.open('xb') as f:f.write(new.private_bytes(serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
        pem=new.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
        (root/'backend/lib/paired.ts').write_text('export const publicKey='+json.dumps(pem.decode())+'\n')
    key=serialization.load_pem_private_key(file.read_bytes(),password=None)
    data='mma1.miss-minute.'+secrets.token_hex(16)
    sig=base64.urlsafe_b64encode(key.sign(data.encode())).decode().rstrip('=')
    with (private/(args.name+'.token')).open('x') as out:out.write(data+'.'+sig+'\n')
if __name__=='__main__':main()
