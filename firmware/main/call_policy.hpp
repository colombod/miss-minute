#pragma once
struct CallPolicy {
    static constexpr unsigned limitMs=180000, maxRepairs=2;
    unsigned repairs=0;
    unsigned backoff(bool normal,bool transient,bool ended,unsigned elapsed){
        if(!normal||!transient||ended||repairs>=maxRepairs||elapsed>=limitMs)return 0;
        const unsigned delay=1000u<<repairs;
        if(limitMs-elapsed<=delay)return 0;
        ++repairs;
        return delay;
    }
};
