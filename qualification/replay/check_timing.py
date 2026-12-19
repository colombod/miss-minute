"""Recompute independent December 19 observations locally, without reading room audio."""
import json
from pathlib import Path
import numpy as np
from prepare import digest, pins, require


def answer_gap(end, first, *, same_clock, correct):
    if end is None or first is None or not same_clock or not correct:
        return None
    require(0 <= end <= first, 'invalid endpoint order')
    return first-end


def intended_only(onsets, mutes, cuts, complete):
    if not complete:
        return None
    return (len(mutes)==len(cuts)==len(onsets) and
            all(t<=m<=c<next_t for t,m,c,next_t in
                zip(onsets,mutes,cuts,onsets[1:]+[float('inf')])))


if __name__=='__main__':
    private=Path(__file__).resolve().parents[3]
    base=private/'mm-duy/run'
    scored=json.loads((base/'scored.json').read_text())
    require(digest(base/'telemetry.npz')==scored['hashes']['telemetry.npz'],'telemetry')
    raw=np.load(base/'telemetry.npz')
    ref=raw['ref'].ravel()
    observations=[o for o in scored['observations'] if o['prompt'] in (2,5)]
    onsets=[o['onset'] for o in observations]
    cuts=(np.flatnonzero(np.diff(raw['cuts'],prepend=0)>0)*20).tolist()
    mutes=scored['low']
    require(scored['checks']['healthy'] and scored['checks']['intendedOnly'] and
            intended_only(onsets,mutes,cuts,True),'unexpected stop')
    require(not intended_only(onsets,[0]+mutes,cuts,True),'extra mute accepted')
    require(intended_only([],[],[],False) is None,'empty capture')
    require(not scored['checks']['stops'],'review changed stop evidence')
    for o,mute in zip(observations,mutes):
        require(o['electrical']['status']=='already quiet before mute','natural end')
        path=f"gate-c-voice/ask{o['prompt']}.pcm"
        require(digest(private/path)==pins[path],'prompt')
        end=o['onset']+(private/path).stat().st_size/48
        start=int(np.ceil(end/10))
        first=10*(start+int(np.flatnonzero(ref[start:]>20)[0]))
        # Spoken answers were independently reviewed in the staged capture.
        gap=answer_gap(end,first,same_clock=True,correct=True)
        for t,clock,correct in [(None,True,True),(end,False,True),(end,True,False)]:
            require(answer_gap(t,first,same_clock=clock,correct=correct) is None,'unqualified answer')
        print(o['prompt'],'command ms',mute-o['onset'],'stop unknown, clip-end proxy ms',round(gap))
