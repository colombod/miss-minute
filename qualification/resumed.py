"""Recompute both parts of the campaign without reading any credentials."""
from collections import Counter
from decimal import Decimal
from fractions import Fraction as F
import json
from math import ceil
from pathlib import Path
import re
import sqlite3
import sys

from reconcile import check, load, price, require, unique

RESULT = Path(__file__).parent/'results/resumed.json'


def export(path):
    """Emit only settled, allowlisted accounting fields. Ignore private prior snapshots."""
    from contextlib import closing
    trials = []
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True)) as db:
        for name, deployment, before, raw in db.execute(
                'select name,deployment,balance,result from gateway_trials order by rowid'):
            require(raw, 'unresolved trial')
            data = json.loads(raw, object_pairs_hook=unique)
            require(name == data['name'], 'trial identity')
            kind = data.get('feature','live')
            lines = []
            for n, line in enumerate(data['lines'],1):
                keys = ('model','usd','final','connection','seconds','reportedSeconds','paused',
                        'feature','input','cached','output','textIn','cachedText','audioIn',
                        'cachedAudio','audioOut','textOut','write','write30m',
                        'write12h','writeUnspecified','reasoning')
                require(set(line) <= set(keys), 'unexpected accounting field')
                lines.append(dict(request=f'{name}/{n}', **line))
            trials.append(dict(name=name,execution=deployment,beforeMicroUSD=before,
                               feature=kind,reservedMicroUSD=(600000 if kind=='live' else 1000000) if lines else 0,charge=data['charge'],
                               remainingMicroUSD=data['remainingMicroUSD'],lines=lines))
    return trials


def audit(trials):
    base = load()
    count = check(base)
    remaining = F(base['gatewayAvailableAfterHolds'])*10**6
    groups = {k:Counter() for k in base['estimatedUSD']}
    def add(name, source, execution, feature, row):
        amount = price(row)
        for key,label in (('session',name), ('source',source), ('execution',execution),
                          ('model',row['model']), ('feature',feature)):
            groups[key][label] += amount
        return amount
    for name,s in base['sessions'].items():
        for row in s['lines']:
            add(name,s['source'],s['execution'],s['feature'],row)
    seen = set(base['sessions'])
    require(trials, 'missing records')
    for s in trials:
        name, execution, lines = s['name'],s['execution'],s['lines']
        require(re.fullmatch(r'[a-z0-9-]{1,60}', name) and name not in seen and
                re.fullmatch('dpl_[A-Za-z0-9]+',execution), 'unexpected trial')
        seen.add(name)
        kind = s['feature']
        hold = {'live':600000,'profile':1000000}.get(kind)
        require(hold and remaining == s['beforeMicroUSD'] and
                s['reservedMicroUSD']==(hold if lines else 0) <= remaining,'admission')
        cost = 0
        live = []
        for n,row in enumerate(lines,1):
            require(row['request']==f'{name}/{n}' and row.get('final',kind=='profile') is True,'request')
            if kind=='profile':
                require(row['model']=='gpt-6-luna','profile')
                feature = 'profile'
            elif row['model']=='gpt-live-1.1':
                live.append(row['connection'])
                feature = 'live'
            else:
                require(row['model']=='gpt-realtime-2.1-mini' and
                        row['feature']=='recovery' and row['audioIn']==0,'recovery')
                feature = 'recovery'
            amount = add(name,'gateway',execution,feature,row)
            require(abs(F(row['usd'])*10**6-amount) <= F(1,10**6),'unit cost')
            cost += amount
            count += 1
        require(kind=='profile' or not lines or (1<=len(live)<=12 and sorted(live)==list(range(1,len(live)+1))
                              and len(lines)-len(live)<=2),'connection counts')
        # Mirror Math.ceil on the original binary64 values as a second check.
        # E.g. 0.08750000000000001 USD debits 87501 microdollars.
        # Python 3.12+ sum compensates floating point errors. The gateway
        # uses JS Array.reduce and rounds after each addition.
        estimate = 0.0
        for line in lines:
            estimate += float(line['usd'])
        charge = ceil(estimate*10**6)
        require(charge == s['charge'] and ceil(cost)<=charge<=ceil(cost)+1 and
                charge<=s['reservedMicroUSD'],'settlement')
        remaining -= charge
        require(remaining == s['remainingMicroUSD'],'gateway balance')
    total = sum(groups['model'].values())
    require(total<=20000000,'campaign cap')
    usd = lambda n: round(float(n/10**6), 12)
    return dict(requests=count,sessions=len(groups['session']),estimate=usd(total),
                nominalRemainder=usd(20000000-total),gatewayAvailableAfterHolds=usd(remaining),
                qualificationAvailableAfterHolds=float(base['qualificationAvailableAfterHolds']),
                estimatedUSD={key:{label:usd(v) for label,v in rows.items()} for key,rows in groups.items()})


def verify(path=RESULT):
    data = json.loads(path.read_text(),parse_float=Decimal,object_pairs_hook=unique)
    actual = audit(data['trials'])
    require(json.loads(json.dumps(actual),parse_float=Decimal)==data['cumulative'],'rollup')
    return actual


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--export':
        trials = export(Path(sys.argv[2]))
        print(json.dumps(dict(trials=trials,cumulative=audit(trials)),indent=2))
    elif len(sys.argv)==1:
        result = verify()
        for key,v in result.items():
            if key!='estimatedUSD':
                print(key,v)
    else:
        raise SystemExit('Usage: resumed.py [--export CAMPAIGN_DATABASE]')
