"""Recompute the continuous speech test from derived evidence, without the device."""
from pathlib import Path
import json
from statistics import median
from stop_evidence import reference_stop

folder=Path(__file__).resolve().parents[1]/'contracts/evidence'
import sys,hashlib
if sys.argv[1:] in (['history'],['timed']):
    trial=json.loads((folder/f'wifi-{sys.argv[1]}.json').read_text())
    stage=folder.parents[1]/'.private/history-wifi'
    assert trial['image']==hashlib.sha256((stage/'history-sim/build-gate-d/miss-minute-agent.bin').read_bytes()).hexdigest()
    assert trial['trace']['sha256']==hashlib.sha256((stage.parent/(sys.argv[1]+'-wifi')/'trace.json').read_bytes()).hexdigest()
else:
    assert not sys.argv[1:]
    trial=json.loads((folder/'wifi-flow.json').read_text())
    assert trial['image']==json.loads((folder/'wifi-active.json').read_text())['image']
assert trial['run'].startswith('flow-')
windows=[p for p in trial['prompts'] if 'stop' in p]
assert len(windows)==len(trial['trace']['votes'])==len(trial['mutes'])==len(trial['cuts'])==2
for i,p in enumerate(windows):
    a=p['passage']
    assert a['sourceFrame']==[65,414][i]
    assert a['start']==[300,1374][i]
    assert a['correlation']>=.7
    assert abs(a['sourceBin']-2*(a['txSequence']-1-a['start']))<=10
    assert 300<=a['remainingLowerMs']==(900-a['sourceBin']-1)*10
    assert len(a['expectedRms'])==31 and min(a['expectedRms'])==a['minRmsNext310ms']>65
    before=p['preDrive']
    assert len(before)==20 and before==a['preDrive500ms'][-20:] and before[-10:]==p['drive'][:10]
    ref=before+p['drive'][10:]
    origin=p['driveStartMs']-100
    assert p['mute']==trial['mutes'][i] and p['cut']==trial['cuts'][i]
    stop=reference_stop(ref,p['onset']-origin,p['mute']-origin,p['cut']-origin)
    if stop['transition'] is not None:stop['transition']+=origin
    assert stop==p['stop']
    vote=trial['trace']['votes'][i]
    print(i+1, 'remaining ms',a['remainingLowerMs'],'limit',max(2,median(before)*.16),
          'drive at onset',ref[20],'before mute',ref[(p['mute']-origin)//10-1],stop)
    assert p['onset']<=vote['capture']<=vote['finished']<=p['mute']
    assert vote['sequence'] and vote['reply']
    assert stop['status']=='observed' and 0<=stop['upper']<300
assert all(trial['checks'].values()) and trial['passed']
