"""Generate an isolated fixture from unmodified detector sources."""
from pathlib import Path
import shutil,json,hashlib
D=Path('.private/temporal-echo')
S=Path('experiments/temporal-echo')
E=Path('contracts/evidence')
assert json.loads((E/'drive-recapture.json').read_text())['passed']
seal=json.loads((E/'turn-guard.json').read_text())['seal']
header=Path('.private/residual/weights.hpp')
assert hashlib.sha256(header.read_bytes()).hexdigest()==seal[str(header)]
target=D/'target'
target.mkdir()
for name in ['CMakeLists.txt','components','dependencies.lock','main','managed_components','partitions.csv','sdkconfig','sdkconfig.defaults','version.txt']:
    p=Path('firmware')/name
    (shutil.copytree if p.is_dir() else shutil.copyfile)(p,target/name)
main=target/'main'
for name in ['turn-guard/guard.hpp','turn-guard/stream.cpp','residual/front.cpp','paired-intent/detector.hpp','paired-intent/features.hpp']:
    dest=main/name
    dest.parent.mkdir(exist_ok=True)
    shutil.copyfile(Path('experiments')/name,dest)
shutil.copyfile(header,main/'paired-intent/weights.hpp')

blocked=Path('.private/duplex-frozen/target/main/residual/front.cpp')
pinned=json.loads((E/'duplex-frozen.json').read_text())['seal']
assert hashlib.sha256(blocked.read_bytes()).hexdigest()==pinned[str(blocked)]
shutil.copyfile(blocked,main/'residual/front.cpp')
shutil.copyfile(S/'temporal.hpp',main/'turn-guard/temporal.hpp')
shutil.copyfile(S/'device.cpp',main/'turn-guard/stream.cpp')
import subprocess
f=str(Path('firmware').resolve())
subprocess.run(['docker','run','--rm','--pull=never','--network','none',
                '-e','MINUTE_DSP_AB=1','-e','MINUTE_FROZEN_DUPLEX=1',
                '-v',str(target.resolve())+':'+f,'-w',f,'espressif/idf:v5.5.4',
                'idf.py','-B','build-dsp-ab','build'],check=True)
