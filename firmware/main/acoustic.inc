// Temporary USB-only instrument. No network open, retry or provider credentials.
// One host exchange per three blocks. A lost host or a tap ends measurement.
__attribute__((noinline)) void roomTest(unsigned ticks,unsigned profile,bool overlay,unsigned trialVolume){
    std::unique_ptr<Duplex> storage(new(std::nothrow) Duplex{});
    if(!storage)return;
    auto &d=*storage;
    d.testProfile=profile;
    d.wireless=true; // Exercise the live near-end selector and room estimator over USB.
    d.overlay=overlay;
    Gateway g;
    interrupt=endLive=false;
    g.slots=static_cast<Gateway::Slot*>(heap_caps_calloc(Gateway::capacity,sizeof(Gateway::Slot),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
    const int saved=volume.load();
    int applied=0;
    bool ok=g.slots&&bsp_extra_codec_volume_set(trialVolume?int(trialVolume):saved,&applied)==ESP_OK&&d.start(0);
    unsigned firstPower=0,firstRun=0,firstVotes=0;
    inLive=ok;
    if(ok)show(Mood::Listen);
    if(ok)ok=message("MMA1 ROOM %u 828\n",ticks);
    g.finished=false;
    struct Sample {Duplex::Sensor sensor; uint16_t flags,ms; uint8_t ima[244];};
    static_assert(sizeof(Sample)==828);
    Sample samples[3]{};
    uint8_t reply[732];
    unsigned start=now(),seq=0;
    while(ok&&seq<ticks&&!endLive&&!interrupt&&now()-start<ticks*20+1500){
        int16_t mono[block];
        if(!d.next(mono)){ok=false;break;}
        // Let USB and the host work while the front end processes the
        // next microphone frame. Consume the reply before the same tick
        // as the synchronous instrument, preserving sequence and receipts.
        if(seq&&seq%3==0){
            if(!readExact(reply,sizeof(reply),500)){ok=false;break;}
            for(unsigned j=0;j<3;j++){
                auto &slot=g.slots[(seq-3+j)%Gateway::capacity];
                if(reply[244*j+3]>88){ok=false;break;}
                ima::convert<false>(reply+244*j,slot.audio);
                slot.delay=now()-slot.at;
            }
            g.returned=seq;
            if(!ok)break;
        }
        fd::Output out{};
        fd::Receipt receipt;
        auto &p=g.playout;
        p.previous=xQueueReceive(d.receipts,&receipt,0)==pdTRUE?
            fd::previous(receipt,d.epoch,g.offered):0;
        const auto before=p.cuts;
        unsigned evidence=d.evidence();
        uint8_t packet[961]{};
        if(!g.tick(false,mono,packet)){ok=false;break;}
        if(p.cuts!=before)d.cut();
        out.seq=p.previous;
        p.previous=0;
        if(out.seq)memcpy(out.mono,packet+1,sizeof(out.mono));
        d.submit(out,seq,mono);
        if(d.firstDuck==seq+1){
            firstPower=d.candidate.power;
            firstRun=d.candidate.run;
            firstVotes=d.candidate.votes;
        }
        show(out.seq?Mood::Speak:Mood::Listen);
        level=envelope(out.seq?out.mono:mono,block);
        auto &s=samples[seq%3];
        s.sensor=d.sensor;
        s.flags=unsigned(d.speech)+2*unsigned(d.duck.load())+4*unsigned(out.seq!=0)+8*unsigned(before!=p.cuts)
            +16*unsigned(d.startup.correlated)+32*unsigned(d.echo)+64*unsigned(d.startup.dominant);
        s.ms=uint16_t(now()-start);
        ima::convert<true>(g.slots[seq%Gateway::capacity].audio,s.ima);
        s.ima[243]|=evidence<<4;
        ++seq;
        if(seq%3)continue;
        if(!message("MMA1 ROOMDATA %u\n",seq)||!sendBytes(samples,sizeof(samples))||
           (seq==ticks&&!readExact(reply,sizeof(reply),500))){ok=false;break;}
    }
    const unsigned elapsed=now()-start;
    inLive=false;
    g.finished=true;
    if(!d.finish())ok=false;
    if(bsp_extra_codec_volume_set(saved,nullptr)!=ESP_OK)ok=false;
    message("MMA1 ROOMVOL %d %d\n",applied,bsp_extra_codec_volume_get());
    message("MMA1 ROOMTIME %u %u %u\n",elapsed,g.playout.gaps,g.playout.lostTicks);
    message("MMA1 ROOMCAUSE %u %u %u\n",firstPower,firstRun,firstVotes);
    message("MMA1 ROOMELF %08x\n",unsigned(esp_app_get_description()->app_elf_sha256[0])<<24|
        unsigned(esp_app_get_description()->app_elf_sha256[1])<<16|
        unsigned(esp_app_get_description()->app_elf_sha256[2])<<8|esp_app_get_description()->app_elf_sha256[3]);
    message("MMA1 ROOMCLIP %u %u %u\n",d.clip[0],d.clip[1],d.clip[2]);
    message("MMA1 ROOMEND %u %u %u\n",seq,unsigned(ok&&seq==ticks),g.playout.cuts);
}
