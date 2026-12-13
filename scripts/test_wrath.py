"""Simulated ACP exchange, without a network or an actual instance."""
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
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

if __name__=='__main__':unittest.main()
