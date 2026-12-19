// Silent host replay. No device, audio APIs, network or model calls.
// 12 kHz selected output, 24 kHz prompts. Approximate a delayed acoustic
// path and a 100 ms AFE. Force VAD high to stress the local echo veto.
#include <fstream>
#include <string>
#include <vector>
#include <cstdio>
#include <cmath>
#include <cassert>
#include "../firmware/main/duplex.hpp"
using Audio=std::vector<int16_t>;
Audio load(const char *path){
    std::ifstream f(path,std::ios::binary|std::ios::ate);
    assert(f&&f.tellg()>0);
    Audio data(size_t(f.tellg())/2);
    f.seekg(0);
    f.read((char*)data.data(),data.size()*2);
    return data;
}
int main(int argc,char **argv){
    const double gain=argc>1?std::stod(argv[1]):.14;
    auto track=load(".private/live-one/reply.s16");
    assert(track.size()>=34*12000);
    Audio prompt[]={ {}, load(".private/gate-c-voice/ask2.pcm"),load(".private/gate-c-voice/ask5.pcm") };
    int misses=0,falseVotes=0,trials=0,worst=0,absent=0;
    for(int level=0;level<=100;level++)for(int delay:{24,123,264}){
        auto ref=[&](int i){return i>=0?track[i/2]*level*.002:0.;};
        auto echo=[&](int i){return 3*ref(i-delay)+.65*ref(i-delay-47);};
        for(int q=0;q<3;q++){
            const int start=q==1?13880:32220;
            auto near=[&](int i){
                int j=i-start*24;
                return j>=0&&j<int(prompt[q].size())?prompt[q][j]*gain:0.;
            };
            fd::Spectrum spec;
            // Prime the real estimator with a quiet nonzero background.
            // VAD is then forced on for every playback frame.
            int16_t background[480];
            for(int i=0;i<480;i++)background[i]=(i/6)%2?6:-6;
            for(int i=0;i<12;i++)spec.room.observe(spec.bands[0],background,true);
            assert(spec.room.onset()==25);
            fd::Startup match;
            fd::Residual residual;
            fd::LocalMute local;
            fd::Duck candidate;
            int first=-1;
            bool selected=false;
            for(int t=q?start-2000:0;t<(q?start+1000:int(track.size()/240)*20);t+=20){
                int16_t mono[480];
                for(int half=0;half<2;half++){
                    fd::Capture in{};
                    for(int j=0;j<240;j++){
                        int i=t*24+half*240+j;
                        in.tdm[4*j]=ref(i);
                        in.tdm[4*j+1]=in.tdm[4*j+3]=echo(i)+near(i);
                        mono[half*240+j]=near(i-2400)+.1*echo(i-2400);
                    }
                    match.add(in,half);
                    residual.add(in,half);
                    spec.add(in.tdm,half);
                }
                bool startup=match.check(selected);
                const auto begin=track.begin()+t*12;
                selected=std::any_of(begin,begin+240,[](int x){return std::abs(x)>65;});
                bool leak=residual.check(mono,true,spec.room.onset());
                spec.measure();
                bool sustained=candidate.update(true,true,startup||leak,mono);
                bool low=local.update(spec,true,startup||match.correlated,sustained,residual.vote(true,startup,spec),
                    !startup&&match.active>=25&&match.correlated&&!match.dominant);
                if(low){
                    if(!q||t<start){falseVotes++;break;}
                    first=t+20-start;
                    break;
                }
            }
            if(q){
                ++trials;
                if(first<0)++absent;
                worst=std::max(worst,first);
                if(first<0||first>=300){
                    if(misses<8)printf("late q=%d level=%d delay=%d at=%d ms\n",q,level,delay,first);
                    ++misses;
                }
            }
        }
    }
    printf("false reductions %d, missed/late %d of %d, latest detection %d ms from clip start\n",falseVotes,misses,trials,worst);
    printf("prompt gain %.3f, no detection within one second %d\n",gain,absent);
    return misses||falseVotes;
}
