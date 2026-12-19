// Temporary USB-only fixture. Return one action and processing time per frame.
void benchmarkGuard(){
    const int count=exchange(0);
    if(count==400*960+1 && pcm[0]>0 && pcm[0]<4800){
        const int lag=pcm[0];
        begin_session();
        for(int i=0;i<400;++i){
            const int at=480*i-lag;
            uint64_t id=at<4800||at>=177600?0:at<91200?1:2;
            auto start=esp_timer_get_time();
            uint8_t result=observe_frame(pcm+1+i*960,id);
            uint32_t us=uint32_t(esp_timer_get_time()-start);
            // Reuse already consumed input space.
            pcm[i*3]=result;
            memcpy(pcm+i*3+1,&us,4);
            if(i%20==19)vTaskDelay(1);
        }
        if(message("MMA1 GUARD %u %08x\n",2400u,crc(2400)))sendBytes(pcm,2400);
    }else message("MMA1 FDFAILED\n");
    memset(pcm,0,max_reply*2);
    busy=false;
}
