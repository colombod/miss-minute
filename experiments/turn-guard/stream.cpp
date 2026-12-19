// Reuse the frozen Front definition without enabling its legacy target entry point.
#include "../residual/front.cpp"
#include "detector.hpp"
#include "guard.hpp"
namespace {
residual::Front input;
attribution::Detector model;
playback::Guard guard;
}
extern "C" void begin_session(){
    std::fill_n(input.history,residual::taps+480,0.f);
    std::fill_n(input.pending,residual::delay,0.f);
    model={};
    guard=playback::Guard{};
}
extern "C" void close_response(uint64_t id){guard.close(id);}
extern "C" uint8_t observe_frame(const int16_t *pcm,uint64_t playing){
    float x[96];
    input.frame(pcm,weights::coeff,weights::floor_gain,x);
    model.step(x);
    playback::Projection projection;
    for(int k=0;k<residual::bins;k++)
        projection.add(input.s.bands[0][k],input.s.bands[1][k]);
    return guard.step(playing,model.run,projection);
}
#ifndef GUARD_TARGET
extern "C" void replay(const int16_t *pcm,const uint64_t *ids,uint8_t *baseline,uint8_t *result){
    begin_session();
    for(int i=0;i<400;i++){
        result[i]=observe_frame(pcm+960*i,ids[i]);
        baseline[i]=model.onset;
    }
}
#endif
