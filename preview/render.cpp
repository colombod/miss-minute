#include "../firmware/main/face.hpp"
#include <cstdio>
#include <cstdlib>
int main(int argc,char **argv){
    uint16_t buf[360*360];
    for(int i=0;i<(argc>1?atoi(argv[1]):1);i++){
        auto mood=minute::Mood((i/32)%5);
        minute::draw(buf,{mood,unsigned(i*50),20+(i*19%80),i%32*100/32,mood!=minute::Mood::Error});
        for(auto c:buf){
            putchar((c>>11)*255/31);putchar(((c>>5)&63)*255/63);putchar((c&31)*255/31);
        }
    }
}
