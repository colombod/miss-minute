import sys,os,json,tempfile,secrets
from pathlib import Path
sys.path.insert(1,'scripts')
import gate_d as g
import scoped_wifi_trial as w
import numpy as np
B=Path(__file__).parent
run='recover-'+secrets.token_hex(4)
w.audio()
trace=[];triggers={}
with tempfile.TemporaryDirectory() as tmp,g.open_badge() as port:
 s=g.c.Session(Path('.private/gate-c-voice'),Path(tmp),physical=False)
 plan={t:s.plan[t] for t in (2400,12360,23880,33840)}
 plan[42000]=s.plan[g.c.STARTS[5]]
 boot=g.ready(port)
 with (B/'series.started').open('x') as out:out.write(run)
 print('WiFi ready',run,flush=True)
 rows,m,rtt=g.collect(port,boot,run,5400,80,plan,trace,triggers)
(B/'trace.json').write_text(json.dumps(trace))
np.savez(B/'rows.npz',rows=rows)
d={'run':run,'triggers':triggers,'metrics':{k.decode():v for k,v in m.items()}}
(B/'metrics.json').write_text(json.dumps(d))
data=g.result(run)
(B/'server.json').write_text(json.dumps(data))
