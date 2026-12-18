"""Generate the timeline view from derived data only."""
import json,math
from pathlib import Path
E=Path('contracts/evidence')
tracks=json.loads((E/'acoustic-trajectories.json').read_text())
d=json.loads((E/'acoustic-history.json').read_text())
assert len(tracks)==7 and d['summary']['candidate']['controlVotes']==0
flow=d['rows'][-1]
assert len(flow['opportunities'])==45 and not any(x['novel'] for x in flow['opportunities'])
assert not any(r['candidate'] for r in d['rows'] if r['lane']=='control' and r['group']!='competing')
html=['''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Miss Minute · Interruption timing</title>
<style>body{font:16px/1.5 system-ui;color:#192838;background:#f6f7fa;margin:auto;max-width:970px;padding:24px}h1{line-height:1.15}article{background:white;border:1px solid #dfe4eb;border-radius:12px;padding:16px;margin:12px 0}svg{width:100%;display:block}b{color:#087566}strong{color:#a3481c}small{float:right}p{max-width:80ch}text{font:13px system-ui;fill:#475367}</style>
<h1>What changed when speech began?</h1>
<p>Seven difficult interruptions, measured every 20 ms. Each line shows residual energy divided by predicted echo error, on a logarithmic scale. A value of 1 means they are equal. The signal must exceed the current threshold in two of three frames to override an echo veto.</p>
<p><b>● Speech plus playback</b> &nbsp; <span style="color:#5366b4">● Playback control</span> &nbsp; <strong>– – Threshold</strong> &nbsp; ◆ First frozen vote</p>
<p>Time is relative to speech onset. Each trace ends at the last eligible vote within the deadline. The live rule never sees the control. Hover over a point for its value.</p>''']
for a in tracks:
    pts=a['points']; start=a['onset']
    path=a['path'].split('/')
    name=('Duplex' if path[1]=='duplex-frozen' else 'Badge')+' '+path[2]
    status={'pass':'On time','late':'Late','miss':'Missed','afterMute':'After recorded mute'}[a['result']['status']]
    X=lambda at:70+(at-start+300)*1.32
    Y=lambda v:104-38*math.log10(max(.01,min(100,v)))
    html.append(f'<article><small>{status}</small><b>{name} · interruption {a["owner"]}</b><svg viewBox="0 0 885 212">')
    for v in [.01,.1,1,10,100]:
        html.append(f'<path d="M70 {Y(v)}H862" stroke="#e0e5ef"/><text x="60" y="{Y(v)+4}" text-anchor="end">{v}</text>')
    for t in range(-300,301,100):
        x=X(start+t)
        html.append(f'<path d="M{x} 18V185" stroke="{("#263549" if t==0 else "#e0e5ef")}"/><text x="{x}" y="202" text-anchor="middle">{str(t)+" ms" if t else "Onset"}</text>')
    for lane,field,color in [('control','z','#5366b4'),('mixed','fence','#a3481c'),('mixed','z','#087566')]:
        dash='stroke-dasharray="6 4"' if field=='fence' else ''
        xy=' '.join(f"{X(p['at']):.1f},{Y(p[lane][field]):.1f}" for p in pts)
        html.append(f'<polyline points="{xy}" fill="none" stroke="{color}" stroke-width="2.2" {dash}/>')
        for p in pts:
            v=p[lane][field];x=X(p['at']);y=Y(v)
            marker=lane=='mixed' and field=='z' and p['at']==a['first']
            html.append(f'<circle cx="{x}" cy="{y}" r="2.6" fill="{color}"><title>{p["at"]-start:+.1f} ms · {lane} {field} {v:.3f}</title></circle>')
            if marker:html.append(f'<path d="M{x} {y-6}l6 6 -6 6 -6 -6Z" fill="#192838"/>')
    html.append('</svg></article>')
html.append('<p>Values outside 0.01–100 are clipped for display. Timing is from offline replay, not speaker-stop latency.</p>')
Path('contracts/AcousticHistory.html').write_text('\n'.join(html))
