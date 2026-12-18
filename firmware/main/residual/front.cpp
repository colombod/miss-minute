#include "spectrum.hpp"
#include "../acoustic_history.hpp"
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
        // Stage coefficients once in internal SRAM for this block of 480.
        // Four independent accumulators per tile. Preserve the order of
        // every addition within each result, with FP contraction disabled.
        alignas(16) float local[taps];
        std::memcpy(local,coeff,sizeof local);
        for(int i=0;i<480;i+=4){
            float a=0,b=0,c=0,d=0;
            const float *x=history+i;
            float x0=x[0],x1=x[1],x2=x[2];
            for(int j=0;j<taps;j+=4){
                float x3=x[j+3],x4=x[j+4],x5=x[j+5],x6=x[j+6];
                const float *k=local+j;
                a+=x0*k[0]; b+=x1*k[0]; c+=x2*k[0]; d+=x3*k[0];
                a+=x1*k[1]; b+=x2*k[1]; c+=x3*k[1]; d+=x4*k[1];
                a+=x2*k[2]; b+=x3*k[2]; c+=x4*k[2]; d+=x5*k[2];
                a+=x3*k[3]; b+=x4*k[3]; c+=x5*k[3]; d+=x6*k[3];
                x0=x4; x1=x5; x2=x6;
            }
            const float echo[]={a,b,c,d};
            for(int j=0;j<4;j++){
                const int t=i+j;
                const float mic=pending[t%delay];
                pending[t%delay]=pcm[2*t];
                acoustic::history.tap(t,mic,mic-echo[j],pcm[2*t+1]);
                s.data[t]={s.window[t]*(mic-echo[j]),s.window[t]*echo[j]};
            }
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
