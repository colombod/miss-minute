#include "../firmware/main/playout.hpp"
#include <cassert>
#include <cstdio>
#include <vector>

// An ordered transport can deliver many late packets in one burst. Repeat
// with several phases so no syllable is favored by the schedule.
int main(){
    std::vector<bool> voiced;
    int16_t block[480];
    while(fread(block,sizeof(block),1,stdin)==1){
        double e=0;
        for(auto v:block)e+=double(v)*v;
        voiced.push_back(e>480*65*65);
    }
    const unsigned size=voiced.size();
    assert(size>=4500);
    for(int i=int(size)-1;i>=0;i--)
        if(voiced[i])for(unsigned j=i+1;j<size&&j<=i+5;j++)voiced[j]=true;
    auto speech=[&](unsigned i){return i<size&&voiced[i];};
    for(int kind=0;kind<3;kind++){
        unsigned lost=0,gaps=0,words=0,peak=0;double age=0;
        for(unsigned phase=0;phase<8;phase++){
            Playout p;
            unsigned ready=0,expected=0;
            for(unsigned tick=0;tick<size+300;tick++){
                while(ready+3<=tick){
                    const unsigned j=(ready+phase*13)%174;
                    const unsigned latency=kind==0?4:(kind==1?10:17)+(j<3?(kind==1?37:100):0);
                    if(ready+latency+2>tick)break;
                    for(unsigned k=0;k<3;k++)p.observe((tick-ready-k)*20);
                    ready+=3;
                }
                const int n=p.select(tick,ready,speech);
                if(n>=0&&speech(n)){
                    while(expected<size&&!speech(expected))expected++;
                    assert(unsigned(n)==expected++);
                    age+=tick-n;words++;peak=std::max(peak,tick-n);
                }
                assert(tick-p.cursor<240);
            }
            while(expected<size&&!speech(expected))expected++;
            assert(expected==size);
            lost+=p.lostTicks;gaps+=p.gaps;
        }
        printf("schedule %d, gaps %u, lost ticks %u, mean %.0f ms, peak %u ms\n",kind,gaps,lost,age*20/words,peak*20);
        assert(!lost&&gaps==0);
        assert(age*20/words<=(kind==0?260:kind==1?1100:2100));
    }
}
