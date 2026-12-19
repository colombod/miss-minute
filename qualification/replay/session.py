"""Parent of the existing run_once wrapper. Generated in the private directory only."""
from pathlib import Path
import json
import re
import time
import subprocess
import sys

from prepare import verify, digest, require, b


def supervise(run, root):
    # Register independent cleanup before requesting temporary access.
    inspect = False
    try:
        run('alias.py')
        run('access.py','open')
        # Allow the deployment-scoped share to propagate before its only exchange.
        if run is execute:
            time.sleep(20)
        run('resolve.py')
        run('check.mjs')
        run('verify_device.py','before')
        inspect = True
        run('run_once.py','--authorized-replay')
    finally:
        failures = []
        actions = []
        if (root/'share.private').exists():
            actions.append(('access.py','close'))
        if inspect:
            actions.append(('verify_device.py','after'))
        actions.append(('alias.py',))
        for action in actions:
            try:
                run(*action)
            except BaseException as exc:
                failures.append(exc)
        if failures:
            raise BaseExceptionGroup('cleanup verification failed',failures)


def execute(name,*args):
    cmd = ['node'] if name.endswith('.mjs') else [sys.executable,'-B']
    subprocess.run([*cmd,b/name,*args],check=True,
                   timeout=None if name=='run_once.py' else 90)


if __name__=='__main__':
    require(__debug__ and sys.argv[1:]==['--authorized-replay'] and
            b==Path('.private/mm-duy/replay-once').resolve(),'private one-shot only')
    verify()
    for path,sha in json.loads((b/'seal.json').read_text()).items():
        require(digest(Path(path))==sha,'changed input')
    d=json.loads((b/'url.txt').read_text())['deployment']
    require(not d['productionUrl'] and re.fullmatch(r'dpl_[A-Za-z0-9]+',d['id']) and
            re.fullmatch(r'https://miss-minute-agent-[a-z0-9]{9}-wintermute-team\.vercel\.app',d['url']),'target')
    for key in ['started','auth.private','share.private','lab80','return80','prefix.private']:
        require(not (b/key).exists(),'stale state')
    (b/'reserved').touch(exist_ok=False)
    for key,value in [('host.private',d['url'][8:]),('id.private',d['id'])]:
        with (b/key).open('x') as out:
            out.write(value)
    supervise(execute,b)
    require((b/'bounds.json').is_file() and not (b/'share.private').exists() and
            not (b/'auth.private').exists(),'missing evidence or revocation')
