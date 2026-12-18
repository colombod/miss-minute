#pragma once
#include <algorithm>
#include <cstdlib>
#include <cstdint>
#include <cstring>

// Independent 20 ms IMA ADPCM blocks. Header: flags, initial sample LE,
// step index. Low nibble first, last high nibble unused.
namespace ima {
constexpr int bytes=244;
constexpr int steps[]={7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767};
constexpr int adjust[]={-1,-1,-1,-1,2,4,6,8};
inline int sample(const uint8_t *p){int16_t v;memcpy(&v,p,2);return v;}
template<bool encode> inline void convert(const uint8_t *src,uint8_t *dst){
    memcpy(dst,src,3);
    int pred=sample(src+1),idx=encode?0:src[3];
    if(encode){
        int delta=std::abs(sample(src+3)-pred);
        while(idx<88&&steps[idx]<delta)++idx;
        dst[3]=idx;
    }
    for(int i=0;i<479;i++){
        int step=steps[idx],off=4+i/2,shift=(i%2)*4;
        int code;
        if(encode){
            int d=sample(src+3+2*i)-pred;
            code=(d<0?8:0)|std::min(7,std::abs(d)*4/step);
            if(shift)dst[off]|=code<<4;
            else dst[off]=code;
        }else code=(src[off]>>shift)&15;
        int diff=(step>>3)+(code&4?step:0)+(code&2?step>>1:0)+(code&1?step>>2:0);
        pred=std::clamp(pred+(code&8?-diff:diff),-32768,32767);
        idx=std::clamp(idx+adjust[code&7],0,88);
        if(!encode){int16_t v=pred;memcpy(dst+3+2*i,&v,2);}
    }
}
}
