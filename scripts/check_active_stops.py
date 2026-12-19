"""Recompute both electrical stops from the saved trace without hardware."""
import json
from pathlib import Path
from statistics import median
from stop_evidence import reference_stop

evidence=Path(__file__).resolve().parents[1]/'contracts/evidence'
trial=json.loads((evidence/'wifi-active.json').read_text())
prior=json.loads((evidence/'wifi-pauses.json').read_text())
assert trial['image']==prior['image'] and trial['deployment']==prior['deployment']
windows=[p for p in trial['prompts'] if 'stop' in p]
assert len(windows)==len(trial['trace']['votes'])==len(trial['mutes'])==len(trial['cuts'])==2
for i,p in enumerate(windows):
    before=p['preDrive']
    assert len(before)==20 and before[-10:]==p['drive'][:10]
    ref=before+p['drive'][10:]
    origin=p['driveStartMs']-100
    assert p['mute']==trial['mutes'][i] and p['cut']==trial['cuts'][i]
    stop=reference_stop(ref,p['onset']-origin,p['mute']-origin,p['cut']-origin)
    if stop['transition'] is not None:stop['transition']+=origin
    assert stop==p['stop']
    vote=trial['trace']['votes'][i]
    print(i+1, 'limit',max(2,median(before)*.16),'drive at onset',ref[20],
          'before mute',ref[(p['mute']-origin)//10-1], 'vote sequence',vote['sequence'],stop)
    assert p['onset']<=vote['capture']<=vote['finished']<=p['mute']
    assert vote['sequence'] and vote['reply']
    assert stop['status']=='observed' and 0<=stop['upper']<300
assert all(trial['checks'].values()) and trial['passed']
