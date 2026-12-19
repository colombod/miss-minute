"""Serialize one-shot gateway trials against the existing private campaign DB.

The gateway itself holds 600000 microdollars before opening Live. The trial
record prevents duplicate launches and requires an exact gateway readback.
No restart, release or change of the original direct-use holds.
"""
from contextlib import closing
from decimal import Decimal
import json
import re
import sqlite3
import time

from allowance import allowance
from reconcile import price

HOLD = 600000
LIMIT = 10000000


def require(ok, message):
    if not ok:
        raise ValueError(message)


def snapshot(data):
    budget = data['budget']
    remaining = Decimal(str(budget['remainingUSD'])) * 10**6
    require(budget['limitUSD'] == 10 and 0 <= remaining <= LIMIT and
            remaining == int(remaining), 'Unexpected gateway allocation')
    entries = budget['entries']
    ids = {x['id'] for x in entries}
    require(len(entries) == len(ids), 'Duplicate gateway ID')
    require(all(type(x.get('charge')) is int and x['charge'] >= 0 and
                x.get('status') != 'pending' for x in entries), 'Outstanding request')
    return int(remaining), entries


def begin(path, name, deployment, prior, current, deadline):
    require(re.fullmatch('[a-z0-9-]{1,60}', name) and re.fullmatch('dpl_[A-Za-z0-9]+', deployment),
            'Invalid trial or deployment')
    require(time.time()+900 < deadline, 'Insufficient time to restore')
    require(allowance(path)['limitCents'] == 1000, 'Unknown campaign cap')
    remaining, entries = snapshot(current)
    require(snapshot(prior) == (remaining, entries), 'Unexpected ledger change')
    require(remaining >= HOLD, 'Insufficient gateway funds')
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=rw',uri=True)) as db, db:
        db.execute('begin immediate')
        db.execute('''create table if not exists gateway_trials(
            name text primary key, deployment text, started real, balance integer,
            prior text, result text)''')
        require(not db.execute('select 1 from gateway_trials where result is null').fetchone(),
                'Unresolved gateway trial')
        db.execute('insert into gateway_trials values(?,?,?,?,?,null)',
                   (name, deployment, time.time(), remaining, json.dumps(entries)))
    return remaining


def settle(path, name, data, launched):
    remaining, entries = snapshot(data)
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=rw',uri=True)) as db, db:
        db.execute('begin immediate')
        row = db.execute('select deployment,balance,prior from gateway_trials where name=? and result is null',
                         (name,)).fetchone()
        require(row, 'Missing active trial')
        deployment, balance, raw = row
        before = json.loads(raw)
        require(len(entries) == len(before)+int(launched) and entries[:len(before)] == before,
                'Unexpected trial activity')
        result = dict(name=name, remainingMicroUSD=remaining, charge=0, lines=[])
        if launched:
            entry = entries[-1]
            require(entry.get('execution') == deployment and entry['feature'] == 'live'
                    and entry['reserved'] == HOLD and entry.get('status') == 'settled'
                    and entry['lines'], 'Trial did not settle completely')
            for n, line in enumerate(entry['lines'],1):
                require(line['requestId'] == entry['id']+'/'+str(n) and line['model'] == 'gpt-live-1.1'
                        and abs(float(price(line))/1e6-line['usd']) < 1e-10, 'Unexpected usage')
                result['lines'].append({k:v for k,v in line.items() if k != 'requestId'})
            cost = sum(x['usd'] for x in result['lines'])*10**6
            require(cost-1e-7 <= entry['charge'] < cost+1.0000001 and entry['charge'] <= HOLD,
                    'Unexpected gateway charge')
            result['charge'] = entry['charge']
        require(balance-remaining == result['charge'], 'Balance mismatch')
        db.execute('update gateway_trials set result=? where name=?',(json.dumps(result),name))
        return result
