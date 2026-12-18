"""Offline serial replay of the passage scheduling failure. No audio or hardware."""
from unittest.mock import patch,Mock
import io
import numpy as np
import gate_d as g

def test(markers,timed=False):
    rows=np.zeros(2400,dtype=g.dtype)
    for i,seq in markers:rows['played'][i]=seq
    stream=b''.join(b'MMA1 DDATA %d\n'%(i+3)+rows[i:i+3].tobytes() for i in range(0,len(rows),3))
    wire=io.BytesIO(stream+b'MMA1 DCOUNTS 2400 2 0\nMMA1 DEND 1 11\n')
    wire.write=Mock()
    triggers={}
    with patch.object(g,'ping',return_value=b'X X b'),patch.object(g,'volume',return_value=80),patch.object(g.subprocess,'Popen') as mock:
        mock.return_value.wait.return_value=0
        g.collect(wire,b'X X b','flow-12345678',2400,80,
                  {i:(0,'fake') for i in [2400,12360,23880,33840,40500]},[],triggers,timed=timed)
        assert mock.call_count==3+len(triggers)
    if timed:return triggers
    return [t['sequence'] for t in triggers.values()]

assert test([(380,302),(1449,1375),(2233,2206)])==[]
assert test([(632,617),(1706,1691)])==[617,1691]
print('Missed markers cannot launch prompts on later replies')

# Replay the prior run's 1.5 s playout lag from its full TX trace.
import json
from pathlib import Path
previous=json.loads(Path('contracts/evidence/wifi-history.json').read_text())
trace=json.loads(Path('.private/history-wifi/trace.json').read_text())
markers=[(i,r[3]) for i,r in enumerate(trace)]
for at in [12360,33840]:
    assert previous['triggers'][str(at)]['launchMs']>at+1400
assert test(markers,True)=={12360:dict(anchorMs=12360,launchMs=12360,sequence=542),
                            33840:dict(anchorMs=33840,launchMs=33840,sequence=1616)}
assert test([(617,1375),(691,617),(1691,0),(1765,1691)],True)=={}
print('Fixed-clock launches verified with previous lag, wrong passage and late markers')
