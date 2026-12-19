"""Build only an isolated local replay. No deployments, device I/O or playback."""
from pathlib import Path
import hashlib,json,subprocess,sys,shutil,tempfile
b=Path(__file__).resolve().parent
def require(ok,why):
    if not ok: raise ValueError(why)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
pins={
    'mm-duy/run/meter/build/miss-minute-agent.bin':'c22d100dd0c41cedb87bfda8e89a9f96615a61c3748eb51ce8f8cdbf67aae36e',
    'live-qualified/release/build/miss-minute-agent.bin':'b95be51134ab70d568966fab726da70654dcf713f65eb88b2b09bf1fcc3c2152',
    'gate-c-voice/ask2.pcm':'59d601b2e9ba21c35e15d5adf80e4b03c5ddf6ff00762a9d705289899468da64',
    'gate-c-voice/ask5.pcm':'1cf92a2a2fe94692aed3015ad0d1311ebf430200104284a2f25305eb6f52293e'}
def verify():
    hashes=json.loads((b/'sealed.json').read_text())
    for name,value in hashes.items():require(digest(b/name)==value,name)
    actual={str(f.relative_to(b)) for f in (b/'bench').rglob('*') if f.is_file()}
    require(actual=={k for k in hashes if k.startswith('bench/')},'unexpected adapter file')

def isolate(s):
    # Replace only the real provider, persistent consultation and retry paths.
    s='\n'.join(l for l in s.splitlines() if not (l.startswith('import ') and any(k in l for k in ['openai','eve.mjs'])))+'\n'
    s=s.replace('liveConversation({onUsage=', 'liveConversation({oneShot=false,onUsage=')
    s=s.replace('create=()=>new LiveWS(new OpenAI())','create')
    s=s[:s.index('    consult:async')]+"""    consult:async()=>{throw Error('No external tools')},
"""+s[s.index('    report:(delegation_id'):]
    s=s.replace('  const render=new RenderReceipts()',"""  if(!lab||!oneShot||!scoped||!duplex||!adaptive||!create)throw Error('Replay only')
  const render=new RenderReceipts()""")
    s=s.replace('  function connect(){',"""  let epochs=0
  function connect(){
    if(++epochs>2)throw Error('Unexpected replacement')""")
    a=s.index('      if(!ready&&attempt')
    z=s.index("    ws.socket.on('close',lost)",a)
    return s[:a]+"""      ended=true;turns.close()
    }
"""+s[z:]

def build(private,work):
    root=b.parents[1]
    require(digest(b/'expect.json')==EXPECTED,'unexpected pins')
    clips=json.loads((b/'expect.json').read_text())
    for path,sha in pins.items():require(digest(private/path)==sha,path)
    out=work/'bench/lib'
    out.mkdir(parents=True)
    (work/'bench/api').mkdir()
    (work/'node_modules').symlink_to(root/'backend/node_modules',target_is_directory=True)
    for name in ['prepare.py','launch.py','score.py','generate.mjs','virtual.mjs','negative.py','dry.py','transport.py','test_transport.py']:
        shutil.copyfile(b/name,work/name)
    for name in ['access.ts','paired.ts','ima.mjs','wire.mjs','meter.mjs','live.mjs','live-turn.mjs','voice-policy.mjs',
                 'review.mjs','guard.mjs','speech.mjs','provisional.mjs','count-progress.mjs','reply-scope.mjs','vad.mjs']:
        src=root/'backend/lib'/name
        require(digest(src)==LIB[name],name)
        s=src.read_text()
        if name=='review.mjs':s=s[:s.index('export function collect')]
        if name=='live.mjs':s=isolate(s)
        if name.endswith('.ts'):
            # Ship executable ESM. Vercel can emit JS while preserving a
            # literal .ts specifier in the importing .mjs entry point.
            s=subprocess.run(['node','--input-type=module','-e',
                "import {stripTypeScriptTypes} from 'node:module';import {readFileSync} from 'node:fs';process.stdout.write(stripTypeScriptTypes(readFileSync(0,'utf8')))"],
                input=s,text=True,capture_output=True,check=True).stdout
            name=name[:-3]+'.mjs'
        (out/name).write_text(s)
    for name,target in [('adapter.mjs',out),('expect.json',out),('voice.mjs',work/'bench/api'),
                         ('package.json',work/'bench'),('vercel.json',work/'bench')]:
        shutil.copyfile(b/name,target/name)
    for f in (work/'bench').rglob('*'):
        if f.is_file():
            require(not any(k in f.read_text().lower() for k in
                ('openai','livews','fetch(','http://','https://','import(','node:net','node:https','process.env')),f.name)
    for item in clips:
        key=str(item['id'])+'.pcm'
        src=private/'timed-wifi'/key
        require(digest(src)==item['source'],key)
        shutil.copyfile(src,out/key)
    for n in (2,5):
        name='ask'+str(n)+'.pcm'
        shutil.copyfile(private/'gate-c-voice'/name,work/name)
    subprocess.run(['node','generate.mjs'],cwd=work,check=True)
    files=[f for f in work.rglob('*') if f.is_file()]
    (work/'sealed.json').write_text(json.dumps({str(f.relative_to(work)):digest(f) for f in files}))
EXPECTED='f8b071fb26b33d3ffb1453bd7727e49918f9aab906a4a7f5a1e78a397e352526'
LIB={
  "access.ts": "b4029544b12612c4aaf93ac14f428788a8f7042658816e19c70d9216385d823f",
  "count-progress.mjs": "1df995f7d0be45618cf36d82c554921a5878e11f151d2780a5d55efaa781c3fb",
  "guard.mjs": "3bae65101bca5a2d46696d923143805082c0fe1e069e8610bc109ffc0c0dd66c",
  "ima.mjs": "78d3566b957d6d3ec602738b6fc6a806d9bf1d2d1d3ca2a250e84e45915c111b",
  "live-turn.mjs": "c8a9eec8fc957d008e9ef6eed3a6a3c8ec74e41ce27f6bdfd7bebd81737f3bcf",
  "live.mjs": "4bf8738f9e4e43976b5482551cf3c0fbdacd6ea2b2650d13797f152559617c6a",
  "meter.mjs": "259bbe89ca0aadcea61aa684de8e91a694c8143bbb16b50d31a1a6177b274b33",
  "paired.ts": "d66c2e01aec3a23c072b7a7180ec1dad2105aa88f1180d5a6bb233aef9f13394",
  "provisional.mjs": "69a41e1a1a5e4c0b65fe33a11466040d86c761d594239e676096d4de9fe32ff2",
  "reply-scope.mjs": "3ff44aabc8842be04e3bee24c91bec39dbe17d2e7934b9ca3882c8fdcb793f9e",
  "review.mjs": "c1a2b1599df6b46cdbb574c2834e99fd3f7224e2847ad91437cf40d05e0ed690",
  "speech.mjs": "dd33ef8366f75a240969b971f5f5104e52bb1e79d76f91e93177ebda030f3b00",
  "vad.mjs": "6f69d22270f9a68f3b5d5a993af8f88ee7e017d4b827275c4987629388924c77",
  "voice-policy.mjs": "b6d6bd723a59ae307ec1905f75aec5c04fe403112d7545451b29f20b5a9217c8",
  "wire.mjs": "bc48f37f930c83b03f139583381cf923920400a9137e6a48b7dc0369ee24be44"
}

if __name__=='__main__':
    require(len(sys.argv)==2 and __debug__,'Expected one private fixture directory')
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        build(Path(sys.argv[1]).resolve(),work)
        for script in ('test_transport.py','negative.py'):
            subprocess.run([sys.executable,'-B',script],cwd=work,check=True,timeout=60)
