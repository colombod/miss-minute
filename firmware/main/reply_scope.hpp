#pragma once
#include <cstdint>
namespace fd {
// TX can lead the DAC. Do not assign pre-drive microphone samples to an
// incoming reply. Reuse the existing 480-sample reference quiet criterion.
// Once driven, the normal pause tail owns the decision to release this ID.
struct DrivenReply {
    unsigned seen=0;
    unsigned capture(unsigned id,const int16_t *interleaved){
        if(!id||seen==id)return id;
        unsigned energy=0;
        for(unsigned j=1;j<960;j+=2){
            const int sample=interleaved[j];
            energy+=sample<0?-sample:sample;
        }
        if(energy<=480*3)return 0;
        seen=id;
        return id;
    }
};
// Bit 5 negotiates scoped playback. Bit 6 marks the first emitted audio
// block of a new reply. Never infer a new reply from a queue underrun.
struct ReplyScope {
    unsigned serial=0,active=0,reported=0;
    unsigned select(unsigned flags){
        if(!(flags&1))return 0;
        if(!(flags&32)){active=0;return 0;}
        if(!active||(flags&64))active=++serial;
        return active;
    }
    // 35 x 20 ms, matching the existing speaker tail. A pause carries
    // ownership only. It never advances the offered or played sequence.
    static constexpr unsigned tailFrames=35;
    unsigned remaining=0;
    unsigned tick(unsigned flags){
        if(flags&1){
            select(flags);
            remaining=active?tailFrames:0;
            return active;
        }
        if(!remaining)return 0;
        --remaining;
        return active;
    }
    void retire(){active=remaining=0;}
    // An age on evidence 1 identifies an offered block, never a DAC receipt.
    unsigned request(unsigned blocked,unsigned sent,unsigned offered){
        if(!active||active!=blocked||reported==active||!sent||sent>offered)return 0;
        unsigned age=offered+1-sent;
        if(age>254)return 0;
        reported=active;
        return age;
    }
};
}
