"""Rebind the archived single-run wrapper offline. No hardware entry point here."""
from pathlib import Path
import json
import os
import re
import subprocess
import sys
import tempfile

from prepare import b, build, digest, pins, require

ARCHIVE = {
    'run/physical.py':'baf8a9be4657a408d664dbcd14330513d5e8fe791492a86717db76c82f5162e8',
    'run/run_once.py':'266131f9a0805d6ff0908e78c7f2d6663f94c91efaae3675fed254fedfc15f61',
    'run/anchor.py':'2db5fb3c68d82f707f2c58bdd2cfe8839a70172629d0923316bb11e3ef55d239',
    'run/player.swift':'571838b552a776d799c0941384bec2b922c35ed84313e6afbb811939d0976909',
    'run/access.py':'515c1ebda3c303b82f873912f14e36c86b03f94b9287f6aa6158dbe1e81250d6',
    'run/check.mjs':'c1116da8e6d21cedcb3f4966616776142acfa1fb5273b248f49c22b604643cdf',
    'run/resolve.py':'40dfc67605c1f98b59f56f87af3d5099cb9395ad83f42d29871944931a6351b9',
    'alias.py':'b760d8c89e9cbc5fd0d976bf4e09b3745ead65ca1537930d78f4c65898c13483',
    'rollback.py':'f0191e55711b3bcf807d5736564dd1ba114b9615b069e6d61059b837a938ee5e',
    'verify_device.py':'7a27c9ffdb52c6833d641b44cb756bdc014c8767c761a30bdad4e7c2f35b9652',
}
DEST = '.private/mm-duy/replay-once'


def replace(text, old, new):
    require(text.count(old)==1, old)
    return text.replace(old,new)


def assemble(private, work):
    root = private.parent
    vault = private/'mm-duy'
    for name,value in ARCHIVE.items():
        require(digest(vault/name)==value,name)
    require(digest(root/'scripts/install.py')=='27cbd2cf8879498327c0a6ae15ba220c2034730ce8f8a867d25b758a196ca554','installer')
    subprocess.run([sys.executable,'-B',vault/'rollback.py'],cwd=root,check=True,timeout=30)
    build(private,work)
    def read(name):
        return (vault/name).read_text()
    def write(name,text):
        if name.endswith('.py'):
            compile(text,name,'exec')
        (work/name).write_text(text)
    write('anchor.py',read('run/anchor.py'))
    write('call.py',(b/'capture.py').read_text())
    swift = replace(read('run/player.swift'),'[1,2,4,5,6]','[2,5]')
    write('player.swift',replace(swift,'count == 6','count == 3'))
    subprocess.run(['swiftc','-module-cache-path',vault/'clang-cache','player.swift','-o','player'],
                   cwd=work,check=True,timeout=60)
    physical = replace(read('run/physical.py'),"B=Path('.private/mm-duy/run')",f"B=Path('{DEST}')")
    physical = replace(physical,"p=B/name/","p=B.parent/'run'/name/")
    physical = replace(physical,"timeout=320","timeout=130")
    physical = replace(physical, "assert 5<=v<=100", "assert 5<=v<=100\n  (B/'volume.private').write_text(str(v))")
    physical = replace(physical," sys.path.insert(0,'scripts')\n from duplex_lab",
                       " assert __debug__ and (B/'reserved').exists()\n sys.path.insert(0,'scripts')\n from duplex_lab")
    write('physical.py',physical)
    outer = replace(read('run/run_once.py'),'.private/mm-duy/run',DEST)
    outer = replace(outer,'--authorized-once','--authorized-replay')
    outer = replace(outer,"if not (b/'host.private')", "assert (b/'reserved').exists()\nif not (b/'host.private')")
    outer = replace(outer,'before=current()', "before=current()\n(b/'mac.private').write_text(repr(before))")
    write('run_once.py',outer)
    write('verify_device.py',replace(read('verify_device.py'),"p=Path('.private/mm-duy')",f"p=Path('{DEST}')"))
    write('session.py',(b/'session.py').read_text())
    # No prior URL, launch marker, cookies or receipts are copied.
    host = re.search(r"host='([^']+)'",read('run/resolve.py'))[1]
    check = replace(read('run/check.mjs'),host,"'+file(new URL('host.private',import.meta.url),'utf8')+'")
    write('check.mjs',check)
    subprocess.run(['node','--check','check.mjs'],cwd=work,check=True)
    write('resolve.py',replace(read('run/resolve.py'),repr(host),"(b/'host.private').read_text()"))
    access = read('run/access.py')
    old = re.search(r"assert d\['id'\]=='([^']+)'",access)[1]
    access = replace(access,repr('https://'+host),"'https://'+(b/'host.private').read_text()")
    write('access.py',replace(access,repr(old),"(b/'id.private').read_text()"))
    alias = replace(read('alias.py'),"Path(__file__).parent/'run'","Path(__file__).parent")
    alias = replace(alias,repr(old),"(b/'id.private').read_text()")
    write('alias.py',alias+"""
assert a['meta']['replaySeal']==(b/'replay.sha').read_text()
assert a.get('target') != 'production'
""")
    for f in work.glob('*.py'):
        require(host not in f.read_text() and old not in f.read_text(),'stale target')
    write('replay.sha',digest(work/'sealed.json'))
    targets = [f for f in work.iterdir() if f.is_file()]
    seal = {str(Path(DEST)/p.name):digest(p) for p in targets}
    for path in pins:
        seal['.private/'+path]=digest(private/path)
    for path in ['install','gate_c','duplex_lab','relay','gate_a','scoped_wifi_trial','backup']:
        key = 'scripts/'+path+'.py'
        seal[key]=digest(root/key)
    seal['.private/mm-duy/rollback.py']=ARCHIVE['rollback.py']
    write('seal.json',json.dumps(seal,sort_keys=True))


if __name__=='__main__':
    os.umask(0o077)
    require(__debug__ and sys.argv[1:] in (['--dry'],['--package']), 'explicit mode required')
    private=b.parents[2]
    require(private.name=='.private','use checkpoint worktree')
    with tempfile.TemporaryDirectory(dir=private/'mm-duy') as tmp:
        work=Path(tmp)
        assemble(private,work)
        for script in ('test_transport.py','negative.py'):
            subprocess.run([sys.executable,'-B',script],cwd=work,check=True,timeout=60)
        subprocess.run([sys.executable,'-B',b/'test_host.py',work],cwd=private.parent,check=True,timeout=30)
        subprocess.run([sys.executable,'-B',b/'check_pty.py',work],cwd=private.parent,check=True,timeout=60)
        if sys.argv[1]=='--package':
            dest=private.parent/DEST
            require(not dest.exists(),'one package only')
            work.rename(dest)
        print('offline wrapper verified')
