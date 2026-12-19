"""One held-out score. Calibrate no parameters from test inputs."""
from alignment import B,sha,labels,read
import ctypes as ct,numpy as np,json,time
from pathlib import Path
import sys
sys.path.insert(0,'experiments/paired-intent')
from score import outputs,score,cfg
E=Path('contracts/evidence')
def main():
 sealed=json.loads((B/'sealed.json').read_text())
 assert sealed['model']==sha('experiments/badge-fit/badge-gru.npz')==json.loads((E/'badge-fit.json').read_text())['sha']
 assert sealed['library']==sha(B/'frozen.dylib')
 fn=ct.CDLL(str(B/'frozen.dylib')).scores
 fn.argtypes=[ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_void_p];fn.restype=None
 api=(fn,cfg()[1])
 report=dict(sealed=sealed,script=sha(__file__),rows=[],passed=False)
 with (B/'validation.lock').open('x') as log:
  print(time.time(),file=log,flush=True)
  for i in range(17,25):
   row=labels(i)
   for kind in ['control','mixed']:
    raw=read(i,kind)
    row[kind]['decisions']=outputs(api,raw[:,0],raw[:,1])
   starts=[e['onset'] for e in row['events']]
   outcome=score(row['mixed']['decisions'],row['control']['decisions'],starts)
   outcome['strict']=row['valid'] and outcome['strict']
   row.update(outcome)
   report['rows'].append(row)
   print(json.dumps(row),file=log,flush=True)
   print(i,row['valid'],row['strict'],row['delays'],row['control']['decisions'],row['extra'])
 report['passed']=all(v['strict'] for v in report['rows'])
 with (E/'badge-validation.json').open('x') as out:json.dump(report,out,indent=2)
if __name__=='__main__':main()
