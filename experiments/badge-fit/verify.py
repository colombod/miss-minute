"""Audit the sealed results without running either neural network."""
import hashlib,json,statistics,sys
from pathlib import Path
E=Path('contracts/evidence')
B=Path('.private/badge-fit')
S=Path('experiments/badge-fit')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(n):return json.loads((E/(n+'.json')).read_text())
def main():
 if not __debug__:raise SystemExit('Run with assertions enabled')
 cap=load('badge-captures')
 fit=load('badge-fit')
 val=load('badge-validation')
 assert sha(S/'badge-gru.npz')==fit['sha']==val['sealed']['model']
 assert sha('experiments/paired-intent/adc-gru.npz')==fit['source']
 assert val['script']==sha(S/'validate.py')
 for path,h in fit['inputs'].items():
  if path.endswith('plan.json'):assert cap['plan']==h
  else:assert sha(S/Path(path).name)==h
 assert len(fit['losses'])==48 and fit['validPairs']==16
 assert [x['id'] for x in fit['training']]==list(range(1,17))
 assert [r['id'] for r in val['rows']]==list(range(17,25))
 assert len({x['digest'] for x in cap['captures']})==50
 assert all(x['frames']==400 and x['lost']==[0,0,0] and x['gaps']==0 and max(x['peak'])<32760 for x in cap['captures'])
 records={(x['id'],x['condition']):x for x in cap['captures']}
 valid=[]
 for v in fit['training']+val['rows']:
  for k,h in v['hashes'].items():
   assert records[(v['id'],k)]['digest']==h
  assert records[(v['id'],'control')]['source']==records[(v['id'],'mixed')]['source']
  ok=v['skew']<=20 and min(v[k]['peak'] for k in ['control','mixed'])>=10 and all(e['peak']>=10 and e['peak']>e['background'] and e['drive']>.1 for e in v['events'])
  assert ok==v['valid']
  if v['id']<17:assert ok;continue
  t=v['mixed']['decisions']
  ds=[next((p-e['onset'] for p in t if e['onset']<=p<e['onset']+2000),None) for e in v['events']]
  assert ds==v['delays']
  assert v['strict']==(ok and len(t)==2 and not v['control']['decisions'] and all(x is not None and x<300 for x in ds))
  if ok:valid.extend(ds)
 assert len(valid)==12 and sum(d<300 for d in valid)==8 and round(statistics.median(valid))==214
 assert sum(v['strict'] for v in val['rows'])==3 and not val['passed']
 assert sum(len(v['control']['decisions']) for v in val['rows'])==1
 print('Verified 50 captures, 16 training pairs, 8 held-out pairs, 3 strict passes. No promotion.')
 if '--private' in sys.argv:
  for (i,k),v in records.items():assert sha(B/str(i)/(k+'.pcm'))==v['digest']
  assert sha(B/'plan.json')==cap['plan']
  for key in ('','2'):
   def receipt(folder,prefix):
    return json.loads((B/(folder+key)/('upgrade-'+prefix+'-verified.json')).read_text())
   lab=receipt('lab','8c95302b57da')
   ret=receipt('return','8ba10a773baa')
   assert lab['prior']==ret['target'] and lab['target']==ret['prior']
   assert lab['before']==ret['before']
  assert 'prior app restored and ready, volume unchanged' in (B/'remaining.log').read_text()
  print('Raw capture digests and verified application restore receipts match.')
if __name__=='__main__':main()
