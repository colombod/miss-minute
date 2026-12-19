import numpy as np
from stream import Separator,factory,Speech
def check():
    rng=np.random.default_rng(42)
    model=factory()
    with Separator() as worker:
        def run(x,y):
            worker.start(len(x))
            return np.stack([worker.push(a,b) for a,b in zip(x,y)])
        x=rng.normal(0,.01,(16,512)).astype('f')
        y=rng.normal(0,.02,(16,512)).astype('f')
        z=np.zeros_like(x)
        a=run(x,y)
        b=run(x,y)
        np.testing.assert_array_equal(a,b)
        assert np.isfinite(a).all() and np.any(a)
        assert not np.array_equal(a,run(x,z))
        assert not np.array_equal(a,run(z,y))
        xx=x.copy();xx[8:]=0
        np.testing.assert_array_equal(a[:8],run(xx,y)[:8])
        one=Speech(model)
        for block in run(z,z): one.push(block)
        assert not one.events
        print('stream reset, reference dependence, microphone dependence, causality and silence passed')
if __name__=='__main__':check()
