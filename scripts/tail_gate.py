"""One fixed USB gate. Captures only when explicitly requested. Logs no audio."""
import argparse,json,os
from pathlib import Path
import numpy as np
from duplex_lab import stimulus
from speaker_guard import analyze,fixture_pairs,validate
from dsp_ab import open_badge,ping,read,run,require

profiles=('count','repeat','holdout')
controls=('echo','echo-room','echo-fan','echo-late')

def far_source(profile):
    if profile=='holdout':
        far=np.zeros(240000)
        for i in range(9):
            x=np.fromfile(Path('.private/gate-c-voice')/f'{11+i}.pcm','<i2')
            at=24000*i+9600
            far[at:at+len(x)]=np.rint(.75*x)
    else:
        far=np.rint(read('badge-bench-count')[3600*24:13600*24]*.35)
        far[-9600:]=0
    return far

def pause_pair(base):
    # Use the actual electrical reference to locate the last voiced frame.
    level=np.sqrt(np.mean(base[:,1].astype(float).reshape(-1,480)**2,axis=1))
    last=int(np.flatnonzero(level>20)[-1])+1
    at=(last+5)*480
    clip=read('follow')*.10
    size=at+len(clip)+240*24
    require(size<=600*480,'Fixture too long')
    x=np.pad(base,((0,max(0,((size+479)//480)*480-len(base))),(0,0))).astype(float)
    x[at:at+len(clip),0]+=clip
    require(abs(x).max()<32767,'Clipped pause')
    return x.round().astype('<i2'),[(at,clip)]

def check(name,rows):
    for r in rows:
        m=r['metrics']
        require(m['FDPROFILE']==[0,4,96] and m['FDLOSS']==[0,0,0] and not m['FDAFE'][1],'Profile or scheduling')
        require(r['command']==('FDTAIL' if r['case'].startswith('fault') else 'FDNORMAL'),'Unexpected injection')
    if name=='silent':
        require([r['case'] for r in rows]==[*controls,'fault500','fault468'],'Incomplete controls')
        for r in rows:
            require(not r['ducks_ms'],'Unexpected reduction')
            if r['command']=='FDTAIL':
                require(r['prior_periodic_ms'] and r['blocked_ms'] and not r['periodic_ms'],'Fault not exercised')
                require(r['frames']*20 in r['prior_periodic_ms'],'Last frame not tested')
    else:
        validate(rows[:4])
        require(len(rows)==5 and rows[4]['case']=='pause','Missing pause')
        r=rows[4]
        require(len(r['ducks_ms'])==1 and 0<=r['ducks_ms'][0]-r['scores'][0]['start_ms']<=300,'Missed pause')

def execute(folder,name):
    report=folder/(name+'.json')
    require(not report.exists(),'Refusing to overwrite an attempt')
    rows=[]
    with open_badge() as w:
        boot=ping(w)
        info=dict(boot=boot.decode(),runs=rows)
        def trial(key,x,q=(),fault=False):
            require(ping(w)==boot,'Reboot')
            row=analyze(w,name+'-'+key,x,q,folder if (folder/'trace').is_file() else None,fault=fault)
            row['case']=key
            rows.append(row)
            report.write_text(json.dumps(info,indent=2)+'\n')
        if name=='silent':
            for key in controls:trial(key,stimulus(key))
            for ticks in [500,468]:
                x=stimulus('echo')[:ticks*480].copy()
                x[-24000:]=0
                trial('fault'+str(ticks),x,fault=True)
        else:
            info['capture'],base,_=run(w,'FDCAPTURE',far_source(name))
            for case,x,q in fixture_pairs(base):trial(case,x,q)
            trial('pause',*pause_pair(base))
        require(ping(w)==boot,'Reboot')
    check(name,rows)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('name',choices=['silent',*profiles])
    args=p.parse_args()
    os.umask(0o077)
    execute(args.folder,args.name)
