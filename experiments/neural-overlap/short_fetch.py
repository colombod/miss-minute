"""Public data only. No model invocation."""
import hashlib, json, subprocess, tarfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
D=Path('.private/neural-overlap')
F=D/'commands'
URL='https://storage.googleapis.com/download.tensorflow.org/data/speech_commands_test_set_v0.02.tar.gz'
SHA='cc2a00c1147c2254e9be3fa0f779d8c17421dc349b86366567a8edfa9acd51df'
BASE='https://media.githubusercontent.com/media/microsoft/AEC-Challenge/8f861f0f8ffca26a3d1d16f17f2594ea89abe7ac/'
def fetch(url,path):
    if path.exists():return
    tmp=path.with_suffix('.part')
    subprocess.run(['curl','-fsSL','--max-time','90','--retry','2',url,'-o',str(tmp)],check=True)
    tmp.rename(path)
def order(name):return hashlib.sha256(('stop-transfer-v1/'+name).encode()).hexdigest()
def first(paths):
    x={}
    for name in sorted(paths,key=order):
        x.setdefault(Path(name).name.split('_')[0],name)
    return x
def collect():
    F.mkdir(exist_ok=True)
    archive=D/'stop-test.tgz'
    fetch(URL,archive)
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==SHA
    used={Path(p).name.split('_')[0] for k in ('recordings','holdout') for _,p in json.loads((D/(k+'.json')).read_text())}
    def unused(name):
        return first(v['path'] for v in json.loads((D/(name+'.json')).read_text())
                     if v['name'].endswith('_mic.wav') and v['name'].split('_')[0] not in used)
    far=unused('far')
    double=unused('doubletalk')
    with tarfile.open(archive) as tf:
        clips=first(v.name for v in tf if v.isfile() and v.name.startswith('./stop/') and v.name.endswith('.wav'))
        rooms=sorted(far,key=lambda room:(room not in double,order(room)))
        assert len(rooms)>=len(clips)==156
        rows=[]
        for i,(voice,room) in enumerate(zip(sorted(clips,key=order),rooms)):
            clip=clips[voice]
            dst=F/f'{i}-stop.wav'
            data=tf.extractfile(clip).read()
            if not dst.exists():dst.write_bytes(data)
            assert dst.read_bytes()==data
            row={'id':i,'stop':clip,'far':far[room]}
            if room in double:row['native']=double[room]
            rows.append(row)
    path=F/'source.json'
    if path.exists():assert rows==json.loads(path.read_text())
    else:path.write_text(json.dumps(rows,indent=2))
    print('planned',len(rows),'native',sum('native' in row for row in rows),flush=True)
    def acquire(row):
        for lane in ('far','native'):
            if lane not in row:continue
            for chan in ['mic','lpb']:
                path=F/f"{row['id']}-{lane}-{chan}.wav"
                fetch(BASE+row[lane].replace('_mic.wav','_'+chan+'.wav'),path)
                with path.open('rb') as f:assert f.read(4)==b'RIFF'
        return row['id']
    with ThreadPoolExecutor(4) as pool:
        for i in pool.map(acquire,rows):print(i,flush=True)
if __name__=='__main__':collect()
