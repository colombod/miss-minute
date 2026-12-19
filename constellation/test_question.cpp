#include <initializer_list>
#include "../firmware/main/question.h"
#include <cassert>
int main(){
    QuestionWindow w;
    assert(!w.consume(true,true,20,1));
    for(bool question:{false,true})for(bool enabled:{false,true}){
        w.arm(question,enabled,20,1);
        assert(w.consume(true,true,500,1)==(question&&enabled));
        assert(!w.consume(true,true,501,1));
    }
    w.arm(true,true,20,1); assert(!w.consume(false,true,300,1));
    w.arm(true,true,20,1); assert(!w.consume(true,true,300,2));
    w.arm(true,true,20,1); assert(!w.consume(true,false,300,1));
    w.arm(true,true,20,1); assert(!w.consume(true,true,8020,1));
    w.arm(true,true,UINT32_MAX-10,1); assert(w.consume(true,true,20,1));
}
