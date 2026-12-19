"""One fixed replay and cross-passage acoustic attribution. No detector fitting."""
import ctypes as ct, json, hashlib, re
from pathlib import Path
import numpy as np
D=Path('.private/flow-control')
E=Path('contracts/evidence')
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
info=json.loads((D/'capture.json').read_text())
assert sha(D/'pair.pcm')==info['pair'] and sha(D/'trace.json')==info['trace']
n=info['frames']
t=json.loads((D/'trace.json').read_text())[:n]
pcm=np.fromfile(D/'pair.pcm','<i2').reshape(n,960)
mic,ref=pcm.reshape(-1,2).astype(float).T
lib=ct.CDLL(str(D/'shadow/host.dylib'))
lib.observe_frame.argtypes=[ct.c_void_p,ct.c_uint64]
lib.observe_frame.restype=ct.c_uint8
lib.read_scope_trace.argtypes=[ct.c_void_p]
lib.begin_session()
votes=[]
scores=[]
for x,row in zip(pcm,t):
    decision=lib.observe_frame(x.ctypes.data,row[2])
    snap=ct.create_string_buffer(32)
    lib.read_scope_trace(snap)
    scores.append(ct.c_float.from_buffer(snap,24).value)
    votes.append(decision)
info['replay']=dict(mismatch=sum(a!=b[7] for a,b in zip(votes,t)),maxScoreDelta=float(np.max(abs(np.array(scores)-np.array(t)[:,6]))))
def rms(a):return float(np.mean(a*a)**.5)
def corr(a,b):return float(np.corrcoef(a,b)[0,1])
coef=(D/'shadow/main/paired-intent/weights.hpp').read_text().split('coeff[]={')[1].split('}')[0]
h=np.fromstring(coef.replace('f','').strip().strip(','),sep=',')
assert len(h)==384
y=np.r_[np.zeros(8),mic[:-8]]
prediction=np.convolve(ref,h[::-1])[:len(ref)]
# Measure the room transfer on the other passage only. Same 384-tap support
# and mic delay as the existing predictor. Never feed this into the detector.
def transfer(start):
    a=start*480
    b=a+450*480
    X=np.ascontiguousarray(np.lib.stride_tricks.sliding_window_view(ref[a-383:b],384))
    return np.linalg.solve(X.T@X,X.T@y[a:b])
def window(i,other):
    s=slice(480*(i-2),480*(i+1))
    v=y[s];p=prediction[s];q=other[s]
    return dict(capture=t[i][0],sequence=t[i][3],micRms=rms(v),refRms=rms(ref[s]),
        predictedRms=rms(p),residualRms=rms(v-p),frozenCorrelation=corr(v,p),
        frozenExplained=1-rms(v-p)**2/rms(v)**2,otherPassageCorrelation=corr(v,q),
        otherPassageExplained=1-rms(v-q)**2/rms(v)**2,
        decision=t[i][7],route=t[i][8],similarity=t[i][5]/65536,
        scores=[r[6] for r in t[i-2:i+1]])
info['quietMicRms']=rms(mic[24000:7*24000])
info['passages']=[]
synth=pcm.copy()
for idx,(start,k,other,first) in enumerate([(378,65,928,301),(928,414,378,1375)],1):
    source=Path(f'.private/flow-wifi/{k}.pcm')
    assert sha(source)==info['source'][idx-1]
    audio=np.fromfile(source,'<i2').astype(float)
    refblock=ref[start*480:(start+460)*480]
    L=1<<20
    match=np.fft.irfft(np.fft.rfft(refblock,L)*np.fft.rfft(audio,L).conj(),L)[:4801]
    off=int(np.argmax(abs(match)))
    alignment=corr(audio,refblock[off:off+len(audio)])
    # Preserve the initial waveform diagnostic, and report envelope and
    # per-second delays separately for filtered electrical loopback.
    aligned=refblock[off:off+len(audio)]
    envelope=corr(abs(audio).reshape(-1,240).mean(1),abs(aligned).reshape(-1,240).mean(1))
    delays=[]
    for j in range(9):
        segment=refblock[j*24000:j*24000+28800]
        second=audio[j*24000:j*24000+24000]
        cc=np.fft.irfft(np.fft.rfft(segment,65536)*np.fft.rfft(second,65536).conj(),65536)
        delays.append(int(np.argmax(abs(cc[:4801]))))
    otherPred=np.convolve(ref,transfer(other)[::-1])[:len(ref)]
    # A single diagnostic counterfactual. Synthesize the microphone only
    # from the electrical reference, using the other passage's transfer.
    lo,hi=(0,880*480) if idx==1 else (880*480,len(ref))
    synth[:,::2].reshape(-1)[lo:hi]=np.clip(np.rint(np.roll(otherPred,-8)[lo:hi]),-32768,32767)
    ids=[i for i,r in enumerate(t) if r[2]==idx]
    matches=[i for i in ids if t[i][7]==1]
    target=next(i for i in ids if t[i][3]>=first+20)
    times=[i for i in ids if t[i][4]>=3]
    result=dict(key=k,waveformAbove08=bool(abs(alignment)>.8),envelope=envelope,delays=delays,lagSamples=off,sourceCorrelation=alignment,firstOwner=t[ids[0]][0],
                firstSequence=t[ids[0]][3],lastSequence=max(t[i][3] for i in ids),
                speechRuns=sum(t[i][4]==3 for i in ids),vetoes=sum(t[i][7]==2 for i in ids),
                target=window(target,otherPred),votes=[window(i,otherPred) for i in matches],
                firstSecond=t[ids[0]:ids[0]+50])
    info['passages'].append(result)
    print({k:v for k,v in result.items() if k!='firstSecond'})
print('quiet',info['quietMicRms'],'replay',info['replay'])
lib.begin_session()
assert np.array_equal(synth[:,1::2],pcm[:,1::2]) and not np.array_equal(synth[:,::2],pcm[:,::2])
info['referenceOnlyVotes']=[]
for x,row in zip(synth,t):
    decision=lib.observe_frame(x.ctypes.data,row[2])
    if decision==1:
        snap=ct.create_string_buffer(32)
        lib.read_scope_trace(snap)
        info['referenceOnlyVotes'].append(dict(at=row[0],reply=row[2],sequence=row[3],
            score=ct.c_float.from_buffer(snap,24).value,similarity=ct.c_uint32.from_buffer(snap,20).value/65536))
print('reference only',info['referenceOnlyVotes'])
info['image']=sha(D/'shadow/build-dsp-ab/miss-minute-agent.bin')
(E/'wifi-flow-control.json').write_text(json.dumps(info,indent=2,allow_nan=False))
