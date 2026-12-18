#include "acoustic_history.hpp"
#include <cassert>

int main(){
    auto &h=acoustic::history;
    // Moderate echo tracking with matching 200 Hz pitch, then independent reference.
    for(int j=0;j<3;j++){
        h.beginFrame();
        for(int i=0;i<480;i++){
            int v=i%120<60?100:-100;
            h.tap(i,1.5f*v,v,v);
        }
    }
    assert(h.screen(false)==3);
    assert(h.screen(true)==1);
    std::fill_n(h.reference,1440,0);
    assert(h.screen(false)==1);
    // Cold start must discard the previous session's signal and novelty.
    h.reset();
    assert(h.frames==0 && !h.novel());
    for(int j=0;j<3;j++){
        h.beginFrame();
        for(int i=0;i<480;i++){
            int v=j==2 && i==240?100:0;
            h.tap(i,v,v,0);
        }
    }
    assert(h.screen(false)==4 && h.screen(true)==4);
    // Strict Q16 floor with two of the three most recent samples above it.
    h.depth=18;
    h.ratios.fill(0);
    h.ratios[17]=65537;
    h.ratios[16]=65536;
    assert(!h.novel());
    h.ratios[16]++;
    assert(h.novel());
    temporal::Detector guard;
    temporal::Decision decision;
    h.owner=7;
    h.step(guard,8,0,{},decision);
    assert(h.depth==1 && !h.novel());
    h.step(guard,0,0,{},decision);
    assert(h.depth==0 && !h.novel());
}

// A nonlinear speaker residual must not latch a mute. A subsequent
// independent proposal on the same reply remains eligible.
struct PaceRegression {
    PaceRegression(){
        acoustic::History h;
        unsigned seed=1;
        for(int frame=0;frame<3;++frame){
            h.beginFrame();
            for(int i=0;i<480;++i){
                seed=1664525u*seed+1013904223u;
                float p=float(int(seed>>24)-128);
                float e=.1f*p+.001f*p*p;
                h.tap(i,p+e,e,0);
            }
        }
        assert(h.screen(true)==5);
        for(int frame=0;frame<3;++frame){
            h.beginFrame();
            for(int i=0;i<480;++i)h.tap(i,500,500,0);
        }
        assert(h.screen(true)==1);
    }
} paceRegression;
