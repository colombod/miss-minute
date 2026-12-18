"""Authenticated test-project-only outbox and link observations."""
import json,uuid,time,sys,ssl
from http.client import HTTPSConnection
from pathlib import Path
from gate_d import private,ready,open_badge,ping,require
HOST='miss-minute-gate-d.vercel.app'
def http(path,key='admin',method='GET',headers=None):
    con=HTTPSConnection(HOST,timeout=18,context=ssl.create_default_context())
    try:
        con.request(method,path,headers={'Authorization':'Bearer '+(private/key).read_text(),**(headers or {})})
        r=con.getresponse()
        return r.status,r.read()
    finally:con.close()
def inbox():
    code,b=http('/api/inbox')
    require(code==200,'Outbox status '+str(code))
    return json.loads(b)
def latest():
    code,b=http('/api/fixture?key=result-latest')
    if code==200:return json.loads(b)
    return dict(status=code)
def battery_history():
    import re
    code,body=http('/api/fixture?key=battery-links')
    require(code==200,'No battery index')
    rows=[]
    for key in json.loads(body):
        require(re.fullmatch(r'result-link-[0-9a-f]{8}-0-[01]',key),'Unexpected link key')
        code,raw=http('/api/fixture?key='+key)
        require(code==200,'Missing link record')
        entry=json.loads(raw)
        require(key=='result-link-'+entry['state'] and isinstance(entry['at'],int),'Link mismatch')
        rows.append(dict(state=entry['state'],at=entry['at']))
    return sorted(rows,key=lambda x:x['at'])

def links(file,seconds=900):
    from replay_gate_d import validate_links
    start=int(time.time()*1000)
    observed=[]
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        try:
            row=latest()
        except OSError:
            time.sleep(5)
            continue
        if row.get('at',0)>=start and not any(x['state']==row['state'] for x in observed):
            observed.append(row)
            file.write_text(json.dumps(observed,indent=2))
            print(row['state'],row['at'],flush=True)
            try:validate_links(observed)
            except RuntimeError:pass
            else:return
        time.sleep(5)
    validate_links(observed)
def command(w,x,match,seconds=12):
    w.write(b'P'+x+b'\n')
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        line=w.readline().strip()
        if line.startswith(b'MMA1 '):print(line[:80],flush=True)
        if line.startswith(b'MMA1 '+match+b' '):return line.decode()
    raise RuntimeError('No '+match.decode())
def delivery(file):
    report={'events':[]}
    def record(data):
        report['events'].append(data)
        file.write_text(json.dumps(report,indent=2))
    require(not inbox()['items'],'Previous items still pending')
    jobs=[str(uuid.uuid4()) for _ in range(2)]
    report['jobs']=jobs
    with open_badge() as w:
        b=ready(w)
        record(b.decode())
        record(command(w,b'DNET',b'DNET'))
        record(command(w,b'DTLS',b'DTLS',20))
        require(report['events'][-1]=='MMA1 DTLS 1','Did not reject wrong certificate')
        record(command(w,b'DPAUSE',b'DPAUSE'))
        for job,clip in zip(jobs,['reply2','reply7']):
            hdr={'X-Job':job,'X-Clip':clip}
            for expected in [201,409]:
                status,_=http('/api/inbox',method='POST',headers=hdr)
                record([clip,status])
                require(status==expected,'Unexpected idempotency response')
        code,_=http('/api/inbox','device','POST',{'X-Minute-Ack':jobs[1]})
        require(code==409,'Out-of-order ack accepted')
        record(code)
        record(command(w,b'DPOLL',b'DHEARD',35))
        require(report['events'][-1].startswith('MMA1 DHEARD 0 '),'Pause did not interrupt')
        q=inbox()
        record(q)
        require([i['key'] for i in q['items']]==jobs,'Incomplete delivery removed')
        from esptool.reset import HardReset
        HardReset(w,uses_usb=True).reset()
        time.sleep(3)
        w.reset_input_buffer()
        new=ping(w)
        require(b!=new,'No restart')
        record(new.decode())
        end=time.monotonic()+150
        while time.monotonic()<end:
            line=w.readline().strip()
            if line.startswith(b'MMA1 DHEARD '):
                print(line,flush=True)
                record(line.decode())
                if sum(str(x).startswith('MMA1 DHEARD 1 ') for x in report['events'])==2:break
        else:raise RuntimeError('Incomplete replay')
        for _ in range(15):
            q=inbox()
            if not q['items']:break
            time.sleep(2)
        record(q)
        require(not q['items'] and q['closed'][-2:]==jobs,'Order or completion failed')
        require(new==ping(w),'Unexpected reset')
        require(http('/api/inbox','device')[0]==204,'Delivered item replayed')
        record(latest())
        print('Delivery PASS')
if __name__=='__main__':
    if len(sys.argv)==1:print(latest(),inbox())
    elif sys.argv[1]=='history':print(json.dumps(battery_history(),indent=2))
    elif sys.argv[1]=='links':links(private/'links.json')
    else:delivery(private/(sys.argv[1]+'.json'))
