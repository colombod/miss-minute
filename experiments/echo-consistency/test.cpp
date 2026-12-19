#include "replay.cpp"
#include <cassert>
using namespace consistency;
int main(){
    assert(!(Decision{2,1,0,Q}.allow()));
    assert((Decision{3,1,0,Q}.allow()));
    assert(!(Decision{10000000,1,Q,0}.allow()));
    assert(!(Decision{0,1,0,0}.allow()));
    for(float g:weights::floor_gain)assert(g>=0&&g<9);
    fd::Spectrum spec;
    for(int phase=0;phase<3;phase++){
        for(int i=0;i<480;i++){
            float v=6.28318530718f*20*i/480;
            float a=1000.f*std::sin(v);
            float b=phase==0?a:phase==1?-a:1000.f*std::cos(v);
            spec.data[i]={spec.window[i]*a,spec.window[i]*b};
        }
        spec.measure();
        auto d=stats(spec).decision();
        assert(d.s>Q-10);
        if(phase<2)assert(d.w>Q-10&&!d.allow());
        else assert(d.w<10&&d.allow());
    }
    Guard g;
    Stats clear{50,1,50,50,50,50,0},copy{50,1,50,50,50,50,50};
    Decision d{};
    for(int i=1;i<=2;i++)assert(g.step(1,i,copy,d)==playback::none);
    assert(g.step(1,3,copy,d)==playback::echo);
    assert(!g.spent);
    assert(g.step(1,4,clear,d)==playback::cut);
    assert(g.step(1,5,clear,d)==playback::consumed);
    assert(g.step(0,6,clear,d)==playback::inactive);
    for(int i=1;i<=2;i++)assert(g.step(2,i,clear,d)==playback::none);
    assert(g.step(2,3,clear,d)==playback::cut);
    assert(g.step(1,4,clear,d)==playback::inactive);
}
