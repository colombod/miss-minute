// USB-only research image. Capture one synchronized mix/reference pair.
// The replay path uses a fresh AFE for every profile, without opening I2S.
bool capturePair(unsigned frames){
#ifdef MINUTE_SHADOW
    // Two 9 s passages from the exact decoded downlink, one uninterrupted session.
    if(frames!=900)return false;
    frames=Duplex::rowLimit;
#else
    if(frames<100||frames>600)return false;
#endif
    std::unique_ptr<Duplex> storage(new(std::nothrow) Duplex{});
    if(!storage)return false;
    auto &d=*storage;
    const unsigned bytes=frames*block*4;
    d.recording=static_cast<int16_t*>(heap_caps_malloc(bytes,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
    if(!d.recording)return false;
    d.recordFrames=frames;
#ifdef MINUTE_SHADOW
    d.useScope=true;
#endif
    d.wireless=true;
    interrupt=endLive=false;
    bool ok=d.start(0);
    inLive=ok;
    if(ok)show(Mood::Listen);
    for(unsigned i=0;ok&&i<frames;i++){
        int16_t mono[block];
        if(endLive||interrupt||!d.next(mono)){ok=false;break;}
        fd::Output out{};
#ifdef MINUTE_SHADOW
        // Allow 20 ms for the first RX frame before the initial TX write.
        constexpr unsigned first=378,second=first+450+100;
        if((i>=first&&i<first+450)||(i>=second&&i<second+450)){
            const bool later=i>=second;
            unsigned offset=i-(later?second:first);
            out.seq=(later?1375:301)+offset;
            memcpy(out.mono,pcm+((later?450:0)+offset)*block,sizeof(out.mono));
        }
        out.response=d.scope.replies.tick(out.seq?(i==first||i==second?99:35):0);
#else
        out.seq=i+1;
        memcpy(out.mono,pcm+i*block,sizeof(out.mono));
#endif
        fd::Receipt discard;
        xQueueReceive(d.receipts,&discard,0);
        d.submit(out,i,mono);
    }
    inLive=false;
    ok=d.finish()&&ok&&d.rowCount==frames;
#ifdef MINUTE_SHADOW
    if(ok){
        auto hash=esp_rom_crc32_le(0,reinterpret_cast<uint8_t*>(d.recording),bytes);
        ok=message("MMA1 FDRESULT %u %08x\n",bytes,unsigned(hash))&&sendBytes(d.recording,bytes);
    }
#else
    if(ok)memcpy(pcm,d.recording,bytes);
#endif
    memset(d.recording,0,bytes);
    heap_caps_free(d.recording);
    return ok;
}
void compareDSP(const char *cmd){
    const bool record=!strcmp(cmd,"FDCAPTURE");
    const int n=exchange(0);
    unsigned bytes=0;
    if(n>0&&n%(2*block)==0){
#ifdef MINUTE_RESPONSE_SCOPE
        if(!strcmp(cmd,"FDSCOPE")){
            Gateway g;
            g.simulated=g.adaptive=g.probe=g.duplex=true;
            g.slots=static_cast<Gateway::Slot*>(heap_caps_calloc(Gateway::capacity,sizeof(Gateway::Slot),MALLOC_CAP_8BIT|MALLOC_CAP_SPIRAM));
            g.finished=false;
            if(g.slots&&n==400*block*2&&duplexCall(&g,400,0))bytes=n;
            g.finished=true;
        }else
#endif
        if(record){
#ifdef MINUTE_SHADOW
            if(n==900*block&&capturePair(900)){
                memset(pcm,0,max_reply*2);
                show(Mood::Idle);
                busy=false;
                return;
            }
#else
            if(capturePair(n/block))bytes=unsigned(n)*4;
#endif
        }else if(duplexCall(nullptr,n/(2*block),!strcmp(cmd,"FDTAIL")?2:!strcmp(cmd,"FDAGGR")?1:0)){
            bytes=n;
        }
    }
    if(bytes){
        if(message("MMA1 FDRESULT %u %08x\n",bytes,crc(bytes)))sendBytes(pcm,bytes);
    }else message("MMA1 FDFAILED\n");
    memset(pcm,0,max_reply*2);
    show(Mood::Idle);
    busy=false;
}
