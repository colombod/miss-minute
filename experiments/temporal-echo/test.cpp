#include "temporal.hpp"
#include <cassert>
using namespace temporal;
int main(){
    Frame past{1,100,10,10}, loud{400,100,10,200}, different{8,8,2,0};
    Decision v{};
    Detector d;
    for(int i=0;i<20;i++)d.step(1,0,past,v);
    for(int i=1;i<=3;i++)d.step(1,i,loud,v);
    assert(v.size==18 && !v.route);
    for(int i=0;i<55;i++)d.step(1,0,past,v);
    for(int i=1;i<=3;i++)d.step(1,i,loud,v);
    assert(v.size==50 && v.route==2 && v.upper==Q/10);
    assert(d.step(1,4,different,v)==playback::consumed);
    assert(d.step(0,0,past,v)==playback::none);
    for(int i=1;i<=3;i++)d.step(2,i,loud,v);
    assert(!v.size && !v.route);
    assert(d.step(1,4,loud,v)==playback::inactive);
    for(int i=1;i<=3;i++)d.step(2,i,different,v);
    assert(v.route==1);
    Detector e;
    for(int i=0;i<25;i++)e.step(1,0,loud,v);
    for(int i=1;i<=3;i++)e.step(1,i,loud,v);
    assert(v.upper==v.ratio && !v.route);
    for(int i=4;i<=420;i++)e.step(1,i,loud,v);
    assert(v.size==23 && v.n==18 && !v.route);
    assert(ratio(1.e20,1)==65535u*Q);
}
