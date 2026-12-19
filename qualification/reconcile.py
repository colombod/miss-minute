"""Independent audit of the December 19 sanitized ledger, using that day's rates."""
from collections import Counter
from decimal import Decimal
from fractions import Fraction as F
import json
from math import ceil
from pathlib import Path

LEDGER = Path(__file__).parent/'results/usage.json'
RESERVES = dict(live=600000, profile=1000000, tts=50000, turn=500000)


def require(ok, label):
    if not ok:
        raise ValueError(label)


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), 'duplicate JSON key')
    return data


def load():
    return json.loads(LEDGER.read_text(), parse_float=Decimal, object_pairs_hook=unique)


def price(row):
    """Return exact microdollars. Do not accumulate rounded line prices."""
    model = row['model']

    def units(key):
        n = row[key]
        require(type(n) is int and n >= 0, key)
        return n

    if model == 'gpt-live-1.1':
        seconds, paused = units('seconds'), units('paused')
        require(paused <= seconds and row['final'] and units('reportedSeconds') == seconds, model)
        return F(50000*(seconds-paused) + 20000*paused, 60)
    if model == 'gpt-6-luna':
        total, read, write, out = map(units, ('input', 'cached', 'write', 'output'))
        require(read+write <= total, 'cached Luna input')
        short = 0
        if 'write30m' in row:
            short = units('write30m')
            require(short+units('write12h')+units('writeUnspecified') == write, 'write split')
        prompt = F(total-read-write, 10) + F(read, 100) + F(short, 8) + F(write-short, 4)
        return prompt*2 + F(3*out, 4) if total > 272000 else prompt + F(out, 2)
    if model == 'gpt-realtime-2.1-mini':
        t, a, ct, ca, ot, oa = map(units, ('textIn','audioIn','cachedText','cachedAudio','textOut','audioOut'))
        require(t+a == units('input') and ot+oa == units('output'), 'Mini totals')
        require(ct <= t and ca <= a and ct+ca == units('cached'), 'cached Mini input')
        return F(60*(t-ct)+1000*(a-ca)+6*ct+30*ca+240*ot+2000*oa, 100)
    per_minute = {'gpt-realtime-whisper': 17000, 'gpt-4o-mini-tts': 15000}
    require(model in per_minute and row['seconds'] > 0, 'duration model')
    return F(row['seconds'])*per_minute[model]/60


def check(data):
    require(data['currency'] == 'USD' and data['ceiling'] == 20 and data['date'] == '2026-12-19', 'campaign')
    holds = data['qualificationHoldsCents']
    require(all(type(v) is int and v > 0 for v in holds.values()) and sum(holds.values()) <= 1000, 'holds')
    require(F(1000-sum(holds.values()), 100) == data['qualificationAvailableAfterHolds'], 'campaign remainder')
    groups = {k: Counter() for k in ('session', 'source', 'execution', 'model', 'feature')}
    gateway = count = 0
    for name, session in data['sessions'].items():
        lines = session['lines']
        require(lines and session['execution'] in holds, 'missing reservation')
        for i, row in enumerate(lines, 1):
            require(row['request'] == f'{name}/{i}', 'request order')
            cost = price(row)
            require(abs(cost/10**6-F(row['usd'])) <= F(1, 2*10**12), 'line cost')
            count += 1
            groups['session'][name] += cost
            groups['model'][row['model']] += cost
            for key in ('source', 'execution', 'feature'):
                groups[key][session[key]] += cost
        if session['source'] == 'gateway':
            hold = RESERVES[session['feature']]
            require(hold == session['reservedMicroUSD'], 'gateway tariff')
            final = all(row.get('final', True) for row in lines)
            require(session['status'] == ('settled' if final else 'held'), 'settlement')
            charge = max(ceil(groups['session'][name]), 0 if final else hold)
            require(charge == session['accountedMicroUSD'], 'gateway charge')
            gateway += charge
    require(gateway <= 10**7 and 10-F(gateway, 10**6) == data['gatewayAvailableAfterHolds'], 'gateway remainder')
    require(set(data['estimatedUSD']) == set(groups), 'summary dimensions')
    for key, amounts in groups.items():
        stated = data['estimatedUSD'][key]
        require(set(amounts) == set(stated), key)
        for label, amount in amounts.items():
            require(abs(amount/10**6-F(stated[label])) <= F(1, 2*10**10), label)
            if key == 'execution':
                require(amount <= 10000*holds[label], 'trial exceeded reservation')
    total = sum(groups['model'].values())/10**6
    require(0 < total <= 20 and abs(total-F(data['estimate'])) <= F(1, 2*10**9), 'estimate')
    require(F(data['nominalRemainder']) == 20-F(data['estimate']), 'nominal remainder')
    return count


if __name__ == '__main__':
    data = load()
    print(check(data), 'requests across', len(data['sessions']), 'sessions')
    for key in ('estimate', 'nominalRemainder', 'qualificationAvailableAfterHolds', 'gatewayAvailableAfterHolds'):
        print(key, 'USD', data[key])
