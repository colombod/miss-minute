#include "portable.cpp"
#include "features.cpp"
extern "C" bool local_frame(const float* x){
    model.step(x);
    return model.onset;
}
