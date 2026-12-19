#include "../firmware/main/call_policy.hpp"
#include <cassert>
int main(){
    for(unsigned flags=0;flags<8;flags++){
        CallPolicy p;
        const bool ok=flags==3;
        for(unsigned n=0;n<6;n++){
            auto wait=p.backoff(flags&1,flags&2,flags&4,10000);
            assert(wait==(ok&&n<2?(1000u<<n):0u));
        }
    }
    CallPolicy p;
    assert(!p.backoff(true,true,false,179000));
    assert(!p.backoff(true,true,false,180000));
    assert(p.repairs==0);
}
