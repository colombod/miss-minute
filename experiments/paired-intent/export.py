from pathlib import Path
import numpy as np
import hashlib,json
src=Path(__file__).parent
P=Path('.private/paired-intent')
def main():
    report=json.loads(Path('contracts/evidence/paired-fit.json').read_text())
    path=src/'adc-gru.npz'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==report['sha']
    with np.load(path,allow_pickle=False) as data,(P/'weights.hpp').open('w') as f:
        print('#pragma once\nnamespace weights {',file=f)
        for k in data.files:
            assert k.isidentifier() and np.isfinite(data[k]).all()
            print('inline constexpr float '+k+'[]={',file=f)
            xs=data[k].ravel()
            for i in range(0,len(xs),8):
                print(','.join(f'{v:.9e}f' for v in xs[i:i+8])+',',file=f)
            print('};',file=f)
        print('}',file=f)
if __name__=='__main__':main()
