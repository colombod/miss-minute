"""Cross-check the published, sanitized run records. No device or network access."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import wave

ROOT = Path(__file__).resolve().parents[1] / 'results' / 'constellation'
RELEASE = '73f9ef0c224987506a337dbde831597834e4a5a320a639081e4c999f23ad6a77'


def read(name):
    return json.loads((ROOT / (name + '.json')).read_text())


def verify():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    agents = read('agents')
    turns = read('transactions')
    device = read('device')
    stamps = [datetime.fromisoformat(x['utc']) for x in device]
    assert stamps == sorted(stamps)
    obs = agents['registered_test']
    session = agents['replay']['profile']['session_sha256']
    assert all(r['session_sha256'] == session for r in obs.values())
    assert obs['reload']['status'] == 'needs_review'
    assert obs['resumed_read']['status'] == 'idle'
    assert 'silver maple' in obs['save']['messages'][-1]['text'].lower()
    assert obs['resumed_read']['messages'][-1]['text'] == turns['profile']['assistant']
    assert 'silver maple' in turns['profile']['assistant'].lower()
    assert 'silver maple' not in turns['profile']['user'].lower()
    for scope in agents['replay'].values():
        assert scope['foreign_session'] == 'Unknown session' and scope['replayed_chunks'] >= 2

    events = agents['speaker']
    assert len({e['sessionHash'] for e in events}) == 1
    assert any(e['kind'] == 'notice' and e['result']['state'] == 'queued' for e in events)
    answers = [e for e in events if e['result']['state'] == 'answered']
    assert answers
    for result in answers:
        origin, = [e for e in events if e['keyHash'] == result['keyHash'] and e['method'] == 'minute_speak']
        assert result['method'] == 'minute_status' and origin['kind'] == 'question'
        assert result['agent'] == origin['agent'] == 'Envy'
        assert origin['result']['state'] == 'queued'
        assert origin['timestamp_ms'] < result['timestamp_ms']
        assert json.loads(result['agentText']) == result['result']
    answer = next(e['result'] for e in answers if e['result']['answer'] == 'Emerald Green')
    assert json.loads(turns['repeat']['content'][0]['text']) == answer
    assert turns['monitor'][-1]['result'] == answer
    assert all(row['result'] == {'state': 'played'} for row in turns['monitor'][:-1])
    assert turns['reply'][1]['user'].lower().rstrip('.') == 'confirm reply'
    assert 'Emerald Green' in turns['reply'][0]['assistant']
    assert turns['quiet']['muted'] == [204, 'queued'] and turns['quiet']['enabled'][0] == 200
    assert turns['quiet']['after_ack'] == 'played'
    rows = [r['event'] for r in device]
    assert 'MMA1 HEARD 1 1 0' in rows
    assert any(rows[i:i+2] == ['MMA1 HEARD 1 1 1','MMA1 POLL 0 1 1']
               and rows[i+2].startswith('MMA1 START ') and rows[i+2].endswith(' 1')
               and rows[i+3] == 'MMA1 CALL 1' for i in range(len(rows)-3))

    clips = read('audio')
    by_file = {item['file']: item for item in clips}
    required = {'theme.wav','notice.wav','question.wav','reply.wav','wrath.wav',
                'flask-draft.wav','offline-math.wav','flask-reply.wav'}
    assert required <= by_file.keys()
    for name, item in by_file.items():
        assert Path(name).name == name
        with wave.open(str(ROOT / name)) as sound:
            assert (sound.getnchannels(),sound.getframerate(),sound.getsampwidth()) == (1,24000,2)
            assert sound.getnframes() == item['samples'] > 0
            samples = sound.readframes(sound.getnframes())
        assert len(samples) == item['samples'] * 2 and any(samples)
        assert hashlib.sha256(samples).hexdigest() == item['pcm_sha256']
        assert any(r['utc'] == item['usb_read_utc'] and r['event'].endswith(item['pcm_sha256']) for r in device)
    jobs = read('handoffs')
    assert {job['agent'] for job in jobs} == {'Wrath','Flask'}
    assert len({job['id'] for job in jobs}) == len(jobs)
    for job in jobs:
        snapshots = job['observations']
        assert job['verified_peer'] and snapshots[-1]['phase'] == 'done'
        assert hashlib.sha256(snapshots[-1]['reply'].encode()).hexdigest() == job['reply_sha256']
        queued = [r['utc'] for r in snapshots if r['phase'] == 'queued']
        assert queued and queued[-1] < snapshots[-1]['utc']
        if job['agent'] == 'Flask':
            assert queued[0] < by_file['offline-math.wav']['usb_read_utc'] < queued[-1]
            assert snapshots[-1]['utc'] < by_file['flask-reply.wav']['usb_read_utc']
            boots = [r for r in device if r['event'].startswith('BOOT ')]
            before = max((r for r in boots if r['utc'] < queued[0]),key=lambda r:r['utc'])
            after = min((r for r in boots if r['utc'] > by_file['flask-reply.wav']['usb_read_utc']),key=lambda r:r['utc'])
            assert before['event'] == after['event']

    restorations = read('restoration')
    assert len(restorations) >= 3
    for trial in restorations:
        assert trial['preflight_bytes'] == 16 * 1024 * 1024
        assert trial['restored_app_sha256'] == RELEASE and trial['protected_ranges_match']
        assert trial['initial_sector_sha256'] == trial['restored_sector_sha256']
        assert trial['volume'] == 100 and trial['silent_authenticated_exchanges'] == 100
    print(f'Consistent records for {len(clips)} clips, {len(jobs)} handoffs, '
          f'{len(answers)} retrieved answers and {len(restorations)} restorations.')


if __name__ == '__main__':
    verify()
