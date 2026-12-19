"""Offline, fail-closed Gate D verification. Requires matching private lab binary."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
from gate_a import require,BASE
from gate_d_check import verify,normal,faults
from replay_gate_a import replay as replay_a
from replay_gate_b import prove as prove_b
from replay_gate_c import prove as prove_c
from gate_c_noise import plan_for

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def validate_stage(stage):
    files={f['file']:f['data'] for f in json.loads(stage.read_text())}
    for path in ('continuous.mjs','conversation.mjs'):
        require('lab:true,create' in files[path] and 'route:async()=>undefined' in files[path],
                'Unexpected provider configuration')
    require('throw Error("No provider")' in files['lib/live.mjs']
            and 'if(lab)return undefined' in files['lib/live.mjs'],'Live fallback')
    require(all(x in files['auth.mjs'] for x in ('OPENAI_API_KEY','TS_AUTHKEY','AI_GATEWAY_API_KEY','EVE_SIGNING_KEY')),
            'Missing isolation checks')
    require(not any("from 'openai" in s or 'new LiveWS' in s or "from './eve" in s
                    for s in files.values()),'Unexpected live SDK')

def validate_delivery(d):
    jobs=d['jobs'];ev=d['events']
    require(len(jobs)==len(set(jobs))==2 and len(ev)==16,'Incomplete notification test')
    require(ev[3]=='MMA1 DPAUSE 1','Interruption not armed')
    require(ev[0].startswith('MMA1 READY ') and ev[1] in ('MMA1 DNET 1 0 0','MMA1 DNET 1 0 1','MMA1 DNET 1 1 1') and ev[2]=='MMA1 DTLS 1','Link/TLS failure')
    require(ev[4:9]==[['reply2',201],['reply2',409],['reply7',201],['reply7',409],409],'Job duplication/order')
    require(ev[9].startswith('MMA1 DHEARD 0 ') and [i['key'] for i in ev[10]['items']]==jobs,'Premature acknowledgement')
    require(ev[11].startswith('MMA1 READY ') and ev[0]!=ev[11],'No restart')
    require(ev[12]==ev[9].replace('DHEARD 0','DHEARD 1') and ev[13].startswith('MMA1 DHEARD 1 ') and ev[13]!=ev[12],'Wrong playback')
    require(not ev[14]['items'] and ev[14]['closed'][-2:]==jobs,'Not acknowledged')
    require(ev[15]['state'].split('-')[0]==ev[11].split()[2] and ev[15].get('ack')==jobs[-1],'Missing restart receipt')

def validate_links(links):
    import re
    require(any(re.fullmatch('[a-f0-9]{8}-0-[01]',x['state']) and
                type(x['at']) is int and x['at']>0 for x in links),
            'Missing Wi-Fi battery boot without USB')

def replay(folder,image,stage):
    validate_stage(stage)
    def read(key):return json.loads((folder/(key+'.json')).read_text())
    sha=digest(image)
    elf=image.read_bytes()[176:180].hex()
    deployed=digest(stage)
    plan=read('runs')
    require(len(set(plan))==len(plan),'Duplicate run')
    tests=[read(key) for key in plan]
    require(len({t['run'] for t in tests})==len(tests),'Repeated run')
    modes=[t['mode'] for t in tests]
    require(set(modes)>=normal|faults|{'resume'},'Missing scenarios')
    require(any(modes[i:i+2]==['session','session'] and tests[i]['boot']!=tests[i+1]['boot']
                for i in range(len(tests)-1)),'Missing repeat')
    a=next((i for i in range(len(tests)) if modes[i:i+4]==['control','a65','a72','a80']),None)
    require(a is not None and len({t['boot'] for t in tests[a:a+4]})==4,'Missing independent boots')
    require(len({t['source']['sha256'] for t in tests[a+1:a+4]})==3,'Repeated A source')
    require(sum(min(t['time'],t['telemetry']['ROOMTIME'][0],20*t['telemetry']['DCOUNTS'][0])
                for t in tests if t['mode'] in normal)>=1800000,'Insufficient normal duration')
    proof=[]
    for r in tests:
        require(r['image']==sha and r['deployment']==deployed,'Mixed builds')
        verify(r,elf)
        if r['mode'] in normal:
            median,p95=r['rtt'][:2]
            m=r['telemetry']
            proof.append(f"example : GateD.transport {median} {p95} {sum(m['FDLOSS'])} {m['GAPS'][0]} {len(r['replayed'])} = true := by decide")
    by_mode={r['mode']:r for r in tests}
    sessions=[r for r in tests if r['mode'] in ('session','resume')]
    require(all(r['manifest']==digest(folder/'manifest.json') for r in sessions),'Manifest mismatch')
    challenge=by_mode['challenge']
    with tempfile.TemporaryDirectory() as tmp:
        control=Path(tmp)/'control.jsonl'
        control.write_text('\n'.join(json.dumps(t) for t in tests[a:a+4]))
        replay_a(control,image,wireless=True)
        clips=plan_for(Path(tmp),challenge['seed'])
        require([hashlib.sha256(x.tobytes()).hexdigest() for x,_ in clips.values()]==
                [x['sha'] for x in challenge['cases']],'Challenge mismatch')
    prove_b(by_mode['noise'],by_mode['speech'],sha)
    prove_c(challenge,sessions,sha)
    require((folder/'auth.log').read_text().splitlines()[:4]==
            ['missing 401','invalid 401','foreign 401','device 101'],'Missing auth probes')
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'D.lean'
        path.write_text((BASE/'contracts/GateD.lean').read_text()+'\n'+'\n'.join(proof)+'\n')
        subprocess.run([os.environ.get('LEAN','lean'),'-DwarningAsError=true',str(path)],check=True)
    validate_delivery(read('delivery'))
    validate_links(read('links'))
    print('Gate D evidence verified',sha,deployed)

if __name__=='__main__':replay(*map(Path,sys.argv[1:]))
