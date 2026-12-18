#pragma once
#include "features.hpp"
#include "weights.hpp"
namespace attribution {
struct Detector {
    float state[width]{};
    unsigned run=0,frame=0,until=0;
    bool onset=false;
    static float dot(const float *a,const float *b,int n){
        float v=0;
        for(int i=0;i<n;i++)v+=a[i]*b[i];
        return v;
    }
    static float sigmoid(float x){return 1.f/(1.f+expf(-x));}
    float step(const float *x){
        float next[width];
        for(int i=0;i<width;i++){
            const auto wi=[&](int k){
                return dot(x,weights::weight_ih_l0+inputs*k,inputs)+weights::bias_ih_l0[k];
            };
            const auto wh=[&](int k){
                return dot(state,weights::weight_hh_l0+width*k,width)+weights::bias_hh_l0[k];
            };
            const float r=sigmoid(wi(i)+wh(i));
            const float z=sigmoid(wi(i+width)+wh(i+width));
            const float n=tanhf(wi(i+2*width)+r*wh(i+2*width));
            next[i]=n+z*(state[i]-n);
        }
        std::memcpy(state,next,sizeof(next));
        const float p=sigmoid(dot(next,weights::weight,width)+weights::bias[0]);
        frame++;
        run=p>=.85f?run+1:0;
        onset=run>=3 && frame>until;
        if(run>=3)until=frame+55;
        return p;
    }
    float observe(const fd::Spectrum& spectrum){
        float x[inputs];
        features(spectrum,x);
        return step(x);
    }
};
static_assert(sizeof(Detector)<=224);
}
