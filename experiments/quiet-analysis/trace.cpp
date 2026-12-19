#include "../residual/front.cpp"
#include "detector.hpp"
// Expose scores and states without altering inference.
extern "C" void trace(const int16_t *pcm, float *scores, float *states,
                      int n, int splice, const float *other){
    residual::Front front;
    attribution::Detector model;
    for(int t=0;t<n;t++){
        float x[96];
        front.frame(pcm+960*t,weights::coeff,weights::floor_gain,x);
        if(t==splice)std::copy_n(other,48,model.state);
        std::copy_n(model.state,48,states+t*48);
        scores[t]=model.step(x);
    }
}
