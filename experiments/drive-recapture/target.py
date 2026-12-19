"""Generate an isolated fixture from unmodified detector sources."""
from pathlib import Path
import shutil,json,hashlib
D=Path('.private/drive-recapture')
S=Path('experiments/drive-recapture')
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
shutil.copyfile(S/'benchmark.inc',main/'benchmark.inc')
cpp=main/'main.cpp'
s=cpp.read_text()
s=s.replace('namespace {','extern "C" void begin_session();\nextern "C" uint8_t observe_frame(const int16_t*,uint64_t);\nnamespace {',1)
s=s.replace('#include "dsp_ab.inc"','#include "dsp_ab.inc"\n#include "benchmark.inc"')
s=s.replace('if(!strcmp(cmd,"FDTAIL")','if(!strcmp(cmd,"GUARD")){if(!busy.exchange(true))benchmarkGuard();continue;}\n                if(!strcmp(cmd,"FDTAIL")')
assert s.count('benchmarkGuard()')==1
cpp.write_text(s)
cm=main/'CMakeLists.txt'
cm.write_text(cm.read_text().replace('SRCS "main.cpp"','SRCS "main.cpp" "turn-guard/stream.cpp"').replace('INCLUDE_DIRS "."','INCLUDE_DIRS "." "paired-intent"')+
'\nset_source_files_properties(turn-guard/stream.cpp PROPERTIES COMPILE_OPTIONS "-O2;-ffp-contract=off" COMPILE_DEFINITIONS GUARD_TARGET)\n')
