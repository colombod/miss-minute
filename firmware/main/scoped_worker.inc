// RX and TX never wait for the inference worker. IDs belong to the actual
// TX buffer, not to the most recently received WebSocket message.
struct ScopedWorker {
    struct Frame {int16_t pcm[960];unsigned id;
#if defined(MINUTE_GATE_D) || defined(MINUTE_SHADOW)
        unsigned at,seq;
#endif
    };
    QueueHandle_t q=nullptr;
    std::atomic<bool> running{false},closing{false};
    std::atomic<unsigned> playing{0},blocked{0},lastSent{0},lastReply{0};
    fd::ReplyScope replies;
    fd::DrivenReply driven;
    unsigned processed=0,lost=0,requests=0;
#if defined(MINUTE_GATE_D) || defined(MINUTE_SHADOW)
    std::atomic<unsigned> samples10{0};
    static constexpr unsigned capacity=5400;
    ScopeTrace *trace=nullptr;
    unsigned rxStack=0,txStack=0,workerStack=0,sentAt[3]{};
    std::atomic<unsigned> sequence{0};
    unsigned stops[8]{},stopCount=0;
    void noteMute(){
        if(stopCount<8)stops[stopCount++]=samples10.load()*10;
    }
#endif
#if defined(MINUTE_HISTORY) && defined(MINUTE_GATE_D)
    unsigned workerUs=0,rxUs=0,txUs=0,totalUs=0,peakUs=0,overruns=0,searchPeakUs=0;
    static unsigned runtime(){
        TaskStatus_t status{};
        vTaskGetInfo(nullptr,&status,pdFALSE,eInvalid);
        return unsigned(status.ulRunTimeCounter);
    }
#endif
    Frame partial{};
    bool half=false;
    bool start(){
        q=xQueueCreateWithCaps(4,sizeof(Frame),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
        if(!q)return false;
#if defined(MINUTE_GATE_D) || defined(MINUTE_SHADOW)
        trace=static_cast<ScopeTrace*>(heap_caps_calloc(capacity,sizeof(ScopeTrace),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
        if(!trace)return false;
#endif
        begin_session();
        running=true;
        if(xTaskCreatePinnedToCore([](void* p){
            auto *s=static_cast<ScopedWorker*>(p);
            Frame frame;
            while(!s->closing||uxQueueMessagesWaiting(s->q)){
                if(xQueueReceive(s->q,&frame,pdMS_TO_TICKS(20))!=pdTRUE)continue;
#if defined(MINUTE_HISTORY) && defined(MINUTE_GATE_D)
                const auto started=esp_timer_get_time();
#endif
#ifdef MINUTE_SHADOW
                observe_frame(frame.pcm,frame.id); // Observe only. Never latch a mute.
#else
                if(observe_frame(frame.pcm,frame.id)==1 && frame.id)s->blocked=frame.id;
#endif
#if defined(MINUTE_GATE_D) || defined(MINUTE_SHADOW)
#if defined(MINUTE_HISTORY) && defined(MINUTE_GATE_D)
                const unsigned elapsed=unsigned(esp_timer_get_time()-started);
                s->totalUs+=elapsed;
                s->peakUs=std::max(s->peakUs,elapsed);
                s->overruns+=elapsed>20000;
#endif
                if(s->processed<capacity){
                    auto &row=s->trace[s->processed];
                    row.captured=frame.at;row.finished=s->samples10.load()*10;
                    row.id=frame.id;row.sequence=frame.seq;
                    read_scope_trace(&row);
#if defined(MINUTE_HISTORY) && defined(MINUTE_GATE_D)
                    if(row.reserved&16)s->searchPeakUs=std::max(s->searchPeakUs,elapsed);
#endif
                }
#endif
                ++s->processed;
            }
#if defined(MINUTE_GATE_D) || defined(MINUTE_SHADOW)
#if defined(MINUTE_HISTORY) && defined(MINUTE_GATE_D)
            s->workerUs=runtime();
#endif
            s->workerStack=uxTaskGetStackHighWaterMark(nullptr);
#endif
            s->running=false;
            vTaskDelete(nullptr);
        },"minute_scope",8192,this,5,nullptr,0)!=pdPASS){running=false;return false;}
        return true;
    }
    void capture(const fd::Capture& input){
#if defined(MINUTE_GATE_D) || defined(MINUTE_SHADOW)
        partial.at=++samples10*10;
        partial.seq=sequence.load();
#endif
        auto id=playing.load();
        if(!half)partial.id=id;
        else if(partial.id!=id)partial.id=0;
        for(int i=0;i<fd::frame;i++){
            const auto *x=input.tdm+4*i;
            auto *dst=partial.pcm+480*half+2*i;
            dst[0]=(int(x[1])+x[3])/2;dst[1]=x[0];
        }
        if(half){
            partial.id=driven.capture(partial.id,partial.pcm);
            if(xQueueSend(q,&partial,0)!=pdTRUE)++lost;
        }
        half=!half;
    }
    unsigned request(unsigned offered){
        const unsigned id=blocked.load();
        if(!id||lastReply!=id)return 0;
        const unsigned age=replies.request(id,lastSent.load(),offered);
#if defined(MINUTE_GATE_D) || defined(MINUTE_SHADOW)
        if(age&&requests<3)sentAt[requests]=samples10.load()*10;
#endif
        if(age)++requests;
        return age;
    }
    void finish(){
        if(!q)return;
        closing=true;
        while(running)vTaskDelay(1);
        vQueueDeleteWithCaps(q);
        q=nullptr;
#if defined(MINUTE_GATE_D) || defined(MINUTE_SHADOW)
#if defined(MINUTE_HISTORY) && defined(MINUTE_GATE_D)
        message("MMA1 HISTCPU %u %u %u\n",workerUs,rxUs,txUs);
        message("MMA1 HISTTIME %u %u %u\n",totalUs,peakUs,overruns);
        message("MMA1 HISTMEM %u %u %u\n",unsigned(heap_caps_get_minimum_free_size(MALLOC_CAP_INTERNAL)),
                unsigned(heap_caps_get_minimum_free_size(MALLOC_CAP_SPIRAM)),searchPeakUs);
#endif
        message("MMA1 STACKS %u %u %u\n",rxStack,txStack,workerStack);
        message("MMA1 REQUESTS %u %u %u\n",sentAt[0],sentAt[1],sentAt[2]);
        const unsigned bytes=std::min(capacity,processed)*sizeof(ScopeTrace);
        if(bytes){
            auto hash=esp_rom_crc32_le(0,reinterpret_cast<uint8_t*>(trace),bytes);
            if(!message("MMA1 STRACE %u %08x\n",bytes,unsigned(hash))||!sendBytes(trace,bytes))++lost;
        }
        heap_caps_free(trace);
        message("MMA1 MUTES %u %u %u\n",stops[0],stops[1],stops[2]);
#endif
        message("MMA1 FDSCOPE %u %u %u\n",processed,lost,requests);
    }
};
