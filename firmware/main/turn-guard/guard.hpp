#pragma once
#include <cstdint>

namespace playback {
struct Projection {
    float dot=0, residual=0, echo=0;
    void add(float r,float e){
        dot+=r*e;
        residual+=r*r;
        echo+=e*e;
    }
    bool consistent() const {
        return residual==0 || (echo>0 && 2.f*dot*dot>=residual*echo);
    }
};
enum Result : uint8_t { none, cut, echo, consumed, inactive };
struct Guard {
    uint64_t latest=0;
    bool spent=false;
    Projection window[3]{};
    unsigned depth=0,slot=0;

    void close(uint64_t id){
        if(id && id>=latest){
            latest=id;
            spent=true;
            depth=0;
        }
    }

    // Called at playout, never at enqueue. Zero denotes no active output.
    // Response ids are monotonic within a session, including after a cut.
    Result step(uint64_t playing,unsigned run,Projection current){
        if(!playing || playing<latest){
            depth=0;
            return run>=3 ? inactive : none;
        }
        if(playing>latest){
            latest=playing;
            spent=false;
            depth=0;
        }
        if(!run){depth=0;return none;}
        window[slot]=current;
        slot=(slot+1)%3;
        if(depth<3)++depth;
        if(depth<3 || run<3)return none;
        if(spent)return consumed;
        Projection total;
        for(auto f:window){
            total.dot+=f.dot;
            total.residual+=f.residual;
            total.echo+=f.echo;
        }
        if(total.consistent())return echo;
        spent=true;
        return cut;
    }
};
}
