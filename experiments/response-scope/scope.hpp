#pragma once
#include "detector.hpp"
namespace scoped {
struct Classifier {
    attribution::Detector net{};
    uint64_t latest=0;
    bool pending=false;
    // 1 = fresh start before inference, 2 = carried speech ended after inference.
    unsigned step(uint64_t id,const float* x){
        unsigned action=0;
        if(id>latest){
            if(latest){
                pending=net.run!=0;
                if(!pending){net={};action=1;}
            }
            latest=id;
        }
        net.step(x);
        if(pending&&!net.run){
            net={};
            pending=false;
            action=2;
        }
        return action;
    }
};
}
