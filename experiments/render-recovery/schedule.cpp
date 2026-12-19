#include "recovery.hpp"
#include "../../firmware/main/ima.hpp"
#include <cassert>
#include <cstdio>
using namespace minute;
// Generate the actual IMA control bytes for the JS count replay. The model
// queues one source frame per capture, then suspends mid-frame once in each
// segment. Number and timing labels are never passed to the recovery class.
int main(){
    Recovery c(9);
    for(const int frames : {341,310,3000}){
        const unsigned start=c.tick();
        Key pending{};
        for(int i=0;i<frames+20;++i){
            assert(c.capture());
            assert(c.receive(c.generation(),c.tick()-1));
            uint32_t receipt=0;
            for(int j=0;j<2;j++){
                if(i==100&&j==1){pending=c.suspect(c.tick());assert(pending);}
                auto w=c.claim();
                if(!w.key)continue;
                uint32_t completed;
                assert(c.complete(w.key,w.count,true,true,completed));
                if(completed){assert(!receipt);receipt=completed;}
            }
            if(i==120)assert(!c.settle({pending,c.tick()},true));
            unsigned age=receipt?c.tick()+1-receipt:0;
            assert(age<255);
            uint8_t raw[961]{},block[244]{};
            raw[0]=uint8_t(age);
            ima::convert<true>(raw,block);
            assert(std::fwrite(block,1,244,stdout)==244);
        }
        assert(c.cursor()==start+unsigned(frames));
        auto t=c.suspect(c.tick());
        assert(t);
        assert(c.capture());
        assert(c.settle({t,c.tick()},true));
    }
}
