"""One fixed seed partition of Speech Commands v2. Excludes test speakers."""
import tarfile, io, hashlib, wave, json
from pathlib import Path
import numpy as np
P=Path('.private/paired-intent')
SHA='af14739ee7dc311471de98f5f9d2c9191b18aedfe957f4a6ff791c709868ff58'
def speaker(name):return Path(name).name.split('_nohash')[0]
def order(name):return hashlib.sha256(('4117/'+name).encode()).hexdigest()
def main():
    archive=P/'training.tar.gz'
    with archive.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==SHA
    files=[]
    excluded=set()
    with tarfile.open(archive,mode='r|gz') as tf:
        for x in tf:
            if x.name.split('/')[-1] in ('validation_list.txt','testing_list.txt'):
                excluded.update(speaker(line) for line in tf.extractfile(x).read().decode().splitlines())
            if '_nohash_' in x.name and x.name.endswith('.wav'):files.append(x.name)
    assert excluded and len(files)>100000
    chosen=sorted((n for n in files if speaker(n) not in excluded),key=order)[:8192]
    assert len({Path(n).parent.name for n in chosen})==35
    mapping={n:i for i,n in enumerate(chosen)}
    audio=np.zeros((len(chosen),16000),'<i2')
    with tarfile.open(archive,mode='r|gz') as tf:
        for x in tf:
            if x.name not in mapping:continue
            with wave.open(io.BytesIO(tf.extractfile(x).read())) as f:
                assert f.getframerate()==16000 and f.getsampwidth()==2 and f.getnchannels()==1
                y=np.frombuffer(f.readframes(f.getnframes()),'<i2')
                audio[mapping[x.name],:len(y)]=y
    assert (np.max(np.abs(audio.astype(float)),axis=1)>0).all()
    np.save(P/'train.npy',audio)
    (P/'train.json').write_text(json.dumps(chosen))
    print(len(chosen),'clips',len(set(map(speaker,chosen))),'training speakers',len(excluded),'excluded')
if __name__=='__main__':main()
