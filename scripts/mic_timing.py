"""One physical long hold. Measure both signals in memory and emit timing only."""
import argparse
import re
import subprocess
import time
import zlib
import numpy as np
import live
import relay

def segments(power,threshold,origin=0):
    groups=[]
    for i in np.flatnonzero(power>threshold):
        t=int(i)*20+origin
        if groups and t-groups[-1][1]<=140:groups[-1][1]=t+20
        else:groups.append([t,t+20])
    return [[max(0,a),b] for a,b in groups if b-a>=80]

def overlap_latency(cut,delay,far,low,high):
    """Return a range in ms. Reject pauses, ambiguous onsets and unrelated speech."""
    # The cut tick is the first muted DAC frame. Verify that there was
    # speaker energy immediately before it and at both near-end onsets.
    stop=cut+delay
    estimates=[]
    for intervals in (low,high):
        matches=[a for a,b in intervals if cut-1800<=a<cut and b>=cut-500]
        if len(matches)!=1:return None
        start=matches[0]
        if not any(a<=start and b>=stop for a,b in far):return None
        estimates.append(stop-start)
    if abs(estimates[0]-estimates[1])>120:return None
    return max(0,min(estimates)-20),max(estimates)+20

FRAME=np.dtype([('tick','<u4'),('cuts','<u4'),('audio','<i2',(2,480))])

def windows_from_trace(data):
    frames=np.frombuffer(data,dtype=FRAME)
    frames=frames[np.argsort(frames['tick'],kind='stable')]
    return np.split(frames,np.flatnonzero(np.diff(frames['tick'])>60)+1)

def analyze(frames):
    print('Window begins at call ms',int(frames['tick'][0]),'times below relative to window')
    if len(frames)<30:raise RuntimeError('Test too short')
    events=np.flatnonzero(np.diff(frames['cuts'],prepend=frames['cuts'][0]))*20
    print('Duration, worst tick, cuts (ms)',int(frames['tick'][-1]-frames['tick'][0]),int(np.max(np.diff(frames['tick']))),events.tolist())
    pcm=frames['audio']
    filtered=subprocess.run(['node','test/mic-filter.mjs'],cwd=relay.BASE/'backend',input=pcm.tobytes(),stdout=subprocess.PIPE,check=True)
    near=np.frombuffer(filtered.stdout,dtype='<i2').reshape(-1,480)
    def rms(x):return np.sqrt(np.mean(x.astype(float)**2,axis=1))
    mic,far=pcm[:,0,:],pcm[:,1,:]
    if not np.any(far):print('No reply on speaker');return
    # Positive lags align actual sound captured at the mic with the PCM
    # handed to I2S. Use phase weighting to reduce pitch ambiguity.
    m=mic.ravel().astype(float)
    f=far.ravel().astype(float)
    n=1<<(len(m)+6000).bit_length()
    product=np.fft.rfft(m,n)*np.fft.rfft(f,n).conj()
    corr=np.abs(np.fft.irfft(product/(np.abs(product)+1e-8),n)[:4800])
    delay=int(np.argmax(corr))
    strength=corr[delay]/max(float(np.median(corr)),1e-8)
    print('Acoustic delay ms, peak/median',round(delay/24,1),round(strength,1))
    # Independent estimate of onset. Fit the speaker->mic response robustly
    # across voiced windows, so the production gate can't hide a missed onset.
    if strength>7 and len(f)>4096:
        padded=np.pad(f,(delay,0))[:len(m)]
        def windows(x):
            return np.lib.stride_tricks.sliding_window_view(x,2048)[::512]
        win=np.hanning(2048)
        farwin=windows(padded)
        loud=rms(farwin)>350
        if loud.sum()>=8:
            X=np.fft.rfft(farwin[loud]*win)
            Y=np.fft.rfft(windows(m)[loud]*win)
            coeffs=np.conj(X)*Y/(np.abs(X)**2+300**2)
            H=np.median(coeffs.real,axis=0)+1j*np.median(coeffs.imag,axis=0)
            impulse=np.fft.irfft(H)
            impulse[1152:-96]=0
            estimate=np.fft.irfft(np.fft.rfft(padded,n)*np.fft.rfft(np.roll(impulse,96),n),n)[96:96+len(m)]
            power=rms((m-estimate).reshape(-1,480))
            leakage=rms(padded.reshape(-1,480))
            scale=float(np.median(power[leakage>350]/leakage[leakage>350]))
            print('Echo subtraction residual scale',round(scale,4))
            intervals=[]
            for floor in (25,70):
                intervals.append(segments(power,np.maximum(floor,2.4*scale*leakage)))
                print('Independent mic intervals ms',floor,intervals[-1])
            # Use uninterrupted DAC energy, without the 140 ms grouping
            # used in the human-readable list of utterances.
            echo_delay=round(delay/24)
            voiced=np.flatnonzero(rms(far)>70)
            spans=[(int(g[0])*20+echo_delay,(int(g[-1])+1)*20+echo_delay)
                   for g in np.split(voiced,np.flatnonzero(np.diff(voiced)>1)+1) if g.size]
            for at in events:
                estimate=overlap_latency(int(at),echo_delay,spans,*intervals)
                print('Cut at',int(at),'ms. Estimated acoustic stop range in ms',
                      estimate if estimate and np.max(np.diff(frames['tick']))<=30 else 'inconclusive')
    print('Speaker intervals ms',segments(rms(far),70,round(delay/24)))
    for threshold in (20,45,90):
        print('Filtered microphone intervals ms, threshold',threshold,segments(rms(near),threshold,-40))
    print('Mic peak, clipping percent',int(np.max(np.abs(m))),round(np.mean(np.abs(m)>=32760)*100,2))
    print('20ms RMS by 1s block (mic, filtered, speaker)')
    for i in range(0,len(frames),50):
        print(i//50,*[int(np.max(rms(x[i:i+50]))) for x in (mic,near,far)])

def run(wait_seconds=120,long_call=False):
    command=b'PTIMINGCALL\n' if long_call else b'PTIMING\n'
    with relay.open_badge() as uart:
        live.connect(uart)
        for _ in range(25):
            uart.write(b'PNET\n')
            if uart.readline().strip()==b'MMA1 NET 1 1 1':break
            time.sleep(.5)
        else:raise RuntimeError('Badge offline')
        uart.write(command)
        line=uart.readline().strip()
        if not re.fullmatch(rb'MMA1 ARMED [a-f0-9]{8}',line):raise RuntimeError('Arm failed')
        print(line.decode(),flush=True)
        end=time.monotonic()+wait_seconds
        renew=time.monotonic()+90
        uart.timeout=1
        data=None
        while time.monotonic()<end:
            line=uart.read_until(b'\n',128).strip()
            if line==b'MMA1 MEASURING':
                end=time.monotonic()+(225 if long_call else 50)
                renew=float('inf')
            elif time.monotonic()>=renew:
                uart.write(command)
                renew=time.monotonic()+90
            if re.fullmatch(rb'MMA1 (MEASURING|NO_MEMORY|TIMED|CLOCK|AUDIO|RX|LINK|BUFFER|GAPS)( [0-9a-f]+)*',line):
                print(line.decode(),flush=True)
                if line.startswith((b'MMA1 TIMED',b'MMA1 NO_MEMORY')):break
            match=re.fullmatch(rb'MMA1 TRACE ([a-f0-9]{8}) (\d+) ([a-f0-9]{8})',line)
            if match:
                size=int(match[2])
                if size>1250*1928 or size%1928:raise RuntimeError('Unexpected length')
                uart.write(b'READ '+match[1]+b'\n')
                uart.timeout=18
                data=uart.read(size)
                if len(data)!=size or zlib.crc32(data)!=int(match[3],16):raise RuntimeError('Incomplete trace')
                uart.timeout=1
        uart.write(b'PDISARM\n')
        if data:
            for frames in windows_from_trace(data):
                if len(frames)>=30:analyze(frames)
                else:print('Insufficient contiguous audio for onset estimate')
        else:print('No diagnostic audio captured')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--long-call',action='store_true',help='Retain two timing windows while the conversation continues')
    run(long_call=parser.parse_args().long_call)
