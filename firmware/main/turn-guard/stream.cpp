#include "../residual/front.cpp"
#include "scope.hpp"
#include "temporal.hpp"
namespace {
residual::Front front;
scoped::Classifier model;
temporal::Detector guard;
#ifndef GUARD_TARGET
attribution::Detector baseline;
temporal::Detector oldGuard;
double *sample;
#endif
}
extern "C" void begin_session(){
    std::fill_n(front.history,residual::taps+480,0.f);
    std::fill_n(front.pending,residual::delay,0.f);
    acoustic::history.reset(); model={}; guard=temporal::Detector{};
}
extern "C" uint8_t observe_frame(const int16_t *pcm,uint64_t playing){
    float x[96];
    acoustic::history.beginFrame(); front.frame(pcm,weights::coeff,weights::floor_gain,x);
    [[maybe_unused]] auto action=model.step(playing,x);
    temporal::Frame f;
    for(int k=0;k<32;k++){
        double r=front.s.bands[0][k],p=front.s.bands[1][k];
        double scale=1.+weights::floor_gain[k]*p;
        f.r+=r*r; f.p+=p*p; f.b+=scale*scale; f.dot+=r*p;
    }
    temporal::Decision value{};
#ifndef GUARD_TARGET
    baseline.step(x);
    auto old=oldGuard.step(playing,baseline.run,f,value);
    if(sample){
        double row[]={f.r,f.p,f.b,f.dot,double(model.net.run),double(action),
                      double(model.pending),double(model.latest),double(old),double(model.net.frame)};
        std::copy_n(row,10,sample);
    }
#endif
    return acoustic::history.step(guard,playing,model.net.run,f,value);
}
#ifndef GUARD_TARGET
extern "C" void compare(const int16_t *pcm,const uint64_t *ids,uint8_t *actions,double *raw){
    begin_session(); baseline={}; oldGuard=temporal::Detector{};
    for(int j=0;j<400;j++){
        sample=raw+j*10;
        actions[j]=observe_frame(pcm+960*j,ids[j]);
    }
    sample=nullptr;
}
#endif
