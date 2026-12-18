// One instance per Duplex lifetime. The single voice task owns the session.
// Only the detector worker mutates GRU state. No codec or link calls on RX.
struct FrozenDuplex {
    struct Frame {
        int16_t pcm[960];
        unsigned id,tick;
    };
    QueueHandle_t q=nullptr;
    std::atomic<bool> running{false},closing{false};
    std::atomic<unsigned> clock10{0},playing{0},blocked{0};
    unsigned samples=0,dropped=0,processed=0,peakUs=0,overruns=0,maxAge=0;
    unsigned cuts=0,mutes=0,decision[2]{},mute[2]{},totalUs=0;
    Frame partial{};
    bool start(unsigned frames){
        samples=frames*2;
        q=xQueueCreateWithCaps(4,sizeof(Frame),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
        if(!q)return false;
        begin_session();
        running=true;
        if(xTaskCreatePinnedToCore([](void *p){
            auto *self=static_cast<FrozenDuplex*>(p);
            self->work();
            self->running=false;
            vTaskDelete(nullptr);
        },"minute_guard",8192,this,5,nullptr,0)!=pdPASS){
            running=false;
            return false;
        }
        return true;
    }
    void capture(const fd::Capture& input){
        unsigned n=clock10.fetch_add(1);
        if(n>=samples)return;
        if(!(n&1))partial.id=playing.load();
        else if(partial.id!=playing.load())partial.id=0;
        for(int i=0;i<240;i++){
            const int16_t *x=input.tdm+4*i;
            int16_t *y=partial.pcm+480*(n&1)+2*i;
            y[0]=(int(x[1])+x[3])/2;
            y[1]=x[0];
        }
        partial.tick=n+1;
        if((n&1)&&xQueueSend(q,&partial,0)!=pdTRUE)++dropped;
    }
    void work(){
        Frame frame;
        while(!closing.load()||uxQueueMessagesWaiting(q)){
            if(xQueueReceive(q,&frame,pdMS_TO_TICKS(20))!=pdTRUE)continue;
            const auto start=esp_timer_get_time();
            const auto result=observe_frame(frame.pcm,frame.id);
            unsigned us=unsigned(esp_timer_get_time()-start);
            totalUs+=us;
            peakUs=std::max(peakUs,us);
            overruns+=us>=20000;
            maxAge=std::max(maxAge,clock10.load()-frame.tick);
            ++processed;
            if(result==1 && frame.id){
                if(cuts<2)decision[cuts]=frame.tick;
                ++cuts;
                blocked=frame.id;
            }
        }
    }
    // TX is the sole codec mute owner while running. Keep feeding zeros to
    // drain DMA and refuse old audio for the entire interrupted response.
    bool render(unsigned id,std::atomic<bool>& muted,int32_t *stereo){
        playing=id;
        const bool stop=id && blocked.load()==id;
        if(stop)memset(stereo,0,2*fd::frame*sizeof(int32_t));
        if(stop!=muted.load()){
            unsigned at=clock10.load();
            if(bsp_audio_voice_mute(stop)!=ESP_OK)return false;
            muted=stop;
            if(stop){
                if(mutes<2)mute[mutes]=at;
                ++mutes;
            }
        }
        return true;
    }
    void finish(){
        closing=true;
        while(running.load())vTaskDelay(1);
        if(q)vQueueDeleteWithCaps(q);
        message("MMA1 FDGUARD %u %u %u\n",processed,dropped,totalUs);
        message("MMA1 FDCOST %u %u %u\n",peakUs,overruns,maxAge);
        message("MMA1 FDCUTS %u %u %u\n",cuts,decision[0],decision[1]);
        message("MMA1 FDMUTES %u %u %u\n",mutes,mute[0],mute[1]);
    }
};
