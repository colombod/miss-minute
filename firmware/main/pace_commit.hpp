#pragma once
#include <cstring>

namespace acoustic {
// Check a proposed interruption before either actuator sees it. The caller
// already requires novelty and three strongly tracked frames. Frame-local
// centering makes the cyclic comparisons invariant to the input DC offset.
struct PaceCommit {
    static constexpr int N=480;
    float predicted[3*N]{};
    void advance(){std::memmove(predicted,predicted+N,2*N*sizeof(float));}
    bool follows(const float *error) const {
        float linear[20]{},square[20]{};
        for(int frame=0;frame<3;++frame){
            auto e=error+frame*N;
            auto p=predicted+frame*N;
            float mean=0;
            for(int i=0;i<N;++i)mean+=e[i];
            mean/=N;
            for(int shift=0;shift<20;++shift){
                float a=0,b=0;
                int j=shift*24;
                for(int i=0;i<N;++i){
                    float x=p[j];
                    float v=(e[i]-mean)*x;
                    a+=v;b+=v*x;
                    if(++j==N)j=0;
                }
                if(!shift && !(a>0 && b>0))return false;
                linear[shift]+=a;
                square[shift]+=b;
            }
        }
        for(int shift=1;shift<20;++shift)
            if(!(linear[0]>linear[shift] && square[0]>square[shift]))return false;
        return true;
    }
};
}
