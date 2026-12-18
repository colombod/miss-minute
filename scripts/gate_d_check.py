"""Acceptance checks run on aggregate evidence. No network or provider imports."""
from gate_a import require,validate
from gate_b import check
import gate_c as c
import gate_c_noise as noise

normal={'control','a65','a72','a80','speech','noise','challenge','session','ping'}
faults={'drop','outage','repeat','stall','slow50','slow100','slow200','jitter','tap'}
def verify(r,elf):
    mode=r['mode'];m=r['telemetry']
    n=m['DSTART'][0]
    seq,cuts,repairs=m['DCOUNTS']
    require(not r['replayed'],'Output sequence reused')
    require(mode in normal|faults|{'resume'},'Unknown mode')
    require(m['ROOMELF']==elf and m['ROOMVOL']==[r['volume'],80],'Build or volume mismatch')
    require(m['DEND'][1]==int(r['boot'],16)==m['DSTART'][1],'Boot changed')
    require(m['FDLOSS']==[0,0,0] and m['FDCPU']==[0,0,1] and m['ROOMCLIP']==[0,0,0],'Loss, clipping or CPU')
    require(m['FDAFE'][1]==0 and m['FDRUN'][0]>=seq*2 and m['FDAFE'][0]>=seq*320//512-4,'AFE stalled')
    require(r['batches']>0 and len(r['rtt'])==4 and sorted(r['rtt'])==r['rtt'],'Incomplete RTT observations')
    require(cuts==len(r['cuts']) and m['FDDUCK'][0]==len(r['ducks']),'Events mismatch')
    if mode=='repeat':
        require(repairs==2 and m['DEND'][0]==0 and seq<n and r['recoveryFrames']>0,'Repair exhaustion')
        return
    if mode=='tap':
        require(repairs==1 and seq<n and m['DEND'][0]==1 and r['recoveryFrames']>0,'Tap ignored')
        return
    require(seq==n and m['DEND'][0]==1,'Incomplete streaming')
    if mode in {'drop','outage','resume'}:
        require(repairs==1 and r['recoveryFrames']>0 and r['postRepairPlayed']>=100,'Failed to recover')
        require(not r['duringRepairPlayed'],'Played while repairing')
        if mode=='resume':verify_resume(r)
        return
    require(repairs==r['recoveryFrames']==0 and r['batches']>=n//3-12,'Unexpected disconnect')
    require(m['ROOMTIME'][1:]==[0,0],'Underrun')
    if mode in normal:
        require(r['rtt'][0]<=100 and r['rtt'][1]<=200,'RTT over budget')
    if mode in {'speech','noise'}:
        require(r['noise']==(mode=='noise') and r['scale']==.25,'Wrong stimulus')
        check(r,elf,wireless=True)
    elif mode=='challenge':noise.verify(r,elf)
    elif mode=='session':c.verify(r,elf)
    elif mode=='control':
        windows=r['windows']
        require(len(windows)==len(r['cuts'])==len(r['ducks'])==2,'Control count')
        for i,x in enumerate(windows):
            require(x['at']==[3000,8400][i] and x['confidence']>=10 and x['before']>5
                    and x['duck'] is not None and x['low'] is not None and x['cut'] is not None
                    and 0<=x['duck']<=x['low']<=300 and x['duck']<=x['cut']<1200 and not x['rebound']
                    and x['onset']+x['cut']==r['cuts'][i] and x['onset']+x['duck']==r['ducks'][i],
                    'Acoustic re-arm control failed')
        validate(r,elf,80,True,acoustic_onsets=[x['onset'] for x in windows])
    elif mode.startswith('a'):validate(r,elf,80)
    else:
        require(r['played']>=n-140 and not r['ducks'] and not r['cuts'],'Unintended stop')
        if mode.startswith('slow'):require(r['rtt'][0]>=int(mode[4:]),'Delay not observed')
        if mode=='stall':require(r['rtt'][-1]>=500,'Stall not observed')

def verify_resume(r):
    require(r['inputs']==list(range(1,8)) and len(r['recognized'])==7,'Missing request')
    for i,x in enumerate(r['recognized']):
        require(x['match']==i+1 and x['confidence']>=10,'Prompt not recognized')
    require([int(w['key']) for w in r['words'] if w['key'].isdigit()]==list(range(1,51)),'Broken count')
    require([w['key'] for w in r['words'] if not w['key'].isdigit()]==['reply2','reply3','reply5','reply7'],'Answer sequence')
    require(all(w['ratio']>=.9 and w['reference']>=.65 and w['credited']>=7 for w in r['words']),'Incomplete word')
    require(len(r['boundaries'])==len(r['checkpoints'])==len(r['cuts'])==len(r['ducks'])==2,'Unexpected cut')
    for k,i in enumerate((1,4)):
        x=r['external'][i]
        require(x['active'] and x['onset']<=r['ducks'][k]<=r['cuts'][k]<x['onset']+1200,'Late interruption')
        before,after=r['boundaries'][k]
        require(before+1==after==r['checkpoints'][k],'Wrong resume')
    require(r['restored']==r['boundaries'][-1][0] and r['duplicates']==r['stale']==0,'Bad restored state')
    require(len(r['external'])==8 and all(x['confidence']>=10 for x in r['external']),'External evidence incomplete')
    require(r['external'][-1]['active'],'Unverified noise overlap')
    require(r['post50'] and r['words'][-1]['key']=='reply7','No final follow-up')
