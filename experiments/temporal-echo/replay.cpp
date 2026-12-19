#include "../residual/front.cpp"
#include "detector.hpp"
#include "temporal.hpp"
extern "C" void compare(const int16_t *pcm,const uint64_t *ids,uint8_t *old,uint8_t *now,
                        temporal::Decision *values,double *raw){
    residual::Front front;
    attribution::Detector model;
    playback::Guard baseline;
    temporal::Detector proposed;
    for(int t=0;t<400;t++){
        float x[96];
        front.frame(pcm+960*t,weights::coeff,weights::floor_gain,x);
        model.step(x);
        playback::Projection projection;
        temporal::Frame f;
        for(int k=0;k<32;k++){
            double r=front.s.bands[0][k],p=front.s.bands[1][k];
            projection.add(r,p);
            double scale=1.+weights::floor_gain[k]*p;
            f.r+=r*r;f.p+=p*p;f.b+=scale*scale;f.dot+=r*p;
        }
        old[t]=baseline.step(ids[t],model.run,projection);
        now[t]=proposed.step(ids[t],model.run,f,values[t]);
        double v[]={f.r,f.p,f.b,f.dot,double(model.run)};
        std::copy_n(v,5,raw+5*t);
    }
}
