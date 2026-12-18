// Bounded 20 ms credits. The badge clocks the duplex link, so a slow host
// cannot build up an unbounded speaker queue or send stale frames after stop.
constexpr unsigned extendedFrames=120*50;
static_assert(extendedFrames*ima::bytes>=max_reply*2);
bool streamConversation(bool loopback,Gateway *gateway=nullptr,unsigned fixtureFrames=0,bool compactFixture=false,bool muted=false,uint8_t *extra=nullptr){
    if(extra&&(!muted||fixtureFrames!=extendedFrames))return false;
    if(muted&&!compactFixture)return false;
    if(compactFixture&&(!loopback||!gateway||!fixtureFrames||(!extra&&fixtureFrames>max_reply*2/ima::bytes)))return false;
    auto fixture=extra?extra:reinterpret_cast<uint8_t*>(pcm);
    const unsigned start=now();
    unsigned silenceFrames=0;
    if(!gateway){
        if(!message("MMA1 STREAM %08x %u\n",boot,unsigned(loopback)))return false;
        char cmd[40];
        if(!line(cmd,sizeof(cmd),3000)||strcmp(cmd,"BEGIN"))return false;
    }
    if(bsp_audio_voice_open(rate,!loopback)!=ESP_OK)return false;
    // The test path opens the DAC only. The first six DMA buffers are never
    // sent to the host, including any pre-press microphone samples.
    int16_t stereo[block*2]={};
    int16_t mono[block]={};
    struct __attribute__((packed)) Packet {
        uint32_t seq,checksum;
        uint8_t flags;
        int16_t samples[block];
    } packet{};
    auto packetAudio=reinterpret_cast<uint8_t*>(&packet)+offsetof(Packet,flags);
    bool good=true;
    if(!loopback){
        for(int i=0;i<5;i++){
            size_t n=0;
            if(bsp_audio_voice_read(stereo,sizeof(stereo),&n,200)!=ESP_OK || n!=sizeof(stereo)){good=false;break;}
        }
        if(good && bsp_audio_duplex_enable()!=ESP_OK)good=false;
    }
    interrupt=false;endLive=false;inLive=true;
    show(Mood::Listen);
    if(fixtureFrames&&bsp_audio_voice_mute(muted)!=ESP_OK)good=false;
    unsigned seq=0,previous=now(),slow=0,worst=0,voiced=0,first=0;
    const unsigned began=previous;
    CallPolicy policy;
    bool recovering=false;
    const bool normal=gateway&&!loopback&&!fixtureFrames&&!timing.frames&&gateway->adaptive;
    while(good && !endLive && now()-start<CallPolicy::limitMs){
        if(timing.frames&&!timing.longCall&&timing.count>=Timing::limit)break;
        size_t n=0;
        if(!loopback){
            if(bsp_audio_voice_read(stereo,sizeof(stereo),&n,200)!=ESP_OK || n!=sizeof(stereo)){good=false;break;}
            for(int i=0;i<block;i++)mono[i]=(int(stereo[2*i])+stereo[2*i+1])/2;
        }
        if(endLive)break;
        if(fixtureFrames){
            if(seq>=fixtureFrames)break;
            if(compactFixture){
                auto data=fixture+seq*ima::bytes;
                if(data[3]>88){good=false;break;}
                ima::convert<false>(data,packetAudio);
                memcpy(mono,packet.samples,sizeof(mono));
            }else memcpy(mono,pcm+seq*block,sizeof(mono));
        }
        if(gateway){
            bool stop=interrupt.exchange(false);
            bool unavailable=false;
            if(recovering&&!gateway->repairing){
                recovering=false;
                if(gateway->repairError){
                    gateway->reason=gateway->repairError;
                    gateway->transient=!strcmp(gateway->reason,"Check Wi-Fi")||
                                       !strcmp(gateway->reason,"Vercel offline");
                    unavailable=true;
                }else gatewayState="Voice connected";
            }
            if(!recovering){
                if(stop&&!gateway->adaptive)silenceFrames=Gateway::lead+1;
                if(unavailable||!gateway->frame(stop,mono,packetAudio)){
                    unsigned wait=policy.backoff(normal,gateway->transient,endLive,now()-start);
                    if(!wait||!gateway->repair(wait)){good=false;break;}
                    recovering=true;
                    gatewayState="Reconnecting";
                    message("MMA1 REPAIR %u %u\n",policy.repairs,seq);
                }
            }
            if(recovering){packet.flags=0;memset(mono,0,sizeof(mono));}
            if(silenceFrames){packet.flags&=~1;--silenceFrames;}
        }else{
            unsigned crcIn=esp_rom_crc32_le(0,reinterpret_cast<uint8_t*>(mono),sizeof(mono));
            if(!message("MMA1 FRAME %08x %u %08x\n",seq,interrupt.exchange(false)?1:0,crcIn) ||
               !sendBytes(mono,sizeof(mono)) || !readExact(&packet,sizeof(packet),900) ||
               packet.seq!=seq || esp_rom_crc32_le(0,reinterpret_cast<uint8_t*>(&packet.flags),1+sizeof(mono))!=packet.checksum){
                good=false;break;
            }
        }
        seq++;
        if(endLive || (packet.flags&4))break;
        // The repair task owns playout during reconnect. Read it only in a diagnostic.
        auto trace=timing.frames&&gateway&&!recovering?timing.record(seq-1,gateway->playout.cuts):nullptr;
        if(trace){
            trace->tick=now()-began;
            trace->cuts=gateway->playout.cuts;
            memcpy(trace->input,mono,sizeof(mono));
        }
        bool speaking=(packet.flags&1)&&!interrupt;
        if(speaking){
            show(Mood::Speak);
            memcpy(mono,packet.samples,sizeof(mono));
            level=envelope(mono,block);
        }else{
            show(recovering?Mood::Think:Mood::Listen);
            level=envelope(mono,block);
            memset(mono,0,sizeof(mono));
        }
        if(trace)memcpy(trace->output,mono,sizeof(mono));
        if(compactFixture){
            // Preserve the actual speaker input and the cumulative cut count.
            packet.flags=uint8_t(gateway->playout.cuts);
            memcpy(packet.samples,mono,sizeof(mono));
            ima::convert<true>(packetAudio,fixture+(seq-1)*ima::bytes);
        }else if(fixtureFrames)memcpy(pcm+(seq-1)*block,mono,sizeof(mono));
        if(speaking){if(!voiced)first=now()-began;voiced++;}
        for(int i=0;i<block;i++)stereo[2*i]=stereo[2*i+1]=mono[i];
        if(muted)memset(stereo,0,sizeof(stereo));
        if(bsp_audio_voice_write(stereo,sizeof(stereo),&n,200)!=ESP_OK || n!=sizeof(stereo)){good=false;break;}
        unsigned at=now(),interval=at-previous;
        if(seq>5){worst=std::max(worst,interval);if(interval>30)slow++;}
        previous=at;
    }
    inLive=false;
    bsp_audio_voice_mute(true);
    if(bsp_audio_voice_close()!=ESP_OK)good=false;
    if(gateway){
        gateway->abandon=true;
        gateway->joinRepair();
        message("MMA1 CLOCK %u %u %u\n",seq,previous-began,slow);
        message("MMA1 AUDIO %u %u %u\n",worst,voiced,first);
        if(gateway->adaptive){
            wifi_ap_record_t radio{};
            const int signal=esp_wifi_sta_get_ap_info(&radio)==ESP_OK?int(radio.rssi):0;
            message("MMA1 RX %u %u %u\n",unsigned(-signal),
                    unsigned(gateway->returned),gateway->playout.cursor);
            auto &p=gateway->playout;
            message("MMA1 LINK %u %u %u\n",gateway->measured,gateway->percentile(),gateway->maxDelay);
            message("MMA1 BUFFER %u %u %u\n",p.target*20,p.peak*20,gateway->ageSum*20/std::max(1u,gateway->played));
            message("MMA1 GAPS %u %u %u\n",p.gaps,p.lostTicks,p.cuts);
        }
    }
    if(!gateway)message("MMA1 CLOSED %u %u %u\n",seq,now()-start,unsigned(good));
    return good;
}
