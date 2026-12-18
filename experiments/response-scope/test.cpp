#include "scope.hpp"
#include <cassert>
int main(){
    float x[96]{};
    scoped::Classifier c;
    c.step(0,x);
    assert(c.step(1,x)==0 && c.net.frame==2);
    c.net.run=0;
    assert(c.step(2,x)==1 && c.net.frame==1);
    assert(c.step(1,x)==0 && c.latest==2);
    c.net.run=4;
    attribution::Detector expected=c.net;
    expected.step(x);
    auto flag=c.step(3,x);
    if(expected.run)assert(c.pending && flag==0 && c.net.run==5);
    else assert(!c.pending && flag==2 && !c.net.frame);
    for(unsigned i=0;i<100;i++){
        c.net.run=1;c.pending=true;
        c.net.state[i%48]=1.f;
        expected=c.net;expected.step(x);
        auto action=c.step(0,x);
        assert(c.latest==3);
        if(expected.run)assert(c.pending && !action);
        else assert(action==2 && !c.net.frame && !c.pending);
    }
}
