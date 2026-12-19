#include "observer.hpp"
#include <cstdio>
#include <cassert>
#include <chrono>
#include <cstring>
#include <array>
using minute::Observer;
using Clock=std::chrono::steady_clock;
int main(int argc,char **argv){
    Observer obs;
    if(argc==2&&std::strcmp(argv[1],"--check")==0){
        int16_t a[480]{},b[480]{};
        for(int i=0;i<50;++i)assert(!obs.tick(a,b,false));
        unsigned seed=3;
        for(int i=0;i<500;++i){
            for(int j=0;j<480;j++){
                seed=seed*1664525u+1013904223u;
                a[j]=int(seed>>16)-32768;
                b[j]=int(seed&65535)-32768;
            }
            assert(!obs.tick(a,b,true));
            assert(std::isfinite(obs.last.rms)&&std::isfinite(obs.last.period));
        }
        assert(obs.block==550*160/128&&obs.pos==550*160%128);
        std::printf("state=%zu blocks=%u remainder=%u\n",sizeof(obs),obs.block,obs.pos);
        return 0;
    }
    int16_t m[480],r[480];
    int frame=0;
    while(std::fread(m,sizeof(*m),480,stdin)==480){
        if(std::fread(r,sizeof(*r),480,stdin)!=480)return 2;
        auto start=Clock::now();
        // Archived veto and ticket logic are applied by the session replay.
        const bool edge=obs.tick(m,r,false);
        const auto us=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count()/1000.;
        const auto &v=obs.last;
        if(!std::isfinite(v.rms)||!std::isfinite(v.period)||!std::isfinite(v.concentration))return 3;
        std::printf("%d %d %.3f %.3f %.3f %.4f %.4f %.4f %.4f %d %u\n",
            ++frame,int(edge),us,v.rms,obs.floor,v.period,v.concentration,v.correlation,
            v.ratio,int(v.voiced),obs.votes);
    }
    return frame==500?0:4;
}
