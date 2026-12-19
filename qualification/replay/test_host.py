"""Exercise generated scripts with no serial, audio, install, or network APIs."""
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import subprocess
import sys
import tempfile
import time

if __name__ != '__main__':
    import unittest
    raise unittest.SkipTest('invoke via host.py --dry')

package = Path(sys.argv[1])
sys.path.insert(0,str(package))
from session import supervise
from prepare import require,verify

verify()
for outcome in ('normal','capture-error','revocation-error','preflight-error'):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        events=[]
        def action(name,*args):
            events.append((name,*args))
            if args==('open',):
                (root/'share.private').touch()
            if ((name=='check.mjs' and outcome=='preflight-error') or
                (name=='run_once.py' and outcome=='capture-error') or
                (args==('close',) and outcome=='revocation-error')):
                raise RuntimeError(outcome)
        try:
            supervise(action,root)
        except (RuntimeError,ExceptionGroup):
            require(outcome!='normal','normal cleanup')
        else:
            require(outcome=='normal','error lost')
        require(events[-1]==('alias.py',) and events.count(('access.py','close'))==1,'revoke/alias')
        require((('verify_device.py','after') in events)==(outcome!='preflight-error'),'verify')
        require(events.count(('run_once.py','--authorized-replay'))==int(outcome!='preflight-error'),'once')

# Run the actual outer finally paths. Substitute disposable paths and
# intercept every OS action before evaluating the generated wrapper.
for failure in (False,True):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/'reserved').touch()
        (root/'host.private').write_text('miss-minute-agent-abcdefghi-wintermute-team.vercel.app')
        (root/'auth.private').touch()
        volume=[37,True]
        def output(cmd,**kwargs):
            if cmd[0]=='system_profiler':
                return 'MacBook Pro Speakers: Default Output Device: Yes'
            require(cmd[0]=='osascript','command')
            if cmd[-1].startswith('set volume'):
                volume[:]=[int(cmd[-1].split()[4]),'with output muted' in cmd[-1]]
            return f'output volume:{volume[0]}, output muted:{str(volume[1]).lower()}'
        def script(name):
            return (package/name).read_text().replace('.private/mm-duy/replay-once',str(root))
        with patch.object(subprocess,'check_output',output), patch.object(subprocess,'run'), \
             patch.object(subprocess,'Popen',return_value=SimpleNamespace(stdout=[],wait=lambda:int(failure))), \
             patch.object(sys,'argv',['run_once.py','--authorized-replay']):
            try:
                exec(script('run_once.py'),{'__name__':'__main__'})
            except SystemExit as exc:
                require(exc.code==int(failure),'exit')
            else:
                raise RuntimeError('missing wrapper exit')
        require(volume==[37,True],'volume restore')
        (root/'seal.json').write_text('{}')
        fake=SimpleNamespace(open_badge=lambda:nullcontext(None),ping=lambda _:1,volume=lambda _:100,audio=lambda:None)
        events=[]
        def install(folder,new,old):
            events.append(folder)
            (root/folder/('upgrade-'+new[1][:12]+'-verified.json')).touch()
        def call(cmd,**kwargs):
            require(cmd[-1]=='--once' or str(cmd[-1]).endswith('/call.py'),'unknown child')
            if cmd[-1]=='--once' and failure:
                raise subprocess.TimeoutExpired('synthetic stall',130)
        def setup():
            for d in ('return80','lab80'):
                (root/d).mkdir()
        code=script('physical.py').replace("lab=image('meter')","lab=('meter','dummy')").replace(
            '\n prepare()\n','\n install=sim_install\n setup()\n')
        require('install=sim_install' in code and 'lab=image(' not in code,'simulation substitutions')
        with patch.dict(sys.modules,dict(duplex_lab=fake,gate_a=fake,scoped_wifi_trial=fake)), \
             patch.object(subprocess,'run',call),patch.object(time,'sleep'):
            try:
                exec(code,dict(__name__='__main__',sim_install=install,setup=setup))
            except subprocess.TimeoutExpired:
                require(failure,'unexpected timeout')
        require(events==['lab80','return80'],'rollback order')
print('SIMULATED normal, capture timeout, preflight failure and revocation failure cleanup passed')

# Execute the generated entry point, including both real WAV encodes.
# Substitute only external I/O and the separately exercised serial parser.
import wave
import call
sys.path.insert(0, str(Path.cwd()/"scripts"))
import gate_c
from shutil import copyfile
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for k in (2,5):
        copyfile(package/f'ask{k}.pcm',root/f'ask{k}.pcm')
    (root/'reserved').touch()
    (root/'host.private').write_bytes(b'dummy')
    (root/'auth.private').write_bytes(b'dummy')
    events = []
    def player(directory,paths):
        require(directory==root and len(paths)==2,'prompt paths')
        for k,path in zip((2,5),paths):
            with wave.open(path,'rb') as f:
                require((f.getnchannels(),f.getsampwidth(),f.getframerate())==(1,2,24000),'format')
                require(f.readframes(f.getnframes())==(root/f'ask{k}.pcm').read_bytes(),'prompt data')
        events.append('player')
        return nullcontext(None)
    wire=SimpleNamespace(write=lambda _:None,read=lambda _:b'MMA1 NET 1 1 1')
    fake=SimpleNamespace(Player=player,open_badge=lambda:nullcontext(wire),ping=lambda _:1,volume=lambda _:80)
    real_wav=gate_c.wav
    def encode(path,data):
        events.append(path.name)
        return real_wav(path,data)
    def probe(*args):
        events.append('capture')
        return [240,240]
    with patch.dict(sys.modules,dict(anchor=fake,duplex_lab=fake,gate_a=fake)), \
         patch.object(call,'b',root),patch.object(call,'stage',lambda *args:events.append('stage')), \
         patch.object(call,'capture',probe),patch.object(gate_c,'wav',encode), \
         patch.object(sys,'argv',['call.py','--once']):
        call.main()
        require(events==['2.wav','5.wav','player','stage','capture'],'prompt order')
        events.clear()
        sys.argv.pop()
        call.main()
        require(events==['2.wav','5.wav','player'],'pre-install preparation')
        import launch
        for missing in ('65.pcm', '414.pcm'):
            with tempfile.TemporaryDirectory() as partial:
                directory = Path(partial)
                other = '65.pcm' if missing == '414.pcm' else '414.pcm'
                copyfile(package/other, directory/other)
                with patch.object(launch,'b',directory):
                    try:
                        call.main()
                    except FileNotFoundError as e:
                        require(Path(e.filename).name==missing,'wrong missing dependency')
                    else:
                        raise AssertionError('missing reference accepted')
        with patch.object(fake,'Player',side_effect=RuntimeError('player unavailable')):
            try:
                call.main()
            except RuntimeError as e:
                require(str(e)=='player unavailable','wrong player failure')
            else:
                raise AssertionError('missing player accepted')
print('Pre-install and capture prompt WAV round-trip passed with simulated I/O')
