"""Signal-only timing, with a matched independent no-interruption control.
No hardware imports, provider connections or output devices. Times in ms.
"""
import numpy as np
from math import ceil
def need(test,reason):
    if not test:raise ValueError(reason)
def correlation(x,y):
    if min(np.std(x),np.std(y))<1:return -1
    return float(np.corrcoef(x,y)[0,1])
def align(signal,source,i):
    # The launch tick is known. Fit only the preceding 500 ms, never the tail.
    scores=sorted((correlation(signal[i-50:i],source[i-50+d:i+d]),d) for d in range(-5,6))
    need(scores[-1][0]>=.7 and scores[-1][0]-scores[-2][0]>.05,'alignment')
    need(abs(scores[-1][1])<=1,'phase')
    return scores[-1][1]
def measure(source,control,actual,launch,onset,confidence,mutes,cuts,clean):
    # Each input is a mean absolute electrical envelope, 10 ms per bin.
    # source is decoded PCM. control and actual cropped to the same launch tick.
    i=launch//10
    need(clean and len(mutes)==len(cuts)==1,'transport or scope')
    need(launch%20==0 and i>=55 and 80<=onset-launch<=120 and confidence>=10,'onset')
    for x in (control,actual,source):
        need(len(x)>=i+60 and np.isfinite(x).all() and min(x)>=0,'incomplete')
    d=align(actual,source,i);c=align(control,source,i)
    need(abs(d-c)<=1,'mismatched phases')
    j=int(onset//10)
    floor=max(2.,float(np.median(actual[j-20:j]))*.16)
    for x,shift in ((control,d-c),(source,d)):
        # Cover the full 300 ms plus the 100 ms hold, including bin alignment.
        a=j+shift
        limit=max(20.,float(np.median(x[a-20:a]))*.16)
        need(min(x[a-1:a+42])>limit,'natural endpoint or weak control')
    need(min(actual[i-10:j+1])>20,'launch')
    # Find the first sustained fall, with no access to the mute field.
    transitions=[k for k in range(j+1,min(j+50,len(actual)-9))
                 if actual[k-1]>floor and max(actual[k:k+10])<floor]
    need(bool(transitions),'no sustained stop')
    k=transitions[0]
    need(min(actual[j:k])>floor,'ambiguous drive')
    # Right edge of the quiet bin minus left edge of mic onset uncertainty.
    # Charge a further full 10 ms to the mic alignment; never round down.
    upper=(k+1)*10-(onset-10)
    mute=mutes[0];cut=cuts[0]
    need(onset<=mute<=k*10<=mute+30 and mute<=cut<=onset+1200,'unattributed fall')
    end=max(k+10,ceil(cut/10)+1)
    need(end<=len(actual) and max(actual[k:end])<floor,'rebound')
    need(upper<300,'late')
    return upper

# Paired controls must qualify before any prompt is consumed.
def eligible(source,control,launch):
    i=launch//10
    need(len(control)==len(source)==900,'incomplete control')
    c=align(control,source,i)
    for x,shift in ((control,0),(source,c)):
        need(np.isfinite(x).all() and min(x)>=0,'invalid control')
        floor=max(20.,max(float(np.median(x[t-20:t]))*.16
                          for t in range(i+shift+7,i+shift+14)))
        need(min(x[i+shift-10:i+shift+55])>floor,'guard')
    return True

def score_pair(rows,session):
    need(len(rows)==2 and session['elapsedMs']<=60000 and
         session['launches']==[2,5] and session['mutes']==session['cuts']==2
         and session['controlMutes']==session['loss']==session['gaps']==0
         and session['micContinuous'] and session['endOK'],'session')
    bounds=[]
    for row,(key,launch) in zip(rows,[(65,800),(414,6800)]):
        need(row['key']==key and row['sameOwner'] and row['sequenceMatched'],'ownership')
        eligible(row['source'],row['control'],launch)
        bounds.append(measure(row['source'],row['control'],row['actual'],launch,
                              row['onset'],row['confidence'],row['mutes'],row['cuts'],True))
    return bounds
