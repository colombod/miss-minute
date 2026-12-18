#pragma once
#include <cstdint>
namespace fd {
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
