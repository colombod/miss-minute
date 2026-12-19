from pathlib import Path
import hashlib,json,os,shutil
os.umask(0o077)
D=Path('.private/temporal-echo')
E=Path('contracts/evidence')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
assert load(E/'drive-recapture.json')['passed'] and load(E/'drive-replay.json')['passed']
old=load(Path('.private/badge-fit/plan.json'))
extra={r['id']:r['fixture'] for r in load(E/'drive-recapture.json')['rows']}
plan=[]
for i in range(20,22):
    item=extra.get(i,old[i])
    source=Path('.private/drive-recapture' if i in extra else '.private/badge-fit')/str(i)
    dest=D/str(i)
    dest.mkdir()
    for name,key in [('near.wav','external'),('ref.pcm','speaker')]:
        assert sha(source/name)==item[key]
        shutil.copyfile(source/name,dest/name)
    plan.append(dict(id=i,starts=item.get('starts',[36000,122400]),external=item['external'],speaker=item['speaker']))
with (D/'plan.json').open('x') as out:json.dump(plan,out,indent=2)
