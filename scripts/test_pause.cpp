#include "reply_scope.hpp"
#include <cassert>
int main(){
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
