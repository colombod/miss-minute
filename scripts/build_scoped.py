"""Build either the Wi-Fi candidate or its USB-only simulated transport twin."""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys
assert sys.argv[1:] in (['wifi'],['usb'],['simulation'],['pause-sim'],['pause-wifi'],['shadow'],['history-sim'],['history-wifi'])
history=sys.argv[1].startswith('history-')
shadow=sys.argv[1]=='shadow'
lab=shadow or sys.argv[1]=='usb'
simulation=sys.argv[1] in ('simulation','pause-sim','history-sim')
root=Path('.private/history-wifi' if history else '.private/flow-control' if shadow else '.private/pause-wifi' if sys.argv[1].startswith('pause-') else '.private/wifi-sim' if simulation else '.private/wifi-scope')
target=root/sys.argv[1]
src=Path('firmware')
gate=json.loads(Path('contracts/evidence/response-scope.json').read_text())
assert gate['passed']
device=json.loads(Path('contracts/evidence/response-scope-device.json').read_text())
target.mkdir(parents=True,exist_ok=True)
for name in ['CMakeLists.txt','components','dependencies.lock','main','managed_components','partitions.csv','sdkconfig','sdkconfig.defaults','version.txt']:
    p=src/name
    if p.is_dir():shutil.copytree(p,target/name,dirs_exist_ok=True)
    else:shutil.copyfile(p,target/name)
for name in ['turn-guard/stream.cpp','turn-guard/scope.hpp','turn-guard/temporal.hpp','turn-guard/guard.hpp',
             'residual/front.cpp','paired-intent/detector.hpp','paired-intent/features.hpp','paired-intent/weights.hpp']:
    file=Path('.private/response-scope/target/main')/name
    if file.name in ('stream.cpp','scope.hpp'):
        file=Path('experiments/response-scope')/file.name
        digest=gate['seal'][str(file)]
    else:digest=device['seal'][str(file)]
    assert hashlib.sha256(file.read_bytes()).hexdigest()==digest,file
    dst=target/'main'/name
    dst.parent.mkdir(exist_ok=True)
    shutil.copyfile(file,dst)
# Expose already computed values from the sealed code, only in lab builds.
scope=target/'main/turn-guard/scope.hpp'
stream=scope.with_name('stream.cpp')
def substitute(path,original,replacement):
    text=path.read_text()
    assert text.count(original)==1
    path.write_text(text.replace(original,replacement))
if simulation or shadow:
    substitute(scope,'struct Classifier {','struct Classifier {\n    float lastScore=0;')
    substitute(scope,'net.step(x);','lastScore=net.step(x);')
    substitute(stream,'namespace {',"""#include "../scope_trace.hpp"
static ScopeTrace snapshot{};
extern "C" void read_scope_trace(ScopeTrace* row){
    row->score=snapshot.score;row->run=snapshot.run;row->similarity=snapshot.similarity;
    row->action=snapshot.action;row->result=snapshot.result;row->route=snapshot.route;
}
namespace {""")
    substitute(stream,'return guard.step(playing,model.net.run,f,value);',"""auto decision=guard.step(playing,model.net.run,f,value);
    snapshot.score=model.lastScore;snapshot.run=model.net.run;snapshot.similarity=value.sim;
    snapshot.action=action;snapshot.result=decision;snapshot.route=value.route;
    return decision;""")
if history:
    # Observe the sealed FIR output and filter only proposed cuts.
    front=target/'main/residual/front.cpp'
    substitute(front,'#include "spectrum.hpp"','#include "spectrum.hpp"\n#include "../acoustic_history.hpp"')
    anchor='s.data[t]={s.window[t]*(mic-echo[j]),s.window[t]*echo[j]};'
    substitute(front,anchor,'acoustic::history.tap(t,mic,mic-echo[j],pcm[2*t+1]);\n                '+anchor)
    substitute(stream,'model={};','acoustic::history.reset(); model={};')
    substitute(stream,'front.frame(pcm','acoustic::history.beginFrame(); front.frame(pcm')
    substitute(stream,'guard.step(playing,','acoustic::history.step(guard,playing,')
    with (target/'main/CMakeLists.txt').open('a') as out:
        out.write('\ntarget_compile_definitions(${COMPONENT_LIB} PRIVATE MINUTE_HISTORY=1)\n')
    if simulation:
        substitute(stream,'row->action=snapshot.action;', 'row->reserved=acoustic::history.last;row->action=snapshot.action;')
        for key in ('USE_TRACE_FACILITY','GENERATE_RUN_TIME_STATS'):
            name='CONFIG_FREERTOS_'+key
            substitute(target/'sdkconfig','# '+name+' is not set',name+'=y')
if shadow:
    # No Wi-Fi credentials or provider in the speaker-only build.
    for name in ['stream.cpp','scope.hpp','temporal.hpp','guard.hpp']:
        path=Path('main/turn-guard')/name
        assert (target/path).read_bytes()==(Path('.private/pause-wifi/pause-sim')/path).read_bytes()
    with (target/'main/CMakeLists.txt').open('a') as out:
        out.write('\ntarget_compile_definitions(${COMPONENT_LIB} PRIVATE MINUTE_SHADOW=1)\n')
if simulation:
    import re
    token=Path('.private/gate-d/device').read_text()
    assert re.fullmatch(r'mma1\.miss-minute\.[a-f0-9]{32}\.[a-zA-Z0-9_-]{86}',token)
    folder=target/'build-gate-d'
    folder.mkdir(exist_ok=True)
    (folder/'identity.h').write_text('#define GATE_D_TOKEN '+json.dumps(token)+'\n')
    (folder/'identity.h').chmod(0o600)
    # Use the known acoustic fixture level in RAM only.
    main=target/'main/main.cpp'
    code=main.read_text().replace('#if defined(MINUTE_FROZEN_DUPLEX) || defined(MINUTE_SHADOW)\n    volume.store(80)', '#ifdef MINUTE_GATE_D\n    volume.store(80)')
    assert '#ifdef MINUTE_GATE_D\n    volume.store(80)' in code
    main.write_text(code)
f=str(src.resolve())
subprocess.run(['docker','run','--rm','--pull=never','--network','none',
                '-e','MINUTE_GATE_D='+str(int(simulation)),'-e','MINUTE_RESPONSE_SCOPE=1','-e','MINUTE_DSP_AB='+str(int(lab)),
                '-v',str(target.resolve())+':'+f,'-w',f,'espressif/idf:v5.5.4',
                'idf.py','-B','build-gate-d' if simulation else 'build-dsp-ab' if lab else 'build','build'],check=True)
