"""Aggregate the immutable run without re-executing inference."""
import json,hashlib
import numpy as np
from pathlib import Path
src=Path('contracts/evidence/neural-overlap.json')
r=json.loads(src.read_text())
assert r['complete'] and len(r['records'])==32
for f,h in r['hashes'].items():assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
print('elapsed',r['start'],r['end'],'processing',r['cpuMs'],'blocks',r['blocks'],'over',r['over32'])
print('native_seconds',sum(x['doubleSeconds'] for x in r['records']),'control_seconds',sum(x['controlSeconds'] for x in r['records']))
def summary(items):
    events=[e for x in items for e in x['events']]
    lat=[v['delay'] for v in events if v['delay'] is not None]
    print('events',len(events),'responses',len(lat),'below300',sum(t<300 for t in lat),
          'unconfounded fast',sum(e['cleanHit'] for e in events),
          'controlActive',sum(e['controlActive'] for e in events),
          'sessionOK',sum(v['sessionOK'] for v in items),'extras',sum(len(v['extra']) for v in items),
          'latency p50,p95,max',np.percentile(lat,[50,95,100]).round(1) if lat else None)
for lane in ('raw','neural'):
    s=[x['paths'][lane] for x in r['records']]
    segments=[seg for row in s for seg in row['double']['segments']]
    print(lane,'native regions with evidence',sum(seg['detectedMs']>0 for seg in segments),'of',len(segments),
        'activeMs',sum(seg['detectedMs'] for seg in segments),'eligibleMs',sum(seg['eligibleMs'] for seg in segments))
    print('controls triggering',sum(bool(row['far']['events']) for row in s),'triggers',sum(len(row['far']['events']) for row in s),
        'activeMs',sum(row['far']['activeMs'] for row in s))
    for k in ('0','-10'):
        print(k,end=' ')
        summary([row[k] for row in s if k in row])
    print('legacy',[(k,v[lane]['events']) for k,v in r['legacy'].items() if 'events' in v[lane]])
    summary([v[lane]['test'] for v in r['legacy'].values() if 'test' in v[lane]])
print('promoted',r['passed'])
