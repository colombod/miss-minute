#include "../residual/front.cpp"
#include "detector.hpp"
#include "check.hpp"

consistency::Stats stats(const fd::Spectrum& spec){
    consistency::Stats f;
    for(int k=0;k<32;k++){
        double r=spec.bands[0][k],p=spec.bands[1][k];
        double scale=1.+weights::floor_gain[k]*p;
        f.b+=scale*scale;
        f.r+=r*r; f.p+=p*p; f.mag+=r*p;
    }
    // Twice the real-channel transforms from FFT(residual + i prediction).
    // The common factor of two cancels upon normalization.
    for(int k=1;k<128;k++){
        auto a=spec.data[k],b=spec.data[512-k];
        double rx=a.x+b.x,ry=a.y-b.y,px=a.y+b.y,py=b.x-a.x;
        f.rr+=rx*rx+ry*ry;
        f.pp+=px*px+py*py;
        f.wave+=rx*px+ry*py;
    }
    return f;
}
extern "C" void compare(const int16_t *pcm,const uint64_t *ids,uint8_t *old,uint8_t *now,
                        consistency::Decision *values,double *raw){
    residual::Front front;
    attribution::Detector model;
    playback::Guard baseline;
    consistency::Guard proposed;
    for(int t=0;t<400;t++){
        float x[96];
        front.frame(pcm+960*t,weights::coeff,weights::floor_gain,x);
        model.step(x);
        playback::Projection projection;
        for(int k=0;k<32;k++)projection.add(front.s.bands[0][k],front.s.bands[1][k]);
        old[t]=baseline.step(ids[t],model.run,projection);
        auto f=stats(front.s);
        double v[]={f.r,f.b,f.p,f.mag,f.rr,f.pp,f.wave};
        std::copy_n(v,7,raw+7*t);
        now[t]=proposed.step(ids[t],model.run,f,values[t]);
    }
}
