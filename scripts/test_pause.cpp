#include "reply_scope.hpp"
#include <cassert>
int main(){
    fd::DrivenReply drive;
    int16_t samples[960]{};
    // Mic1 selected response 2 at 35.940 s. The first three 20 ms frames
    // had a quiet reference despite a live microphone, then 19/539 drive.
    auto frame=[&](unsigned id,int a,int b){
        for(int i=0;i<480;i++){
            samples[2*i]=32000;
            samples[2*i+1]=i<240?a:b;
        }
        return drive.capture(id,samples);
    };
    assert(frame(1,100,100)==1);
    for(int i=0;i<3;i++)assert(!frame(2,0,0));
    assert(!frame(2,-3,3));
    assert(frame(2,19,539)==2);
    assert(frame(2,0,0)==2);
    assert(!frame(0,512,512));
    assert(!frame(3,0,0));
    assert(frame(3,-32768,0)==3);
    assert(!frame(4,0,0));
    for(unsigned n=0;n<=255;n++){
        fd::ReplyScope s;
        assert(!s.tick(0));
        auto first=s.tick(99);
        assert(first==1);
        for(unsigned j=1;j<=n;j++)
            assert(s.tick(2)==(j<=35?first:0));
        assert(s.tick(35)==first);
        assert(s.tick(0)==first);
        assert(s.request(first,20,20+n)==(n<=253?n+1:0));
        assert(!s.request(first,20,20+n));
        auto second=s.tick(99);
        assert(second>first&&!s.request(first,20,21));
        assert(s.tick(0)==second);
        assert(s.request(second,29,30)==2);
        s.retire();
        assert(!s.tick(0)&&!s.request(second,29,31));
        assert(s.tick(35)>second);
        assert(!s.tick(1)&&!s.tick(0));
    }
}
