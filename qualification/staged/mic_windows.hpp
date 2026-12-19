#pragma once
#include <cstdint>

// Diagnostic only. One ordered sequence per boot. Each budget includes
// 320 ms for acoustic transport and the existing audio front end.
struct MicWindows {
    static constexpr unsigned lengths[5]={115+16,99+16,94+16,98+16,86+16};
    unsigned index=0, remaining=0, sent=0;
    uint32_t opened=0;
    bool trigger(char key,uint32_t now){
        if(remaining||index>=5||key!="12456"[index])return false;
        opened=now;
        remaining=lengths[index++];
        return true;
    }
    const int16_t *next(const int16_t *mono,uint32_t now){
        static constexpr int16_t silence[480]{};
        if(!remaining)return silence;
        if(!mono||uint32_t(now-opened)>lengths[index-1]*20){
            remaining=0;
            return silence;
        }
        --remaining;
        ++sent;
        return mono;
    }
};
