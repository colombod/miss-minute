// Architecture review only. Use host types and mirror the ring admission
// check in Gateway::tick. No driver, device, model, or production changes.
#include "../firmware/main/playout.hpp"
#include "../firmware/main/duplex.hpp"
#include <cassert>
#include <cstdio>

int main(){
    fd::SpeakerTail tail;
    tail.tick(true);
    const auto voice = tail.evidence(true,false,false);
    const auto silence = tail.evidence(false,false,false);
    printf("active playback, no mute, no echo veto: VAD on=%u VAD off=%u\n", voice,silence);
    assert(voice==silence && silence==8);
    // A held reduction and a brand new one cannot be distinguished either.
    assert(tail.evidence(true,true,false)==11);

    // Determine hold duration from the real policy and modeled DMA drain.
    WirelessHold guard;
    unsigned drain=0,duration=0;
    for(unsigned t=0;t<100;t++){
        if(guard.tick(true,t==0))drain=4;
        else if(drain)--drain;
        if(drain)duration++;
    }
    assert(duration==63);
    // Continuous voiced source, 12 ticks of lead. Every 200 ticks,
    // a false suspicion freezes selection. No cuts, no skipped silence.
    Playout p;
    unsigned failures=0;
    for(unsigned i=0;i<800;i++){
        const unsigned seq=i+12,ready=seq;
        if(seq-std::min(ready,p.cursor)>=240){
            printf("ring admission failure: hold=%u prior held ticks=%u pending=%u elapsed_ms=%u\n",
                   i/200+1,i-p.cursor,seq-p.cursor,i*20);
            assert(i/200==3 && i-p.cursor==228);
            failures++;
            break;
        }
        if(i%200<duration)continue;
        const int expected=int(p.cursor);
        assert(p.select(seq,ready,[](unsigned){return true;})==expected);
    }
    assert(failures==1);
    // Mirror both half-writes. A mute arriving between writes makes the
    // whole frame ineligible for a receipt even if the first half was sent.
    fd::Output out{1,1,{}};
    std::fill_n(out.mono,480,int16_t(200));
    int32_t stereo[2*fd::frame];
    for(int muteAt:{0,1,2}){
        bool complete=true;
        unsigned full=0;
        for(int half=0;half<2;half++){
            const bool low=half>=muteAt;
            assert(fd::render(out,1,half,low,stereo));
            if(low)complete=false;
            if(stereo[0]==200*65536)full+=fd::frame;
        }
        printf("full-level samples submitted=%u receipt=%d\n",full,int(complete));
        assert(full==unsigned(muteAt)*240 && complete==(muteAt==2));
    }
    assert(!fd::render(out,2,0,false,stereo));
    assert(!fd::previous({1,3},2,6));
}
