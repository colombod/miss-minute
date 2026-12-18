// One diagnostic call after a deliberate long hold. No flash writes.
// The serial controller must still be present after the codec has closed.
#include "capture.hpp"
struct Timing {
    struct Frame {
        uint32_t tick,cuts;
        int16_t input[block],output[block];
    };
    static constexpr unsigned limit=Capture::limit;
    bool longCall=false;
    Capture capture{};
    Frame *record(unsigned seq,unsigned cuts){
        if(!frames)return nullptr;
        if(!longCall)return &frames[count++];
        const int index=capture.select(seq,cuts);
        count=capture.count;
        return index<0?nullptr:&frames[index];
    }
    std::atomic<unsigned> armedAt{0};
    Frame *frames=nullptr;
    unsigned count=0;
    bool armed(){
        unsigned t=armedAt.load();
        return t&&now()-t<120000;
    }
    bool begin(){
        if(!armed())return false;
        armedAt=0;count=0;capture=Capture{};
        frames=static_cast<Frame*>(heap_caps_calloc(limit,sizeof(Frame),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
        if(!frames)message("MMA1 NO_MEMORY\n");
        return frames;
    }
    void finish(){
        if(!frames)return;
        unsigned bytes=count*sizeof(Frame),challenge=esp_random(),echoed=0;
        char buf[64];
        if(bytes&&message("MMA1 TRACE %08x %u %08x\n",challenge,bytes,
            esp_rom_crc32_le(0,reinterpret_cast<uint8_t*>(frames),bytes))&&
            line(buf,sizeof(buf),1800)&&sscanf(buf,"READ %x",&echoed)==1&&echoed==challenge)
            sendBytes(frames,bytes);
        memset(frames,0,limit*sizeof(Frame));
        heap_caps_free(frames);
        frames=nullptr;
    }
} timing;
