#pragma once
#include <cstdint>

// Single owner, one authenticated socket lifetime. RX retains its existing
// 240-slot ring. The TX worker must copy samples before returning to the
// coordinator, never retain a pointer into the ring. No PLL or clock reset
// during a hold. This class accepts decisions, never classifies audio.
namespace minute {
struct Key {
    uint32_t connection=0, epoch=0, serial=0;
    explicit operator bool() const { return serial!=0; }
    bool operator==(const Key &b)const{
        return serial==b.serial && connection==b.connection && epoch==b.epoch;
    }
};
struct Write {
    Key key{};
    uint32_t seq=0, offset=0, count=0;
};
struct Decision {
    Key key{};
    uint32_t observed=0;
};
enum class Fault {none, overrun, sequence, write, receipt, exhausted};
class Recovery {
    static constexpr uint32_t limit=240,holdFrames=20;
    const uint32_t connection;
    uint32_t epoch=1,serial=0,clock=0,first=0,ready=0,offset=0;
    uint32_t opened=0,lastEdge=0;
    Key pending{};
    Write worker{};
    bool playing=false;
    Fault error=Fault::none;
    Key issue(){
        if(serial==UINT32_MAX){error=Fault::exhausted;return {};}
        return {connection,epoch,++serial};
    }
public:
    explicit Recovery(uint32_t nonce):connection(nonce){
        if(!nonce)error=Fault::sequence;
    }
    uint32_t tick()const{return clock;}
    uint32_t generation()const{return epoch;}
    uint32_t cursor()const{return first;}
    uint32_t sample()const{return offset;}
    bool held()const{return bool(pending);}
    Fault fault()const{return error;}
    // Called before publishing capture sequence clock-1. Retain the old
    // slot until its entire voiced prefix has been acknowledged.
    bool capture(){
        if(clock==UINT32_MAX){error=Fault::exhausted;return false;}
        ++clock;
        if(pending&&clock-opened>=holdFrames)pending={};
        if(clock-first>limit&&error==Fault::none)error=Fault::overrun;
        return error==Fault::none;
    }
    // Link delivers monotonically ordered frames, including silence.
    bool receive(uint32_t generation,uint32_t seq){
        if(error!=Fault::none||generation!=epoch||seq<ready)return false;
        if(seq!=ready||seq>=clock){error=Fault::sequence;return false;}
        ++ready;
        return true;
    }
    // When speech starts within a reply gap, inspect the head BEFORE
    // issuing a write. Only a ready voiced frame about to be claimed in
    // the active epoch may arm this path. Never inspect a future slot.
    Key suspect(uint32_t edge,bool active=true,bool headVoiced=false){
        if(error!=Fault::none||edge!=clock||edge<=lastEdge)return {};
        lastEdge=edge;
        if(!active||pending||first==ready||clock-first+holdFrames>limit)return {};
        if(!playing&&(!headVoiced||worker.key))return {};
        pending=issue();
        opened=clock;
        return pending;
    }
    // score.observed is an absolute capture sequence on this connection.
    // The local ticket is required even if remote speech detection is valid.
    bool settle(Decision score,bool confirm){
        if(error!=Fault::none||!pending||!(score.key==pending)||
           score.observed<=opened||score.observed>clock||clock-opened>=holdFrames)return false;
        pending={};
        if(confirm){
            if(epoch==UINT32_MAX){error=Fault::exhausted;return false;}
            ++epoch;
            first=ready=clock;
            playing=false;
            offset=0;
            // Keep the worker occupied until its old completion arrives.
            // There can never be two simultaneous hardware submissions.
        }
        return true;
    }
    Write claim(){
        if(error!=Fault::none||pending||worker.key||first==ready)return {};
        worker={issue(),first,offset,240-offset%240};
        return worker;
    }
    // The coordinator records a synchronous accepted prefix, never merely
    // a queued write. No receipt is emitted for a partial or retired frame.
    bool complete(Key key,uint32_t accepted,bool known,bool voiced,uint32_t &receipt){
        receipt=0;
        if(error!=Fault::none||!worker.key||!(key==worker.key))return false;
        const auto w=worker;
        worker={};
        if(!known||accepted>w.count){error=Fault::write;return false;}
        if(key.epoch!=epoch)return false;
        if(accepted)playing=voiced;
        offset+=accepted;
        if(offset==480){
            if(voiced){
                const auto age=clock-first;
                if(age==0||age>=255){error=Fault::receipt;return false;}
                receipt=first+1; // matches fd::previous and Playout::previous
            }
            offset=0;
            ++first;
        }
        return true;
    }
};
}
