"""Localize dependence on past context at fixed structural boundaries. No settings search."""
from pathlib import Path
import json
# Reuse the read-only definitions above the original analysis entry point.
import ast
path=Path(__file__).with_name('audit.py')
code=ast.parse(path.read_text())
code.body=code.body[:next(j for j,x in enumerate(code.body) if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and x.targets[0].id=='rows')]
exec(compile(code,str(path),'exec'),globals())
rows=[]
for i,n in [(20,0),(21,1)]:
    past=record(i,n,False);now=record(i,n,True)
    p,m,c,a,states=now
    b=past[3]
    control=trace(c)[1]
    row=dict(pair=i,contrasts={},pre=[])
    for key,j,k in [('response',10+n*180,10+n*180),('before300',a//480-15,b//480-15),('onsetFrame',a//480,b//480)]:
        for desc,repl in [('earlier',past[4][k]),('sameControl',control[j])]:
            scores,tmp=trace(m,j,repl)
            v=summary(scores,a)
            v['stateDistanceAtOnset']=float(np.linalg.norm(states[a//480]-tmp[a//480]))
            row['contrasts'][key+desc]=v
            print(i,key,desc,v['firstMs'],round(v['bestTriple'],3),round(v['stateDistanceAtOnset'],3))
    for _,x,y,t,st in [past,now]:
        j=t//480
        q=slice((j-15)*480,j*480)
        z=x[q,0]-y[q,0]
        v=dict(near20=[round(rms(w),1) for w in z.reshape(-1,480)],refError=rms(x[q,1]-y[q,1]),echo=rms(y[q,0]),residual=rms(residual(x)[q]),score=trace(x)[0][j-5:j].tolist())
        print(v['near20'],round(v['refError'],1),round(v['echo']),round(v['residual']),[round(w,3) for w in v['score']])
        row['pre'].append(v)
    rows.append(row)
with (E/'quiet-history.json').open('x') as out:json.dump(rows,out,indent=2)
