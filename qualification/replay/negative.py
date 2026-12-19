from dry import simulate
for mode,reason in [('no-control','ambiguous lead'),('late-control','guard'),('ambiguous','ambiguous lead'),('third','extra mute'),('deadline','deadline'),('frame','wrong owner'),('mic','capture'),('lag','unattributed fall')]:
    error=simulate(60 if mode=='lag' else 20,mode)
    print(mode,error,flush=True)
    if error!=reason:raise ValueError((mode,error))
