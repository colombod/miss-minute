// Offline control-path probe. No device, timing simulation, model or audio I/O.
// Mirror Gateway::tick, Duplex::submit and the TX worker under a full queue.
// Inject one false positive, no subsequent votes and no server cut.
#include "../firmware/main/playout.hpp"
#include "../firmware/main/duplex.hpp"
#include <cstdio>
#include <cassert>
int main(){
    Playout playout;
    WirelessHold guard;
    fd::SpeakerTail tail;
    unsigned drain=0, lowTicks=0, lost=0, heldEvidence=0;
    bool duck=false;
    for(unsigned i=0;i<100;i++){
        unsigned evidence=tail.evidence(false,duck,false);
        if((evidence&10)==10)heldEvidence++;
        int seq=playout.select(i+12,i+12,[](unsigned){return true;});
        if(seq<0)return 2;
        tail.tick(true);
        duck=guard.tick(true,i==0);
        if(duck){drain=4;lowTicks++;}
        else if(drain)--drain;
        if(drain)lost++;
    }
    printf("votes=1 cuts=%u selected=%u held_evidence=%u low_ms=%u muted_selected_ms=%u\n",
           playout.cuts,playout.cursor,heldEvidence,20*lowTicks,20*lost);

    // Counterfactual at a safe frame boundary. Use the same duration,
    // including the modeled codec drain, to isolate cursor ownership.
    Playout trial;
    unsigned rendered=0,maxPending=0;
    for(unsigned i=0;i<100+lost;i++){
        const unsigned ready=std::min(i+12,100u);
        maxPending=std::max(maxPending,ready-trial.cursor);
        assert(maxPending<240); // Gateway::capacity, single hold only
        if(i<lost)continue;
        const int chosen=trial.select(i+12,ready,[](unsigned){return true;});
        assert(chosen==int(rendered));
        rendered++;
    }
    assert(rendered==100);
    printf("proposed_boundary_hold replayed_in_order=%u peak_pending=%u extra_ticks=%u\n",
           rendered,maxPending,lost);
}
