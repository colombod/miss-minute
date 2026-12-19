"""Issue one expiring MCP Authorization header on the offline pairing Mac."""
import argparse
from base64 import urlsafe_b64decode, urlsafe_b64encode
from pathlib import Path
import os
import re
import time
from cryptography.hazmat.primitives.serialization import load_pem_private_key


def issue(private, source, agent, days):
    key = load_pem_private_key((private / 'relay.pem').read_bytes(), password=None)
    data, sig = source.read_text().strip().rsplit('.', 1)
    if not re.fullmatch(r'mma1\.miss-minute\.[a-f0-9]{32}', data):
        raise ValueError('Expected paired workspace')
    key.public_key().verify(urlsafe_b64decode(sig + '=='), data.encode())
    if agent not in ('Wrath', 'Envy', 'Winry', 'Flask', 'profile') or not 1 <= days <= 30:
        raise ValueError('Invalid agent or lifetime')
    principal = data.split('.')[2]
    expiry = int(time.time()) + days * 86400
    body = f'mma1.profile.{principal}.{expiry}' if agent == 'profile' else f'mma1.events.{principal}.{agent}.{expiry}'
    return ('Bearer ' if agent != 'profile' else '') + body + '.' + urlsafe_b64encode(key.sign(body.encode())).decode().rstrip('=')


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent')
    parser.add_argument('workspace_token', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--days', type=int, default=7)
    args = parser.parse_args()
    header = issue(args.workspace_token.resolve().parent, args.workspace_token, args.agent, args.days)
    with args.output.open('x') as out:
        out.write(header)
