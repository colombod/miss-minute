"""One physical capture per condition, no controller decisions or uploads."""
import os,sys,time,json,subprocess
from pathlib import Path
sys.path.insert(0,'scripts')
from dsp_ab import open_badge,ping,run,require
from alignment import B,sha,labels
import numpy as np
class Player:
 def __init__(self,line,path):
  self.line=line;self.path=path;self.proc=None
 def __getattr__(self,key):return getattr(self.line,key)
 @property
 def timeout(self):return self.line.timeout
 @timeout.setter
 def timeout(self,v):self.line.timeout=v
 def readline(self):
  raw=self.line.readline()
  if raw.startswith(b'MMA1 FDPROFILE ') and self.path:
   require(self.proc is None,'Repeated capture')
   self.proc=subprocess.Popen(['/usr/bin/afplay',str(self.path)])
  return raw
 def finish(self):
  if self.path:require(self.proc is not None and self.proc.wait(timeout=12)==0,'External playback failed')
def series():
 os.umask(0o077)
 items=json.loads((B/'plan.json').read_text())
 assert len(items)==25
 with open_badge() as w:
  boot=ping(w)
  time.sleep(4)
  print('capture ready',boot.decode(),flush=True)
  if '--remaining' in sys.argv:
   require(labels(0)['valid'],'Unverified instrumentation')
   items=items[1:]
  for item in items:
   i=item['id']
   folder=B/str(i)
   output=subprocess.check_output(['system_profiler','SPAudioDataType'],text=True,timeout=12)
   ind=output.index('Default Output Device: Yes')
   require('MacBook Pro Speakers:' in output[max(0,ind-140):ind], 'Mac speaker route changed')
   if time.time()>float((B/'deadline').read_text())-720:raise RuntimeError('restore reserve')
   far=folder/'ref.pcm'
   external=folder/'near.wav'
   require(sha(far)==item['speaker'] and sha(external)==item['external'],'Fixture changed')
   for kind in ['control','mixed']:
    require(ping(w)==boot,'Reboot detected')
    dest=folder/(kind+'.pcm')
    with (folder/(kind+'.started')).open('x') as stamp:stamp.write(str(time.time()))
    proxy=Player(w,external if kind=='mixed' else None)
    print(i,kind,'start',time.time(),flush=True)
    try:record,data,_=run(proxy,'FDCAPTURE',np.fromfile(far,'<i2'))
    finally:
     if proxy.proc is not None and proxy.proc.poll() is None:proxy.proc.wait(timeout=12)
    proxy.finish()
    require(record['input_sha256']==item['speaker'] and data.shape==(192000,2),'Wrong source or sample count')
    with dest.open('xb') as f:f.write(data.tobytes())
    (folder/(kind+'.json')).write_text(json.dumps(record))
    print(i,kind,'captured',record['metrics']['FDLEVEL'],flush=True)
   if i==0:
    info=labels(0)
    print('synchronization',json.dumps(info),flush=True)
    require(min(e['peak'] for e in info['events'])>=10 and info['skew']<=20 and info['mixed']['peak']>=10,'Synchronization failed')
  require(ping(w)==boot,'Reboot after recording')
  (B/'complete').write_text(str(time.time()))
if __name__=='__main__':series()
