#include "mic_windows.hpp"
#include <cassert>
#include <algorithm>
int main(){
    int16_t input[480];
    for(int i=0;i<480;i++)input[i]=i+1;
    auto silent=[](const int16_t* p){
        return std::all_of(p,p+480,[](int16_t v){return !v;});
    };
    MicWindows m;
    uint32_t now=0xfffffff0;
    assert(silent(m.next(input,now))&&!m.trigger('6',now));
    for(auto key:"12456"){
        if(!key)break;
        assert(m.trigger(key,now)&&!m.trigger(key,now));
        for(unsigned j=0;j<MicWindows::lengths[m.index-1];j++){
            now+=20;
            assert(m.next(input,now)==input);
        }
        assert(silent(m.next(input,now))&&!m.trigger(key,now));
    }
    assert(m.sent==572&&!m.trigger('1',now));
    MicWindows stalled;
    assert(stalled.trigger('1',50));
    assert(silent(stalled.next(input,2671))&&silent(stalled.next(input,51)));
    assert(stalled.trigger('2',3000));
    assert(silent(stalled.next(nullptr,3010))&&silent(stalled.next(input,3020)));
}
