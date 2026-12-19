from pathlib import Path
import hashlib, json,subprocess,concurrent.futures as cf
root=Path('.private/neural-overlap')
used={path.split('/')[-1].split('_doubletalk')[0].split('_nearend')[0].split('_farend')[0] for _,path in json.loads((root/'recordings.json').read_text())}
def pool(file,kind):
    names=[item['path'] for item in json.loads((root/file).read_text()) if item['name'].endswith('_mic.wav') and item['name'].split('_'+kind)[0] not in used]
    return sorted(names,key=lambda p:hashlib.sha256(('handoff-v1/'+p).encode()).hexdigest())[:8]
folder=root/'holdout'
folder.mkdir(exist_ok=True)
tasks=[]
for i,(near,far) in enumerate(zip(pool('nearend-singletalk.json','nearend'),pool('far.json','farend'))):
    for chan,src in [('near',near),('far',far),('ref',far.replace('_mic.wav','_lpb.wav'))]:
        tasks.append((str(i)+'-'+chan+'.wav',src))
(root/'holdout.json').write_text(json.dumps(tasks,indent=2))
def download(job):
    name,path=job
    dst=folder/name
    if not dst.exists():
        subprocess.run(['curl','-sSfL','--retry','2','--max-time','90','https://media.githubusercontent.com/media/microsoft/AEC-Challenge/8f861f0f8ffca26a3d1d16f17f2594ea89abe7ac/'+path,'-o',str(dst)+'.part'],check=True)
        Path(str(dst)+'.part').rename(dst)
    with dst.open('rb') as f:assert f.read(4)==b'RIFF'
    return name+' '+str(dst.stat().st_size)
if __name__=='__main__':
    with cf.ThreadPoolExecutor(4) as q:
        for record in q.map(download,tasks):print(record,flush=True)
