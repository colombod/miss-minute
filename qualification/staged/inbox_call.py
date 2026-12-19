"""One physical replay trial. Invoke only after verified installation of inbox_fixture."""
import base64
import hashlib
import http.client
import json
from pathlib import Path
import re
import sys
import time
import uuid

import serial

sys.path.insert(0, 'scripts')
import backup
from duplex_lab import open_badge, ping
from gate_a import volume

HOST = 'miss-minute-gate-d.vercel.app'
GATE = Path('.private/gate-d')
CLIPS = [('reply2', 9010, '0bcda789b8d1f531400828f704d0d8910a594f7680aef91d0a30f1d9c0371e41'),
         ('reply7', 18471, '09ae43cda4d12b240349f74dd8bad9df162648c2f8a0c795f43d44a9fe75e685')]


def request(role='admin', method='GET', expected=200, *, fixture=False, **headers):
    c = http.client.HTTPSConnection(HOST, timeout=15)
    try:
        if role:
            headers['Authorization'] = 'Bearer ' + (GATE/role).read_text()
        path = '/api/fixture?key=asset-lines-0' if fixture else '/api/inbox'
        c.request(method, path, headers=headers)
        response = c.getresponse()
        body = response.read()
        if response.status != expected:
            raise RuntimeError(f'Inbox {method} returned {response.status}, expected {expected}')
        return body
    finally:
        c.close()


def queue(keys):
    q = json.loads(request())
    assert [(x['key'], x['text']) for x in q['items']] == list(zip(keys, [x[0] for x in CLIPS]))
    return q['closed']


def enqueue(job, clip):
    for status in (201, 409):
        request('admin', 'POST', status, **{'X-Job': job, 'X-Clip': clip})


def ready(w):
    boot = ping(w)
    assert volume(w) == 80
    for _ in range(25):
        w.write(b'PNET\n')
        if w.readline().strip() == b'MMA1 NET 1 1 0':
            return boot
        time.sleep(1)
    raise RuntimeError('Expected paired Wi-Fi and disarmed inbox')


def replay(w, boot, pause):
    token = (GATE/'device').read_bytes()
    cfg = json.loads((GATE/'public.json').read_text())
    assert re.fullmatch(rb'mma1\.miss-minute\.[a-f0-9]{32}\.[a-zA-Z0-9_-]{86}', token)
    assert token.split(b'.')[2].decode() == cfg['workspace']
    assert ping(w) == boot
    w.write(b'PINBOX %s %d\n%s\n' % (boot.split()[2], int(pause), token))
    w.timeout = 45
    assert w.readline().strip() == b'MMA1 ARMED 1'
    results = []
    for _, n, _ in CLIPS[:1 if pause else 2]:
        assert w.readline().strip() == b'MMA1 PLAYBACK %d' % n
        assert w.readline().strip() == b'MMA1 HEARD %d %d' % (int(not pause), n)
        results.append(dict(samples=n, completed=not pause))
        print('playback', results[-1], flush=True)
    assert ping(w) == boot and volume(w) == 80
    return results


def preflight():
    if not __debug__:
        raise RuntimeError('Assertions required')
    cfg = json.loads((GATE/'public.json').read_text())
    assert cfg['expires'] > (time.time()+350)*1000
    assert hashlib.sha256((GATE/'admin').read_bytes()).hexdigest() == cfg['adminHash']
    token = (GATE/'device').read_bytes()
    assert re.fullmatch(rb'mma1\.miss-minute\.[a-f0-9]{32}\.[a-zA-Z0-9_-]{86}', token)
    assert token.split(b'.')[2].decode() == cfg['workspace']
    request(None, expected=401)
    request('foreign', expected=401)
    queue([])
    request('device', expected=204)
    data = json.loads(request(fixture=True))
    for key, samples, digest in CLIPS:
        pcm = base64.b64decode(data[key]['pcm'], validate=True)
        assert len(pcm) == samples*2 and hashlib.sha256(pcm).hexdigest() == digest
    print('Gate D accepted only the test workspace, empty inbox and both clips verified')


def run(folder):
    if not __debug__:
        raise RuntimeError('Assertions required')
    assert folder.is_dir() and not (folder/'started').exists()
    preflight()
    jobs = [str(uuid.uuid4()), str(uuid.uuid4())]
    initial = queue([])
    request('device', expected=204)
    with open_badge() as w:
        first = ready(w)
        with (folder/'started').open('x') as out:
            json.dump(jobs, out)
        enqueue(jobs[0], CLIPS[0][0])
        audio = request('device')
        assert len(audio) == 2*CLIPS[0][1] and hashlib.sha256(audio).hexdigest() == CLIPS[0][2]
        events = replay(w, first, True)
        assert queue(jobs[:1]) == initial
    with serial.Serial(port=None, timeout=10, write_timeout=10, exclusive=True) as wire:
        backup.connect(wire)
        try:
            enqueue(jobs[1], CLIPS[1][0])
            request('device', 'POST', 409, **{'X-Minute-Ack': jobs[1]})
            assert queue(jobs) == initial
            print('Interrupted job retained, second queued offline, invalid ACK rejected', flush=True)
        finally:
            backup.HardReset(wire).reset()
    time.sleep(15)
    with open_badge() as w:
        second = ready(w)
        assert first != second
        events.extend(replay(w, second, False))
        for _ in range(12):
            if not json.loads(request())['items']:
                break
            time.sleep(1)
        assert queue([]) == (initial+jobs)[-128:]
        request('device', expected=204)
        assert ping(w) == second and volume(w) == 80
    report = dict(boot_changed=True, stable_within_each_boot=True, volume=80,
                  queue_depths=[0, 1, 2, 0], playback=events, duplicate_enqueues=[409, 409],
                  out_of_order_ack=409, ordered_closures=2, final_device_get=204,
                  fixture_sha256=[x[2] for x in CLIPS])
    (folder/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print('Two jobs acknowledged in order on the second boot, inbox empty')


if __name__ == '__main__':
    if sys.argv[1:] == ['--check']:
        preflight()
        sys.exit(0)
    if len(sys.argv) != 3 or sys.argv[1] != '--once':
        raise SystemExit('Requires --check or --once PRIVATE_EVIDENCE_DIRECTORY')
    run(Path(sys.argv[2]))
