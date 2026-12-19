#include "spectrum.hpp"
#include <cstring>

namespace residual {
constexpr int taps=384, delay=8, bins=32;
struct Front {
    fd::Spectrum s;
    float history[taps+480]{}, pending[delay]{};

    // Input is synchronous [microphone average, electrical reference].
    // Coefficients in oldest-to-newest order. No future samples.
    void frame(const int16_t *pcm,const float *coeff,const float *floor,float *out){
        for(int i=0;i<480;i++){
            const float ref=pcm[2*i+1];
            history[taps-1+i]=ref;
            s.data[i]={s.window[i]*pcm[2*i],s.window[i]*ref};
        }
        s.measure();
        for(int k=0;k<bins;k+=2){
            for(int ch=0;ch<2;ch++){
                const auto a=s.bands[ch];
                out[64+ch*16+k/2]=.25f*log2f(1.f+a[k]+a[k+1])-1.f;
            }
        }
        for(int i=0;i<480;i++){
            float echo=0;
            for(int j=0;j<taps;j++)echo+=history[i+j]*coeff[j];
            const float mic=pending[i%delay];
            pending[i%delay]=pcm[2*i];
            s.data[i]={s.window[i]*(mic-echo),s.window[i]*echo};
        }
        std::memmove(history,history+480,(taps-1)*sizeof(float));
        s.measure();
        for(int k=0;k<bins;k++){
            const float err=s.bands[0][k],pred=s.bands[1][k];
            if(!floor){out[k]=err;out[k+bins]=pred;continue;}
            out[k]=.25f*log2f(1.f+err)-.5f;
            out[k+bins]=.25f*log2f((1.f+err)/(1.f+floor[k]*pred));
        }
    }
};
}
#ifndef ESP_TARGET
extern "C" void extract(const int16_t *pcm,int count,const float *h,const float *floor,float *out){
    residual::Front front;
    for(int t=0;t<count;t++)front.frame(pcm+960*t,h,floor,out+96*t);
}
#else
#include "detector.hpp"
namespace {
residual::Front front;
attribution::Detector detector;
}
extern "C" bool detect_frame(const int16_t *pcm){
    float x[96];
    front.frame(pcm,weights::coeff,weights::floor_gain,x);
    detector.step(x);
    return detector.onset;
}
extern "C" void reset_stream(){
    std::fill_n(front.history,residual::taps+480,0.f);
    std::fill_n(front.pending,residual::delay,0.f);
    detector={};
}
#endif
