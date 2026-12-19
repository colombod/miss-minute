"""Independent, offline lexical diagnostics. No words persisted to shared reports."""
from collections import Counter
import os,json,re,runpy,sys
from signal_io import D,R,S,load,pair,sha
from stream import Separator,pcm
import numpy as np
from pathlib import Path
out=Path('contracts/evidence')
def local():
    os.environ['HF_HUB_OFFLINE']='1'
    os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
    if (D/'asr-env.py').exists():return runpy.run_path(str(D/'asr-env.py'))['model']
    from faster_whisper import WhisperModel
    return WhisperModel('small',device='cpu',compute_type='int8',local_files_only=True,cpu_threads=4)
def words(model,x):
    segs,_=model.transcribe(np.asarray(x,dtype='f'),language='en',beam_size=1,temperature=0,condition_on_previous_text=False,word_timestamps=True)
    return re.findall(r"[a-z0-9]+", ' '.join(s.text for s in segs).lower())
def overlap(a,b):return sum((Counter(a)&Counter(b)).values())
def native():
    sealed=json.loads((out/'neural-overlap.json').read_text())
    for path,h in sealed['hashes'].items():assert sha(path)==h
    model=local()
    results=[]
    with Separator() as worker,(D/'native-asr-private.jsonl').open('x') as log:
        for i in range(32):
            mic,ref=pair(i,'double')
            n=len(mic)//512
            worker.start(n)
            clean=np.concatenate([worker.push(pcm(a),pcm(b)) for a,b in zip(mic[:n*512].reshape(n,512),ref[:n*512].reshape(n,512))])
            end=len(clean)-384
            ref_words=words(model,ref[end-10*S:end])
            direct=words(model,mic[end-10*S:end])
            retained=words(model,clean[-10*S:])
            print(json.dumps([i,ref_words,direct,retained]),file=log,flush=True)
            result=dict(id=i,reference=len(ref_words),mic=len(direct),clean=len(retained),
                        micReference=overlap(ref_words,direct),cleanReference=overlap(ref_words,retained),
                        nonReferenceShared=sum(((Counter(direct)-Counter(ref_words))&
                                                (Counter(retained)-Counter(ref_words))).values()))
            results.append(result)
            print(i,flush=True)
    with (out/'neural-words.json').open('x') as f:json.dump(results,f,indent=2);f.write('\n')
if __name__=='__main__':native()
