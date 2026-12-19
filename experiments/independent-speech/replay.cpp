#include "turn-guard/stream.cpp"
#include <cstdint>
#include <cmath>

// Run the frozen front and classifier once. A second instance of the same
// guard can decline an otherwise accepted vote without spending the reply.
extern "C" void measure(const int16_t *pcm,const uint64_t *ids,int count,
                        uint8_t *actions,double *raw){
    begin_session();
    for(int j=0;j<count;j++){
        actions[j]=observe_frame(pcm+960*j,ids[j]);
        double *v=raw+j*5;
        for(int k=0;k<32;k++){
            double r=front.s.bands[0][k],p=front.s.bands[1][k];
            double scale=1.+weights::floor_gain[k]*p;
            v[0]+=r*r;v[1]+=p*p;v[2]+=scale*scale;v[3]+=r*p;
        }
        v[4]=model.net.run;
    }
}
extern "C" void screen(const double *raw,const uint64_t *ids,int count,
                       const uint64_t *grid,const uint64_t *bounds,int length,
                       uint8_t *actions){
    temporal::Detector candidate;
    for(int j=0;j<count;j++){
        const double *v=raw+j*5;
        temporal::Frame f{v[0],v[1],v[2],v[3],false};
        temporal::Decision decision{};
        auto result=candidate.step(ids[j],unsigned(v[4]),f,decision);
        if(result==playback::cut){
            double r=0,b=0;
            for(auto &x:candidate.win){r+=x.r;b+=x.b;}
            auto it=std::lower_bound(grid,grid+length,uint64_t(std::ceil(b)));
            if(it==grid+length || uint64_t(r)<=bounds[it-grid]){
                candidate.spent=false;
                result=playback::echo;
            }
        }
        actions[j]=result;
    }
}
