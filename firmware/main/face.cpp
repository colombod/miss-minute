#include "face.hpp"
#include <algorithm>
#include <cmath>

namespace minute {
namespace {
constexpr uint16_t rgb(unsigned c) {
    return ((c>>8)&0xf800) | ((c>>5)&0x7e0) | ((c>>3)&0x1f);
}
constexpr auto gold=rgb(0xffaf47),milk=rgb(0xffedb5),dark=rgb(0x1c100b),muted=rgb(0x905330);
struct Dial {
    uint16_t *p;
    void dot(int x,int y,int r,uint16_t c){
        for(int i=std::max(-r,-y);i<=std::min(r,359-y);++i){
            int w=int(sqrtf(float(r*r-i*i)));
            int a=std::max(0,x-w), b=std::min(359,x+w);
            if(a<=b)std::fill(p+360*(i+y)+a,p+360*(i+y)+b+1,c);
        }
    }
    void paint(Frame f){
        const float t=f.ms*.001f;
        bool active=f.mood==Mood::Listen||f.mood==Mood::Speak;
        auto accent=f.mood==Mood::Error?rgb(0xff6857):f.mood==Mood::Speak?rgb(0x72e2bf):gold;
        std::fill(p,p+360*360,dark);
        dot(180,180,176,muted);dot(180,180,174,dark);
        for(int i=0;i<120;++i){
            float a=i*.052359878f;
            float dx=sinf(a),dy=-cosf(a);
            auto color=i%10==0?milk:muted;
            int width=i%10?4:11;
            if(f.mood==Mood::Listen&&i*100<120*f.progress){color=accent;width=12;}
            if(f.mood==Mood::Think&&(int(f.ms/16)+120-i)%120<12){color=milk;width=14;}
            for(int j=0;j<width;++j)dot(180+int((165-j)*dx),180+int((165-j)*dy),1,color);
        }
        // A live level indicator with a moving carrier, stationary at zero input.
        for(int i=-14;i<=14;i++){
            float fade=(15-std::abs(i))/15.f;
            float wave=.55f+.45f*sinf(t*8+i*1.1f)*cosf(t*3+i*.3f);
            int h=2+int(fade*(active?f.level*.62f:14.f+7.f*sinf(t*2))*wave);
            int x=180+i*8;
            for(int j=-h;j<=h;j+=2)dot(x,178+j,2,accent);
        }
    }
};
}
void draw(uint16_t *pixels,Frame f){Dial{pixels}.paint(f);}
}
