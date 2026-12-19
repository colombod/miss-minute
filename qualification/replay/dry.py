from launch import Meter,record,need,b,np
import json,subprocess
def simulate(delay=20,fault=None,trace=None):
    meter=Meter();runner=meter.runner
    tx=[(0,0.,0.)]*72
    mic=np.ones(2700*160);r=np.ones(2700*2);mutes=[];cuts=0;owner=0;muted=False
    q=subprocess.Popen(['node',str(b/'virtual.mjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,cwd=b)
    events=[]; pending=set();retired=False
    try:
        for i in range(0,2550,3):
            up=[]
            for n in range(i,i+3):
                flags,u,v=tx[n]
                if flags&64:owner+=1;retired=False
                if n in pending:cuts+=1;retired=True
                s=(n-72)+1 if flags&1 and not retired else 0
                vote=bool(mutes and n*20==mutes[-1])
                if vote:
                    muted=True
                    # Model an output mute, flushing already selected queued samples.
                    r[2*n+delay//10:2*n+6]=1
                if flags&64:muted=False
                if s and not muted:r[2*n+6:2*n+8]=np.array([u,v])*.4+1
                args=(s,owner if s else 0,r[2*n:2*n+2],mic[160*n:160*n+160],cuts,2+len(mutes) if mutes and n*20>=mutes[-1] else (3 if len(mutes)==2 else 0),n*20+20,muted and (bool(s) or n in pending))
                sample=np.zeros(1,record)
                for k,v in zip(('selected','receipt','ref','mic','cuts','flags','ms','low'),args):sample[k][0]=v
                if fault=='no-control' and owner==2:sample['ref']=1
                if fault=='late-control' and n==1168:sample['ref']=0
                if fault=='ambiguous' and owner==3:sample['ref']=60
                if fault=='third' and n==2480:sample['low']=1
                if fault=='deadline' and n==500:sample['ms']=60000
                if fault=='frame' and n==750:sample['selected']=3
                if fault=='mic' and n==150:sample['mic']=0
                if trace is not None:trace.append(sample.tobytes())
                event=meter.accept(n+1,sample.tobytes())
                if event:
                    need(event==[2,5][len(events)],'wrong launch')
                    events.append(event)
                    at=(n+1)*20+100
                    x=np.fromfile(b/f'ask{event}.pcm','<i2')[::3]
                    mic[at*8:at*8+len(x)]+=x
                    mutes.append(at+200)
                up.append([72 if s and (not muted or vote) else 0,vote,event])
            print(json.dumps(up),file=q.stdin,flush=True)
            data=q.stdout.readline()
            need(data,'adapter terminated at '+str(i))
            down=json.loads(data)
            for j,block in enumerate(down):
                if block[0]&8:pending.add(i+j+6)
            tx.extend(down)
        need(meter.stop_due,'host stop missing')
        print('done',file=q.stdin,flush=True);q.stdin.close()
        need(q.wait(timeout=5)==0,'adapter failed')
        bounds=meter.end(dict(METEREND=[1],FDSCOPE=[2550,0,2],FDAFE=[1,0,0],CLOCK=[2550,51000,0],
             FDLOSS=[0,0,0],GAPS=[0,0,2],LINK=[0,2550,2547],LIVELOW=[2,*mutes]))
        print('simulated controls',len(runner.controls),'launches',events,'bounds',bounds,'duration',len(runner.ms)*20)
        need(bounds==[240,240],'score mismatch')
        return mutes
    except ValueError as exc:
        if fault is None:raise
        need(len(events)<= (2 if fault in ('third','lag') else 0),'unsafe launch')
        return str(exc)
    finally:
        if q.poll() is None:q.kill();q.wait()
if __name__=='__main__':simulate()
