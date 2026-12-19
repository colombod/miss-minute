#include "../residual/front.cpp"
#include "detector.hpp"
#include "temporal.hpp"
namespace {
residual::Front input;
attribution::Detector model;
temporal::Detector guard;
}
extern "C" void begin_session(){
    std::fill_n(input.history,residual::taps+480,0.f);
    std::fill_n(input.pending,residual::delay,0.f);
    model={};
    guard=temporal::Detector{};
}
extern "C" uint8_t observe_frame(const int16_t *pcm,uint64_t playing){
    float x[96];
    input.frame(pcm,weights::coeff,weights::floor_gain,x);
    model.step(x);
    temporal::Frame f;
    for(int k=0;k<32;k++){
        double r=input.s.bands[0][k],p=input.s.bands[1][k];
        double scale=1.+weights::floor_gain[k]*p;
        f.r+=r*r;f.p+=p*p;f.b+=scale*scale;f.dot+=r*p;
    }
    temporal::Decision value{};
    return guard.step(playing,model.run,f,value);
}
