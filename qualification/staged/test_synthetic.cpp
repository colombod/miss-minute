#include "synthetic.hpp"
#include <cassert>
#include <algorithm>
#include <cstdio>

int main(){
    SyntheticInput input;
    auto silence=[&]{
        const auto* samples=input.next();
        assert(std::all_of(samples,samples+480,[](auto x){return x==0;}));
    };
    silence();
    for(const auto& clip:SyntheticInput::clips){
        assert(!input.trigger('0'));
        assert(input.trigger(clip.key));
        assert(!input.trigger(clip.key));
        for(unsigned n=0;n<clip.frames;n++){
            auto data=input.next();
            assert(data==clip.pcm+480*n);
            assert(std::fwrite(data,2,480,stdout)==480);
        }
        silence();
        assert(!input.trigger(clip.key));
    }
    assert(input.index==5&&!input.active);
}
