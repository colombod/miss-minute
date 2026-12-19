#include <initializer_list>
#include <cassert>
#include "../firmware/main/capture.hpp"
int main(){
    for(unsigned first : {0u,320u,624u,625u,1200u,6600u,8999u}){
        for(unsigned gap : {65u,100u,105u,499u,630u,1200u,9000u}){
            Capture c;
            unsigned timeline[Capture::limit]={};
            for(unsigned tick=0;tick<9000;tick++){
                int n=c.select(tick,unsigned(tick>=first)+unsigned(tick>=first+gap));
                if(n>=0){
                    assert(n<1250);
                    timeline[n]=tick+1;
                }
                assert(c.count<=Capture::limit);
            }
            for(unsigned at : {first,first+gap}){
                if(at>=9000)continue;
                bool retained=false;
                for(unsigned n=0;n<c.count;n++){
                    assert(timeline[n]);
                    if(timeline[n]==at+1)retained=true;
                }
                assert(retained);
            }
        }
    }
    Capture silent;
    for(unsigned i=0;i<9000;i++)assert(silent.select(i,0)==int(i%625));
    assert(silent.count==625);
}
