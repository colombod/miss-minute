#include "recovery.hpp"
#include "../../firmware/main/duplex.hpp"
#include "../../firmware/main/ima.hpp"
#include <cassert>
#include <cstdio>
#include <cstring>
using namespace minute;
static void offer(Recovery& c){
    assert(c.capture());
    assert(c.receive(c.generation(),c.tick()-1));
}

struct Sink {
    unsigned sent=0,receipts=0;
    void finish(Recovery &c,Write w,unsigned n){
        assert(w.key && w.seq*480+w.offset==sent && w.count<=240 && n<=w.count);
        sent+=n;
        uint32_t receipt=0;
        assert(c.complete(w.key,n,true,true,receipt));
        if(sent%480==0 && n){
            assert(receipt==sent/480);
            assert(fd::previous({w.key.epoch,w.seq},w.key.epoch,c.tick())==receipt);
            const auto age=c.tick()+1-receipt;
            assert(age>=1&&age<=240);
            uint8_t raw[961]{},compressed[244]{},roundtrip[961]{};
            raw[0]=uint8_t(age);
            ima::convert<true>(raw,compressed);
            ima::convert<false>(compressed,roundtrip);
            assert(roundtrip[0]==age);
            ++receipts;
        }else assert(!receipt);
        assert(!c.complete(w.key,n,true,true,receipt)&&!receipt);
    }
    void half(Recovery &c){
        auto w=c.claim();
        if(w.key)finish(c,w,w.count);
    }
};
int main(){
    for(unsigned pos=0;pos<=480;pos++)for(int race=0;race<2;race++){
        Recovery c(17);Sink sink;
        for(int i=0;i<12;i++)offer(c);
        assert(!c.suspect(c.tick())); // no audible prefix
        offer(c);
        sink.half(c);sink.half(c);
        if(pos>240)sink.half(c);
        auto w=c.claim();
        const auto n=pos>240?pos-240:pos;
        if(!race)sink.finish(c,w,n);
        auto t=c.suspect(c.tick());
        assert(t);
        if(race)sink.finish(c,w,n);
        assert(!c.claim().key);
        assert(!c.settle({t,c.tick()},true));
        const auto before=sink.sent;
        for(int i=0;i<19;++i){
            offer(c);
            assert(!c.suspect(c.tick()));
            assert(!c.claim().key);
        }
        if(race)assert(c.settle({t,c.tick()},false)); // explicit reject
        offer(c); // otherwise timeout
        assert(!c.held()&&sink.sent==before&&!c.settle({t,c.tick()},true));
        for(unsigned j=0;j<c.tick()*2;j++)sink.half(c);
        assert(sink.sent==c.tick()*480&&sink.receipts==c.tick());
    }
    Recovery gap(76);
    offer(gap);
    assert(!gap.suspect(gap.tick(),false,true));
    offer(gap);
    assert(!gap.suspect(gap.tick(),true,false));
    offer(gap);
    auto stop=gap.suspect(gap.tick(),true,true);
    assert(stop&&!gap.claim().key&&gap.sample()==0);
    offer(gap);
    assert(gap.settle({stop,gap.tick()},false));
    auto preserved=gap.claim();
    assert(preserved.seq==0&&preserved.offset==0&&preserved.count==240);
    Recovery c(71);
    for(int k=0;k<4;k++){
        offer(c);
        auto w=c.claim();
        uint32_t ack;
        assert(c.complete(w.key,240,true,true,ack)&&!ack);
        auto old=c.claim();
        assert(old.key);
        auto t=c.suspect(c.tick());
        assert(t);
        offer(c);
        auto wrong=t;wrong.connection++;
        assert(!c.settle({wrong,c.tick()},true));
        assert(!c.settle({t,c.tick()+1},true));
        assert(c.settle({t,c.tick()},true));
        assert(!c.settle({t,c.tick()},true));
        offer(c);
        assert(!c.claim().key);
        assert(!c.complete(old.key,240,true,true,ack)&&!ack);
        assert(!c.suspect(c.tick()));
        auto first=c.claim();
        assert(first.key.epoch==c.generation()&&first.seq==c.tick()-1&&first.offset==0);
        assert(c.complete(first.key,240,true,true,ack)&&!ack);
        assert(c.complete(c.claim().key,240,true,true,ack)&&ack==c.tick());
    }
    Recovery q(81);
    Sink sink;
    for(int i=0;i<12;i++)offer(q);
    unsigned peak=0,holds=0,refused=0;
    for(unsigned i=0;i<5000;i++){
        offer(q);
        peak=std::max(peak,q.tick()-q.cursor());
        if(i%200==1){if(q.suspect(q.tick()))++holds;else ++refused;}
        sink.half(q);sink.half(q);
    }
    for(int i=0;i<480;i++)sink.half(q);
    assert(sink.sent==q.tick()*480&&q.fault()==Fault::none);
    assert(holds==11&&refused==14);
    Recovery full(82);
    for(int j=0;j<240;j++)offer(full);
    assert(!full.capture()&&full.fault()==Fault::overrun);
    Recovery damaged(83);offer(damaged);
    uint32_t ack;
    assert(!damaged.complete(damaged.claim().key,0,false,true,ack));
    assert(!damaged.claim().key&&damaged.fault()==Fault::write);
    std::printf("bytes=%zu partial-order-cases=962 epoch-cuts=4 frames=%u peak=%u admitted=%u refused=%u samples=%u\n",
       sizeof(c),q.tick(),peak,holds,refused,sink.sent);
}
