#pragma once
#include "turn-guard/temporal.hpp"
#include <array>
#include "pace_commit.hpp"
#include <cstring>

// Single owner: the inference worker. No allocation, waiting or network I/O.
// Audio history is continuous. Novelty history belongs to one playing reply.
namespace acoustic {
struct History {
    static constexpr int block=480, size=3*block;
    PaceCommit provisional;
    float residual[size]{}, centered[size]{};
    int16_t reference[size]{};
    float energy[3]{}, mic[3]{};
    std::array<uint32_t,18> ratios{};
    uint64_t owner=0;
    unsigned depth=0, frames=0;
    uint8_t last=0; // 1 allowed, 2 tracking, 3 harmonic, 4 transient, 5 speaker distortion. +8 novel, +16 searched.

    void reset(){owner=depth=frames=last=0;}
    void beginFrame(){
        last=0;
        provisional.advance();
        if(frames<3)++frames;
        std::memmove(residual,residual+block,2*block*sizeof(float));
        std::memmove(reference,reference+block,2*block*sizeof(int16_t));
        for(auto p:{energy,mic}){p[0]=p[1];p[1]=p[2];p[2]=0;}
    }
    void tap(int i,float delayed,float error,int16_t ref){
        provisional.predicted[2*block+i]=delayed-error;
        residual[2*block+i]=error;
        reference[2*block+i]=ref;
        energy[2]+=error*error;
        mic[2]+=delayed*delayed;
    }
    bool novel() const {
        if(depth<18)return false;
        auto sorted=ratios;
        std::sort(sorted.begin(),sorted.begin()+15);
        const uint64_t hi=sorted[11],lo=sorted[3];
        const auto limit=std::max<uint64_t>(131072,2*hi+3*(hi-lo));
        int hits=0;
        for(int i=15;i<18;i++)hits+=2ull*ratios[i]>limit;
        return hits>=2;
    }
    template<typename T> void center(const T *x){
        float sum=0;
        for(int i=0;i<size;i++)sum+=x[i];
        const float mean=sum/size;
        for(int i=0;i<size;i++)centered[i]=x[i]-mean;
    }
    float dot(int lag) const {
        float a=0,b=0,c=0,d=0;
        const float *x=centered,*y=x+lag;
        int i=0;
        for(;i+3<size-lag;i+=4){
            a+=x[i]*y[i];b+=x[i+1]*y[i+1];
            c+=x[i+2]*y[i+2];d+=x[i+3]*y[i+3];
        }
        for(;i<size-lag;i++)a+=x[i]*y[i];
        return (a+b)+(c+d);
    }
    // Increase overlap from the shortest vectors. No subtractive cancellation.
    int periodic(int first,int end){
        float left=0,right=0,best=.5f;
        int winner=0;
        for(int i=0;i<size-end;i++){
            left+=centered[i]*centered[i];
            right+=centered[size-1-i]*centered[size-1-i];
        }
        for(int lag=end;lag>=first;--lag){
            float denom=std::sqrt(left*right);
            if(denom>0){
                float score=dot(lag)/denom;
                if(score>.5f && score>=best){best=score;winner=lag;}
            }
            left+=centered[size-lag]*centered[size-lag];
            right+=centered[lag-1]*centered[lag-1];
        }
        return winner;
    }
    unsigned screen(bool fresh){
        if(frames<3)return 1;
        unsigned strong=0,moderate=0;
        float sum=0,peak=0;
        for(int i=0;i<3;i++){
            strong+=4*energy[i]<mic[i];
            moderate+=2*energy[i]<mic[i];
            sum+=energy[i];peak=std::max(peak,energy[i]);
        }
        if(fresh && strong==3 && provisional.follows(residual))return 5;
        if(strong>=2)return fresh?1:2;
        const bool impulse=sum>0 && 10*peak>=9*sum;
        if(!impulse && (moderate<2 || fresh))return 1;
        last|=16;
        center(residual);
        const int lag=periodic(55,300);
        if(!lag)return impulse?4:1;
        if(moderate<2 || fresh)return 1;
        center(reference);
        return periodic(lag,lag)?3:1;
    }
    playback::Result step(temporal::Detector& guard,uint64_t id,unsigned run,
                          const temporal::Frame& f,temporal::Decision& value){
        if(!id || id!=owner)depth=0;
        owner=id;
        std::rotate(ratios.begin(),ratios.begin()+1,ratios.end());
        ratios.back()=temporal::ratio(f.r,std::ceil(f.b));
        if(id && depth<18)++depth;
        auto result=guard.step(id,run,f,value);
        if(result!=playback::cut)return result;
        const bool fresh=novel();
        const auto code=screen(fresh);
        last|=code|(fresh?8:0);
        if(code==1)return result;
        guard.spent=false; // Veto consumes no interruption for this reply.
        return playback::echo;
    }
};
inline History history;
}
