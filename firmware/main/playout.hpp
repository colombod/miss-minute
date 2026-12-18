#pragma once
#include <algorithm>
#include <cstdint>

// All times below are in 20 ms frames. Keep the recent high percentile
// rather than tracking the worst stall for the rest of the conversation.
struct Playout {
    unsigned cursor=0, target=8, peak=8, gaps=0, lostTicks=0, cuts=0;
    unsigned window[100]={}, observations=0, hold=0, previous=0;
    bool talking=false;
    // At a speech boundary, require a complete short phrase or a reserve
    // based on recent tail latency. No extra waiting during steady speech.
    unsigned reserve=6, protect=0;
    // A continuous stream has no later boundary at which to regain lead.
    // Wi-Fi reserves a tail budget, but a complete short reply can start early.
    unsigned continuousFloor=0;
    void risk(unsigned delay){
        const unsigned needed=std::clamp(delay+3,6u,120u);
        if(needed>=reserve){reserve=needed;protect=300;}
        else if(protect)--protect;
        else if(observations%5==0)--reserve;
    }
    void observe(unsigned ms){
        const unsigned delay=(ms+19)/20;
        risk(delay);
        window[observations++%100]=delay;
        if(observations%10)return;
        unsigned hist[21]={}, count=std::min(observations,100u);
        for(unsigned i=0;i<count;i++)hist[std::min(20u,window[i])]++;
        unsigned rank=(count*95+99)/100, d=0;
        while(d<20 && rank>hist[d])rank-=hist[d++];
        unsigned wanted=std::clamp(d+2,5u,20u);
        target=std::max(wanted,target-1);
        peak=std::max(peak,target);
    }
    void cut(unsigned first){
        cursor=std::max(cursor,first);
        talking=false;hold=0;previous=0;cuts++;
    }
    // Return the chosen sequence or -1 for local silence. Adapt at pauses,
    // never discard voiced samples to catch up with the link.
    template<class Speech> int select(unsigned tick,unsigned ready,Speech speech){
        while(cursor<ready && !speech(cursor) && tick-cursor>target){cursor++;talking=false;hold=0;}
        if(cursor>=ready){
            if(talking){
                if(!hold){gaps++;hold=4;}
                lostTicks++;
            }
            return -1;
        }
        if((!talking||hold)&&speech(cursor)){
            // Never strand a short reply behind a long reserve. The first
            // silent frame proves the complete voiced run has arrived.
            const unsigned lead=tick-cursor>=reserve?3:reserve;
            const unsigned need=std::max(hold,std::max({3u,lead,continuousFloor}));
            if(ready-cursor<need){
                unsigned end=cursor+1;
                while(end<ready&&speech(end))end++;
                if(end==ready){
                    if(hold)lostTicks++;
                    return -1;
                }
            }
        }
        hold=0;
        if(!talking && tick-cursor<target)return -1;
        talking=speech(cursor);
        return int(cursor++);
    }
};

// On wireless duplex links the local reduction can precede the confirmed
// cut by up to the test's 1200 ms budget. Never start a hold from VAD alone.
struct WirelessHold {
    unsigned remaining=0;
    bool tick(bool stream,bool low){
        if(!stream)remaining=0;
        else if(low&&!remaining)remaining=60;
        else if(remaining)--remaining;
        return low||remaining;
    }
};
