"""Normal NLP before/after on identical in-memory recordings across an app-only update."""
import argparse, os, time, subprocess, json
from pathlib import Path
import numpy as np
from dsp_ab import open_badge,ping,read,plan,run,score,require,rms

def fixture_pairs(base):
    levels=np.sqrt(np.mean(base[:,1].astype(float).reshape(-1,480)**2,axis=1))
    first=np.flatnonzero(levels>max(20,float(levels.max())*.04))
    require(len(first)>0,'Silent speaker reference')
    trimmed=base[max(0,int(first[0])-2)*480:]
    q=plan(trimmed,read('stop'),read('follow'))
    yield 'lead',base,[]
    yield 'trim',trimmed,[]
    for key,scale in [('quiet',.035),('ordinary',.10)]:
        data=trimmed.astype(float)
        for at,x in q:data[at:at+len(x),0]+=x*scale
        require(abs(data).max()<32767,'Clipped mix')
        yield key,data.round().astype('<i2'),[(at,x*scale) for at,x in q]

def analyze(w,case,x,q,trace=None,*,fault=False):
    row,y,e=run(w,'FDTAIL' if fault else 'FDNORMAL',x)
    row['prior_periodic_ms']=(np.flatnonzero(e&128)*20+20).tolist()
    row['case']=case
    row['blocked_ms']=(np.flatnonzero(e&16)*20+20).tolist()
    row['periodic_ms']=(np.flatnonzero(e&32)*20+20).tolist()
    row['spectral_ms']=(np.flatnonzero(e&64)*20+20).tolist()
    row['scores']=[]
    for at,clip in q:
        s=score(y,e,at,clip)
        s['start_ms']=at//24
        s['ref_rms']=round(rms(x[at:at+4800,1]),1)
        s['duck_ms']=next((d-at//24 for d in row['ducks_ms'] if 0<=d-at//24<1500),None)
        row['scores'].append(s)
    if trace:
        data=b''.join(a.tobytes()+b.tobytes()+bytes([v]) for a,b,v in zip(x.reshape(-1,960),y.reshape(-1,480),e))
        result=subprocess.run([str(trace/'trace')],input=data,stdout=subprocess.PIPE,check=True)
        (trace/(case+'.csv')).write_bytes(result.stdout)
    print(case,row['ducks_ms'],[s['duck_ms'] for s in row['scores']],flush=True)
    return row

def main(folder):
    os.umask(0o077)
    require(not (folder/'baseline.json').exists(),'Existing results')
    results={}
    for phase in ('baseline','candidate'):
        if phase=='candidate':
            print('Holding fixture in RAM for up to 30 minutes. USB released.',flush=True)
            until=time.monotonic()+1800
            while not (folder/'candidate.ready').exists():
                require(time.monotonic()<until,'No candidate')
                time.sleep(2)
        with open_badge() as w:
            boot=ping(w)
            print(phase,boot,flush=True)
            rows=[]
            if phase=='baseline':
                far=np.rint(read('badge-bench-count')[3600*24:13600*24]*.35)
                far[-9600:]=0
                capture,base,_=run(w,'FDCAPTURE',far)
                pairs=list(fixture_pairs(base))
            for key,x,q in pairs:
                require(ping(w)==boot,'Unexpected restart')
                row=analyze(w,key,x,q,folder if phase=='baseline' else None)
                if phase=='candidate':
                    require(row['input_sha256']==results[key],'Different replay PCM')
                results[key]=row['input_sha256']
                rows.append(row)
                (folder/(phase+'.json')).write_text(json.dumps(dict(boot=boot.decode(),capture=capture,runs=rows),indent=2)+'\n')
            require(ping(w)==boot,'Unexpected restart')
            if phase=='candidate':validate(rows)

def validate(rows):
    require([r['case'] for r in rows]==['lead','trim','quiet','ordinary'],'Missing fixture')
    for row in rows:
        require(row['metrics']['FDPROFILE'][0]==0,'Normal NLP required')
        require(row['metrics']['FDLOSS']==[0,0,0] and row['metrics']['FDAFE'][1]==0,'Audio loss')
        expected=0 if row['case'] in ('lead','trim') else 2
        require(len(row['ducks_ms'])==len(row['scores'])==expected,'Unexpected local reduction count')
        for d,s in zip(row['ducks_ms'],row['scores']):
            require(0<=d-s['start_ms']<=(300 if row['case']=='ordinary' else 1500),'Late reduction')
            require(s['ref_rms']>=80,'No simultaneous speaker')

def holdout(folder,original=False):
    # Different source, first word timing, spacing and peak level.
    os.umask(0o077)
    file=folder/('count.json' if original else 'holdout.json')
    require(not file.exists(),'Existing holdout')
    far=np.zeros(240000)
    for i in range(9):
        x=np.fromfile(Path('.private/gate-c-voice')/f'{11+i}.pcm','<i2')
        at=24000*i+9600
        far[at:at+len(x)]=np.rint(.75*x)
    if original:
        far=np.rint(read('badge-bench-count')[3600*24:13600*24]*.35)
        far[-9600:]=0
    with open_badge() as w:
        boot=ping(w)
        capture,base,_=run(w,'FDCAPTURE',far)
        rows=[]
        for key,x,q in fixture_pairs(base):
            require(ping(w)==boot,'Reboot')
            rows.append(analyze(w,key,x,q,folder if (folder/"trace").is_file() else None))
            file.write_text(json.dumps(dict(boot=boot.decode(),capture=capture,runs=rows),indent=2)+'\n')
        require(ping(w)==boot,'Reboot')
        validate(rows)

def synthetic(folder):
    from duplex_lab import stimulus
    os.umask(0o077)
    file=folder/'synthetic.json'
    require(not file.exists(),'Existing synthetic report')
    with open_badge() as w:
        boot=ping(w)
        rows=[]
        for case in ['echo','echo-room','echo-fan','echo-late']:
            require(ping(w)==boot,'Reboot')
            rows.append(analyze(w,case,stimulus(case),[]))
            file.write_text(json.dumps(dict(boot=boot.decode(),runs=rows),indent=2)+'\n')
        require(ping(w)==boot,'Reboot')
        require(all(not r['ducks_ms'] for r in rows),'Unexpected speaker-only reduction')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--synthetic',action='store_true',help='Four silent echo controls')
    mode.add_argument('--count',action='store_true',help='Repeat the original acoustic count on candidate only')
    mode.add_argument('--holdout',action='store_true',help='New acoustic capture on candidate only')
    args=p.parse_args()
    if args.synthetic:synthetic(args.folder)
    elif args.holdout or args.count:holdout(args.folder,args.count)
    else:main(args.folder)
