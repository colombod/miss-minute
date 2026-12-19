#include "observer.hpp"
#include <new>
extern "C" {
unsigned observer_bytes(){return sizeof(minute::Observer);}
void observer_init(void *state){new(state) minute::Observer();}
bool observer_frame(minute::Observer *state,const int16_t *m,const int16_t *r,bool veto){
    return state->tick(m,r,veto);
}
}
