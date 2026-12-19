#pragma once
#include <cstdint>
#include <cmath>
#include <algorithm>

namespace minute {
struct Complex {
    float r=0, i=0;
    Complex operator+(Complex b)const{return {r+b.r,i+b.i};}
    Complex operator-(Complex b)const{return {r-b.r,i-b.i};}
    Complex operator*(Complex b)const{return {r*b.r-i*b.i,r*b.i+i*b.r};}
    Complex scale(float f)const{return {r*f,i*f};}
    Complex conj()const{return {r,-i};}
    float power()const{return r*r+i*i;}
};

// 24 kHz to 8 kHz, identical causal low pass and DC/rumble blocker.
// Two cascaded 3-point means give a null at the decimation frequency.
struct Channel {
    float z[4]{},x=0,h=0;
    float push(const int16_t *p){
        float v=0;
        for(int i=0;i<3;i++){
            const float a=p[i]+z[0]+z[1];
            z[1]=z[0];z[0]=p[i];
            v=(a+z[2]+z[3])/9;
            z[3]=z[2];z[2]=a;
        }
        h=.88f*(h+v-x);x=v;
        return h;
    }
};

struct Observer {
    static constexpr int F=256, B=128, P=4;
    Channel mic,ref;
    Complex roots[B]{},R[P][F]{},H[P][F]{},error[F]{},work[F]{};
    float input[B]{},past[B]{},signal[F]{},power[F]{},window[F]{};
    unsigned pos=0,block=0,votes=0,quiet=0;
    bool armed=true;
    float floor=30;
    struct Metrics {
        float rms=0,period=0,concentration=0,correlation=0,ratio=0;
        bool voiced=false;
    } last;
    Observer(){
        for(int i=0;i<B;i++){
            const float a=6.28318530718f*i/F;
            roots[i]={cosf(a),-sinf(a)};
            window[i]=.5f-.5f*roots[i].r;
            window[i+B]=1-window[i];
        }
    }
    void fft(Complex *d,bool inverse){
        for(int i=1,j=0;i<F;i++){
            int b=B;
            while(j&b){j^=b;b>>=1;}
            j|=b;
            if(i<j)std::swap(d[i],d[j]);
        }
        for(int n=1;n<F;n*=2)
            for(int i=0;i<F;i+=2*n)
                for(int j=0;j<n;j++){
                    const auto w=roots[j*(B/n)],a=d[i+j];
                    const auto b=d[i+j+n]*(inverse?w.conj():w);
                    d[i+j]=a+b;d[i+j+n]=a-b;
                }
        if(inverse)for(int i=0;i<F;i++)d[i]=d[i].scale(1.f/F);
    }

    // One 16 ms hop. Partitioned overlap-save with rotating time-domain
    // support constraint. Filter state is independent of the output hold.
    bool step(){
        const unsigned slot=block%P;
        fft(R[slot],false);
        for(int i=0;i<F;i++){
            Complex estimate{};
            float total=0;
            for(unsigned k=0;k<P;k++){
                const auto x=R[(slot+P-k)%P][i];
                estimate=estimate+x*H[k][i];
                total+=x.power();
            }
            work[i]=estimate;
            // Normalize against at least the current excitation. A sudden
            // loud playback onset must not produce an oversized update.
            power[i]=std::max(total,.7f*power[i]+.3f*total);
        }
        fft(work,true);
        float yy=0,dd=0,yd=0,xx=0;
        for(int i=0;i<B;i++){
            const float d=work[i+B].r,y=input[i]-d;
            signal[i]=signal[i+B];signal[i+B]=y;
            yy+=y*y;dd+=d*d;yd+=y*d;xx+=input[i]*input[i];
            error[i]={};error[i+B]={y,0};
        }
        last.rms=sqrtf(yy/B);
        last.correlation=fabsf(yd)/sqrtf(1+yy*dd);
        last.ratio=yy/(1+xx);
        fft(error,false);
        for(int i=0;i<F;i++){
            // Do not fit independent speech to a quiet reference.
            const float norm=power[i]+32768.f;
            const auto update=error[i].scale(.65f/(norm+error[i].power()/P));
            for(unsigned k=0;k<P;k++)
                H[k][i]=H[k][i]+R[(slot+P-k)%P][i].conj()*update;
        }
        fft(H[slot],true);
        for(int i=B;i<F;i++)H[slot][i]={};
        fft(H[slot],false);
        ++block;
        return verify();
    }

    // A broad harmonic pattern must persist across multiple hops.
    // Impacts lack periodic persistence. A decaying single resonance can
    // be highly periodic, but is concentrated in one narrow spectral lobe.
    bool verify(){
        float energy=0;
        for(int i=0;i<F;i++){
            energy+=signal[i]*signal[i];
            work[i]={signal[i]*window[i],0};
        }
        fft(work,false);
        float total=0,peak=0,prev=0;
        for(int i=1;i<B;i++){
            const float p=work[i].power();
            total+=p;peak=std::max(peak,p+prev);prev=p;
        }
        last.concentration=peak/(1+total);
        float match=0;
        for(int lag=18;lag<=100;lag++){
            float dot=0;
            for(int j=lag;j<F;j++)dot+=signal[j]*signal[j-lag];
            match=std::max(match,dot);
        }
        last.period=match/(1+energy);
        const bool active=last.rms>std::max(60.f,2*floor);
        last.voiced=active&&last.period>.4f&&last.concentration<.8f&&last.correlation<.3f;
        floor+=(last.rms<floor?.125f:.015625f)*(std::min(last.rms,4*floor+30)-floor);
        votes=((votes<<1)|unsigned(last.voiced))&31;
        if(!last.voiced){if(quiet<32)++quiet;}else quiet=0;
        if(quiet>=32)armed=true;
        if(armed&&last.voiced&&__builtin_popcount(votes)>=3){
            armed=false;
            return true;
        }
        return false;
    }

    // Called with exactly 480 synchronous mic, reference pairs per tick.
    // Hold requests are edges, never an old mute or a renewed timer.
    bool tick(const int16_t *m,const int16_t *r,bool veto){
        bool edge=false;
        for(int i=0;i<480;i+=3){
            input[pos]=mic.push(m+i);
            auto *x=R[block%P];
            x[pos]={past[pos],0};
            past[pos]=ref.push(r+i);
            x[pos+B]={past[pos],0};
            if(++pos==B){pos=0;edge=step()||edge;}
        }
        return edge&&!veto;
    }
};
static_assert(sizeof(Observer)<=32768);
}
