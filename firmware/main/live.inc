// Fixed 20 ms credits. The badge clocks the duplex link, so a slow host
// cannot build up an unbounded speaker queue or send stale frames after stop.
bool streamConversation(bool loopback,Gateway *gateway=nullptr){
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
    bool good=true;
    if(!loopback){
        for(int i=0;i<5;i++){
            size_t n=0;
            if(bsp_audio_voice_read(stereo,sizeof(stereo),&n,200)!=ESP_OK || n!=sizeof(stereo)){good=false;break;}
        }
        if(good && bsp_audio_duplex_enable()!=ESP_OK)good=false;
    }
    interrupt=false;endLive=false;inLive=true;
    show(Mood::Listen,loopback?"USB test":"Live / connecting");
    unsigned seq=0;
    while(good && !endLive && now()-start<180000){
        size_t n=0;
        if(!loopback){
            if(bsp_audio_voice_read(stereo,sizeof(stereo),&n,200)!=ESP_OK || n!=sizeof(stereo)){good=false;break;}
            for(int i=0;i<block;i++)mono[i]=(int(stereo[2*i])+stereo[2*i+1])/2;
        }
        if(endLive)break;
        if(gateway){
            bool stop=interrupt.exchange(false);
            if(stop)silenceFrames=Gateway::lead+1;
            if(!gateway->frame(stop,mono,&packet.flags)){good=false;break;}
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
        bool speaking=(packet.flags&1)&&!interrupt;
        if(speaking){
            show(Mood::Speak,loopback?"USB test":"Live / tap to cut");
            memcpy(mono,packet.samples,sizeof(mono));
            level=envelope(mono,block);
        }else{
            show(Mood::Listen,loopback?"USB test":(packet.flags&2)?"Live / tap to end":"Live / connecting");
            level=envelope(mono,block);
            memset(mono,0,sizeof(mono));
        }
        for(int i=0;i<block;i++)stereo[2*i]=stereo[2*i+1]=mono[i];
        if(bsp_audio_voice_write(stereo,sizeof(stereo),&n,200)!=ESP_OK || n!=sizeof(stereo)){good=false;break;}
    }
    inLive=false;
    bsp_audio_voice_mute(true);
    if(bsp_audio_voice_close()!=ESP_OK)good=false;
    if(!gateway)message("MMA1 CLOSED %u %u %u\n",seq,now()-start,unsigned(good));
    return good;
}
