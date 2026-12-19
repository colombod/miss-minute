"""One counterfactual diagnostic, never a hardware authorization."""
import ast,hashlib,subprocess,json
from pathlib import Path
import numpy as np
from overlap import frames,level,measure,check,select,twins
lock=Path('.private/embedded-interrupt')
binary=lock/'replay'
src=Path('scripts/duplex_lab.py')
lab=Path('.private/eve-audio')
evidence=Path('contracts/evidence')
sealed=json.loads((evidence/'embedded-interrupt.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for p,h in sealed['hashes'].items():
    if sha(Path(p))!=h:raise RuntimeError('unsealed input '+p)
tree=ast.parse(src.read_text())
tree.body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in ('read','stimulus')]
exec(compile(tree,str(src),'exec'))
original=read
words=[np.rint(read(w)/12) for w in ('stop','follow')]
def make(name,far):
    # Reuse the exact project room model, replacing only its speaker waveform.
    def substitute(n):
        if n!='sweep':raise ValueError(n)
        return np.pad(far,(29*24000,0))
    mixer=type(stimulus)(stimulus.__code__,dict(np=np,read=substitute,__builtins__=__builtins__))
    mic,ref=mixer(name).astype(float).T
    if not np.array_equal(ref,far):raise ValueError('clipped or mismatched reference')
    return mic
def observe(mic,ref):
    data=np.stack([mic.reshape(-1,480),ref.reshape(-1,480)],axis=1).astype('<i2')
    rows=subprocess.check_output([binary],input=data.tobytes(),timeout=10)
    a=np.loadtxt(rows.splitlines())
    if a.shape!=(500,11):raise ValueError('trace incomplete')
    return a
sweep=read('sweep')[29*24000:39*24000]
count=np.rint(read('badge-bench-count')[2200*24:12200*24]*.35)
report={'binary':sha(binary),'count':sha(lab/'badge-bench-count.pcm'),'legacy':{},'sources':{},'pairs':[]}
f=frames(sweep)
for t in (2000,6400):
    report['legacy'][t]=dict(minimum=level(f),rms=measure(f,t//20).round(2).tolist())
trials=[]
for label,ref in [('sweep',sweep),('count',count)]:
    times=select(ref)
    report['sources'][label]=dict(times=times,rms=[check(ref,t).round(2).tolist() for t in times])
    for case in ('echo','echo-room','echo-fan','echo-late'):
        control=make(case,ref)
        mix=control.copy()
        for t,word in zip(times,words):mix[t*24:t*24+len(word)]+=word
        twins(control,mix,ref,times,words)
        trials.append((label,case,times,control,mix,ref))
with (lock/'overlap-once').open('x') as out:json.dump(report,out)
for label,case,times,control,mix,ref in trials:
    c=observe(control,ref)
    m=observe(mix,ref)
    n=times[0]//20
    if not np.array_equal(c[:n,3:],m[:n,3:]):raise ValueError('non-causal observer')
    def edge(a):return [int(i)*20 for i in a[a[:,1]>0,0]]
    ce,me=edge(c),edge(m)
    row=dict(source=label,case=case,control_edges=ce,mixed_edges=me,events=[])
    for t,word in zip(times,words):
        a=t*24
        near=word[:7200]
        background=control[a:a+7200]
        ratio=10*np.log10(np.dot(near,near)/np.dot(background,background))
        event=[i-t for i in me if t<i<t+300]
        confound=[i-t for i in ce if t<i<t+300]
        row['events'].append(dict(at=t,ratio_db=round(float(ratio),2),candidate_ms=event,control_ms=confound,
            distinct=bool(event and not confound)))
    row['outside']= [i for i in me if not any(t<i<=t+len(word)/24 for t,word in zip(times,words))]
    report['pairs'].append(row)
with (evidence/'overlap-audit.json').open('x') as out:json.dump(report,out,indent=2);out.write('\n')
print(report['legacy'],report['sources'])
for p in report['pairs']:print(p['source'],p['case'],[(e['ratio_db'],e['candidate_ms'],e['control_ms']) for e in p['events']])
