#pragma once
// Two disjoint 12.5 second rings. Preserve the lead-in to each cut
// and another two seconds for estimating the acoustic tail.
struct Capture {
    static constexpr unsigned window=625,limit=2*window;
    unsigned ring=0,offset=0,count=0,freeze=0,lastCuts=0;
    int select(unsigned tick,unsigned cuts){
        if(ring>=2)return -1;
        const unsigned slot=ring*window+offset++%window;
        if(slot>=count)count=slot+1;
        if(cuts>lastCuts&&lastCuts<2){
            lastCuts=cuts;
            freeze=tick+100;
        }
        if(freeze&&tick>=freeze&&count>=window){
            ring=lastCuts>=2?2:ring+1;
            offset=freeze=0;
        }
        return int(slot);
    }
};
