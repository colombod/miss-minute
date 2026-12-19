#include "recovery.hpp"
// Force emission of each method even when no device is attached.
using namespace minute;
extern "C" {
bool frame_tick(Recovery *r,uint32_t epoch,uint32_t seq){return r->capture()&&r->receive(epoch,seq);}
Key hold_frame(Recovery *r,uint32_t edge,bool active,bool voiced){return r->suspect(edge,active,voiced);}
bool decide_frame(Recovery *r,Decision t,bool valid){return r->settle(t,valid);}
Write claim_frame(Recovery *r){return r->claim();}
bool finish_frame(Recovery *r,Key k,uint32_t n,bool ok,bool voice,uint32_t *receipt){
    return r->complete(k,n,ok,voice,*receipt);
}
}
static_assert(sizeof(Recovery)<=96);
