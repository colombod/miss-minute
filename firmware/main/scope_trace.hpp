#pragma once
#include <cstdint>
// Lab only. One row per 20 ms input, on the capture clock. No PCM.
struct ScopeTrace {
    uint32_t captured,finished,id,sequence,run,similarity;
    float score;
    uint8_t result,route,action,reserved;
};
static_assert(sizeof(ScopeTrace)==32);
extern "C" void read_scope_trace(ScopeTrace*);
