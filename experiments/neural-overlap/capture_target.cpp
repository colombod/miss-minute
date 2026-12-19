#include "paired_capture.hpp"
paired::Encoder state;
extern "C" int encode(const fd::Capture& data,uint32_t seq){
    return static_cast<int>(state.feed(seq,data));
}
