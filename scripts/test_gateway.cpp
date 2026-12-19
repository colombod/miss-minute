// Host harness. Compile with temporary empty IDF headers. The gateway,
// ring buffer, compact codec, retry policy and playout code are unmodified.
#include <cassert>
constexpr int FIONREAD=0;
static int ioctl(int,int,int*){return -1;}
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <vector>
#include <string>
using esp_transport_handle_t=void*;
using wifi_ps_type_t=int;
enum {ESP_OK=0,WIFI_PS_NONE=0,WIFI_PS_MIN_MODEM=1,MALLOC_CAP_SPIRAM=2,
      MALLOC_CAP_8BIT=4,IPPROTO_TCP=6,TCP_NODELAY=1,WS_TRANSPORT_OPCODES_BINARY=2,pdPASS=1};
namespace net {
bool ready(){return true;}
const char* token(){return "test";}
const char* host(){return "invalid";}
}
static unsigned clockMs=0;
static int connections=0;
static bool checkProbe=false;
static int mock;
static bool worker=false;
static void (*task)(void*)=nullptr;
static void *arg=nullptr;
static int xTaskCreate(void (*entry)(void*),const char* name,int,void* context,int,void*){
    if(std::string(name)=="minute_relink"){task=entry;arg=context;}
    else worker=true;
    return pdPASS;
}
static void vTaskDelay(unsigned ms){clockMs+=ms;}
static void vTaskDelete(void*){}
static unsigned pdMS_TO_TICKS(unsigned v){return v;}
static int64_t esp_timer_get_time(){return int64_t(clockMs)*1000;}
static void* heap_caps_calloc(size_t n,size_t size,int){return calloc(n,size);}
static void heap_caps_free(void *p){free(p);}
static int esp_wifi_get_ps(int*p){*p=1;return 0;}
static int esp_wifi_set_ps(int){return 0;}
static void esp_transport_close(void*){}
static void esp_transport_destroy(void*){}
static void *esp_transport_ssl_init(){return &mock;}
static void *esp_transport_ws_init(void *p){return p;}
static int esp_crt_bundle_attach;
static void esp_transport_ssl_crt_bundle_attach(void*,int){}
static void esp_transport_ws_set_path(void*,const char*){}
static int esp_transport_ws_set_auth(void*,const char*){return 0;}
static int esp_transport_ws_set_headers(void*,const char* h){
    assert(strstr(h,"X-Minute-Codec: ima3"));
    if(checkProbe)assert(strstr(h,"X-Minute-Check: 1\r\n")&&strstr(h,"X-Minute-Lab: 1\r\n")&&strstr(h,"X-Minute-Audio: fd1\r\n"));
    return 0;
}
static int esp_transport_connect(void*,const char*,int,int){connections++;return 0;}
static int esp_transport_ws_get_upgrade_request_status(void*){return 101;}
static int esp_transport_get_socket(void*){return -1;}
static int setsockopt(int,int,int,const void*,int){return 0;}
static std::vector<uint8_t> sent;
static int esp_transport_write(void*,char* data,int n,int){
    assert(n==732);sent.assign(data,data+n);return n;
}
static int esp_transport_poll_read(void*,int){return -1;}
static int esp_transport_read(void*,char*,int,int){return -1;}
static int esp_transport_ws_get_read_opcode(void*){return 2;}
static int esp_transport_ws_get_read_payload_len(void*){return 732;}
#include "../firmware/main/gateway.hpp"
#include "../firmware/main/reply_scope.hpp"
#include <cstdio>
#include "../firmware/main/duplex.hpp"
#define MINUTE_RESPONSE_SCOPE
// Run the actual TX loop on one queued block. Only the RTOS and physical
// codec are simulated. No receipt is synthesized by the relay test.
struct TestTx {
    struct {unsigned lastSent=0,lastReply=0,playing=0,blocked=0;} scope;
    std::atomic<bool> muted{false},duck{false};
    std::atomic<unsigned> epoch{1};
    bool useScope=true,fixture=false,done=false,failed=false,interrupt=false,endLive=false;
    unsigned submitted=0,txLost=0,txCore=0,tx=1,receipts=2,writes=0;
    bool queued=false,codecMuted=false,shortWrite=false;
    fd::Output block{};
    fd::Receipt receipt{};
    int first=0;
    int xPortGetCoreID(){return 1;}
    int xQueueReceive(unsigned,fd::Output *out,unsigned){
        if(!queued){done=true;return 0;}
        queued=false;*out=block;return pdTRUE;
    }
    int xQueueSend(unsigned,fd::Receipt *ack,unsigned){
        assert(writes==2&&!codecMuted);
        receipt=*ack;return pdTRUE;
    }
    int bsp_audio_voice_mute(bool stop){codecMuted=stop;return ESP_OK;}
    int bsp_audio_voice_write(int32_t *pcm,size_t n,size_t *bytes,unsigned){
        if(codecMuted)for(unsigned i=0;i<n/sizeof(*pcm);i++)assert(!pcm[i]);
        if(!writes)first=pcm[0]/65536;
        ++writes;
        *bytes=n-(shortWrite&&writes==2?1:0);
        return ESP_OK;
    }
    static constexpr int pdTRUE=1;
#include "playback.h"
    unsigned submit(unsigned tick){
        receipt={};done=false;queued=true;writes=0;first=0;
        playback();
        return fd::previous(receipt,epoch,tick);
    }
};
#undef MINUTE_RESPONSE_SCOPE
// Clocked by the JS relay. Inject only the classifier decision.
static int handoff(){
    Gateway g;
    g.duplex=true;
    assert(!g.open());
    fd::ReplyScope replies;
    TestTx driver;
    auto &blocked=driver.scope.blocked;
    unsigned ack=0;
    int16_t mic[480]{1};
    for(unsigned base=0;base<360;base+=3){
        for(unsigned j=0;j<3;j++){
            uint8_t packet[961]{};
            auto &p=g.playout;
            unsigned cuts=p.cuts;
            g.evidence=8;
            if(base+j==105){
                assert(ack && replies.active==1);
                blocked=replies.active;
                g.speechAge=replies.request(blocked,ack,g.offered);
                assert(g.speechAge);
            }
            p.previous=g.speechAge?0:ack;
            assert(g.tick(false,mic,packet));
            if(cuts!=p.cuts){replies.retire();++driver.epoch;}
            unsigned id=replies.tick(p.previous?packet[0]:0);
            auto &out=driver.block;
            out.epoch=driver.epoch;
            out.response=id;
            out.seq=p.previous;
            memcpy(out.mono,packet+1,sizeof(out.mono));
            // Unowned mute during the provider gap, held until new playback.
            driver.duck=base+j>=200 && id==0;
            ack=driver.submit(g.offered);
            assert(!driver.failed && driver.writes==2);
            if(base+j==240)assert(driver.codecMuted);
            int first=driver.first;
            auto &s=g.slots[(base+j)%Gateway::capacity];
            printf("%u %u %u %u %d %u\n",unsigned(s.audio[0]),unsigned(s.evidence),id,ack,int(first),p.cuts);
        }
        fflush(stdout);
        uint8_t wire[732]{},len[2];
        assert(fread(len,1,2,stdin)==2);
        unsigned size=len[0]+256u*len[1];
        assert(size<=732 && fread(wire,1,size,stdin)==size && Gateway::expand(wire,size));
        for(unsigned j=0;j<3;j++){
            auto &s=g.slots[(base+j)%Gateway::capacity];
            ima::convert<false>(wire+j*ima::bytes,s.audio);
            s.delay=60-j*20;
        }
        g.returned=base+3;
    }
    g.finished=true;
    return 0;
}
int main(int argc,char **argv){
    if(argc==2 && !strcmp(argv[1],"handoff"))return handoff();
    TestTx failed;
    failed.block.epoch=failed.block.seq=failed.block.response=1;
    failed.shortWrite=true;
    assert(!failed.submit(1)&&failed.failed&&!failed.submitted);
    for(unsigned mask=0;mask<8;mask++){
        uint8_t expected[732]{},wire[732]{};
        int pos=0;
        for(unsigned j=0;j<3;j++){
            auto b=expected+244*j;
            if(mask&(1<<j)){memset(b,j+1,244);b[0]=3;}
            else b[0]=j==0?10:j==1?2:20;
            int size=b[0]&1?244:1;
            memcpy(wire+pos,b,size);pos+=size;
        }
        assert(Gateway::expand(wire,pos));
        assert(!memcmp(expected,wire,732));
    }
    uint8_t malformed[732]={1};
    assert(!Gateway::expand(malformed,3));
    assert(!Gateway::expand(malformed,245));
    assert(!Gateway::expand(malformed,489));
    Gateway g;
    CallPolicy policy;
    assert(!g.open()&&worker);
    uint8_t out[961]{};
    int16_t mic[480]{};
    mic[0]=555;
    for(unsigned i=0;i<Gateway::capacity;i++){
        clockMs+=20;
        assert(g.tick(false,mic,out));
        assert(out[0]==0);
    }
    assert(!g.tick(false,mic,out)&&g.transient);
    for(int attempt=1;attempt<=2;attempt++){
        unsigned delay=policy.backoff(true,g.transient,false,clockMs);
        assert(delay==unsigned(attempt*1000));
        g.finished=true;
        worker=false;
        assert(g.repair(delay)&&g.repairing);
        task(arg);
        assert(!g.repairing&&!g.repairError&&worker);
        assert(g.offered==0&&g.returned==0&&g.playout.cursor==0);
        mic[0]=attempt;
        for(int i=0;i<3;i++)assert(g.tick(false,mic,out));
        g.transfer(); // One write, then the mock disconnects.
        assert(sent.size()==732&&sent[1]==attempt&&sent[2]==0);
        g.finished=true;
        assert(!g.tick(false,mic,out)&&g.transient);
    }
    assert(!policy.backoff(true,true,false,clockMs)&&connections==3);
    Gateway stopped;
    assert(!stopped.open());
    stopped.finished=true;
    assert(stopped.repair(1000));
    stopped.abandon=true;
    task(arg);
    assert(connections==4&&!stopped.repairing);
    Gateway probe;
    probe.probe=probe.duplex=true;
    checkProbe=true;
    assert(probe.open());
    assert(!probe.open(false,true));
    probe.finished=true;
    checkProbe=false;
    Gateway fd;
    fd.duplex=true;
    assert(!fd.open());
    for(int i=0;i<3;i++){
        fd.evidence=8+i;
        assert(fd.tick(false,mic,out));
    }
    fd.transfer();
    assert(fd.firstFailure.load()==Gateway::PollFailed);
    fd.fail(Gateway::ReadFailed);
    assert(fd.firstFailure.load()==Gateway::PollFailed);
    for(int i=0;i<3;i++)assert(sent[(i+1)*244-1]>>4==8+i);
    fd.finished=true;
    Gateway scoped;
    scoped.duplex=true;
    assert(!scoped.open());
    scoped.evidence=8;
    assert(scoped.tick(false,mic,out));
    scoped.speechAge=1;
    assert(scoped.tick(false,mic,out));
    assert(!scoped.speechAge);
    scoped.speechAge=1;
    assert(scoped.tick(true,mic,out));
    scoped.transfer();
    assert(sent[244]==1 && (sent[487]>>4)==1);
    assert(sent[488]==255 && (sent[731]>>4)==8);
    scoped.finished=true;
    Gateway repeat;
    assert(!repeat.open());
    assert(repeat.tick(false,mic,out));
    repeat.slots[0].audio[0]=130;
    repeat.returned=1;
    assert(repeat.tick(false,mic,out)&&repeat.repeatPrompt);
    repeat.finished=true;
    Gateway idle;
    assert(!idle.open());
    assert(idle.tick(false,mic,out));
    idle.slots[0].audio[0]=20;
    idle.returned=1;
    idle.finished=true;
    assert(!idle.tick(false,mic,out)&&!idle.transient);
    // Reproduce both measured stalls and the dual case where playback
    // has fallen behind despite a healthy network. Protect the old slot.
    for(unsigned retired:{15u,36u}){
        for(bool speakerSlow:{false,true}){
            Gateway stalled;
            assert(!stalled.open());
            const unsigned next=retired+Gateway::capacity;
            stalled.offered=next;
            stalled.measured=stalled.returned=speakerSlow?next:retired;
            stalled.playout.cursor=retired;
            stalled.slots[retired].audio[0]=77;
            int16_t input[480]{};
            uint8_t packet[961]{};
            assert(!stalled.tick(false,input,packet));
            assert(stalled.transient&&!strcmp(stalled.reason,"Audio backlog"));
            assert(stalled.slots[retired].audio[0]==77&&stalled.offered==next);
            stalled.finished=true;
        }
    }
}
