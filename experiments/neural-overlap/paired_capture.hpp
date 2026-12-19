#pragma once
#include "duplex.hpp"

namespace paired {
// One instance per authenticated stream. Sequence failure is terminal,
// since silently skipping a DMA block breaks the recurrent history.
enum class Result { pending, ready, broken };
struct Encoder {
    fd::Filter filters[3]{};
    uint32_t expected=0;
    uint8_t bytes[1284]{};
    bool failed=false;

    void put(int idx,int sample) {
        const auto v=static_cast<uint16_t>(sample);
        bytes[4+2*idx]=uint8_t(v);
        bytes[5+2*idx]=uint8_t(v>>8);
    }

    // Consume a 10 ms capture. Copy the completed record before next use.
    Result feed(uint32_t dma,const fd::Capture& input) {
        if(failed || dma!=expected || dma==UINT32_MAX){
            failed=true;
            return Result::broken;
        }
        ++expected;
        int offset=(dma&1)*160;
        for(int i=0;i<fd::frame;i+=3){
            int filtered[3][3];
            for(int j=0;j<3;j++){
                const auto p=input.tdm+4*(i+j);
                filtered[0][j]=filters[0].sample(p[1]);
                filtered[1][j]=filters[1].sample(p[3]);
                filtered[2][j]=filters[2].sample(p[0]);
            }
            for(int j:{0,2}){
                const auto sample=[&](int c){return (2*filtered[c][j]+filtered[c][1])/3;};
                put(offset,(sample(0)+sample(1))/2);
                put(320+offset,sample(2));
                offset++;
            }
        }
        if(!(dma&1))return Result::pending;
        for(unsigned j=0;j<4;j++)bytes[j]=uint8_t((dma/2)>>(j*8));
        return Result::ready;
    }
};
static_assert(fd::frame==240 && fd::samples==320);
static_assert(sizeof(Encoder)<=1536);
}
