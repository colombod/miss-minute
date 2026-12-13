#include "face.hpp"
#include <algorithm>
#include <cmath>

namespace minute {
namespace {
constexpr uint16_t rgb(unsigned c) {
    return ((c>>8)&0xf800) | ((c>>5)&0x7e0) | ((c>>3)&0x1f);
}
constexpr auto gold=rgb(0xffbf55),ivory=rgb(0xfff0cc),ink=rgb(0x32170e),orange=rgb(0xff871a),
               shade=rgb(0xeb580c),brass=rgb(0xa73409),rose=rgb(0xf3503b);
struct Dial {
    uint16_t *p;
    void oval(int x,int y,int rx,int ry,uint16_t c){
        if(rx<=0||ry<=0)return;
        for(int i=std::max(-ry,-y);i<=std::min(ry,359-y);++i){
            int w=int(rx*sqrtf(float(ry*ry-i*i))/ry+.5f);
            int a=std::max(0,x-w), b=std::min(359,x+w);
            if(a<=b)std::fill(p+360*(i+y)+a,p+360*(i+y)+b+1,c);
        }
    }
    void dot(int x,int y,int r,uint16_t c){oval(x,y,r,r,c);}
    void arc(int x,int y,int half,int rise,int width,uint16_t color,int slope=0){
        for(int u=-half;u<=half;++u)
            dot(x+u,y+rise*u*u/(half*half)+slope*u/half,width,color);
    }
    void eye(int x,int y,int look,int lift,int h,int side,Mood mood){
        int brow=mood==Mood::Listen?-5:mood==Mood::Think?side*9:side*2;
        for(int i=-27;i<=28;++i){
            int r=5-3*(i+27)/55;
            dot(x+side*i,y-66+brow+9*i*i/729+i*(mood==Mood::Error?-8:3)/27,r,ink);
        }
        if(h<=8){arc(x,y,34,-6,4,ink);return;}
        oval(x,y+2,41,h+4,ink);
        oval(x,y+3,37,h-1,rgb(0xffcf84));
        oval(x,y,37,h-3,ivory);
        if(h<18)return;
        int px=x+look,py=y+lift*h/48;
        oval(px,py,22,h*7/10,ink);
        oval(px,py+h/5,17,h*4/10,rgb(0x9d4514));
        oval(px,py-2,16,h/2,ink);
        oval(px-7,py-h/3,6,std::min(h/5,8),ivory);
        dot(px+8,py+4,3,ivory);
    }
    void paint(Frame f){
        const float t=f.ms*.001f;
        const bool hear=f.mood==Mood::Listen,talk=f.mood==Mood::Speak,think=f.mood==Mood::Think;
        std::fill(p,p+360*360,ink);
        dot(180,180,178,brass);
        dot(180,178,175,ivory);
        dot(180,178,170,ink);
        dot(180,178,166,shade);
        dot(180,174,162,gold);
        dot(180,178,159,orange);
        // Chunky hour indexes over a tangerine dial. The little sweep of
        // cream ticks shows that the assistant is preparing an answer.
        for(int i=0;i<60;++i){
            float a=i*.104719755f;
            float dx=sinf(a),dy=-cosf(a);
            auto color=i%5?brass:ink;
            if(think && (int(f.ms/30)+60-i)%60<5)color=ivory;
            if(hear && (i<3 || i>57 || (f.progress&&i*100<60*f.progress)))color=ivory;
            if(i%5)dot(180+int(151*dx),180+int(151*dy),2,color);
            else{
                int end=i%15?141:136;
                for(int r=153;r>=end;r--)dot(180+int(r*dx),180+int(r*dy),i%15?4:5,color);
            }
        }
        auto wifi=f.joined?ink:brass;
        arc(180,57,10,4,1,wifi);arc(180,63,6,2,1,wifi);dot(180,69,2,wifi);
        if(!f.joined)for(int j=-9;j<=9;++j)dot(180+j,63-j,2,ink);
        int y=158+int(2*sinf(t*2))+(hear?-4:talk?2:0);
        unsigned blink=f.ms%4570;
        int h=hear?50:46;
        if(blink>3850&&blink<4070)h=h*std::abs(int(blink)-3960)/110;
        int look=think?8:hear?0:int(5*sinf(t*1.14f));
        for(int side:{-1,1}){
            int x=180+side*53;
            eye(x,y-2,look-side*5,think?-8:1,h,side,f.mood);
            int cheek=180+side*96;
            oval(cheek,y+50,21,12,rgb(0xff6419));
            dot(cheek-9,y+49,2,brass);dot(cheek,y+54,2,brass);dot(cheek+9,y+47,2,brass);
        }
        oval(180,y+32,11,8,ink);oval(180,y+30,8,5,shade);oval(177,y+29,4,2,ivory);
        if(think){oval(193,y+76,11,13,ink);}
        else if(f.mood==Mood::Error)arc(180,y+75,28,8,4,ink);
        else if(hear)arc(180,y+82,34,-10,4,ink);
        else{
            const int mouth=y+64;
            int opening=talk?std::clamp(f.level*23/100,0,23):5;
            int width=talk?49-opening/3:58;
            for(int u=-width;u<=width;++u){
                int d=width*width-u*u;
                int top=mouth+10*d/(width*width)-u*4/width;
                int bottom=mouth+(32+opening)*d/(width*width)-u*4/width;
                for(int v=top;v<=bottom;++v){
                    auto color=v<top+12&&std::abs(u)<width-8?ivory:
                        (v>mouth+20+opening/2+(u+6)*(u+6)/50?rose:ink);
                    p[v*360+180+u]=color;
                }
            }
            arc(180,mouth+10,width,-10,3,ink,-4);
            arc(180,mouth+32+opening,width,-32-opening,3,ink,-4);
            for(int side:{-1,1})arc(180+side*width,mouth-1-side*4,7,3,2,ink,side*3);
        }
        if(hear||talk){
            for(int i=-2;i<=2;++i){
                int amp=3+std::clamp(f.level,0,100)*(4-std::abs(i))/45;
                oval(180+8*i,296,2,amp,hear?ivory:ink);
            }
        }
    }
};
}
void draw(uint16_t *pixels,Frame f){Dial{pixels}.paint(f);}
}
