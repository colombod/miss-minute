import os,sys,runpy,tempfile,shutil,io,json
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(1,'scripts')
import gate_d as g
import scoped_wifi_trial as w
import numpy as np
B=Path(__file__).parent
rows=np.zeros(5400,dtype=g.dtype)
for at,seq in [(625,551),(1699,1625)]:rows['played'][at]=seq
stream=b''.join(b'MMA1 DDATA %d\n'%(i+3)+rows[i:i+3].tobytes() for i in range(0,len(rows),3))
port=io.BytesIO(stream+b'MMA1 DCOUNTS 5400 2 0\nMMA1 DEND 1 11\n')
port.write=Mock()
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp)/'trial.py'
 shutil.copyfile(B/'trial.py',t)
 boot=b'X X b'
 with patch.object(w,'audio'),patch.object(g,'open_badge',return_value=port),patch.object(g,'ready',return_value=boot),patch.object(g,'ping',return_value=boot),patch.object(g,'volume',return_value=80),patch.object(g,'result',side_effect=lambda r:{'run':r}),patch.object(g.subprocess,'Popen') as mock:
  mock.return_value.wait.return_value=0
  runpy.run_path(str(t))
  assert [Path(x.args[0][-1]).stem for x in mock.call_args_list]==['ask1','ask2','ask4','ask5','ask6']
  m=json.loads((t.parent/'metrics.json').read_text())
  assert [v['sequence'] for v in m['triggers'].values()]==[551,1625]
  assert np.load(t.parent/'rows.npz')['rows'].shape==(5400,)
print('Five prompts, two markers, 5400 USB rows passed offline')
