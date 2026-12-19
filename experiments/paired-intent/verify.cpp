#include "detector.hpp"
#include <cassert>
#include <cstdio>
#include <random>
int main(){
    attribution::Detector test;
    std::mt19937 rand(1091);
    fd::Spectrum s;
    int16_t block[960]{};
    unsigned last=0;
    for(int i=1;i<=2000;i++){
        for(int half=0;half<2;half++){
            for(auto& x:block)x=i<10?0:i<100?INT16_MIN:i<200?INT16_MAX:int16_t(rand());
            s.add(block,half);
        }
        s.measure();
        float score=test.observe(s);
        assert(score>=0&&score<=1);
        if(test.onset){
            assert(i>=3 && (!last||i-last>55));
            last=i;
        }
    }
    printf("2000 frames sanitized, incremental state %zu bytes, shared spectrum %zu bytes\n",sizeof(test),sizeof(s));
}
