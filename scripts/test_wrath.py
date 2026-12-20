"""Simulated ACP exchange, without a network or an actual instance."""
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import wrath

def exchange(title='Wrath', stop='end_turn'):
    def update(session,text):
        return {'method':'session/update','params':{'sessionId':session,'update':{
            'sessionUpdate':'agent_message_chunk','content':{'type':'text','text':text}}}}
    lines=[{'id':1,'result':{'agentInfo':{'title':title}}},
           update('s1','Previous answer'),
           {'id':2,'result':{'sessionId':'s1'}},
           {'id':81,'method':'session/request_permission','params':{}},
           update('other','Wrong session'),
           update('s1','Clock '),update('s1','ready.'),
           {'id':3,'result':{'stopReason':stop}}]
    return SimpleNamespace(stdin=io.StringIO(),stdout=map(json.dumps,lines))

class Tests(unittest.TestCase):
    def test_resume_and_reject_tool(self):
        with TemporaryDirectory() as root:
            binding=Path(root)/'session'
            for method in ['session/new','session/load']:
                p=exchange()
                self.assertEqual(wrath.run_agent(p,'hello',binding),'Clock ready.')
                frames=list(map(json.loads,p.stdin.getvalue().splitlines()))
                self.assertEqual(frames[1]['method'],method)
                self.assertEqual(frames[2]['params']['sessionId'],'s1')
                self.assertEqual(frames[3]['result']['outcome']['outcome'],'cancelled')
                if method=='session/load':self.assertEqual(frames[1]['params']['sessionId'],'s1')
    def test_wrong_instance(self):
        p=exchange(title='Other')
        with TemporaryDirectory() as root, self.assertRaises(RuntimeError):
            wrath.run_agent(p,'hello',Path(root)/'session')
        self.assertNotIn('session/prompt',p.stdin.getvalue())
    def test_unverified_terminal(self):
        with TemporaryDirectory() as root, self.assertRaises(RuntimeError):
            wrath.run_agent(exchange(stop='cancelled'),'hello',Path(root)/'session')

    def test_pinned_peer(self):
        peer=dict(HostName=wrath.SERVER,ID='unit',DNSName='amplifier-srv-01.test.ts.net.',
                  TailscaleIPs=['100.83.2.1','fd7a:115c:a1e0::1'],Online=True)
        status={'Peer':{'p':peer}}
        with self.assertRaises(RuntimeError):wrath.peer_address(status)
        with patch.object(wrath,'PEER_SHA256',wrath.hashlib.sha256(b'unit').hexdigest()):
            self.assertEqual(wrath.peer_address(status),('100.83.2.1','amplifier-srv-01.test.ts.net'))
            for change in (dict(Online=False),dict(TailscaleIPs=['192.168.1.1']),dict(DNSName='untrusted')):
                with self.assertRaises(RuntimeError):wrath.peer_address({'Peer':{'p':dict(peer,**change)}})

    def test_private_envelope_is_stdin_only(self):
        job=dict(id='proof',message='arbitrary user text',at=1000)
        with patch.object(wrath,'api',return_value=None),patch.object(wrath.subprocess,'run') as run:
            wrath.forward_once()
            run.assert_not_called()
        with patch.object(wrath,'api',return_value=job),patch.object(wrath.subprocess,'check_output',return_value='{}'), \
                patch.object(wrath,'peer_address',return_value=('100.83.2.1','test.ts.net')), \
                patch.object(wrath.subprocess,'run') as run:
            wrath.forward_once()
            args=run.call_args.args[0]
            self.assertIn('StrictHostKeyChecking=yes',args)
            self.assertNotIn(job['message'],' '.join(args))
            self.assertEqual(json.loads(run.call_args.kwargs['input']),job)

if __name__=='__main__':unittest.main()
