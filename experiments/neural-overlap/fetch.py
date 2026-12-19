"""Public AEC challenge test recordings. No account or inference API."""
from pathlib import Path
import hashlib, json,subprocess,concurrent.futures as cf
root=Path('.private/neural-overlap')
def listing(short,kind):
    return {f['name'].split('_'+kind+'_')[0]:f['path'].rsplit('_',1)[0] for f in json.loads((root/(short+'.json')).read_text()) if f['name'].endswith('_mic.wav')}
d=listing('doubletalk','doubletalk')
f=listing('far','farend-singletalk')
n=listing('nearend-singletalk','nearend-singletalk')
def moving(short,kind):
    return {f['name'].split('_'+kind+'-with-movement_')[0]:f['path'].rsplit('_',1)[0] for f in json.loads((root/(short+'.json')).read_text()) if f['name'].endswith('-with-movement_mic.wav')}
def sort(keys):return sorted(keys,key=lambda k:hashlib.sha256(k.encode()).hexdigest())
both=sort(set(d)&set(f)&set(n))
keys=(both+sort((set(d)&set(f))-set(both)))[:24]
md=moving('doubletalk','doubletalk')
mf=moving('far','farend-singletalk')
extra=sort((set(md)&set(mf)&set(n))-set(keys))
keys+=extra
d.update({k:md[k] for k in extra})
f.update({k:mf[k] for k in extra})
def any_condition(short,kind):
    return {f['name'].split('_'+kind)[0]:f['path'].rsplit('_',1)[0] for f in json.loads((root/(short+'.json')).read_text()) if f['name'].endswith('_mic.wav')}
ad=any_condition('doubletalk','doubletalk')
af=any_condition('far','farend')
for k in sort((set(ad)&set(af)&set(n))-set(keys)):
    keys.append(k)
    d[k]=ad[k]
    f[k]=af[k]
print(len(keys),len(extra))
folder=root/'recordings'
folder.mkdir(exist_ok=True)
tasks=[]
for i,key in enumerate(keys):
    for name,lane in [('double',d),('far',f),('near',n)]:
        if key not in lane:continue
        for chan in ['mic','lpb'] if name!='near' else ['mic']:
            tasks.append((str(i)+'-'+name+'-'+chan+'.wav',lane[key]+'_'+chan+'.wav'))
(root/'recordings.json').write_text(json.dumps(tasks,indent=2))
def download(job):
    name,path=job
    dst=folder/name
    if not dst.exists():
        r=subprocess.run(['curl','-sSfL','--retry','2','--max-time','90','https://media.githubusercontent.com/media/microsoft/AEC-Challenge/main/'+path,'-o',str(dst)+'.part'])
        if r.returncode:return 'failed '+name
        Path(str(dst)+'.part').rename(dst)
    with dst.open('rb') as f:assert f.read(4)==b'RIFF'
    return name+' '+str(dst.stat().st_size)
if __name__=='__main__':
    with cf.ThreadPoolExecutor(5) as pool:
        for line in pool.map(download,tasks):print(line,flush=True)
