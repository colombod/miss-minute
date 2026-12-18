#pragma once
#include <cmath>
#include <algorithm>
#include <cstdint>

namespace fd {
// Separate raw microphone bands and the post-AFE floor. One 240 ms
// block of quiet is enough to start. Its lower quartile ignores brief
// impacts. Rise slowly afterwards and release faster as the room quiets.
struct Room {
    uint16_t block[18][12]{},floor[18]{};
    unsigned used=0,settle=0;
    bool ready=false;
    unsigned onset() const {return ready?std::clamp(3u*floor[17],25u,160u):55u;}
    unsigned above(unsigned k,unsigned mic) const {
        return ready&&mic<=3u*floor[k]?0:mic;
    }
    void observe(const uint16_t (&bands)[64],const int16_t *mono,bool eligible){
        if(!eligible){used=0;settle=6;return;}
        if(settle){--settle;return;}
        float power=0;
        for(int i=0;i<480;i+=6){
            int sum=0;
            for(int j=0;j<6;j++)sum+=mono[i+j];
            const float avg=sum/6.f;
            power+=avg*avg;
        }
        // Digital silence is not a measurement of room noise.
        if(power==0){used=0;return;}
        for(int k=0;k<17;k++)block[k][used]=bands[k];
        block[17][used]=uint16_t(sqrtf(power/80));
        if(++used<12)return;
        for(int k=0;k<18;k++){
            auto row=block[k];
            std::nth_element(row,row+3,row+12);
            const unsigned sample=row[3],prior=floor[k];
            floor[k]=!ready?sample:sample>prior?(3*prior+sample+3)/4:(prior+sample)/2;
        }
        used=0;
        ready=true;
    }
};

// Hann-windowed synchronous microphone and electrical reference. Pack the
// two real channels into one complex transform. 4 bins per 187.5 Hz band.
struct Spectrum {
    Room room;
    struct Pair {float x,y;};
    Pair data[512]{},roots[256]{};
    float window[480]{};
    uint16_t bands[2][64]{};
    Spectrum(){
        constexpr float tau=6.28318530718f;
        for(int i=0;i<256;i++)roots[i]={cosf(tau*i/512),-sinf(tau*i/512)};
        for(int i=0;i<480;i++)window[i]=.5f-.5f*cosf(tau*i/480);
    }
    void add(const int16_t *tdm,int half){
        for(int j=0;j<240;j++){
            const int i=half*240+j;
            auto p=tdm+j*4;
            data[i]={window[i]*.5f*(int(p[1])+p[3]),window[i]*p[0]};
        }
    }
    void measure(){
        for(int i=480;i<512;i++)data[i]={};
        for(int i=1,j=0;i<512;i++){
            int b=256;
            while(j&b){j^=b;b>>=1;}
            j|=b;
            if(i<j)std::swap(data[i],data[j]);
        }
        for(int n=1;n<512;n*=2)
            for(int i=0;i<512;i+=2*n)
                for(int j=0;j<n;j++){
                    auto a=data[i+j],b=data[i+j+n],w=roots[j*(256/n)];
                    const float u=w.x*b.x-w.y*b.y, v=w.y*b.x+w.x*b.y;
                    data[i+j]={a.x+u,a.y+v};
                    data[i+j+n]={a.x-u,a.y-v};
                }
        float m=0,r=0;
        for(int k=1;k<=255;k++){
            const auto a=data[k],b=data[512-k];
            m+=(a.x+b.x)*(a.x+b.x)+(a.y-b.y)*(a.y-b.y);
            r+=(a.x-b.x)*(a.x-b.x)+(a.y+b.y)*(a.y+b.y);
            if(k%4==3){
                bands[0][k/4]=std::min(65535.f,sqrtf(m/184320));
                bands[1][k/4]=std::min(65535.f,sqrtf(r/184320));
                m=r=0;
            }
        }
    }
};

// Only playout-selected blocks start this window. A queued response
// cannot arm it. Match 30 overlap ticks plus DMA and receipt delay.
struct SpeakerTail {
    unsigned remaining=0;
    bool tick(bool selected){
        if(selected)remaining=35;
        else if(remaining)--remaining;
        return remaining!=0;
    }
    unsigned evidence(bool speech,bool duck,bool echo) const {
        const bool voice=speech&&(!remaining||duck);
        return 8u|unsigned(voice)|(unsigned(duck)<<1)|(unsigned(echo)<<2);
    }
};

// Empirical upper-band gains for the 1.85B at 24/24 dB. Require evidence
// across multiple 187.5 Hz bands above the hardware speaker reference.
struct LocalMute {
    // A weak vowel can arrive before AFE classification. Require two
    // adjacent broad frames, a rise from the preceding 80 ms, and a
    // fundamental above the electrical reference. Reject bass impacts.
    unsigned bassHistory[5]{},historySize=0;
    unsigned background[11]{};
    unsigned frication=0,independentBands=0;
    bool priorBody=false,priorCore=false,priorUpper=false;
    bool previousBroad=false,previousClear=false,previousWide=false,previousPeak=false;
    bool risingVoice(unsigned low,unsigned mid,unsigned upper,unsigned next,
                     unsigned refLow,unsigned refMid,bool veto,unsigned refUpper=0,
                     bool consonant=false){
        const bool broad=!veto&&low>=22&&5*low<=4*mid&&
                         mid>=75&&upper>=100&&next>=70;
        // The loudspeaker can mask the middle band while the upper
        // neighbor still has independent energy. Count only its excess.
        const unsigned extra=upper>refUpper?upper-refUpper:0;
        const bool clear=broad&&mid>=110&&3*mid+extra>refMid+75;
        // Permit slight masking only with additional low-band support.
        const bool wide=broad&&low>=35&&100*low>=2500+9*refLow&&
                        (upper>=refUpper||(8*upper>=7*refUpper&&2*low>=refLow));
        const unsigned floor=*std::min_element(bassHistory+1,bassHistory+5);
        // A fan raises the low band during speaker vowels. Track the
        // preceding 200 ms minus estimated speaker leakage, excluding
        // both candidate frames. A short dip must not rearm the fan.
        unsigned sum=0;
        for(int i=10;i>0;--i){sum+=background[i];background[i]=background[i-1];}
        background[0]=8*low>refLow?8*low-refLow:0;
        const unsigned peak=std::max(low,bassHistory[0]);
        const bool rise=historySize==5&&peak>=floor+16&&24*peak>sum;
        // A brief unvoiced consonant followed by a vowel can be recognized
        // even when the speaker masks the vowel's middle harmonics.
        const bool body=!veto&&low>=14&&5*low<=4*mid&&mid>=50&&upper>=50&&next>=36;
        const bool core=body&&low>=26&&mid>=75&&9*mid>=2*refMid&&upper>=85;
        const bool upperRise=body&&low>=25&&mid>=85&&5*upper>9*refUpper+200;
        const unsigned attackPower=10*std::max(background[0],background[1]);
        const bool onset=attackPower>sum+80*16||upperRise||priorUpper;
        // A speaker vowel with a small bass fluctuation also passes
        // the shape test. Require independent energy during the attack.
        const bool excess=mid>=50&&(100*mid>36*refMid||2*upper>3*refUpper+80||
                          (mid>=130&&40*mid>11*refMid&&attackPower>sum+80*22));
        independentBands=((independentBands<<1)|unsigned(!veto&&excess))&7;
        const bool soft=consonant&&onset&&body&&priorBody&&(core||priorCore)&&independentBands;
        priorBody=body;priorCore=core;priorUpper=upperRise;
        const bool hit=soft||(rise&&broad&&previousBroad&&(clear||previousClear)&&
                            (wide||previousWide)&&(mid>=220||previousPeak));
        previousPeak=broad&&mid>=220;
        previousBroad=broad;previousClear=clear;previousWide=wide;
        for(int i=4;i>0;i--)bassHistory[i]=bassHistory[i-1];
        bassHistory[0]=low;
        if(historySize<5)historySize++;
        return hit;
    }
    bool attack=false;
    bool priorPeak=false,priorShoulder=false;
    unsigned lastLow=0,lastMid=0;
    bool envelope(unsigned l,unsigned m,unsigned h,unsigned ref,bool echo){
        // A peak above the reference can fall on either side of the
        // frame boundary. Its neighbour must carry all three bands.
        const bool strong=!echo&&l>=25&&m>=280&&h>=75&&10*m>1800+6*ref;
        const bool adjacent=!echo&&l>=25&&m>=150&&h>=45;
        const bool supported=!echo&&l>=20&&m>=150&&h>=45&&10*m>=6*ref;
        const bool across=supported&&lastLow&&lastLow+l>=65&&std::max(lastLow,l)>=60&&lastMid+m>=500&&std::max(lastMid,m)>=280;
        lastLow=supported?l:0;lastMid=supported?m:0;
        const bool pair=across||(priorPeak&&adjacent)||(priorShoulder&&strong);
        priorPeak=strong;priorShoulder=adjacent;
        return pair;
    }
    unsigned harmonicRun=0;
    bool harmonics(bool vowel,bool strong,bool echo){
        if(echo||!vowel){harmonicRun=0;return false;}
        bool confirmed=harmonicRun>=2||(strong&&harmonicRun>=1);
        harmonicRun=std::min(2u,harmonicRun+1);
        return confirmed;
    }
    unsigned previous[17]{},hold=0,last=0,older=0,voiced=0;
    bool distributed=false;
    bool update(const Spectrum &s,bool playing,bool echo,bool sustained,bool near=false,bool weakMatch=false){
        auto signal=[&](unsigned k){return s.room.above(k,s.bands[0][k]);};
        constexpr unsigned gain[]={1,1,2,4,9,15,19,20,17,15,12,9,7,7,7,7,8};
        unsigned peak=0,sum=0,count=0;
        for(int k=2;k<17;k++){
            const unsigned ref=s.bands[1][k],mic=signal(k);
            const unsigned floor=135*gain[k]*(2+std::max(ref,previous[k]*35/100))/100;
            previous[k]=ref;
            if(mic>floor+30){
                ++count;
                sum+=mic-floor;
                peak=std::max(peak,mic-floor);
            }
        }
        if(!playing){
            historySize=frication=independentBands=0;
            priorBody=priorCore=priorUpper=false;
            std::fill_n(background,11,0);
            previousBroad=previousClear=previousWide=previousPeak=false;
            priorPeak=priorShoulder=attack=distributed=false;
            lastLow=lastMid=hold=last=older=voiced=harmonicRun=0;
            return false;
        }
        // The fundamental can support upper harmonics, never a tone alone.
        const bool fundamental=signal(1)>160+unsigned(s.bands[1][1]);
        const bool strong=count>=2&&peak>=100&&sum>=180;
        const bool support=peak>=165||(peak>=85&&count>=2)||(peak>=55&&fundamental);
        // Below 563 Hz the small speaker rolls off. A vowel masked by
        // louder upper bands can still exceed the measured bass ceiling.
        // Require neighbouring bands and a second observation.
        const unsigned mid=signal(1);
        const bool spread=signal(0)>=25&&mid>=160&&signal(2)>=90;
        const bool bass=spread&&mid>=300&&mid>130u+s.bands[1][1]/2u;
        const unsigned score=echo?0:(strong||bass)?2:(support||spread)?1:0;
        // Impacts and narrow sweeps can trigger two upper-band votes.
        // Look for low harmonics together, above electrical leakage, in
        // the same three frames. Do not accrue support during echo.
        const unsigned low=signal(0);
        // In the gaps between words a quieter vowel can still carry
        // clear harmonics. Require four distinct bands above leakage.
        // A softer vowel may distribute its energy across neighboring
        // bands. Keep the four-band, total energy and reference tests.
        const bool adjacent=low>=25&&signal(2)>=150&&signal(3)>=120&&
                            s.bands[1][2]<=10&&s.bands[1][3]<=10;
        const bool wide=!echo&&low>=12&&mid>=100&&signal(2)>=80&&
                        s.bands[1][0]<=10&&s.bands[1][1]<=10&&(peak>=200||adjacent)&&sum>=400&&count>=4;
        const bool quietVowel=wide&&distributed;
        distributed=wide;
        const bool voice=!echo&&low>=38&&low>25u+s.bands[1][0]/5u&&
                         mid>=190&&signal(2)>=90;
        voiced=((voiced<<1)|unsigned(voice))&7u;
        // Speaker energy can mask the higher bands while a near-end
        // fundamental and its neighbours remain visible below 563 Hz.
        const bool vowel=signal(2)>=90&&
            ((low>=70&&low>40u+s.bands[1][0]/6u&&mid>=155)||
             (low>=35&&low>20u+s.bands[1][0]/8u&&mid>=220&&mid>100u+s.bands[1][1]/2u));
        const bool harmonic=harmonics(vowel,mid>=245,echo);
        // A voiced attack can decay below the onset threshold on the
        // next frame. Require support relative to the speaker on BOTH.
        const bool independent=!echo&&10*mid>=6u*s.bands[1][1];
        const bool confirmed=attack&&independent&&low>=28&&mid>=185&&signal(2)>=75;
        attack=independent&&low>=38&&mid>=300&&signal(2)>=90;
        // A single low-frequency impact between unrelated upper-band
        // peaks must not turn them into a voiced onset.
        const bool repeated=(voiced&(voiced-1))!=0;
        const bool paired=envelope(low,mid,signal(2),s.bands[1][1],echo);
        // 3.75–3.94 or 9.56–10.13 kHz excess over the board's synchronous
        // reference, 60–240 ms before the vowel. Never mute on hiss alone.
        bool hiss=s.bands[0][20]>12u*s.bands[1][20]+12;
        for(unsigned k=51;k<=53;k++)hiss|=s.bands[0][k]>10u*s.bands[1][k]+10;
        frication=(frication<<1)|unsigned(hiss);
        const bool early=risingVoice(low,mid,signal(2),signal(3),s.bands[1][0],s.bands[1][1],
                                     echo&&!weakMatch,s.bands[1][2],frication&0x1ff8u);
        const bool fire=early||near||paired||confirmed||quietVowel||harmonic||(repeated&&((score&&last&&(score==2||last==2||sustained))||
                        (score==2&&older==2)));
        older=last;
        last=score;
        if(fire)hold=25;
        else if(hold)--hold;
        return hold!=0;
    }
};
}
