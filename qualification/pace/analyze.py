from pathlib import Path
import numpy as np,ctypes as ct,json,hashlib,struct,sys
sys.path.insert(0,'scripts')
from acoustic import correlate
B=Path('.private/pace')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
pair=np.fromfile(B/'pair.pcm','<i2').reshape(-1,960)
trace=json.loads((B/'trace.json').read_text())[:len(pair)]
assert len(trace)==len(pair)==1403
mic,ref=pair.reshape(-1,2).astype(float).T
ask=np.fromfile('.private/gate-c-voice/ask5.pcm','<i2').astype(float)
off,conf=correlate(mic[23000*24::3],ask[::3])
onset=23000+off
print('onset',onset,conf)
coef=Path('.private/history-wifi/history-sim/main/paired-intent/weights.hpp').read_text().split('coeff[]={')[1].split('}')[0]
h=np.fromstring(coef.replace('f','').strip().strip(','),sep=',')
pred=np.convolve(ref,h[::-1])[:len(ref)]
delay=np.r_[np.zeros(8),mic[:-8]]
err=delay-pred
def rms(x):return round(float(np.mean(x*x)**.5),2)
def align(start,k):
 src=np.fromfile(B/f'{k}.pcm','<i2').astype(float)
 a=ref[start*480:(start+460)*480]
 n=1<<20
 corr=np.fft.irfft(np.fft.rfft(a,n)*np.fft.rfft(src,n).conj(),n)
 off=int(np.argmax(abs(corr[:4801])))
 x=a[off:off+len(src)]
 env=lambda v:abs(v.reshape(-1,240)).mean(1)
 return dict(offset=off,startMs=start*20+off/24,envelope=float(np.corrcoef(env(x),env(src))[0,1]))
sync=[align(378,65),align(928,414)]
print('alignment',sync)
lib=ct.CDLL('.private/history-wifi/history-sim/host.dylib')
lib.observe_frame.argtypes=[ct.c_void_p,ct.c_uint64]
lib.observe_frame.restype=ct.c_uint8
lib.read_scope_trace.argtypes=[ct.c_void_p]
lib.begin_session()
log=[];scores=[]
for j,(x,row) in enumerate(zip(pair,trace)):
 decision=lib.observe_frame(x.ctypes.data,row[2])
 snap=ct.create_string_buffer(32)
 lib.read_scope_trace(snap)
 _,_,_,_,run,sim,score,decision,route,action,flags=struct.unpack('<6If4B',snap.raw)
 scores.append(score)
 span=slice(j*480,(j+1)*480)
 log.append(dict(at=row[0],id=row[2],sequence=row[3],run=run,score=round(score,4),sim=round(sim/65536,3),decision=decision,route=route,flags=flags,mic=rms(mic[span]),ref=rms(ref[span]),residual=rms(err[span]),pred=rms(pred[span])))
delta=float(max(abs(np.array(scores)-np.array(trace)[:,6])))
cuts=[r for r in log if r['decision']==1]
print('model delta',delta,'cuts',cuts)
print('proposals',[(r['at'],r['flags']) for r in log if r['flags']][:45])
print('near',[(r['at'],r['score'],r['run'],r['decision'],r['flags']) for r in log if onset-40<r['at']<onset+360])
print('prompt drive',rms(ref[int(onset*24):int(onset*24)+480]))
(B/'frames.json').write_text(json.dumps(log))
(B/'result.json').write_text(json.dumps(dict(onset=onset,confidence=conf,alignment=sync,scoreDelta=delta,cuts=cuts,pair=sha(B/'pair.pcm'),trace=sha(B/'trace.json'),micFloor=rms(mic[24000:144000]),promptDrive=rms(ref[int(onset*24):int(onset*24)+480]))))
