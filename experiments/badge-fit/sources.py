"""Public spoken material only. No device I/O."""
import json,sys,subprocess,hashlib,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'experiments/paired-intent')
from corpus import U,ident,D
B=Path('.private/badge-fit')
def main():
    os.umask(0o077)
    used={ident(p) for k in ('holdout','recordings') for _,p in json.loads((D/(k+'.json')).read_text())}
    used.update(ident(v['far']) for v in json.loads((D/'commands/source.json').read_text()))
    old=json.loads(Path('.private/paired-intent/test/mapping.json').read_text())
    used.update(ident(v) for k,v in old.items() if 'near' in k or 'far' in k)
    clips=[r['path'] for r in json.loads((D/'nearend-singletalk.json').read_text()) if r['name'].endswith('_mic.wav') and ident(r['name']) not in used]
    clips=sorted(set(clips),key=lambda p:hashlib.sha256(('badge-1/'+p).encode()).hexdigest())[:50]
    assert len(set(map(ident,clips)))==50
    (B/'sources.json').write_text(json.dumps(clips))
    def take(pair):
        i,p=pair
        dest=B/f'human{i}.wav'
        if not dest.exists():
            tmp=dest.with_suffix('.part')
            subprocess.run(['curl','-fsSL','--max-time','90','--retry','2',U+p,'-o',tmp],check=True)
            tmp.rename(dest)
        print(i,flush=True)
    with ThreadPoolExecutor(4) as pool:list(pool.map(take,enumerate(clips)))
if __name__=='__main__':main()
