from signal_io import D,load,sites,mix,anchor,sha
import numpy as np,json
H=D/'holdout'
entries=[]
for i in range(8):
    paths=[H/f'{i}-{k}.wav' for k in ['far','ref','near']]
    mic,r,near=map(load,paths)
    n=min(len(mic),len(r))//320*320
    mic,r=mic[:n],r[:n]
    points=sites(mic,r)
    near=near[anchor(near):]
    mixin=mix(mic,near,points,0.)
    g=.99/max(1.,float(abs(mixin).max()),float(abs(mic).max()),float(abs(r).max()))
    entries.append(dict(id=i,frames=n//320,sites=points,gain=g,hashes={v.name:sha(v) for v in paths}))
    for scenario,a in [('control',mic),('overlap',mixin)]:
        pair=np.stack((g*a.reshape(-1,320),g*r.reshape(-1,320)),axis=1)
        np.rint(pair*32768).astype('<i2').tofile(H/f'{i}-{scenario}.raw')
print('pairs',len(entries),'frames',sum(i['frames'] for i in entries))
(H/'plan.json').write_text(json.dumps(entries,indent=2))
