#include "recovery.hpp"
#include "../../firmware/main/ima.hpp"
#include <cassert>
#include <cstdint>
// Offline integration adapter. No DSP decision or audio peripheral here.
// The caller supplies explicit speech requests. Each 20 ms packet is copied
// into the existing-size ring, and matched to its actual decoded flag.
namespace {
struct Badge{
    minute::Recovery c{41};
    minute::Key ticket{};
    unsigned received=0,last=0,receipt=0;
    uint8_t frames[240][961]{};
    bool consumed=false;
    int tick(bool request){
        if(!c.capture())return -1;
        const auto age=receipt?c.tick()-receipt:0;
        receipt=0;
        if(!request)consumed=false;
        if(request&&!ticket&&!consumed){
            const bool due=c.cursor()<received && c.tick()-c.cursor()>=13;
            const bool voiced=due && (frames[c.cursor()%240][0]&1);
            ticket=c.suspect(c.tick(),due,voiced);
            consumed=bool(ticket);
        }
        if(c.tick()-c.cursor()>=13){
            for(int i=0;i<2;++i){
                auto w=c.claim();
                if(!w.key)break;
                if(w.seq>=received || w.seq<last)return -2;
                const auto *frame=frames[w.seq%240];
                uint32_t done;
                if(!c.complete(w.key,w.count,true,frame[0]&1,done))return -3;
                if(done){receipt=done;last=done;}
            }
        }
        if(ticket&&!c.held())return -4;
        return int(age)|(c.held()?256:0);
    }
    int feed(const uint8_t* src){
        if(src[3]>88||received>=c.tick())return -5;
        auto seq=received++;
        if(src[0]&8){
            if(!ticket||!c.settle({ticket,c.tick()},true))return -6;
            ticket={};receipt=0;
        }
        if(seq<c.cursor())return 0;
        ima::convert<false>(src,frames[seq%240]);
        if(!c.receive(c.generation(),seq))return -7;
        return 0;
    }
};
Badge b;
}
extern "C" int render_frame(int request){return b.tick(request!=0);}
extern "C" int receive_frame(const uint8_t *src){return b.feed(src);}
