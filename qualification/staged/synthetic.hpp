#pragma once
#include <cstdint>
#include "prompts.hpp"

// No ADC parameter. A trigger can select only the next prerecorded prompt.
struct SyntheticInput {
    struct Clip {char key; const int16_t *pcm; unsigned frames;};
    static constexpr Clip clips[]={
        {'1',prompt1,sizeof(prompt1)/960},{'2',prompt2,sizeof(prompt2)/960},
        {'4',prompt4,sizeof(prompt4)/960},{'5',prompt5,sizeof(prompt5)/960},
        {'6',prompt6,sizeof(prompt6)/960}
    };
    unsigned index=0,offset=0;
    bool active=false;
    bool trigger(char key){
        if(active||index>=5||key!=clips[index].key)return false;
        active=true;
        offset=0;
        return true;
    }
    const int16_t *next(){
        static constexpr int16_t zeros[480]{};
        if(!active)return zeros;
        const auto &clip=clips[index];
        const auto *frame=clip.pcm+480*offset;
        if(++offset==clip.frames){active=false;++index;}
        return frame;
    }
};
