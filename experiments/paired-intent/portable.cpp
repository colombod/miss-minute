#include "detector.hpp"
namespace {
attribution::Detector model;
}
extern "C" bool speech(const fd::Spectrum& measured){
    model.observe(measured);
    return model.onset;
}
extern "C" void begin_stream(){model={};}
#ifndef ESP_TARGET
extern "C" void scores(const float *x,int n,float *p,uint8_t *events){
    attribution::Detector d;
    for(int i=0;i<n;i++){
        p[i]=d.step(x+i*attribution::inputs);
        events[i]=d.onset;
    }
}
#endif
