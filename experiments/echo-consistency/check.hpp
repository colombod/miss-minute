#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include "../turn-guard/guard.hpp"

namespace consistency {
constexpr uint64_t Q=65536;
struct Decision {
    uint64_t r,b,w,s;
    bool allow() const { return r*(Q-w)>b*(Q+s); }
};
inline uint64_t cosine(double dot,double a,double b){
    if(a<=0||b<=0)return 0;
    return uint64_t(Q*std::clamp(dot*dot/(a*b),0.,1.));
}
struct Stats {
    double r=0,b=0,p=0,mag=0,rr=0,pp=0,wave=0;
    void add(const Stats &v){
        r+=v.r;b+=v.b;p+=v.p;mag+=v.mag;
        rr+=v.rr;pp+=v.pp;wave+=v.wave;
    }
    Decision decision()const{
        return {uint64_t(r),uint64_t(std::ceil(b)),cosine(wave,rr,pp),cosine(mag,r,p)};
    }
};
struct Guard {
    uint64_t latest=0;
    bool spent=false;
    Stats window[3]{};
    unsigned depth=0,slot=0;
    playback::Result step(uint64_t id,unsigned run,const Stats& frame,Decision& value){
        using namespace playback;
        if(!id||id<latest){depth=0;return run>=3?inactive:none;}
        if(id>latest){latest=id;spent=false;depth=0;}
        if(!run){depth=0;return none;}
        window[slot]=frame;
        slot=(slot+1)%3;
        if(depth<3)++depth;
        if(depth<3||run<3)return none;
        if(spent)return consumed;
        Stats all;
        for(auto& x:window)all.add(x);
        value=all.decision();
        if(!value.allow())return echo;
        spent=true;
        return cut;
    }
};
}
