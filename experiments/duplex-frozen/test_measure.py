"""Synthetic measurement checks only, no detector decisions."""
from score import measure,lag,onset
import numpy as np
rng=np.random.default_rng(4117)
def example(edge=1150,action=1120,control_gap=False,rebound=False,leak=False):
    base=rng.choice([-100.,100.],size=192000)
    mixed=base.copy()
    mixed[edge*24:]=0
    if rebound:mixed[1600*24:1660*24]=100
    if control_gap:base[edge*24:(edge+100)*24]=0
    return measure(mixed,base,24000,action,380,base if leak else mixed,base)
assert example()['upper']==160 and example()['passed']
assert not example(edge=1290)['passed']
assert example(edge=1080)['status']=='already quiet before mute'
assert not example(action=None)['passed']
assert example(control_gap=True)['status']=='control also quiet'
assert example(leak=True)['status']=='microphone inconclusive'
assert example(rebound=True)['status']=='rebound'
a=rng.normal(size=192000)
b=np.roll(a,1335)
assert lag(b,a,91200)[0]==1335
clip=rng.normal(size=36000)
x=np.zeros(192000)
x[36515:72515]=clip
assert onset(x,a,clip,36000)['sample']==36515
print('Synthetic stop, alignment, rebound and ambiguity checks passed.')
