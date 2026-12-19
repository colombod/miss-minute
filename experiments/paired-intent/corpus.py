"""Public corpus acquisition. No classifier, fitting or selection by measurements."""
from pathlib import Path
import json,hashlib,subprocess
from concurrent.futures import ThreadPoolExecutor
P=Path('.private/paired-intent')
D=Path('.private/neural-overlap')
U='https://media.githubusercontent.com/media/microsoft/AEC-Challenge/8f861f0f8ffca26a3d1d16f17f2594ea89abe7ac/'
def ident(path):return Path(path).name.split('_')[0]
def order(name):return hashlib.sha256(('adc-v1/'+name).encode()).hexdigest()
def first(lane,used):
    choices={}
    items=sorted(json.loads((D/(lane+'.json')).read_text()),key=lambda x:order(x['path']))
    for x in items:
        if x['name'].endswith('_mic.wav') and ident(x['path']) not in used:
            choices.setdefault(ident(x['path']),x['path'])
    return choices
def plan():
    used={ident(p) for k in ('holdout','recordings') for _,p in json.loads((D/(k+'.json')).read_text())}
    used.update(ident(v['far']) for v in json.loads((D/'commands/source.json').read_text()))
    far=first('far',used)
    native=first('doubletalk',used)
    near=first('nearend-singletalk',used|set(far))
    assert len(far)==90 and len(native)==92 and len(near)>=90,(len(far),len(native),len(near))
    keys=sorted(near,key=lambda k:(k in native,order(k)))[:90]
    sources={}
    for lane,paths in [('far',far.values()),('native',native.values()),('near',[near[k] for k in keys])]:
        for i,path in enumerate(paths):
            sources[f'{i}-{lane}-mic.wav']=path
            if lane!='near':sources[f'{i}-{lane}-lpb.wav']=path.replace('_mic.wav','_lpb.wav')
    return sources
def main():
    folder=P/'test'
    folder.mkdir(exist_ok=True)
    jobs=plan()
    listing=folder/'mapping.json'
    if listing.exists():assert jobs==json.loads(listing.read_text())
    else:listing.write_text(json.dumps(jobs,indent=2))
    def fetch(item):
        name,path=item
        dst=folder/name
        if not dst.exists():
            tmp=dst.with_suffix('.part')
            subprocess.run(['curl','-fsSL','--retry','2','--max-time','90',U+path,'-o',tmp],check=True)
            tmp.rename(dst)
        with dst.open('rb') as f:assert f.read(4)==b'RIFF'
        return name
    with ThreadPoolExecutor(4) as executor:
        for name in executor.map(fetch,jobs.items()):print(name,flush=True)
if __name__=='__main__':main()
