"""Outbound badge worker. SSH selects one installed instance. Never run message text as a command."""
import argparse
import base64
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import time

ROOT=Path(__file__).resolve().parents[1]/'.private'
TOKEN=ROOT/'wrath.token'
HOME='/home/colombod/.local/share/agent-instance/wrath'
SSH=['ssh','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8',
     '-o','ServerAliveInterval=10','-o','ServerAliveCountMax=2','amplifier-srv-01',
     'cd '+HOME+' && exec timeout 85 bin/agent-instance acp --home "$PWD"']

def issue():
    from cryptography.hazmat.primitives import serialization
    key=serialization.load_pem_private_key((ROOT/'relay.pem').read_bytes(),password=None)
    first,profile,workspace,signature=(ROOT/'badge.token').read_text().strip().split('.')
    if first!='mma1' or profile!='miss-minute' or not re.fullmatch('[a-f0-9]{32}',workspace):
        raise ValueError('invalid badge binding')
    key.public_key().verify(base64.urlsafe_b64decode(signature+'=='),('.'.join([first,profile,workspace])).encode())
    data='mma1.worker-wrath.'+workspace
    with TOKEN.open('x') as out:
        out.write(data+'.'+base64.urlsafe_b64encode(key.sign(data.encode())).decode().rstrip('=')+'\n')

def api(body):
    client=http.client.HTTPSConnection('miss-minute-agent.vercel.app',timeout=15)
    try:
        client.request('POST','/api/wrath',json.dumps(body),{'Content-Type':'application/json',
            'Authorization':'Bearer '+TOKEN.read_text().strip()})
        res=client.getresponse()
        data=res.read(4096)
        if res.status==204:return None
        if res.status!=200:raise RuntimeError('Worker HTTP '+str(res.status))
        return json.loads(data)
    finally:
        client.close()

def run_agent(proc,message,binding):
    def send(frame):
        proc.stdin.write(json.dumps({'jsonrpc':'2.0',**frame})+'\n')
        proc.stdin.flush()

    chunks=[]
    def rpc(i,method,params):
        send(dict(id=i,method=method,params=params))
        for line in proc.stdout:
            frame=json.loads(line)
            if 'method' in frame:
                if 'id' in frame:
                    if frame['method']=='session/request_permission':
                        send(dict(id=frame['id'],result={'outcome':{'outcome':'cancelled'}}))
                    else:
                        send(dict(id=frame['id'],error={'code':-32601,'message':'Unsupported'}))
                elif i==3 and frame['method']=='session/update':
                    update=frame['params']
                    if update.get('sessionId')!=params['sessionId']:continue
                    part=update['update']
                    if part.get('sessionUpdate')=='agent_message_chunk' and part['content']['type']=='text':
                        chunks.append(part['content']['text'])
            elif frame.get('id')==i:
                if 'error' in frame:raise RuntimeError(method+' failed '+str(frame['error'].get('code')))
                return frame['result']
        raise RuntimeError('Agent disconnected')

    hello=rpc(1,'initialize',dict(protocolVersion=1,clientCapabilities={}))
    if hello.get('agentInfo',{}).get('title')!='Wrath':raise RuntimeError('unexpected agent')
    params=dict(cwd=HOME+'/workspace',mcpServers=[])
    if binding.exists():
        session=binding.read_text().strip()
        rpc(2,'session/load',dict(**params,sessionId=session))
    else:
        session=rpc(2,'session/new',params)['sessionId']
        if not session:raise ValueError('Missing session')
        with binding.open('x') as out:out.write(session+'\n')
    prompt=('Miss Minute badge, conversation only. Reply directly in one short spoken sentence. '
            'Do not use tools, contact others, run commands, make changes or start background work. '
            'If asked for action, describe the proposed next step only. Message follows.\n'+message)
    result=rpc(3,'session/prompt',dict(sessionId=session,prompt=[dict(type='text',text=prompt)]))
    if result.get('stopReason')!='end_turn' or not ''.join(chunks).strip():
        raise RuntimeError('No verified terminal answer')
    return ' '.join(''.join(chunks).split())[:320]

def dispatch(message):
    workspace=TOKEN.read_text().split('.')[2]
    if not re.fullmatch('[a-f0-9]{32}',workspace):raise ValueError('invalid workspace')
    with subprocess.Popen(SSH,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,stderr=subprocess.DEVNULL) as p:
        try:return run_agent(p,message,ROOT/('wrath-'+workspace+'.session'))
        finally:
            p.stdin.close()
            try:p.wait(timeout=3)
            except subprocess.TimeoutExpired:p.terminate()

def tick():
    job=api({'op':'claim'})
    if not job:return False
    print('Claimed one Wrath message.',flush=True)
    reply=''
    try:
        if not 0<len(job['message'])<=220:raise ValueError('invalid message')
        reply=dispatch(job['message'])
    except Exception as exc:
        print('Delivery uncertain.',str(exc) if isinstance(exc,RuntimeError) else type(exc).__name__,flush=True)
    result=api(dict(op='finish',id=job['id'],reply=reply))
    if not result or not result.get('ok') or not reply:raise RuntimeError('No confirmed reply')
    print('Wrath answered and the mailbox acknowledged the result.',flush=True)
    return True

if __name__=='__main__':
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--issue',action='store_true',help='Create a separate worker credential for this badge')
    parser.add_argument('--once',action='store_true')
    args=parser.parse_args()
    if args.issue:issue()
    elif args.once:print('Complete' if tick() else 'No queued message')
    else:
        print('Waiting for confirmed handoffs to Wrath.',flush=True)
        while True:
            try:tick()
            except Exception as exc:
                print(str(exc) if isinstance(exc,RuntimeError) else type(exc).__name__,flush=True)
                time.sleep(20)
            time.sleep(10)
