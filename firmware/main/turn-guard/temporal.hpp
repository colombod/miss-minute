#pragma once
#include "../turn-guard/guard.hpp"
#include <algorithm>
#include <cmath>

namespace temporal {
constexpr uint32_t Q=65536;
struct Frame {
    double r=0,p=0,b=0,dot=0;
    bool quiet=false;
};
struct Decision {
    uint32_t sim=0,total=0,n=0,ratio=0,upper=0,size=0,strong=0,route=0;
};
inline uint32_t ratio(double r,double b){
    return uint32_t(std::min(65535.*Q, Q*r/std::max(b,1.)));
}
struct Detector {
    uint64_t latest=0;
    bool spent=false;
    Frame win[3]{};
    unsigned slot=0,depth=0,n=0,total=0;
    uint32_t history[50]{};
    unsigned pos=0,size=0;

    playback::Result step(uint64_t id,unsigned run,Frame frame,Decision& value){
        using namespace playback;
        if(!id || id<latest){
            depth=n=total=0;
            return run>=3?inactive:none;
        }
        if(id>latest){
            latest=id;spent=false;
            depth=n=total=size=pos=0;
        }
        if(spent)return run>=3?consumed:none;
        if(!run)n=total=0;
        frame.quiet=!run;
        win[slot]=frame;
        slot=(slot+1)%3;
        if(depth<3)++depth;
        if(depth<3)return none;
        Frame f;
        unsigned silence=0;
        for(auto& x:win){
            f.r+=x.r;f.p+=x.p;f.b+=x.b;f.dot+=x.dot;
            silence+=x.quiet;
        }
        f.b=std::ceil(f.b);
        if(silence==3 && f.p>=f.b){
            history[pos]=ratio(f.r,f.b);
            pos=(pos+1)%50;
            if(size<50)++size;
        }
        if(run<3 || silence)return none;
        uint32_t sim=f.r>0&&f.p>0 ? uint32_t(Q*std::clamp(f.dot*f.dot/(f.r*f.p),0.,1.)) : 0;
        if(n==400)n=total=0;
        ++n;total+=sim;
        uint32_t upper=0;
        for(unsigned j=0;j<size;j++)upper=std::max(upper,history[j]);
        const uint32_t z=ratio(f.r,f.b);
        bool ordinary=2*sim<Q && 2*total<Q*n;
        bool record=f.r>f.p && size>=19 && z>std::max(Q,upper);
        unsigned route=f.r==0?0:ordinary?1:record?2:0;
        value={sim,total,n,z,upper,size,unsigned(f.r>f.p),route};
        if(route){spent=true;return cut;}
        return echo;
    }
};
static_assert(sizeof(Detector)<=400);
}
