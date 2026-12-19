#include "../firmware/main/playout.hpp"
#include <cassert>
int main(){
    Playout p;
    for(int i=0;i<100;i++)p.observe(40);
    assert(p.target==5);
    for(int i=0;i<10;i++)p.observe(800);
    assert(p.target==20);
    for(int i=0;i<300;i++)p.observe(40);
    assert(p.target==5);
    // After a bad link, a complete short word can play before the reserve.
    assert(p.reserve>10);
    auto shortWord=[](unsigned n){return n<8;};
    assert(p.select(6,5,shortWord)<0);
    assert(p.select(10,9,shortWord)==0);
    p.cut(11);
    assert(p.select(12,10,shortWord)<0);
    p=Playout{};
    auto voiced=[](unsigned n){return n>=3&&n<40;};
    int expected=3;
    for(unsigned t=0;t<70;t++){
        int n=p.select(t,t>=17&&t<28?17:t,voiced);
        if(n>=0&&voiced(n))assert(n==expected++);
    }
    assert(expected==40&&p.gaps==1);
    p.cut(81);
    for(unsigned t=81;t<120;t++){
        int n=p.select(t,t-9,[](unsigned){return true;});
        assert(n<0||n>=81);
    }
}

struct WirelessRegression {
    WirelessRegression(){
        Playout p;
        p.continuousFloor=70;
        auto speech=[](unsigned){return true;};
        unsigned next=0,ready=0;
        for(unsigned t=0;t<1000;t++){
            while(ready+3<=t && ready+2+(ready==201?50u:5u)<=t)ready+=3;
            int n=p.select(t,ready,speech);
            if(n>=0)assert(unsigned(n)==next++);
        }
        assert(next>=920&&p.gaps==0);
        p.cut(1000);
        assert(p.select(1008,1008,[](unsigned i){return i<1007;})==1000);
    }
} wirelessRegression;

struct ConfirmationRegression {
    ConfirmationRegression(){
        WirelessHold h;
        assert(!h.tick(true,false));
        assert(h.tick(true,true));
        for(unsigned n=1;n<60;n++)assert(h.tick(true,false));
        assert(!h.tick(true,false));
        assert(h.tick(true,true));
        assert(!h.tick(false,false));
        assert(!h.tick(true,false));
    }
} confirmationRegression;
