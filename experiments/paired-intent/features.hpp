#pragma once
#include "spectrum.hpp"
#include <cstring>

namespace attribution {
constexpr int bins=32, inputs=3*bins, width=48;
static_assert(sizeof(float)==sizeof(uint32_t));
// Piecewise linear log2 on positive band magnitudes. Both training
// and inference call the same code. No lookahead or recording-level gain.
inline float level(uint16_t x){
    float shifted=float(x)+1.0f;
    uint32_t bits;
    std::memcpy(&bits,&shifted,sizeof(bits));
    return float(int32_t(bits)-int32_t(127u<<23))*(1.f/8388608.f);
}
inline void features(const fd::Spectrum& s,float *out){
    for(int k=0;k<bins;k++){
        float m=level(s.bands[0][k]),r=level(s.bands[1][k]);
        out[k]=(m-4.f)*.25f;
        out[bins+k]=(r-4.f)*.25f;
        out[2*bins+k]=(m-r)*.25f;
    }
}
}
