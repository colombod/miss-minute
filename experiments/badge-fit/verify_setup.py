"""Integrity checks before a finite offline physical recording run."""
from pathlib import Path
import numpy as np,json
from alignment import near,match,B,sha
def main():
 plan=json.loads((B/'plan.json').read_text())
 assert len(plan)==25 and len({p['far'] for p in plan})==25
 assert len({n for p in plan for n in p['near']})==50
 assert [p['split'] for p in plan]==['sync']+16*['fit']+8*['test']
 for i,p in enumerate(plan):
  assert i==p['id']
  src=B/str(i)
  assert sha(src/'ref.pcm')==p['speaker'] and sha(src/'near.wav')==p['external']
  x=near(i)
  assert len(x)==192000 and max(abs(x))<=3200
  for s in [36000,122400]:
   clip=x[s:s+36000]
   trace=match(x[s-24000:s+60000],clip)
   assert trace.argmax()==24000 and trace.max()>10
 print('50 distinct external excerpts, 25 distinct playback files, clocks and hashes verified')
if __name__=='__main__':main()
