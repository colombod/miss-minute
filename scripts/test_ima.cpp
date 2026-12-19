#include "../firmware/main/ima.hpp"
#include <cstdio>
int main(){
    uint8_t input[961],wire[244],decoded[961];
    while(fread(input,1,961,stdin)==961){
        ima::convert<true>(input,wire);
        ima::convert<false>(wire,decoded);
        fwrite(wire,1,sizeof(wire),stdout);
        fwrite(decoded,1,sizeof(decoded),stdout);
    }
}
