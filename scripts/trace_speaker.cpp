// Feed captured stereo frames, the badge's AFE output and VAD events over
// stdin. Reconstruct the two local decision paths without saving raw audio.
#include "../firmware/main/duplex.hpp"
#include "../firmware/main/playout.hpp"
#include <cstdio>

int main(){
    fd::Startup startup;
    fd::Residual residual;
    fd::Spectrum spectrum;
    fd::Duck candidate;
    fd::LocalMute local;
    WirelessHold guard;
    int16_t input[960],mono[480];
    unsigned char event;
    puts("ms,vad,cold,raw_match,matched,independent,vote,spectral,host,device,low,mid,high,ref0,ref1,ref2,clean_rms,ref_rms,correlation");
    for(int tick=0;fread(input,2,960,stdin)==960;tick++){
        if(fread(mono,2,480,stdin)!=480||fread(&event,1,1,stdin)!=1)return 1;
        for(int half=0;half<2;half++){
            fd::Capture in{};
            for(int j=0;j<240;j++){
                auto p=input+half*480+2*j;
                in.tdm[4*j]=p[1];
                in.tdm[4*j+1]=in.tdm[4*j+3]=p[0];
            }
            startup.add(in,half);
            residual.add(in,half);
            spectrum.add(in.tdm,half);
        }
        bool cold=startup.check(tick>0);
        bool match=residual.check(mono,event&1);
        spectrum.measure();
        bool sustained=candidate.update(event&1,true,cold||match,mono);
        bool vote=residual.vote(true,cold,spectrum);
        bool spectral=local.update(spectrum,true,cold||startup.correlated,sustained);
        bool fire=local.hold==25;
        if(vote)local.hold=25;
        bool host=guard.tick(true,spectral||vote);
        double energy=0,ref=0,best=0;
        for(int i=0;i<400;i++)energy+=residual.clean[i]*residual.clean[i];
        for(int i=0;i<528;i++)ref+=residual.reference[i]*residual.reference[i];
        for(int k=0;k<=128;k++){
            double power=0,cross=0;
            for(int i=0;i<400;i++){
                double x=residual.reference[i+k];
                power+=x*x;
                cross+=x*residual.clean[i];
            }
            if(power>3600&&energy>0)best=std::max(best,std::abs(cross)/sqrt(power*energy));
        }
        auto m=spectrum.bands[0],r=spectrum.bands[1];
        printf("%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%.1f,%.1f,%.3f\n",
            20*(tick+1),event&1,cold,startup.correlated,match,residual.independent,vote,fire,host,
            !!(event&2),m[0],m[1],m[2],r[0],r[1],r[2],sqrt(energy/400),sqrt(ref/528),best);
    }
}
