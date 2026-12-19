"""Audit closed evidence without fitting, inference, downloads, devices or credentials."""
import json,sys
from pathlib import Path
from ledger import sha,read,verify,collect,summarize,words_summary,native_summary,E

def private():
    host=Path('.private/neural-overlap')
    local=Path('.private/paired-intent')
    def key(name):return Path(name).name.split('_')[0]
    def get(path):return json.loads(path.read_text())
    short=get(host/'commands/source.json')
    seen=[key(v) for n,v in get(host/'recordings.json') if 'double-mic' in n]
    seen.extend(key(row['native']) for row in short if 'native' in row)
    seen.extend(key(v) for n,v in get(local/'test/mapping.json').items() if 'native-mic' in n)
    assert len(set(seen))==len(seen)==267
    holdout=set(key(v) for _,v in get(host/'holdout.json'))
    assert not holdout.intersection(seen)
    speakers={key(v['stop']) for v in short}
    train={key(v) for v in get(local/'train.json')}
    assert len(speakers)==156 and len(train)==1805 and not speakers.intersection(train)
    for row in get(host/'manifest.json'):
        for f,digest in row['files'].items():assert sha(host/'recordings'/f)==digest
    print('Private source hashes and independent recording IDs verified.')

def validate():
    if not __debug__:raise SystemExit('Assertions required')
    verify('--private' in sys.argv)
    if '--private' in sys.argv:private()
    runs=collect()
    summaries={name:summarize(rows) for name,rows in runs.items()}
    for k,expected in dict(raw=(0,15),neural=(7,15),handoff=(3,8),mixed=(17,156),isolated=(35,156),
                           simulated=(18,90),physical=(2,90)).items():
        s=summaries[k]
        assert (s['passed'],s['pairs'])==expected
        assert s['scored']==s['late']+s['fast']+s['missing']==2*(s['pairs']-s['invalid'])
    for row in read('neural-stop')['rows']:
        if 'plan' in row:assert all(s['minRelativeRms']>.1 for s in row['plan']['sites'])
    rooms=read('paired-score')['rows']
    assert len(rooms)==92
    assert [sum(bool(x['simulated']['control']) for x in rooms[i:90:3]) for i in range(3)]==[0,17,22]
    assert [sum(x['simulated']['strict'] for x in rooms[i:90:3]) for i in range(3)]==[13,1,4]
    for x in rooms[:90]:
        for lane in ['simulated','physical']:
            if 'overlap' in x[lane]:assert min(x[lane]['overlap'])>.1
    assert sum(bool(r['native']['final']) for r in rooms)==31
    gated=read('paired-dialogue')
    assert [r['result'] for r in gated['recognized']]==list(range(1,8))
    assert not gated['controlEvents']
    assert [s['prompt'] for s in gated['starts'] if s['voiced']]==[2,5]
    assert [(s['localDelay'],s['flushDelay'],s['activeAtFlush']) for s in gated['starts'] if s['voiced']]==[(220,300,True)]*2
    assert [v for _,k,v in gated['events'] if k=='checkpoint']==[8,14]
    a=read('paired-receipts')
    assert a['numeric']==list(range(1,15))+list(range(14,51))
    assert a['answers']==['reply2','reply3','reply5','reply7'] and a['raw51'] and not a['delivered51']
    assert [round(v['energyFraction'],3) for v in a['output'] if v.get('prediction')]==[.917,.882]
    words=words_summary()
    assert words['original']==150 and words['mixed']==dict(strictAndRecognized=9,recognized=156,fast=40,noEvent=41)
    host=read('neural-dialogue')
    assert [s['flushDelay'] for s in host['starts'] if 'flushDelay' in s]==[900]
    assert len(host['cuts'])==3 and host['render'][-1]=='8'
    assert read('paired-fit')['parameters']==21073
    assert sum(v['retained'] for v in read('neural-handoff-words'))==51
    print('Timing, contamination, handoff, receipt and word arithmetic verified.')
    if '--core-only' not in sys.argv:
        native=native_summary()
        assert sum(v['n'] for k,v in native.items() if k.endswith('Native'))==267
        assert sum(v['n'] for k,v in native.items() if k.endswith('Control'))==278
        html=(E/'voice-interruptions.html').read_text()
        payload=json.loads(html.split('const data=',1)[1].split('\nconst el=',1)[0].rstrip(';'))
        assert payload['groups']==runs and payload['summary']==summaries and payload['native']==native
        assert payload['words']==words and payload['receipts']==a
        print('Native word audit and interactive report correspond to the ledgers.')
    print('Evidence integrity passed. Acoustic qualification failed. Hardware promotion blocked.')
if __name__=='__main__':validate()
