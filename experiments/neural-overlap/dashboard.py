"""Generate a self-contained, read-only browser for the sealed experiment."""
from ledger import E,read,verify,collect,summarize,native_summary,words_summary
from pathlib import Path
import json
verify()
groups=collect()
payload=dict(groups=groups,summary={k:summarize(v) for k,v in groups.items()},
             dialogue=read('paired-dialogue'),host=read('neural-dialogue'),receipts=read('paired-receipts'),
             native=native_summary(),words=words_summary())
template=Path(__file__).with_name('report.html.in').read_text()
data=json.dumps(payload,separators=(',',':'),allow_nan=False).replace('<','\\u003c')
(E/'voice-interruptions.html').write_text(template.replace('/*DATA*/',data))
