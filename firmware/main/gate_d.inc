// USB is a one-way measurement sink after arming. No host audio in the transport.
void gateD(const char *cmd){
    unsigned nonce=0,ticks=0,gain=0;
    Gateway g;
    if(sscanf(cmd,"D %x %u %u %43[a-z0-9-]",&nonce,&ticks,&gain,g.run)!=4||
       nonce!=boot||ticks<150||ticks>15150||ticks%3||gain<50||gain>80||
       !net::ready()||page!=Page::Voice||timing.armed()||busy.exchange(true)){
        message("MMA1 DREJECT\n");return;
    }
    const int saved=volume.load();
    int applied=0;
    g.duplex=true;g.trialTicks=ticks;
    g.rtt=static_cast<uint16_t*>(heap_caps_calloc(ticks/3,2,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
    bool ok=g.rtt&&bsp_extra_codec_volume_set(gain,&applied)==ESP_OK;
    if(ok){
        const auto err=g.open();
        if(err)message("MMA1 DOPEN %u\n",!strcmp(err,"Check token")?401:0);
        ok=!err&&duplexCall(&g);
    }
    g.release();
    heap_caps_free(g.rtt);
    if(bsp_extra_codec_volume_set(saved,nullptr)!=ESP_OK)ok=false;
    message("MMA1 ROOMVOL %u %u\n",applied,bsp_extra_codec_volume_get());
    message("MMA1 DEND %u %u\n",ok,boot);
    show(Mood::Idle);
    busy=false;
}
