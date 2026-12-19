"""Integrity checks only. Do not extract speech features or decisions here."""
import json,sys,hashlib
from pathlib import Path
from alignment import B,sha
def main():
 plan=json.loads((B/'plan.json').read_text())
 assert len(plan)==25 and [x['split'] for x in plan]==['sync']+16*['fit']+8*['test']
 assert len({x['far'] for x in plan})==25 and len({n for x in plan for n in x['near']})==50
 sources=json.loads((B/'sources.json').read_text())
 mapping=json.loads(Path('.private/paired-intent/test/mapping.json').read_text())
 id_of=lambda x:Path(x).name.split('_')[0]
 assert len(set(map(id_of,sources+[mapping[f'{i}-far-mic.wav'] for i in range(25)])))==75
 records=[]
 for x in plan:
  i=x['id']
  d=B/str(i)
  assert sha(d/'near.wav')==x['external'] and sha(d/'ref.pcm')==x['speaker']
  for lane in ['control','mixed']:
   capture=d/(lane+'.pcm')
   log=json.loads((d/(lane+'.json')).read_text())
   m=log['metrics']
   assert log['input_sha256']==x['speaker'] and log['command']=='FDCAPTURE'
   assert log['frames']==400 and capture.stat().st_size==768000
   assert m['FDLOSS']==[0,0,0] and m['FDAFE'][1]==0 and max(m['FDLEVEL'][:2])<32760
   assert m['FDRUN'][0]>=800 and m['FDRUN'][1]>=398
   records.append(dict(id=i,split=x['split'],condition=lane,digest=sha(capture),frames=log['frames'],
                       source=x['speaker'],peak=m['FDLEVEL'][:2],received=m['FDRUN'][0],submitted=m['FDRUN'][1],
                       lost=m['FDLOSS'],gaps=m['FDAFE'][1]))
 assert (B/'complete').is_file() and len(set(v['digest'] for v in records))==50
 result=dict(plan=sha(B/'plan.json'),captures=records,sources=sha(B/'sources.json'),clockHz=24000,
             durationSeconds=400,recordingChannels=['mean microphone','electrical reference'])
 with Path('contracts/evidence/badge-captures.json').open('x') as out:json.dump(result,out,indent=2)
 print(len(records),'intact captures, distinct IDs, 400 seconds, no losses or gaps')
if __name__=='__main__':main()
