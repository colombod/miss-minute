#pragma once
#include <cstdint>

// A delayed acknowledgement, a restart or an intervening touch must never
// open the microphone unexpectedly. Unsigned subtraction tolerates rollover.
struct QuestionWindow {
    uint32_t played=0, generation=0;
    bool pending=false;
    void arm(bool question,bool optIn,uint32_t now,uint32_t touch){
        pending=question && optIn;
        played=now;
        generation=touch;
    }
    bool consume(bool acknowledged,bool optIn,uint32_t now,uint32_t touch){
        const bool ok=pending && acknowledged && optIn && generation==touch && now-played<8000;
        pending=false;
        return ok;
    }
};
