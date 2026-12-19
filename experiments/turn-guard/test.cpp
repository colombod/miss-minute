#include "guard.hpp"
#include <cassert>
using namespace playback;
int main(){
    Projection alike,other;
    alike.add(1,2);alike.add(2,4);
    other.add(0,1);other.add(1,0);
    assert(alike.consistent() && !other.consistent());
    Projection quiet,solo;
    solo.add(1,0);
    assert(quiet.consistent()&&!solo.consistent());
    Guard g;
    assert(g.step(0,4,other)==inactive);
    for(int i=1;i<=2;i++)assert(g.step(1,i,alike)==none);
    assert(g.step(1,3,alike)==echo);
    assert(!g.spent);
    assert(g.step(1,0,other)==none);
    for(int i=1;i<=2;i++)assert(g.step(1,i,other)==none);
    assert(g.step(1,3,other)==cut);
    for(int i=0;i<400;i++)assert(g.step(1,4+i,other)==consumed);
    for(int i=0;i<400;i++)assert(g.step(0,0,other)==none);
    for(int i=1;i<=5;i++)assert(g.step(1,i,other)!=cut);
    assert(g.step(2,6,other)==none);
    assert(g.step(1,7,other)==inactive);
    assert(g.step(2,8,other)==none);
    assert(g.step(2,9,other)==none);
    assert(g.step(2,10,other)==cut);
    assert(g.step(2,11,other)==consumed);
    g.close(3);
    for(int i=1;i<=5;i++)assert(g.step(3,i,other)!=cut);
    assert(g.step(4,6,other)==none);
    g.close(3);
    assert(g.step(4,7,other)==none);
    assert(g.step(4,8,other)==cut);
}
