#include "turn-guard/temporal.hpp"
#include <cstdint>
// Bit mask 1..16 encodes strong, moderate, residual period, reference
// period and concentration. The unchanged guard owns the reply state.
extern "C" void apply_screen(const double *raw,const uint64_t *ids,int count,
                             const uint8_t *flags,uint8_t *actions){
    temporal::Detector candidate;
    for(int j=0;j<count;j++){
        const double *v=raw+j*5;
        temporal::Frame f{v[0],v[1],v[2],v[3],false};
        temporal::Decision decision{};
        auto result=candidate.step(ids[j],unsigned(v[4]),f,decision);
        unsigned bits=flags[j];
        const bool echo=(bits&1)||(bits&14)==14;
        const bool transient=(bits&20)==16;
        if(result==playback::cut && (echo||transient)){
            candidate.spent=false;
            result=playback::echo;
        }
        actions[j]=result;
    }
}
