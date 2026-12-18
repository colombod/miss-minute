#include "turn-guard/temporal.hpp"
#include <cstdint>
#include <array>
extern "C" void apply_screen(const double *raw,const uint64_t *ids,int count,
                             const uint8_t *flags,uint8_t *actions,uint8_t *novel){
    temporal::Detector candidate;
    std::array<uint32_t,18> history{};
    unsigned depth=0;
    for(int j=0;j<count;j++){
        const double *v=raw+j*5;
        if(!ids[j]||!j||ids[j]!=ids[j-1]) depth=0;
        std::rotate(history.begin(),history.begin()+1,history.end());
        history.back()=temporal::ratio(v[0],std::ceil(v[2]));
        if(ids[j]&&depth<18)++depth;
        if(depth==18){
            auto sorted=history;
            std::sort(sorted.begin(),sorted.begin()+15);
            uint64_t hi=sorted[11],lo=sorted[3];
            uint64_t limit=std::max<uint64_t>(131072,2*hi+3*(hi-lo));
            int hits=0;
            for(int i=15;i<18;i++) hits+=2ull*history[i]>limit;
            novel[j]=hits>=2;
        }
        temporal::Frame f{v[0],v[1],v[2],v[3],false};
        temporal::Decision decision{};
        auto result=candidate.step(ids[j],unsigned(v[4]),f,decision);
        unsigned bits=flags[j];
        const bool echo=(bits&1)||(bits&14)==14;
        const bool transient=!echo && (bits&20)==16;
        if(result==playback::cut && ((echo&&!novel[j])||transient)){
            candidate.spent=false;
            result=playback::echo;
        }
        actions[j]=result;
    }
}
