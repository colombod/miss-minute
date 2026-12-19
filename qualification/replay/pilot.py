"""Generate and validate the private live pilot locally. Never start a call here."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from host import ARCHIVE,replace
from prepare import b,digest,pins,require

dest='.private/mm-duy/pilot-once'


def build(work):
    base=Path('.private/mm-duy')
    run=base/'run'
    for k,h in ARCHIVE.items():require(digest(base/k)==h,k)
    require(digest(Path('scripts/install.py'))=='27cbd2cf8879498327c0a6ae15ba220c2034730ce8f8a867d25b758a196ca554','installer')
    require(digest(run/'seal.json')=='874ac0cdefb84a2bd6a6144e84d66ecbbdcc840084b0abe05d5dcc830b687c84','candidate')
    require(digest(run/'asr.py')=='9f9a15c3e65ca1751dce7b8c1a2b58cd0ee9195d3a666413de924b199fbc8937','ASR')
    require(digest(run/'url.txt')=='f35366ac2bd4881e14cb2484265e696bec324b5d54054dff8659943fbacc8366','deployment')
    seal=json.loads((run/'seal.json').read_text())
    for k,h in seal.items():require(digest(Path(k))==h,k)
    for k,h in pins.items():require(digest(Path('.private')/k)==h,k)
    subprocess.run([sys.executable,'-B',base/'rollback.py'],check=True,timeout=30)
    for name in ['access.py','resolve.py','check.mjs','url.txt']:
        (work/name).write_bytes((run/name).read_bytes())
    for name in ['transport.py','launch.py','score.py','prepare.py']:
        (work/name).write_bytes((b/name).read_bytes())
    (work/'call.py').write_bytes((b/'pilot_call.py').read_bytes())
    (work/'words.py').write_text((run/'asr.py').read_text().split("print('offline model ready'")[0]+
                               (b/'pilot_words.py').read_text())
    (work/'alias.py').write_text(replace((base/'alias.py').read_text(),"Path(__file__).parent/'run'","Path(__file__).parent"))
    (work/'verify_device.py').write_text(replace((base/'verify_device.py').read_text(),
        "p=Path('.private/mm-duy')",f"p=Path('{dest}')"))
    physical=replace((run/'physical.py').read_text(),'.private/mm-duy/run',dest)
    physical=replace(physical,'p=B/name/',"p=B.parent/'run'/name/")
    physical=replace(physical,' from scoped_wifi_trial import audio\n audio()',""" assert __debug__ and sys.argv[1:]==['--authorized-pilot'] and (B/'reserved').exists()""")
    physical=replace(physical,'timeout=320','timeout=170')
    (work/'physical.py').write_text(physical)
    session=(b/'session.py').read_text().replace('run_once.py','physical.py').replace('--authorized-replay','--authorized-pilot')
    session=replace(session,'.private/mm-duy/replay-once',dest).replace('bounds.json','pilot.json')
    session=replace(session,"        run('verify_device.py','before')","""        run('../rollback.py')
        run('verify_device.py','before')""")
    (work/'session.py').write_text(session)
    for p in work.glob('*.py'):compile(p.read_text(),p.name,'exec')
    for p in ['install','backup','duplex_lab','gate_a','relay']:
        path=Path('scripts')/(p+'.py')
        seal[str(path)]=digest(path)
    seal[str(base/'rollback.py')]=ARCHIVE['rollback.py']
    local={p.name:digest(p) for p in work.iterdir()}
    (work/'sealed.json').write_text(json.dumps(local,sort_keys=True))
    for p in work.iterdir():seal[str(Path(dest)/p.name)]=digest(p)
    (work/'seal.json').write_text(json.dumps(seal,sort_keys=True))
    subprocess.run([sys.executable,'-B',work/'call.py'],check=True)
    subprocess.run([sys.executable,'-B',b/'test_pilot.py'],check=True,timeout=10)
    subprocess.run([sys.executable,'-B',b/'pilot_pty.py',work.resolve()],check=True,timeout=60)


if __name__=='__main__':
    os.umask(0o077)
    require(__debug__ and sys.argv[1:] in (['--dry'],['--package']),'mode')
    with tempfile.TemporaryDirectory(dir='.private/mm-duy') as tmp:
        work=Path(tmp)
        build(work)
        if sys.argv[1]=='--package':
            require(not Path(dest).exists(),'already sealed')
            print('pilot seal',digest(work/'seal.json'))
            work.rename(dest)
