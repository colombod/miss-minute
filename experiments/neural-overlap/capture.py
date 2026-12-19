"""Encode simulated ADC frames or real four-slot PCM, then stream locally."""
from pathlib import Path
import argparse, json, struct, subprocess
import numpy as np
from scipy.signal import resample_poly
from signal_io import D,load
from online import Front
ENCODER=D/'target/verify'

def tdm(m,r):
    assert len(m)==len(r)
    # Host stimulus preparation only. A real device already has 24 kHz samples.
    values=resample_poly(np.stack((m,r)),3,2,axis=1)
    n=values.shape[1]//480*480
    a=np.zeros((n,4),'<i2')
    raw=np.rint(values[:,:n]*32768.)
    if np.max(raw)>32767 or np.min(raw)<-32768:raise ValueError('clipped input')
    a[:,0],a[:,1],a[:,3]=raw[1],raw[0],raw[0]
    return a.tobytes()

def encode(data):
    if not data or len(data)%3840:raise ValueError('expected whole 20 ms frames of four-slot PCM')
    buf=subprocess.run([ENCODER,'--pipe'],input=data,capture_output=True,check=True).stdout
    if len(buf)!=len(data)//3840*1284:raise RuntimeError('capture length')
    return buf

def process(worker,buf):
    worker.reset()
    times=[]
    output=bytearray()
    for seq,i in enumerate(range(0,len(buf),1284)):
        if struct.unpack_from('<I',buf,i)[0]!=seq:raise ValueError('sequence')
        frame=worker.push(seq,buf[i+4:i+1284])
        received,decision=struct.unpack_from('<II',frame)
        if received!=seq or len(frame)!=968:raise ValueError('framing')
        if decision:times.append((seq+1)*20)
        output.extend(frame[8:])
    return times,output

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tdm',type=Path,help='24 kHz LE s16 slots ref, left, unused, right')
    parser.add_argument('--pcm',type=Path,help='optional private 24 kHz LE s16 provider input after gain')
    args=parser.parse_args()
    buf=encode(args.tdm.read_bytes())
    worker=Front()
    try:times,pcm=process(worker,buf)
    finally:worker.close()
    if args.pcm:
        with args.pcm.open('xb') as f:
            args.pcm.chmod(0o600)
            f.write((np.frombuffer(pcm,'<i2').astype('i')*11).clip(-32768,32767).astype('<i2').tobytes())
    print(json.dumps(dict(frames=len(buf)//1284,decisionsMs=times)))
if __name__=='__main__':main()
